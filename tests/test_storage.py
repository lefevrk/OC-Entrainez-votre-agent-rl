import pytest

from helpers import fake_episode
from rl_pilot.storage import RunStore


@pytest.fixture
def store(tmp_path):
    return RunStore(tmp_path / "runs.db")


def test_a_run_is_stored_with_all_its_steps(store):
    episode = fake_episode(seed=7, n_steps=5, outcome="crashed")

    run_id = store.add(episode, "dqn_retenu")

    run = store.get(run_id)
    assert (run["seed"], run["outcome"], run["n_steps"]) == (7, "crashed", 5)
    assert [step["step"] for step in store.steps(run_id)] == [0, 1, 2, 3, 4]


def test_an_unknown_run_is_not_found(store):
    assert store.get(999) is None


def test_clear_removes_the_runs_and_their_steps(store):
    store.add(fake_episode(), "dqn_retenu")

    store.clear()

    assert store.count() == 0
    assert store.steps_frame().empty


def test_the_history_survives_reopening_the_database(tmp_path):
    path = tmp_path / "persistent.db"
    RunStore(path).add(fake_episode(seed=7), "dqn_retenu")

    reopened = RunStore(path)

    assert reopened.count() == 1
    assert reopened.get(1)["seed"] == 7
