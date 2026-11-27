"""Pilote DQN : charge le modèle retenu et décide d'une action."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from stable_baselines3 import DQN
import torch

from rl_pilot.config import MODELS_DIR

BEST_MODEL_PATH = MODELS_DIR / "dqn_lunarlander_best.zip"

ACTION_NAMES = (
    "ne rien faire",
    "moteur d'orientation gauche",
    "moteur principal",
    "moteur d'orientation droit",
)

OBSERVATION_SIZE = 8  # x, y, vx, vy, angle, vitesse angulaire, 2 jambes


@dataclass(frozen=True)
class Decision:
    """Décision du pilote pour une observation.

    Attributes:
        action: Action choisie (0 à 3).
        q_values: Valeur Q estimée pour chacune des 4 actions.
    """

    action: int
    q_values: tuple[float, ...]

    @property
    def action_name(self) -> str:
        """Nom lisible de l'action choisie."""
        return ACTION_NAMES[self.action]

    @property
    def confidence(self) -> float:
        """Écart entre la meilleure valeur Q et la deuxième.

        Un écart faible signifie que le pilote hésite entre deux actions.
        """
        best, second = sorted(self.q_values, reverse=True)[:2]
        return best - second


class DQNPilot:
    """Pilote qui choisit l'action de plus grande valeur Q, sans exploration."""

    name = "dqn_retenu"

    def __init__(self, model: DQN):
        """Crée le pilote à partir d'un modèle DQN déjà chargé."""
        self.model = model

    @classmethod
    def load(cls, path: Path = BEST_MODEL_PATH) -> "DQNPilot":
        """Charge le modèle sauvegardé à `path` (sur CPU).

        Args:
            path: Fichier `.zip` produit par Stable-Baselines3.

        Returns:
            Le pilote prêt à décider.

        Raises:
            FileNotFoundError: Si le fichier du modèle n'existe pas.
        """
        if not Path(path).exists():
            raise FileNotFoundError(f"Modèle introuvable : {path}")
        return cls(DQN.load(path, device="cpu"))

    def decide(self, observation: Sequence[float]) -> Decision:
        """Décide de l'action pour une observation de 8 mesures.

        Args:
            observation: Les 8 mesures de `LunarLander-v3`.

        Returns:
            L'action choisie et les valeurs Q des 4 actions.

        Raises:
            ValueError: Si l'observation n'a pas 8 valeurs.
        """
        array = np.asarray(observation, dtype=np.float32)
        if array.shape != (OBSERVATION_SIZE,):
            raise ValueError(
                f"L'observation doit avoir {OBSERVATION_SIZE} valeurs, "
                f"pas la forme {array.shape}."
            )
        tensor, _ = self.model.policy.obs_to_tensor(array)
        with torch.no_grad():
            q_values = self.model.q_net(tensor)[0].cpu().numpy()
        return Decision(
            action=int(np.argmax(q_values)),
            q_values=tuple(float(value) for value in q_values),
        )

    def __call__(self, observation: Sequence[float]) -> int:
        """Renvoie l'action seule (même interface que les autres pilotes)."""
        return self.decide(observation).action
