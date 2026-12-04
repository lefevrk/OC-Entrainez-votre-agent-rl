"""Page « Partie » : jouer une partie ou revoir une partie déjà jouée.

Aucune logique d'apprentissage par renforcement ici : la page demande une
partie à l'API (ou en relit une de l'historique), puis affiche la vidéo et les
mesures qu'elle renvoie.
"""

import pandas as pd
import streamlit as st

from rl_pilot.client import ApiClient, ApiError

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
FPS = 50
ACTIONS = ["ne rien faire", "moteur gauche", "moteur principal", "moteur droit"]

OUTCOMES = {
    "landed": "Atterrissage réussi",
    "crashed": "Crash",
    "timeout": "Temps écoulé",
}
SHORT_OUTCOMES = {
    "landed": "atterri",
    "crashed": "crash",
    "timeout": "temps écoulé",
}
NEW_GAME, PLAYED_GAMES = "Nouvelle partie", "Parties jouées"


def show_summary(run: dict) -> None:
    """Affiche l'issue et les mesures d'une partie."""
    banner = {"landed": st.success, "crashed": st.error, "timeout": st.warning}
    banner[run["outcome"]](OUTCOMES[run["outcome"]])
    first = st.columns(3)
    first[0].metric("Récompense", f"{run['total_reward']:.0f}")
    first[1].metric("Durée", f"{run['n_steps'] / FPS:.1f} s")
    first[2].metric("Carburant (points)", f"{run['fuel']:.1f}")
    second = st.columns(3)
    second[0].metric("Écart à la zone", f"{run['final_x']:.2f}")
    second[1].metric("Décision", f"{run['decision_us']:.0f} µs")
    second[2].metric("Pas joués", run["n_steps"])


def steps_frame(steps: list[dict]) -> pd.DataFrame:
    """Tableau des pas, avec le temps en secondes."""
    frame = pd.DataFrame(steps)
    frame["temps (s)"] = frame["step"] / FPS
    return frame


def show_trajectory(frame: pd.DataFrame) -> None:
    """Trace l'altitude, la position et l'angle au cours du vol."""
    columns = st.columns(3)
    for column, (name, label, color) in zip(
        columns,
        (
            ("y", "Altitude", BLUE),
            ("x", "Position horizontale", ORANGE),
            ("angle", "Angle (rad)", AQUA),
        ),
        strict=True,
    ):
        column.caption(label)
        column.line_chart(frame, x="temps (s)", y=name, color=color, height=220)


def show_decisions(frame: pd.DataFrame) -> None:
    """Affiche les actions prises et permet d'inspecter une décision."""
    counts = frame["action"].value_counts().reindex(range(4), fill_value=0)
    counts.index = pd.Index(ACTIONS)
    st.caption("Nombre de pas par action")
    st.bar_chart(counts, color=BLUE, height=220, horizontal=True, sort=False)

    st.caption("Inspecter une décision")
    step = st.slider("Pas du vol", 0, len(frame) - 1, 0)
    row = frame.iloc[step]
    left, right = st.columns(2)
    left.write(
        f"À **{row['temps (s)']:.2f} s**, le module est à l'altitude "
        f"**{row['y']:.2f}**, à **{row['x']:.2f}** du centre, incliné de "
        f"**{row['angle']:.2f} rad**. Le pilote choisit : "
        f"**{row['action_name']}**."
    )
    q_values = pd.Series(row["q_values"], index=ACTIONS, name="valeur Q")
    right.caption(
        "Valeur Q de chaque action : le pilote choisit la plus grande"
    )
    right.bar_chart(
        q_values, color=ORANGE, height=220, horizontal=True, sort=False
    )


@st.cache_data(ttl=300, show_spinner=False)
def load_run(run_id: int, _client: ApiClient) -> tuple[dict, bytes]:
    """Relit une partie de l'historique et sa vidéo (gardées 5 minutes)."""
    return _client.episode(run_id), _client.video(run_id)


def run_label(run: dict) -> str:
    """Libellé d'une partie dans la liste de l'historique."""
    return (
        f"n° {run['id']} · graine {run['seed']} · "
        f"{SHORT_OUTCOMES[run['outcome']]} · {run['total_reward']:.0f} pts"
    )


def pick_new_game(client: ApiClient) -> None:
    """Joue une nouvelle partie à la demande et la sélectionne."""
    seed = st.number_input("Graine de l'épisode", 0, 2**31 - 1, 1000)
    st.caption("La graine fixe l'état initial : même graine, même partie.")
    if st.button("Lancer l'atterrissage", type="primary"):
        with st.spinner("L'API joue la partie..."):
            episode = client.create_episode(int(seed))
        st.session_state["run_id"] = episode["run"]["id"]


def pick_played_game(client: ApiClient) -> None:
    """Choisit une partie dans l'historique, les plus récentes d'abord."""
    runs = client.runs(limit=1000)
    if not runs:
        st.info(
            "Aucune partie enregistrée : joues-en une avec « Nouvelle partie »."
        )
        return
    chosen = st.multiselect(
        "Issues affichées",
        list(SHORT_OUTCOMES),
        default=list(SHORT_OUTCOMES),
        format_func=lambda outcome: SHORT_OUTCOMES[outcome],
    )
    runs = [run for run in runs if run["outcome"] in chosen]
    if not runs:
        st.warning("Aucune partie avec ces issues.")
        return
    labels = {run["id"]: run_label(run) for run in runs}
    st.session_state["run_id"] = st.selectbox(
        f"Partie ({len(runs)})",
        list(labels),
        format_func=lambda run_id: labels[run_id],
    )


def show_run(client: ApiClient, run_id: int) -> None:
    """Affiche la vidéo, les mesures et les graphiques d'une partie."""
    episode, video = load_run(run_id, client)
    run, frame = episode["run"], steps_frame(episode["steps"])
    video_column, summary_column = st.columns([3, 2])
    with video_column:
        st.video(video, format="video/mp4")
        st.download_button(
            "Télécharger la vidéo (.mp4)",
            data=video,
            file_name=f"eagle1_graine{run['seed']}.mp4",
            mime="video/mp4",
        )
    with summary_column:
        st.subheader(f"Partie n° {run['id']} (graine {run['seed']})")
        st.caption(
            f"Jouée le {run['created_at'][:19].replace('T', ' à ')} (UTC)"
        )
        show_summary(run)

    trajectory, decisions = st.tabs(["Trajectoire", "Décisions du pilote"])
    with trajectory:
        show_trajectory(frame)
    with decisions:
        show_decisions(frame)


def main() -> None:
    """Construit la page."""
    st.title("Partie")
    st.write(
        "Le pilote est un agent DQN entraîné sur `LunarLander-v3`. "
        "Les parties sont jouées par l'API : cette page affiche ce qu'elle renvoie."
    )

    client = ApiClient()
    try:
        with st.sidebar:
            mode = st.radio("Que faire ?", [NEW_GAME, PLAYED_GAMES])
            if mode == NEW_GAME:
                pick_new_game(client)
            else:
                pick_played_game(client)

        run_id = st.session_state.get("run_id")
        if run_id is None:
            st.info("Choisis une graine puis lance l'atterrissage.")
            return
        show_run(client, run_id)
    except ApiError as error:
        st.error(str(error))


main()
