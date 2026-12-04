"""Page « Tableau de bord » : suivre les performances du pilote.

Les données viennent de l'API (historique des parties et statistiques). La
page ne calcule rien elle-même sur le modèle ou le simulateur.
"""

import pandas as pd
import streamlit as st

from rl_pilot.client import ApiClient, ApiError

GREY, BLUE, ORANGE, AQUA = "#52514e", "#2a78d6", "#eb6834", "#1baf7a"
ACTION_COLORS = [GREY, BLUE, ORANGE, AQUA]
ACTIONS = ["ne rien faire", "moteur gauche", "moteur principal", "moteur droit"]
SHARES = ["share_nothing", "share_left", "share_main", "share_right"]
THRESHOLD = 200

OUTCOMES = {
    "landed": "atterri",
    "crashed": "crash",
    "timeout": "temps écoulé",
}
CIRCUMSTANCES = {
    "altitude": "Altitude",
    "inclinaison": "Inclinaison du module",
    "vitesse_verticale": "Vitesse verticale",
    "ecart_horizontal": "Écart horizontal à la zone",
}


def runs_frame(runs: list[dict]) -> pd.DataFrame:
    """Tableau des parties, de la plus ancienne à la plus récente."""
    frame = pd.DataFrame(runs).sort_values("id").reset_index(drop=True)
    frame["issue"] = frame["outcome"].map(OUTCOMES)
    return frame


def show_metrics(stats: dict) -> None:
    """Affiche les indicateurs clés."""
    columns = st.columns(6)
    columns[0].metric("Parties jouées", stats["n_runs"])
    columns[1].metric("Récompense moyenne", f"{stats['mean_reward']:.0f}")
    columns[2].metric("Écart-type", f"{stats['std_reward']:.0f}")
    columns[3].metric(
        "Réussites (≥ 200)", f"{100 * stats['success_rate']:.0f} %"
    )
    columns[4].metric("Carburant moyen", f"{stats['mean_fuel']:.1f} pts")
    columns[5].metric("Décision", f"{stats['mean_decision_us']:.0f} µs")


def show_rewards(runs: pd.DataFrame) -> None:
    """Trace la récompense de chaque partie, sa moyenne glissante, et sa distribution."""
    window = min(10, len(runs))
    curve = pd.DataFrame(
        {
            "partie": range(1, len(runs) + 1),
            "récompense": runs["total_reward"],
            f"moyenne glissante ({window})": runs["total_reward"]
            .rolling(window, min_periods=1)
            .mean(),
            "seuil (200)": THRESHOLD,
        }
    )
    st.caption(
        "Récompense de chaque partie, dans l'ordre où elles ont été jouées"
    )
    st.line_chart(
        curve,
        x="partie",
        y=["récompense", f"moyenne glissante ({window})", "seuil (200)"],
        color=[BLUE, ORANGE, GREY],
    )

    st.caption("Distribution des récompenses (classes de 20 points)")
    bins = (runs["total_reward"] // 20 * 20).astype(int)
    classes = range(
        bins.min(), bins.max() + 20, 20
    )  # y compris les classes vides
    histogram = (
        bins.value_counts().reindex(classes, fill_value=0).rename("parties")
    )
    st.bar_chart(histogram, color=BLUE, height=250)


def show_outcomes(runs: pd.DataFrame) -> None:
    """Affiche les issues des parties et le lien récompense-carburant."""
    left, right = st.columns(2)
    left.caption("Issue des parties")
    counts = (
        runs["issue"]
        .value_counts()
        .reindex(list(OUTCOMES.values()), fill_value=0)
    )
    left.bar_chart(counts, color=BLUE, height=300)
    right.caption("Récompense selon le carburant consommé")
    right.scatter_chart(
        runs.rename(
            columns={"fuel": "carburant (points)", "total_reward": "récompense"}
        ),
        x="carburant (points)",
        y="récompense",
        color="issue",
        height=300,
    )


def show_decisions(client: ApiClient) -> None:
    """Répartition des actions selon la circonstance de vol choisie."""
    variable = st.selectbox(
        "Circonstance de vol",
        list(CIRCUMSTANCES),
        format_func=lambda name: CIRCUMSTANCES[name],
    )
    rows = client.decisions(variable)
    table = pd.DataFrame(rows)
    shares = table.set_index("circumstance")[SHARES]
    shares.columns = ACTIONS

    st.caption(
        "Part de chaque action dans la circonstance (100 % = tous les pas)"
    )
    st.bar_chart(
        shares,
        color=ACTION_COLORS,  # pyright: ignore[reportArgumentType] (liste de couleurs hex)
        stack="normalize",
        height=320,
        horizontal=True,
        sort=False,
    )

    st.caption(
        "Confiance moyenne : écart entre les valeurs Q des deux meilleures actions. "
        "Plus il est faible, plus le pilote hésite."
    )
    st.dataframe(
        table.rename(
            columns={
                "circumstance": "circonstance",
                "steps": "pas",
                "mean_confidence": "confiance moyenne",
            }
        )[["circonstance", "pas", "confiance moyenne"]],
        hide_index=True,
        width="stretch",
    )


def show_runs(runs: pd.DataFrame) -> None:
    """Liste des parties, filtrable par issue."""
    st.page_link(
        "pages/partie.py",
        label="Revoir une partie (vidéo, trajectoire, décisions) : page « Partie », mode « Parties jouées »",
        icon=":material/play_circle:",
    )
    chosen = st.multiselect(
        "Issues affichées",
        list(OUTCOMES.values()),
        default=list(OUTCOMES.values()),
    )
    table = runs[runs["issue"].isin(chosen)].sort_values("id", ascending=False)
    st.dataframe(
        table[
            [
                "id",
                "seed",
                "issue",
                "total_reward",
                "n_steps",
                "fuel",
                "final_x",
            ]
        ].rename(
            columns={
                "seed": "graine",
                "total_reward": "récompense",
                "n_steps": "pas",
                "fuel": "carburant",
                "final_x": "écart final",
            }
        ),
        hide_index=True,
        width="stretch",
    )


def main() -> None:
    """Construit la page."""
    st.title("Tableau de bord du pilote Eagle-1")

    client = ApiClient()
    with st.sidebar:
        st.header("Jouer des parties")
        n_episodes = st.slider("Nombre de parties", 5, 200, 50, step=5)
        first_seed = st.number_input("Première graine", 0, 2**31 - 1, 1000)
        if st.button("Lancer", type="primary"):
            with st.spinner(f"L'API joue {n_episodes} parties..."):
                try:
                    client.evaluate(n_episodes, int(first_seed))
                except ApiError as error:
                    st.error(str(error))  # on reste sur la page pour le lire
                else:
                    st.rerun()
        st.divider()
        if st.checkbox("Effacer l'historique") and st.button(
            "Confirmer l'effacement"
        ):
            client.clear()
            st.session_state.pop(
                "run_id", None
            )  # la partie affichée n'existe plus
            st.rerun()

    stats = client.stats()
    if stats["n_runs"] == 0:
        st.info(
            "Aucune partie enregistrée : lance des parties depuis la barre latérale."
        )
        return

    show_metrics(stats)
    runs = runs_frame(client.runs())
    tabs = st.tabs(
        [
            "Récompenses",
            "Issues et carburant",
            "Décisions selon les circonstances",
            "Parties",
        ]
    )
    with tabs[0]:
        show_rewards(runs)
    with tabs[1]:
        show_outcomes(runs)
    with tabs[2]:
        show_decisions(client)
    with tabs[3]:
        show_runs(runs)


main()
