"""Épisodes fabriqués à la main, pour tester sans simulateur ni modèle."""

from rl_pilot.simulation import Episode, Step


def fake_episode(seed=1, n_steps=3, outcome="landed", action=2, final_reward=None):
    """Un épisode de `n_steps` pas, qui se termine par l'issue demandée.

    `final_reward` remplace la récompense du dernier pas (par défaut +100, -100
    ou -0,3 selon l'issue).
    """
    final = {
        "landed": {"reward": 100.0, "terminated": True, "truncated": False},
        "crashed": {"reward": -100.0, "terminated": True, "truncated": False},
        "timeout": {"reward": -0.3, "terminated": False, "truncated": True},
    }[outcome]
    steps = []
    for index in range(n_steps):
        last = index == n_steps - 1
        steps.append(
            Step(
                index=index,
                observation=(0.1 * index, 1.0 - 0.1 * index, 0, -0.1, 0, 0, 0, 0),
                action=action,
                q_values=(1.0, 2.0, 3.0, 0.5),
                reward=(final_reward if final_reward is not None else final["reward"])
                if last
                else 1.0,
                terminated=final["terminated"] and last,
                truncated=final["truncated"] and last,
                decision_us=12.0,
            )
        )
    return Episode(seed=seed, steps=steps)
