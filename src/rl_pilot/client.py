"""Client HTTP de l'API, partagé par l'interface, le tableau de bord et le notebook.

Les interfaces ne contiennent aucune logique d'apprentissage par renforcement :
tout passe par ces appels à l'API.
"""

import os

import httpx

DEFAULT_API_URL = "http://127.0.0.1:8000"

EVALUATION_TIMEOUT = 600.0  # secondes : jusqu'à 200 parties dans une requête


class ApiError(Exception):
    """L'API est injoignable ou a répondu par une erreur."""


class ApiClient:
    """Appelle l'API du pilote automatique."""

    def __init__(
        self,
        base_url: str | None = None,
        http: httpx.Client | None = None,
        timeout: float = 120.0,
    ):
        """Crée le client.

        Args:
            base_url: Adresse de l'API. Par défaut, la variable
                d'environnement `RL_PILOT_API_URL`, sinon
                `http://127.0.0.1:8000`.
            http: Client `httpx` à utiliser (un `TestClient` en test).
            timeout: Délai maximal d'une requête, en secondes.
        """
        self.base_url = (
            base_url or os.environ.get("RL_PILOT_API_URL") or DEFAULT_API_URL
        )
        self._http = http or httpx.Client(
            base_url=self.base_url, timeout=timeout
        )

    def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        """Envoie une requête et convertit les échecs en `ApiError`."""
        try:
            response = self._http.request(method, path, **kwargs)
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            detail = error.response.text[:200]
            raise ApiError(
                f"L'API a répondu {error.response.status_code} : {detail}"
            ) from error
        except httpx.HTTPError as error:
            raise ApiError(
                f"API injoignable à {self.base_url} : {error}"
            ) from error
        return response

    def health(self) -> dict:
        """État du service."""
        return self._request("GET", "/health").json()

    def play(self, observation: list[float]) -> dict:
        """Action du pilote pour un état."""
        response = self._request(
            "POST", "/play", json={"observation": observation}
        )
        return response.json()

    def create_episode(self, seed: int) -> dict:
        """Joue une partie complète et renvoie son résumé et ses pas."""
        return self._request("POST", "/episodes", json={"seed": seed}).json()

    def episode(self, run_id: int) -> dict:
        """Relit une partie enregistrée."""
        return self._request("GET", f"/episodes/{run_id}").json()

    def video(self, run_id: int) -> bytes:
        """Vidéo `.mp4` d'une partie."""
        return self._request("GET", f"/episodes/{run_id}/video").content

    def evaluate(self, n_episodes: int, first_seed: int = 1000) -> dict:
        """Joue plusieurs parties à la suite."""
        body = {"n_episodes": n_episodes, "first_seed": first_seed}
        # Jusqu'à 200 parties jouées dans la requête : on attend plus longtemps.
        response = self._request(
            "POST", "/evaluations", json=body, timeout=EVALUATION_TIMEOUT
        )
        return response.json()

    def runs(self, limit: int = 1000, offset: int = 0) -> list[dict]:
        """Parties enregistrées, les plus récentes d'abord."""
        params = {"limit": limit, "offset": offset}
        return self._request("GET", "/runs", params=params).json()

    def stats(self) -> dict:
        """Statistiques sur toutes les parties."""
        return self._request("GET", "/stats").json()

    def decisions(self, variable: str) -> list[dict]:
        """Décisions du pilote selon une circonstance de vol."""
        params = {"variable": variable}
        return self._request("GET", "/stats/decisions", params=params).json()

    def clear(self) -> None:
        """Efface l'historique."""
        self._request("DELETE", "/runs")
