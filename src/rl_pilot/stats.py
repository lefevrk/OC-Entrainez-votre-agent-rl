"""Statistiques sur les parties jouées et sur les décisions du pilote."""

import numpy as np
import pandas as pd

from rl_pilot.simulation import OUTCOMES, SUCCESS_THRESHOLD

# Circonstances de vol : variable -> (colonne, valeur absolue ?, bornes, libellés).
# Les bornes découpent la variable en intervalles, un libellé par intervalle.
CIRCUMSTANCES: dict[str, tuple[str, bool, list[float], list[str]]] = {
    "altitude": (
        "y",
        False,
        [-np.inf, 0.1, 0.5, 1.0, np.inf],
        [
            "sol (y < 0,1)",
            "bas (0,1 à 0,5)",
            "moyen (0,5 à 1)",
            "haut (y > 1)",
        ],
    ),
    "inclinaison": (
        "angle",
        True,
        [0.0, 0.05, 0.2, np.inf],
        [
            "droit (< 0,05)",
            "incliné (0,05 à 0,2)",
            "très incliné (> 0,2)",
        ],
    ),
    "vitesse_verticale": (
        "vy",
        False,
        [-np.inf, -0.5, -0.1, 0.1, np.inf],
        [
            "chute rapide (< -0,5)",
            "descente (-0,5 à -0,1)",
            "stable (±0,1)",
            "montée (> 0,1)",
        ],
    ),
    "ecart_horizontal": (
        "x",
        True,
        [0.0, 0.1, 0.4, np.inf],
        [
            "centré (< 0,1)",
            "décalé (0,1 à 0,4)",
            "très décalé (> 0,4)",
        ],
    ),
}

ACTION_SHARES = (
    "share_nothing",
    "share_left",
    "share_main",
    "share_right",
)


def summarize(runs: pd.DataFrame) -> dict:
    """Résume les parties : niveau, régularité, issues, carburant.

    Args:
        runs: Tableau des parties (colonnes de la table `runs`).

    Returns:
        Un dictionnaire de statistiques. Vide de valeurs (`None`) si aucune
        partie n'a été jouée.
    """
    if runs.empty:
        return {
            "n_runs": 0,
            "mean_reward": None,
            "std_reward": None,
            "min_reward": None,
            "max_reward": None,
            "success_rate": None,
            "outcomes": {outcome: 0 for outcome in OUTCOMES},
            "mean_steps": None,
            "mean_fuel": None,
            "mean_decision_us": None,
        }
    rewards = runs["total_reward"]
    return {
        "n_runs": int(len(runs)),
        "mean_reward": float(rewards.mean()),
        "std_reward": float(rewards.std(ddof=0)),
        "min_reward": float(rewards.min()),
        "max_reward": float(rewards.max()),
        "success_rate": float((rewards >= SUCCESS_THRESHOLD).mean()),
        "outcomes": {
            outcome: int((runs["outcome"] == outcome).sum())
            for outcome in OUTCOMES
        },
        "mean_steps": float(runs["n_steps"].mean()),
        "mean_fuel": float(runs["fuel"].mean()),
        "mean_decision_us": float(runs["decision_us"].mean()),
    }


def decisions_by(steps: pd.DataFrame, variable: str) -> list[dict]:
    """Répartition des actions du pilote selon une circonstance de vol.

    Args:
        steps: Tableau des pas (colonnes de la table `steps`).
        variable: Une clé de `CIRCUMSTANCES` (`altitude`, `inclinaison`...).

    Returns:
        Une ligne par intervalle : nombre de pas, part de chaque action et
        confiance moyenne (écart entre les deux meilleures valeurs Q).

    Raises:
        KeyError: Si `variable` n'est pas une circonstance connue.
    """
    column, absolute, edges, labels = CIRCUMSTANCES[variable]
    if steps.empty:
        return []
    values = steps[column].abs() if absolute else steps[column]
    q_values = np.sort(steps[["q0", "q1", "q2", "q3"]].to_numpy(), axis=1)
    frame = pd.DataFrame(
        {
            "circumstance": pd.cut(
                values, bins=edges, labels=labels, include_lowest=True
            ),
            "action": steps["action"],
            "confidence": q_values[:, -1] - q_values[:, -2],
        }
    )
    rows = []
    for label in labels:
        group = frame[frame["circumstance"] == label]
        shares = [
            float((group["action"] == action).mean()) if len(group) else 0.0
            for action in range(4)
        ]
        rows.append(
            {
                "circumstance": label,
                "steps": int(len(group)),
                **dict(zip(ACTION_SHARES, shares, strict=True)),
                "mean_confidence": (
                    float(group["confidence"].mean()) if len(group) else None
                ),
            }
        )
    return rows
