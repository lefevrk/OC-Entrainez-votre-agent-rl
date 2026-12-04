import numpy as np
import pandas as pd
import pytest

from rl_pilot.stats import decisions_by, summarize


def test_summarize_gives_the_expected_figures():
    runs = pd.DataFrame(
        {
            "total_reward": [250.0, 150.0, 200.0],
            "outcome": ["landed", "crashed", "landed"],
            "n_steps": [100, 100, 100],
            "fuel": [10.0, 10.0, 10.0],
            "decision_us": [20.0, 20.0, 20.0],
        }
    )

    stats = summarize(runs)

    assert stats["n_runs"] == 3
    assert stats["mean_reward"] == pytest.approx(200.0)
    assert stats["std_reward"] == pytest.approx(np.sqrt(5000 / 3))
    assert stats["success_rate"] == pytest.approx(2 / 3)  # 200 compte comme réussi
    assert stats["outcomes"] == {"landed": 2, "crashed": 1, "timeout": 0}


def test_summarize_an_empty_history_has_no_values():
    empty = pd.DataFrame(
        columns=["total_reward", "outcome", "n_steps", "fuel", "decision_us"]
    )

    stats = summarize(empty)

    assert stats["n_runs"] == 0
    assert stats["mean_reward"] is None


def test_decisions_are_grouped_by_altitude_with_their_confidence():
    steps = pd.DataFrame(
        [
            (0.05, 0, 0, 0, 0, 5, 3, 1, 0),  # sol : écart des 2 meilleures = 2
            (0.30, 0, 0, 0, 1, 0, 9, 1, 2),  # bas : écart = 7
            (2.00, 0, 0, 0, 3, 1, 1, 1, 2),  # haut : écart = 1
        ],
        columns=["y", "x", "vy", "angle", "action", "q0", "q1", "q2", "q3"],
    )

    rows = {row["circumstance"]: row for row in decisions_by(steps, "altitude")}

    assert rows["sol (y < 0,1)"]["share_nothing"] == 1.0
    assert rows["sol (y < 0,1)"]["mean_confidence"] == pytest.approx(2.0)
    assert rows["bas (0,1 à 0,5)"]["share_left"] == 1.0
    assert rows["haut (y > 1)"]["share_right"] == 1.0
    assert rows["moyen (0,5 à 1)"]["steps"] == 0  # intervalle sans pas


def test_decisions_of_an_empty_history_are_an_empty_list():
    empty = pd.DataFrame(
        columns=["y", "x", "vy", "angle", "action", "q0", "q1", "q2", "q3"]
    )

    assert decisions_by(empty, "altitude") == []


def test_a_value_exactly_on_the_lowest_bound_is_not_lost():
    steps = pd.DataFrame(
        [
            (0.3, 0.0, 0, 0.0, 0, 0, 1, 0, 0),  # angle et |x| valent exactement 0
            (0.3, 0.3, 0, 0.3, 1, 0, 1, 0, 0),
        ],
        columns=["y", "x", "vy", "angle", "action", "q0", "q1", "q2", "q3"],
    )

    for variable in ("inclinaison", "ecart_horizontal"):
        rows = decisions_by(steps, variable)
        assert sum(row["steps"] for row in rows) == 2
