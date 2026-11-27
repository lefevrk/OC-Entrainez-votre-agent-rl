"""Simulation d'un épisode de LunarLander par un pilote, et rendu vidéo."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
import tempfile
import time
from typing import cast

import gymnasium as gym
import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from rl_pilot.pilots import Decision

ENV_ID = "LunarLander-v3"
FPS = 50  # le simulateur tourne à 50 pas par seconde
SUCCESS_THRESHOLD = 200.0  # récompense à partir de laquelle un vol est réussi

# Coût en points de récompense d'un pas de moteur allumé.
MAIN_ENGINE_COST = 0.3
SIDE_ENGINE_COST = 0.03

OUTCOMES = ("landed", "crashed", "timeout")


@dataclass(frozen=True)
class Step:
    """Un pas d'un épisode : l'état, la décision prise et sa conséquence.

    Attributes:
        index: Numéro du pas, à partir de 0.
        observation: Les 8 mesures vues par le pilote avant d'agir.
        action: Action choisie (0 à 3).
        q_values: Valeur Q des 4 actions au moment de la décision.
        reward: Récompense reçue après l'action.
        terminated: L'épisode s'arrête (atterri ou crash).
        truncated: L'épisode s'arrête par limite de temps.
        decision_us: Temps de calcul de la décision, en microsecondes.
    """

    index: int
    observation: tuple[float, ...]
    action: int
    q_values: tuple[float, ...]
    reward: float
    terminated: bool
    truncated: bool
    decision_us: float


@dataclass
class Episode:
    """Résultat d'un épisode complet.

    Attributes:
        seed: Graine de l'épisode (elle fixe l'état initial).
        steps: Les pas joués, dans l'ordre.
    """

    seed: int
    steps: list[Step] = field(default_factory=list)

    @property
    def total_reward(self) -> float:
        """Récompense totale de l'épisode."""
        return float(sum(step.reward for step in self.steps))

    @property
    def outcome(self) -> str:
        """Issue : `landed`, `crashed` ou `timeout`."""
        last = self.steps[-1]
        if (
            last.terminated
        ):  # a priori prioritaire : la limite de temps peut coïncider
            return "landed" if last.reward > 0 else "crashed"
        return "timeout"

    @property
    def main_steps(self) -> int:
        """Nombre de pas où le moteur principal est allumé."""
        return sum(step.action == 2 for step in self.steps)

    @property
    def side_steps(self) -> int:
        """Nombre de pas où un moteur d'orientation est allumé."""
        return sum(step.action in (1, 3) for step in self.steps)

    @property
    def fuel(self) -> float:
        """Coût en carburant, en points de récompense."""
        return (
            MAIN_ENGINE_COST * self.main_steps
            + SIDE_ENGINE_COST * self.side_steps
        )

    @property
    def final_x(self) -> float:
        """Écart horizontal à la zone d'atterrissage en fin d'épisode."""
        return abs(self.steps[-1].observation[0])

    @property
    def mean_decision_us(self) -> float:
        """Temps de décision moyen, en microsecondes."""
        return float(np.mean([step.decision_us for step in self.steps]))

    @property
    def success(self) -> bool:
        """Le vol atteint-il le seuil de la mission ?"""
        return self.total_reward >= SUCCESS_THRESHOLD


def iter_episode(
    decide: Callable[[tuple[float, ...]], Decision],
    seed: int,
    render: bool = False,
) -> Iterator[tuple[Step, np.ndarray | None]]:
    """Joue un épisode et produit chaque pas au fur et à mesure.

    Un générateur évite de garder tout l'épisode en mémoire : l'appelant
    traite chaque pas (et chaque image) puis passe au suivant.

    Args:
        decide: Fonction observation -> décision (par exemple
            `DQNPilot.decide`).
        seed: Graine de l'épisode.
        render: Si vrai, produit aussi l'image de l'état courant.

    Yields:
        Le pas joué, et l'image de l'état **après** l'action (ou `None`).
    """
    env = gym.make(ENV_ID, render_mode="rgb_array" if render else None)
    try:
        observation, _ = env.reset(seed=seed)
        index, done = 0, False
        while not done:
            seen = tuple(float(value) for value in observation)
            start = time.perf_counter_ns()
            decision = decide(seen)
            elapsed_us = (time.perf_counter_ns() - start) / 1e3
            observation, reward, terminated, truncated, _ = env.step(
                decision.action
            )
            done = terminated or truncated
            frame = cast(np.ndarray, env.render()) if render else None
            yield (
                Step(
                    index=index,
                    observation=seen,
                    action=decision.action,
                    q_values=decision.q_values,
                    reward=float(reward),
                    terminated=terminated,
                    truncated=truncated,
                    decision_us=elapsed_us,
                ),
                frame,
            )
            index += 1
    finally:
        env.close()


def play_episode(
    decide: Callable[[tuple[float, ...]], Decision], seed: int
) -> Episode:
    """Joue un épisode complet, sans rendu, et le renvoie.

    Args:
        decide: Fonction observation -> décision.
        seed: Graine de l'épisode.

    Returns:
        L'épisode, avec tous ses pas.
    """
    episode = Episode(seed=seed)
    for step, _ in iter_episode(decide, seed):
        episode.steps.append(step)
    return episode


def _caption(frame: np.ndarray, text: str) -> np.ndarray:
    """Écrit une légende en haut à gauche d'une image."""
    image = Image.fromarray(frame)
    font = ImageFont.load_default(size=18)
    ImageDraw.Draw(image).text((12, 10), text, fill=(255, 255, 255), font=font)
    return np.asarray(image)


def render_video(
    decide: Callable[[tuple[float, ...]], Decision],
    seed: int,
    label: str = "DQN retenu",
) -> bytes:
    """Rejoue un épisode et renvoie la vidéo `.mp4`.

    L'épisode est rejoué depuis sa graine : à graine égale, le pilote prend
    les mêmes décisions, donc inutile de stocker les images. Elles sont
    écrites une à une, sans être gardées en mémoire. La légende n'a pas
    d'accent : la police par défaut de Pillow ne les affiche pas.

    Args:
        decide: Fonction observation -> décision.
        seed: Graine de l'épisode à rejouer.
        label: Nom du pilote affiché dans la légende.

    Returns:
        Le contenu du fichier `.mp4` (H.264, 50 images par seconde, index
        en tête de fichier pour la lecture dans un navigateur).
    """
    outcome = play_episode(decide, seed)
    verdict = "SUCCES" if outcome.success else "FAILED"
    text = f"{label} | graine {seed} | {verdict} | {outcome.total_reward:.0f} points"

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "episode.mp4"
        # `+faststart` place l'index au début du fichier : les navigateurs
        # peuvent alors lancer la lecture avant d'avoir tout reçu.
        with imageio.get_writer(
            path,
            fps=FPS,
            macro_block_size=1,
            output_params=["-movflags", "+faststart"],
        ) as writer:
            last_frame = None
            for _, frame in iter_episode(decide, seed, render=True):
                last_frame = frame
                writer.append_data(_caption(frame, text))  # type: ignore[arg-type]
            for _ in range(FPS):  # une seconde sur l'état final
                writer.append_data(_caption(last_frame, text))  # type: ignore[arg-type]
        return path.read_bytes()
