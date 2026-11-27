# Démarrage

## Installation

Le projet utilise [uv](https://docs.astral.sh/uv/) :

```bash
uv sync
```

!!! note
    Le dossier `data/` est ignoré par git : il ne contient que l'historique des parties (`data/processed/runs.db`), créé au premier lancement de l'API.

## Commandes utiles

```bash
make lint       # Vérifier le formatage et le linting
make format     # Appliquer le formatage et les corrections Ruff
make test       # Exécuter les tests
make coverage   # Tests et couverture (lignes et branches)
make api        # Lancer l'API du pilote (http://127.0.0.1:8000)
make app        # Lancer l'application : page Partie et tableau de bord (l'API doit tourner)
```

Pour voir le pilote à l'œuvre : `make api` dans un terminal, puis `make app` dans un autre. Voir [API du pilote](api.md) et [Application](interfaces.md).

### Hors du dépôt

Le paquet installé (`pip install .`) contient `rl_pilot`, `api` et `app`, mais pas le modèle ni la base : leurs chemins partent de la racine du dépôt. Hors du dépôt, on les donne par variables d'environnement :

```bash
RL_PILOT_MODEL=/chemin/dqn_lunarlander_best.zip \
RL_PILOT_DB=/chemin/runs.db \
uvicorn api.main:app
```

`RL_PILOT_DB` est facultative : la base est créée à l'endroit indiqué. L'application Streamlit se lance avec `streamlit run` sur le fichier `app/main.py` du paquet, et lit l'adresse de l'API dans `RL_PILOT_API_URL`.

## Construire cette documentation

```bash
uv run mkdocs serve -f docs/mkdocs.yml   # aperçu local
uv run mkdocs build -f docs/mkdocs.yml   # génération du site, dans docs/site
```
