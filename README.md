<a id="readme-top"></a>

<div align="center">

<h3 align="center">Eagle-1 : pilote automatique d'atterrissage lunaire</h3>

  <p align="center">
    Projet <em>Entraînez votre agent RL</em>, parcours OpenClassrooms AI Engineer.
    <br />
    <a href="https://lefevrk.github.io/OC-Entrainez-votre-agent-rl/"><strong>Explorer la doc »</strong></a>
  </p>

  [![Docs](https://github.com/lefevrk/OC-Entrainez-votre-agent-rl/actions/workflows/docs.yml/badge.svg)](https://github.com/lefevrk/OC-Entrainez-votre-agent-rl/actions/workflows/docs.yml)
</div>

<details>
  <summary>Sommaire</summary>
  <ol>
    <li><a href="#le-projet-en-bref">Le projet en bref</a></li>
    <li><a href="#livrables">Livrables</a></li>
    <li><a href="#démarrage-pour-lévaluation">Démarrage pour l'évaluation</a></li>
    <li><a href="#lire-la-démarche-dans-les-notebooks">Lire la démarche dans les notebooks</a></li>
    <li><a href="#grille-dévaluation">Grille d'évaluation</a></li>
    <li><a href="#résultats">Résultats</a></li>
    <li><a href="#choix-techniques">Choix techniques</a></li>
    <li><a href="#limites">Limites</a></li>
    <li><a href="#organisation-du-dépôt">Organisation du dépôt</a></li>
  </ol>
</details>

## Le projet en bref

AstroDynamics demande un pilote automatique pour poser le module Eagle-1 sur la Lune (`LunarLander-v3`), avec un prototype local : API, interface graphique et tableau de bord. L'objectif est une récompense moyenne d'au moins 200 sur 100 épisodes.

**Résultat : un agent DQN à 268 ± 34 sur 100 épisodes, dont 97 % atteignent 200.**

![Tableau de bord sur 100 parties](reports/figures/tableau-de-bord-recompenses.png)

## Livrables

Les cinq livrables de la mission, les seuls évalués au bilan :

| N° | Livrable attendu | Ce qui est demandé | Fichiers |
|:-:|---|---|---|
| 1 | **Notebook** (`.ipynb`) | Démarche complète et commentée : exploration, choix de l'algorithme, entraînement, hyperparamètres, évaluation finale | [`04.02`](notebooks/04.02-kl-lunarlander-dqn-baseline.ipynb) → [`04.03`](notebooks/04.03-kl-lunarlander-dqn-hyperparameters.ipynb) → [`04.04`](notebooks/04.04-kl-lunarlander-final-evaluation.ipynb) → [`05.01`](notebooks/05.01-kl-lunarlander-api-dashboard.ipynb) |
| 2 | **Vidéo** (`.mp4`) | 20 à 30 s montrant une performance réussie | [`eagle1_atterrissages_dqn.mp4`](reports/videos/eagle1_atterrissages_dqn.mp4) (21,8 s) |
| 3 | **API** (code source) | Interagir avec le modèle | [`src/api/`](src/api), avec la bibliothèque [`src/rl_pilot/`](src/rl_pilot) |
| 4 | **Interface graphique** (code source) | Visualiser une partie jouée | [`src/app/main.py`](src/app/main.py), [`src/app/pages/partie.py`](src/app/pages/partie.py) |
| 5 | **Tableau de bord** (`.py`) | Suivre les performances de façon interactive | [`src/app/pages/tableau_de_bord.py`](src/app/pages/tableau_de_bord.py) |

La démarche du livrable 1 est répartie en quatre notebooks, à lire dans l'ordre. L'API a besoin du [meilleur modèle](models/dqn_lunarlander_best.zip) ([réglages](models/dqn_lunarlander_best.json)), versionné avec le dépôt.

La vidéo enchaîne trois atterrissages réussis (graines 1000 à 1002), puis un échec (graine 1024, 60 points) : le premier des trois échecs observés sur les 100 épisodes d'évaluation. Le score de chaque vol est incrusté.

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Démarrage pour l'évaluation

Tout tourne en local, sans réentraînement. Il faut [Python 3.12+](https://www.python.org/downloads/) et [uv](https://docs.astral.sh/uv/getting-started/installation/).

### 1. Installer

```bash
git clone https://github.com/lefevrk/OC-Entrainez-votre-agent-rl.git
cd OC-Entrainez-votre-agent-rl
uv sync
```

### 2. Démarrer l'API (à laisser tourner)

```bash
make api    # http://127.0.0.1:8000, documentation interactive sur /docs
```

### 3. Interagir avec le pilote, dans un second terminal

Au choix, ou les deux : ils parlent à la même API et partagent le même historique des parties.

#### Option A : le notebook

```bash
uv run jupyter notebook notebooks/05.01-kl-lunarlander-api-dashboard.ipynb
```

Exécuter les cellules : le notebook [`05.01`](notebooks/05.01-kl-lunarlander-api-dashboard.ipynb) demande une action à `/play`, joue un vol complet pas à pas, lance des parties côté serveur, affiche la vidéo et les statistiques, et montre la gestion des erreurs.

#### Option B : l'application Streamlit (interface graphique et tableau de bord)

```bash
make app    # http://localhost:8501
```

- **Page « Partie »** : choisir une graine, cliquer sur « Lancer l'atterrissage » pour voir la vidéo, la trajectoire et les décisions du pilote.
- **Page « Tableau de bord »** : choisir 100 parties à partir de la graine 1000, cliquer sur « Lancer », puis parcourir les onglets. Sur un historique vide, on retrouve une récompense moyenne de 268, un écart-type de 34 et 97 % de réussite.

![Page Partie](reports/figures/partie-trajectoire.png)

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Lire la démarche dans les notebooks

Les résultats sont enregistrés : ces notebooks se lisent sans être réexécutés.

| Ordre | Notebook | Étape de la mission |
|:-:|---|---|
| 1 | [`04.02` Baseline DQN](notebooks/04.02-kl-lunarlander-dqn-baseline.ipynb) | Explorer l'environnement, choisir l'algorithme, établir une référence |
| 2 | [`04.03` Hyperparamètres](notebooks/04.03-kl-lunarlander-dqn-hyperparameters.ipynb) | Optimiser et sauvegarder le meilleur modèle |
| 3 | [`04.04` Évaluation finale](notebooks/04.04-kl-lunarlander-final-evaluation.ipynb) | Évaluer sur 100 épisodes et produire la vidéo |
| 4 | [`05.01` API et application](notebooks/05.01-kl-lunarlander-api-dashboard.ipynb) | Interagir avec l'API (option A ci-dessus) |

En complément, non évalués au bilan : les exercices [`01.01`](notebooks/01.01-kl-cartpole-random-policy.ipynb) (politique aléatoire), [`02.01`](notebooks/02.01-kl-frozenlake-q-learning.ipynb) (Q-table), [`03.01`](notebooks/03.01-kl-cartpole-dqn.ipynb) (DQN sur CartPole) et le [pilote PID `04.01`](notebooks/04.01-kl-lunarlander-pid-control.ipynb) ([pourquoi](#pourquoi-un-pilote-pid-)).

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Grille d'évaluation

Chaque indicateur de la fiche d'autoévaluation, et l'endroit où le vérifier.

### Définir les flux de données et sélectionner une API

| Indicateur | Où le vérifier |
|---|---|
| L'API accepte un état et renvoie une action | `POST /play` : notebook [`05.01`](notebooks/05.01-kl-lunarlander-api-dashboard.ipynb) section 3, ou `/docs` ; [`src/api/main.py`](src/api/main.py) |
| L'agent effectue un run complet en appelant l'API | Notebook [`05.01`](notebooks/05.01-kl-lunarlander-api-dashboard.ipynb), section 3 : 331 appels, 287,8 points |
| Les choix d'architecture sont justifiés | [Choix techniques](#choix-techniques), [décisions](docs/docs/decisions.md) |

### Formater les données et configurer une API

| Indicateur | Où le vérifier |
|---|---|
| Code propre, commenté et documenté | `make lint`, `make test`, [documentation](https://lefevrk.github.io/OC-Entrainez-votre-agent-rl/) |
| Meilleur modèle sauvegardé | [`models/`](models) |
| Formatage des données documenté | [`04.02`](notebooks/04.02-kl-lunarlander-dqn-baseline.ipynb) section 1, [`05.01`](notebooks/05.01-kl-lunarlander-api-dashboard.ipynb) section 3, [`src/api/schemas.py`](src/api/schemas.py) |
| Choix de formatage justifiés | [Choix techniques](#choix-techniques) |
| Récompense moyenne au-dessus de 200 sur 100 épisodes | [Résultats](#résultats), [`04.04`](notebooks/04.04-kl-lunarlander-final-evaluation.ipynb) |
| Exploration de `LunarLander-v3` | [`04.02`](notebooks/04.02-kl-lunarlander-dqn-baseline.ipynb), section 1 |
| Choix de l'algorithme justifié | [`04.02`](notebooks/04.02-kl-lunarlander-dqn-baseline.ipynb), section 2 |
| Hyperparamètres optimisés | [`04.03`](notebooks/04.03-kl-lunarlander-dqn-hyperparameters.ipynb) |

### Choisir un système d'exposition des résultats

| Indicateur | Où le vérifier |
|---|---|
| L'interface visualise une partie jouée | Page « Partie » |
| Le choix du système est justifié | [Choix techniques](#choix-techniques) |
| Vidéo de 20 à 30 s avec un atterrissage réussi et sa récompense | [Vidéo](reports/videos/eagle1_atterrissages_dqn.mp4) |
| Tableau de bord aux métriques pertinentes | Parties jouées, récompense moyenne, écart-type, réussites, carburant, temps de décision |

### Construire des tableaux de bord interactifs

| Indicateur | Où le vérifier |
|---|---|
| Au moins un filtre ou un graphique dynamique | Filtre par issue, sélecteur de circonstance de vol |
| Courbes de récompense et métriques | Onglet « Récompenses » : chaque partie, moyenne glissante, seuil de 200, distribution. Les courbes d'apprentissage sont dans [`04.03`](notebooks/04.03-kl-lunarlander-dqn-hyperparameters.ipynb) |
| Choix de design justifiés | [Choix techniques](#choix-techniques) |

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Résultats

100 épisodes sans exploration, graines 1000 à 1099, jamais utilisées pour l'entraînement ni pour le réglage (notebook `04.04`) :

| Pilote | Récompense | Réussite (≥ 200) | Crashs | Carburant (points) |
|---|--:|--:|--:|--:|
| DQN par défaut (baseline) | -18 ± 169 | 5 % | 35 % | 111 |
| **DQN retenu** | **268 ± 34** | **97 %** | **2 %** | **34** |
| PID optimisé (référence) | 281 ± 18 | 100 % | 0 % | 29 |

- **Autres graines :** sur les graines 5000 à 5099, le DQN retenu obtient 266 ± 34.
- **Reproductibilité de l'entraînement :** le modèle livré vient de la meilleure de 8 graines d'entraînement. La moyenne des 8 est de 242, la pire de 223 : c'est l'estimation à retenir pour un nouvel entraînement.
- **Mesure `evaluate_policy` :** le notebook `04.04` (section 2.2) rapporte aussi 264 ± 55, avec la fonction de Stable-Baselines3 et un autre tirage des épisodes.

### Pourquoi un pilote PID ?

Ma formation initiale est l'aéronautique. Avant l'apprentissage par renforcement, j'ai voulu montrer comment un ingénieur aurait traité le problème ([notebook `04.01`](notebooks/04.01-kl-lunarlander-pid-control.ipynb)) : identification du système, trois régulateurs, réglage par placement de pôles, diagrammes de Bode et de Nyquist, puis optimisation avec Optuna.

Qu'il fasse mieux que le DQN est attendu : il intègre la connaissance de la physique du problème. Le DQN, lui, atteint 95 % de ce score en apprenant uniquement par interaction. Le PID sert de référence, le livrable de la mission est le DQN.

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Choix techniques

| Choix | Justification |
|---|---|
| **DQN** (Stable-Baselines3) | L'espace d'actions est discret (4 actions) : un réseau avec une sortie par action convient. |
| **`LunarLander-v3`** | Le brief mentionne `v2`, remplacée par `v3` dans la version de Gymnasium utilisée ; la fiche d'évaluation cite `v3`. |
| **Meilleur checkpoint et learning rate décroissant** | Le DQN est instable : ces deux leviers ont rendu le seuil de 200 atteint sur les 8 graines. |
| **FastAPI** | Validation des entrées par Pydantic, documentation interactive générée, modèle chargé une seule fois au démarrage. |
| **Observation : liste JSON de 8 nombres** | C'est le vecteur de l'environnement, dans le même ordre et sans transformation : le modèle le reçoit comme à l'entraînement. Les valeurs non finies et les contacts hors de 0 à 1 sont refusés. |
| **`/play` sans mémoire, `/episodes` côté serveur** | `/play` est le contrat minimal ; `/episodes` permet à l'interface d'afficher une partie sans simulateur ni modèle. |
| **Toute la logique RL dans l'API** | L'interface, le tableau de bord et les notebooks voient le même pilote. |
| **SQLite** | Historique interrogeable, sans serveur à installer. |
| **Streamlit, une application à deux pages** | Python seul, exécution locale, graphiques et vidéo intégrés ; les deux pages partagent la connexion à l'API. |
| **Tableau de bord : indicateurs puis onglets** | Les chiffres clés d'abord, puis le détail : évolution des récompenses, issues et carburant, comportement du pilote, parties une à une. |
| **Vidéo montée avec `imageio`** (plutôt que `RecordVideo`, conseillé par le brief) | Le notebook `04.04` choisit les vols, les enchaîne en un seul fichier de 20 à 30 s et incruste graine, issue et score sur chaque image. |

Le détail est dans les [décisions du projet](docs/docs/decisions.md), la [documentation de l'API](docs/docs/api.md) et celle de l'[application](docs/docs/interfaces.md).

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Limites

- Tout est mesuré en simulation, sans vent (`enable_wind=False`).
- L'API est faite pour un usage local : pas d'authentification, 200 parties au plus par appel.
- PPO n'a pas été testé.

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

## Organisation du dépôt

```
├── Makefile     <- Commandes : lint, format, test, coverage, docs, api, app
├── data         <- Historique des parties de l'API (créé au lancement, ignoré par git)
├── docs         <- Documentation MkDocs
├── models       <- Meilleur modèle (les autres sont ignorés par git)
├── notebooks    <- Exercices et mission
├── reports      <- Captures d'écran et vidéo
├── src
│   ├── api      <- API FastAPI du pilote
│   ├── app      <- Application Streamlit : pages Partie et Tableau de bord
│   └── rl_pilot <- Bibliothèque partagée : pilote, simulation, historique, statistiques, client
└── tests        <- Tests unitaires
```

<p align="right">(<a href="#readme-top">retour en haut</a>)</p>

---

Projet réalisé par **Kilian LEFEVRE**.
