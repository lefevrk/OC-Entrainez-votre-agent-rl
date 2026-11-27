import pytest

from rl_pilot.pilots import ACTION_NAMES, Decision, DQNPilot


def test_the_confidence_is_the_gap_between_the_two_best_q_values():
    decision = Decision(action=2, q_values=(1.0, 5.0, 9.0, 4.0))

    assert decision.confidence == pytest.approx(4.0)  # 9 - 5


def test_the_decision_names_its_action():
    assert Decision(action=2, q_values=(0, 0, 1, 0)).action_name == ACTION_NAMES[2]


def test_loading_a_missing_model_gives_a_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="introuvable"):
        DQNPilot.load(tmp_path / "absent.zip")
