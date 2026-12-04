"""API du pilote automatique Eagle-1.

Toute la logique d'apprentissage par renforcement est ici : le modèle, le
simulateur et l'historique. Les interfaces (graphique, tableau de bord) ne
font que des appels HTTP.

Lancer le service : `make api`, soit
`uvicorn api.main:app --app-dir src`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response

from rl_pilot.config import PROCESSED_DATA_DIR
from rl_pilot.pilots import ACTION_NAMES, BEST_MODEL_PATH, DQNPilot
from rl_pilot.simulation import Episode, play_episode, render_video
from rl_pilot.stats import decisions_by, summarize
from rl_pilot.storage import RunStore

from . import schemas

DESCRIPTION = """
Pilote automatique du module d'atterrissage **Eagle-1** (`LunarLander-v3`).

* `POST /play` : l'action du pilote pour un état donné.
* `POST /episodes` : joue une partie complète côté serveur.
* `GET /episodes/{id}/video` : la vidéo d'une partie.
* `GET /runs`, `GET /stats`, `GET /stats/decisions` : l'historique et ses
  statistiques, pour le tableau de bord.
"""


def get_pilot(request: Request) -> DQNPilot:
    """Renvoie le pilote chargé au démarrage."""
    return request.app.state.pilot


def get_store(request: Request) -> RunStore:
    """Renvoie l'historique des parties."""
    return request.app.state.store


PilotDep = Annotated[DQNPilot, Depends(get_pilot)]
StoreDep = Annotated[RunStore, Depends(get_store)]


def _summary(row: dict) -> schemas.RunSummary:
    """Convertit une ligne de la table `runs` en résumé."""
    return schemas.RunSummary(**{**row, "success": bool(row["success"])})


def _detail(store: RunStore, run: dict) -> schemas.EpisodeDetail:
    """Assemble une partie : son résumé et tous ses pas."""
    steps = [
        schemas.StepRecord(
            **{
                k: v
                for k, v in row.items()
                if k not in {"run_id", "q0", "q1", "q2", "q3"}
            },
            action_name=ACTION_NAMES[row["action"]],
            q_values=[row["q0"], row["q1"], row["q2"], row["q3"]],
        )
        for row in store.steps(run["id"])
    ]
    return schemas.EpisodeDetail(run=_summary(run), steps=steps)


def _record(pilot: DQNPilot, episode: Episode, store: RunStore) -> dict:
    """Enregistre un épisode et renvoie sa ligne de résumé."""
    run_id = store.add(episode, pilot.name)
    run = store.get(run_id)
    if run is None:
        raise RuntimeError(
            f"La partie {run_id} vient d'être écrite mais est introuvable."
        )
    return run


# Le modèle et la base se changent par variables d'environnement.
MODEL_PATH = Path(os.environ.get("RL_PILOT_MODEL", BEST_MODEL_PATH))
DB_PATH = Path(os.environ.get("RL_PILOT_DB", PROCESSED_DATA_DIR / "runs.db"))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Charge le modèle une seule fois, au démarrage."""
    app.state.pilot = DQNPilot.load(MODEL_PATH)
    app.state.store = RunStore(DB_PATH)
    app.state.model_name = MODEL_PATH.name
    yield


app = FastAPI(
    title="Pilote automatique Eagle-1",
    description=DESCRIPTION,
    version="0.9.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["service"])
def health(request: Request, store: StoreDep) -> schemas.Health:
    """Vérifie que le service tourne et que le modèle est chargé."""
    return schemas.Health(
        status="ok", model=request.app.state.model_name, runs=store.count()
    )


@app.post("/play", tags=["pilote"])
def play(body: schemas.PlayRequest, pilot: PilotDep) -> schemas.PlayResponse:
    """Renvoie l'action du pilote pour un état donné (sans mémoire)."""
    decision = pilot.decide(body.observation)
    return schemas.PlayResponse(
        action=decision.action,
        action_name=decision.action_name,
        q_values=list(decision.q_values),
        confidence=decision.confidence,
    )


@app.post("/episodes", status_code=201, tags=["parties"])
def create_episode(
    body: schemas.EpisodeRequest, pilot: PilotDep, store: StoreDep
) -> schemas.EpisodeDetail:
    """Joue une partie complète, l'enregistre et la renvoie."""
    episode = play_episode(pilot.decide, body.seed)
    run = _record(pilot, episode, store)
    return _detail(store, run)


@app.get("/episodes/{run_id}", tags=["parties"])
def read_episode(run_id: int, store: StoreDep) -> schemas.EpisodeDetail:
    """Renvoie une partie enregistrée, avec tous ses pas."""
    run = store.get(run_id)
    if run is None:
        raise HTTPException(404, f"Partie {run_id} introuvable.")
    return _detail(store, run)


@app.get(
    "/episodes/{run_id}/video",
    tags=["parties"],
    response_class=Response,
    responses={200: {"content": {"video/mp4": {}}}},
)
def read_video(run_id: int, pilot: PilotDep, store: StoreDep) -> Response:
    """Renvoie la vidéo d'une partie, rejouée depuis sa graine."""
    run = store.get(run_id)
    if run is None:
        raise HTTPException(404, f"Partie {run_id} introuvable.")
    video = render_video(pilot.decide, run["seed"])
    return Response(content=video, media_type="video/mp4")


@app.post("/evaluations", status_code=201, tags=["parties"])
def evaluate(
    body: schemas.EvaluationRequest, pilot: PilotDep, store: StoreDep
) -> schemas.EvaluationResponse:
    """Joue plusieurs parties à la suite (graines consécutives)."""
    run_ids = []
    for seed in range(body.first_seed, body.first_seed + body.n_episodes):
        episode = play_episode(pilot.decide, seed)
        run_ids.append(_record(pilot, episode, store)["id"])
    runs = store.runs_frame()
    batch = runs[runs["id"].isin(run_ids)]
    return schemas.EvaluationResponse(
        stats=schemas.Stats(**summarize(batch)), run_ids=run_ids
    )


@app.get("/runs", tags=["historique"])
def list_runs(
    store: StoreDep,
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[schemas.RunSummary]:
    """Liste les parties enregistrées, les plus récentes d'abord."""
    return [_summary(row) for row in store.runs(limit, offset)]


@app.delete("/runs", status_code=204, tags=["historique"])
def clear_runs(store: StoreDep) -> Response:
    """Efface tout l'historique."""
    store.clear()
    return Response(status_code=204)


@app.get("/stats", tags=["historique"])
def stats(store: StoreDep) -> schemas.Stats:
    """Statistiques sur toutes les parties enregistrées."""
    return schemas.Stats(**summarize(store.runs_frame()))


@app.get("/stats/decisions", tags=["historique"])
def decisions(
    store: StoreDep, variable: schemas.Circumstance = "altitude"
) -> list[schemas.DecisionRow]:
    """Répartition des actions du pilote selon une circonstance de vol."""
    rows = decisions_by(store.steps_frame(), variable)
    return [schemas.DecisionRow(**row) for row in rows]
