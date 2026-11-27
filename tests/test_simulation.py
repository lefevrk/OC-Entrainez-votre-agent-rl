from dataclasses import replace
import struct

import numpy as np
import pytest

from helpers import fake_episode
from rl_pilot.pilots import Decision
from rl_pilot.simulation import (
    MAIN_ENGINE_COST,
    SIDE_ENGINE_COST,
    SUCCESS_THRESHOLD,
    _caption,
    iter_episode,
    play_episode,
    render_video,
)

@pytest.mark.parametrize("outcome", ["landed", "crashed", "timeout"])
def test_the_outcome_follows_how_the_episode_ends(outcome):
    assert fake_episode(outcome=outcome).outcome == outcome


def test_an_episode_is_a_success_from_the_mission_threshold():
    just_below = fake_episode(final_reward=SUCCESS_THRESHOLD - 10)  # + 2 points de pas
    at_threshold = fake_episode(final_reward=SUCCESS_THRESHOLD - 2)

    assert not just_below.success
    assert at_threshold.success


def test_fuel_counts_each_engine_at_its_own_price():
    main = fake_episode(n_steps=4, action=2)
    side = fake_episode(n_steps=4, action=1)
    idle = fake_episode(n_steps=4, action=0)

    assert main.fuel == pytest.approx(4 * MAIN_ENGINE_COST)
    assert side.fuel == pytest.approx(4 * SIDE_ENGINE_COST)
    assert idle.fuel == 0.0


def constant_pilot(action):
    """Un pilote factice qui joue toujours la même action, sans modèle."""

    def decide(observation):
        return Decision(action=action, q_values=(0.0, 0.0, 0.0, 0.0))

    return decide


def test_a_pilot_that_does_nothing_crashes_the_module():
    episode = play_episode(constant_pilot(0), seed=1000)

    assert episode.outcome == "crashed"
    assert episode.main_steps == 0
    assert episode.fuel == 0.0
    assert len(episode.steps) < 1000  # il s'écrase bien avant la limite de temps


def test_a_pilot_that_always_fires_the_main_engine_pays_for_every_step():
    episode = play_episode(constant_pilot(2), seed=1000)

    assert episode.main_steps == len(episode.steps)
    assert episode.fuel == pytest.approx(len(episode.steps) * MAIN_ENGINE_COST)


def test_the_steps_record_what_the_pilot_saw_and_decided():
    episode = play_episode(constant_pilot(1), seed=1000)

    assert [step.index for step in episode.steps] == list(range(len(episode.steps)))
    assert all(len(step.observation) == 8 for step in episode.steps)
    assert all(step.action == 1 for step in episode.steps)
    assert all(step.decision_us >= 0 for step in episode.steps)
    assert episode.steps[-1].terminated or episode.steps[-1].truncated


def test_the_same_seed_gives_the_same_episode_and_another_seed_a_different_one():
    first = play_episode(constant_pilot(0), seed=1000)
    again = play_episode(constant_pilot(0), seed=1000)
    other = play_episode(constant_pilot(0), seed=1001)

    assert first.total_reward == again.total_reward
    assert first.steps[0].observation == again.steps[0].observation
    assert first.steps[0].observation != other.steps[0].observation


def test_iter_episode_gives_frames_only_when_asked():
    _, without = next(iter_episode(constant_pilot(0), seed=1000))
    _, with_frame = next(iter_episode(constant_pilot(0), seed=1000, render=True))

    assert without is None
    assert with_frame.shape == (400, 600, 3)


def test_iter_episode_plays_step_by_step_without_running_the_whole_episode():
    steps = iter_episode(constant_pilot(0), seed=1000)

    first, _ = next(steps)
    steps.close()

    assert first.index == 0
    assert not first.terminated


def test_a_caption_keeps_the_size_of_the_frame():
    frame = np.zeros((400, 600, 3), dtype=np.uint8)

    captioned = _caption(frame, "Eagle-1")

    assert captioned.shape == frame.shape
    assert captioned.sum() > 0  # du texte a été dessiné


def test_the_video_is_an_mp4_whose_index_comes_first_so_browsers_can_play_it():
    video = render_video(constant_pilot(0), seed=1000)

    assert video[4:8] == b"ftyp"
    atoms, position = [], 0
    while position < len(video):
        size, kind = struct.unpack(">I4s", video[position : position + 8])
        atoms.append(kind.decode())
        position += size
    assert atoms.index("moov") < atoms.index("mdat")


def test_a_landing_on_the_last_step_is_not_a_timeout():
    # Gymnasium peut marquer à la fois `terminated` et `truncated` au pas 1000.
    episode = fake_episode(outcome="landed")
    last = episode.steps[-1]
    episode.steps[-1] = replace(last, truncated=True)

    assert episode.outcome == "landed"
