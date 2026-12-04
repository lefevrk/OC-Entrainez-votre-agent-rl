"""Schémas des requêtes et des réponses de l'API."""

import math
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from rl_pilot.pilots import OBSERVATION_SIZE

Outcome = Literal["landed", "crashed", "timeout"]
Circumstance = Literal[
    "altitude", "inclinaison", "vitesse_verticale", "ecart_horizontal"
]

MAX_MEASURE = 1e6  # bien au-delà du simulateur, et loin de l'infini en float32
EXAMPLE_OBSERVATION = [0.0, 1.4, 0.0, -0.2, 0.0, 0.0, 0.0, 0.0]


class Health(BaseModel):
    """État du service."""

    status: Literal["ok"]
    model: str = Field(description="Fichier du modèle chargé.")
    runs: int = Field(description="Parties enregistrées dans l'historique.")


class PlayRequest(BaseModel):
    """Un état du module, pour lequel on demande une action."""

    observation: list[float] = Field(
        min_length=OBSERVATION_SIZE,
        max_length=OBSERVATION_SIZE,
        description=(
            "Les 8 mesures : x, y, vitesse horizontale, vitesse verticale, "
            "angle, vitesse angulaire, jambe gauche (0 ou 1), "
            "jambe droite (0 ou 1)."
        ),
        examples=[EXAMPLE_OBSERVATION],
    )

    @field_validator("observation")
    @classmethod
    def check_values(cls, values: list[float]) -> list[float]:
        """Refuse les valeurs non finies et les contacts hors de 0 à 1."""
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Toutes les mesures doivent être finies.")
        if any(abs(value) > MAX_MEASURE for value in values):
            raise ValueError(f"Les mesures valent au plus {MAX_MEASURE:g}.")
        if not all(0.0 <= value <= 1.0 for value in values[6:]):
            raise ValueError("Les contacts des jambes valent entre 0 et 1.")
        return values


class PlayResponse(BaseModel):
    """L'action choisie par le pilote."""

    action: int = Field(ge=0, le=3, description="Action choisie (0 à 3).")
    action_name: str
    q_values: list[float] = Field(description="Valeur Q des 4 actions.")
    confidence: float = Field(
        description="Écart entre les deux meilleures valeurs Q."
    )


class EpisodeRequest(BaseModel):
    """Demande de jouer une partie complète."""

    seed: int = Field(
        default=1000,
        ge=0,
        le=2**31 - 1,
        description="Graine de l'épisode : elle fixe l'état initial.",
    )


class RunSummary(BaseModel):
    """Résumé d'une partie jouée."""

    id: int
    created_at: str
    pilot: str
    seed: int
    total_reward: float
    outcome: Outcome
    success: bool = Field(description="Récompense d'au moins 200.")
    n_steps: int
    main_steps: int = Field(
        description="Pas où le moteur principal est allumé."
    )
    side_steps: int = Field(description="Pas où un moteur latéral est allumé.")
    fuel: float = Field(description="Coût en carburant, en points.")
    final_x: float = Field(description="Écart final à la zone, |x|.")
    decision_us: float = Field(description="Temps de décision moyen (µs).")


class StepRecord(BaseModel):
    """Un pas d'une partie : l'état vu, l'action prise, la récompense."""

    step: int
    x: float
    y: float
    vx: float
    vy: float
    angle: float
    omega: float
    left_leg: float
    right_leg: float
    action: int
    action_name: str
    q_values: list[float]
    reward: float


class EpisodeDetail(BaseModel):
    """Une partie avec tous ses pas."""

    run: RunSummary
    steps: list[StepRecord]


class EvaluationRequest(BaseModel):
    """Demande de jouer plusieurs parties à la suite."""

    n_episodes: int = Field(default=20, ge=1, le=200)
    first_seed: int = Field(default=1000, ge=0, le=2**31 - 1)


class Stats(BaseModel):
    """Statistiques sur un ensemble de parties."""

    n_runs: int
    mean_reward: float | None
    std_reward: float | None
    min_reward: float | None
    max_reward: float | None
    success_rate: float | None = Field(
        description="Part des parties à 200 points ou plus."
    )
    outcomes: dict[str, int]
    mean_steps: float | None
    mean_fuel: float | None
    mean_decision_us: float | None


class EvaluationResponse(BaseModel):
    """Résultat d'une série de parties."""

    stats: Stats
    run_ids: list[int]


class DecisionRow(BaseModel):
    """Décisions du pilote dans une circonstance de vol."""

    circumstance: str
    steps: int
    share_nothing: float
    share_left: float
    share_main: float
    share_right: float
    mean_confidence: float | None
