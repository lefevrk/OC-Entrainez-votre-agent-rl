"""Historique des parties jouées, dans une base SQLite."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
import sqlite3

import pandas as pd

from rl_pilot.simulation import Episode

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    pilot TEXT NOT NULL,
    seed INTEGER NOT NULL,
    total_reward REAL NOT NULL,
    outcome TEXT NOT NULL,
    success INTEGER NOT NULL,
    n_steps INTEGER NOT NULL,
    main_steps INTEGER NOT NULL,
    side_steps INTEGER NOT NULL,
    fuel REAL NOT NULL,
    final_x REAL NOT NULL,
    decision_us REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS steps (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    step INTEGER NOT NULL,
    x REAL, y REAL, vx REAL, vy REAL, angle REAL, omega REAL,
    left_leg REAL, right_leg REAL,
    action INTEGER NOT NULL,
    q0 REAL, q1 REAL, q2 REAL, q3 REAL,
    reward REAL NOT NULL,
    PRIMARY KEY (run_id, step)
);
"""


class RunStore:
    """Enregistre les parties jouées et les relit.

    Chaque opération ouvre sa propre connexion : le magasin peut donc être
    partagé entre les requêtes de l'API, qui s'exécutent dans plusieurs
    threads.
    """

    def __init__(self, path: Path):
        """Crée la base (et son dossier) si elle n'existe pas."""
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Ouvre une connexion, valide les écritures puis la ferme."""
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def add(self, episode: Episode, pilot: str) -> int:
        """Enregistre un épisode et ses pas.

        Args:
            episode: L'épisode joué.
            pilot: Nom du pilote qui l'a joué.

        Returns:
            L'identifiant de la partie.
        """
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO runs (created_at, pilot, seed, total_reward,"
                " outcome, success, n_steps, main_steps, side_steps, fuel,"
                " final_x, decision_us) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    datetime.now(UTC).isoformat(timespec="seconds"),
                    pilot,
                    episode.seed,
                    episode.total_reward,
                    episode.outcome,
                    int(episode.success),
                    len(episode.steps),
                    episode.main_steps,
                    episode.side_steps,
                    episode.fuel,
                    episode.final_x,
                    episode.mean_decision_us,
                ),
            )
            run_id = int(cursor.lastrowid or 0)
            connection.executemany(
                "INSERT INTO steps VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    (run_id, step.index, *step.observation, step.action)
                    + tuple(step.q_values)
                    + (step.reward,)
                    for step in episode.steps
                ],
            )
        return run_id

    def get(self, run_id: int) -> dict | None:
        """Renvoie le résumé d'une partie, ou `None` si elle n'existe pas."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM runs WHERE id = ?", (run_id,)
            ).fetchone()
        return dict(row) if row else None

    def steps(self, run_id: int) -> list[dict]:
        """Renvoie les pas d'une partie, dans l'ordre."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM steps WHERE run_id = ? ORDER BY step",
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def runs(self, limit: int = 100, offset: int = 0) -> list[dict]:
        """Renvoie les parties les plus récentes d'abord."""
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM runs ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [dict(row) for row in rows]

    def count(self) -> int:
        """Nombre de parties enregistrées."""
        with self._connect() as connection:
            return int(
                connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
            )

    def runs_frame(self) -> pd.DataFrame:
        """Toutes les parties, dans un tableau pandas."""
        with self._connect() as connection:
            return pd.read_sql_query(
                "SELECT * FROM runs ORDER BY id", connection
            )

    def steps_frame(self) -> pd.DataFrame:
        """Tous les pas de toutes les parties, dans un tableau pandas."""
        with self._connect() as connection:
            return pd.read_sql_query("SELECT * FROM steps", connection)

    def clear(self) -> None:
        """Efface tout l'historique."""
        with self._connect() as connection:
            connection.execute("DELETE FROM steps")
            connection.execute("DELETE FROM runs")
