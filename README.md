<a id="readme-top"></a>

<!-- PROJECT LOGO -->
<br />
<div align="center">

<h3 align="center">Entraînez votre agent RL</h3>

  <p align="center">
    Entraînement d'un agent d'apprentissage par renforcement.
    <br />
    <a href="https://lefevrk.github.io/OC-Entrainez-votre-agent-rl/"><strong>Explorer la doc »</strong></a>
    <br />
    <br />
    <a href="https://github.com/lefevrk/OC-Entrainez-votre-agent-rl/issues/new?labels=bug&template=bug_report.md">Signaler un bug</a>
    &middot;
    <a href="https://github.com/lefevrk/OC-Entrainez-votre-agent-rl/issues/new?labels=enhancement&template=feature_request.md">Proposer une fonctionnalité</a>
  </p>

  [![Docs](https://github.com/lefevrk/OC-Entrainez-votre-agent-rl/actions/workflows/docs.yml/badge.svg)](https://github.com/lefevrk/OC-Entrainez-votre-agent-rl/actions/workflows/docs.yml)
</div>

<!-- TABLE OF CONTENTS -->
<details>
  <summary>Sommaire</summary>
  <ol>
    <li><a href="#à-propos-du-projet">À propos du projet</a></li>
    <li>
      <a href="#démarrage">Démarrage</a>
      <ul>
        <li><a href="#prérequis">Prérequis</a></li>
        <li><a href="#installation">Installation</a></li>
      </ul>
    </li>
    <li><a href="#utilisation">Utilisation</a></li>
    <li><a href="#organisation-du-projet">Organisation du projet</a></li>
    <li><a href="#remerciements">Remerciements</a></li>
  </ol>
</details>

<!-- ABOUT THE PROJECT -->
## À propos du projet

Ce dépôt contient le projet *Entraînez votre agent RL* du parcours OpenClassrooms AI Engineer.

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

<!-- GETTING STARTED -->
## Démarrage

### Prérequis

- [Python 3.12+](https://www.python.org/downloads/)
- [uv](https://docs.astral.sh/uv/getting-started/installation/) pour gérer les dépendances

### Installation

1. Cloner le dépôt
   ```bash
   git clone https://github.com/lefevrk/OC-Entrainez-votre-agent-rl.git
   cd OC-Entrainez-votre-agent-rl
   ```

2. Installer les dépendances
   ```bash
   uv sync
   ```

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

<!-- USAGE EXAMPLES -->
## Utilisation

Détail complet dans la [documentation](docs/docs/getting-started.md).

### Consulter la documentation

```bash
uv run mkdocs serve -f docs/mkdocs.yml
```

### Commandes utiles

```bash
make lint          # Vérifier le formatage et le linting
make format        # Appliquer le formatage et les corrections Ruff
make test          # Exécuter les tests
make coverage      # Tests et couverture (lignes et branches)
make docs          # Construire le site de documentation
make api           # Lancer l'API du pilote (http://127.0.0.1:8000)
make app           # Lancer l'application : page Partie et tableau de bord (l'API doit tourner)
```

### Voir le pilote automatique à l'œuvre

Dans un premier terminal, `make api` démarre l'API (documentation interactive sur `/docs`). Dans un second, `make app` ouvre l'application Streamlit : la page « Partie » affiche une partie jouée par l'agent, la page « Tableau de bord » suit ses performances. Détails : [API du pilote](docs/docs/api.md) et [Application](docs/docs/interfaces.md).

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Organisation du projet

```
├── Makefile           <- Commandes de développement courantes
├── README.md          <- Documentation principale du projet
├── data
│   └── processed      <- Historique des parties de l'API (runs.db, ignoré par git)
│
├── docs               <- Documentation MkDocs (voir docs/mkdocs.yml)
│
├── models             <- Modèles entraînés (seul le meilleur modèle est versionné)
│
├── notebooks          <- Notebooks d'exploration et de modélisation
│
├── pyproject.toml     <- Métadonnées du package `rl-pilot` et outils de développement
│
├── references         <- Énoncé de la mission et livrables attendus
│
├── reports
│   └── figures        <- Graphiques destinés aux rapports et présentations
│
├── src
│   ├── api                      <- API FastAPI du pilote (main.py, schemas.py)
│   ├── app                      <- Application Streamlit : pages Partie et Tableau de bord
│   └── rl_pilot                 <- Bibliothèque partagée par les trois applications
│       ├── __init__.py          <- Initialise le package
│       ├── client.py            <- Client HTTP de l'API (interface, tableau de bord, notebook)
│       ├── config.py            <- Chemins, paramètres communs et masquage des chemins
│       ├── pilots.py            <- Pilote DQN : chargement du modèle et décision
│       ├── simulation.py        <- Jouer un épisode, mesurer, rendre la vidéo
│       ├── stats.py             <- Statistiques des parties et décisions par circonstance
│       └── storage.py           <- Historique des parties dans SQLite
│
└── tests              <- Tests unitaires
```

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

<!-- ACKNOWLEDGMENTS -->
## Remerciements

Projet réalisé par **Kilian LEFEVRE** dans le cadre du parcours OpenClassrooms AI Engineer - Projet : *Entraînez votre agent RL*.

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>
