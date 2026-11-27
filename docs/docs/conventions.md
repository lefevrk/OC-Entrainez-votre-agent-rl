# Conventions

Les règles de travail du projet : nommage des notebooks, organisation du code et workflow git.

## Notebooks

Les notebooks se nomment `PHASE.NUMÉRO-initiales-description` (standard cookiecutter-data-science), par exemple `01.01-kl-data-exploration`.

Règles communes :

- Un notebook **raconte une analyse** : il pose des questions, mesure, conclut. Son texte se lit seul.
- La **logique réutilisable vit dans `src/`** et est testée par `pytest` ; les notebooks l'importent.
- Les sorties ne contiennent **aucun chemin personnel** : voir [`rl_pilot.config`](reference/config.md).
- Les notebooks sont **modifiés sur place**, jamais régénérés par un script.

## Code

- Le code du projet est dans `src/` : la bibliothèque partagée est `rl_pilot/` (pilote, simulation, historique, statistiques, client), et les deux applications sont `api/` (l'API) et `app/` (l'interface et le tableau de bord), qui l'importent.
- Docstrings au format Google, en français ; la documentation de référence est générée à partir d'elles.
- Dans `src/`, une condition invalide **lève une exception explicite** : `assert` est réservé aux notebooks et aux tests.
- Avant chaque commit, `pre-commit` vérifie le formatage (`ruff`), le linting et lance les tests.

```bash
make lint    # Vérifier le formatage et le linting
make format  # Appliquer le formatage et les corrections
make test    # Exécuter les tests
```

## Tests

```bash
make test       # tous les tests
make coverage   # tests + couverture de la bibliothèque rl_pilot (rapport HTML dans htmlcov/)
```

On écrit des **tests unitaires** : de la logique isolée, sur des données fabriquées, sans modèle, sans simulateur et sans serveur. Ils sont rapides (quelques secondes) et vérifient un comportement utile :

- l'issue d'une partie (atterri, crash, temps écoulé), le seuil de réussite et le coût en carburant ;
- la **simulation** d'un épisode, avec un **pilote factice** (une fonction qui joue toujours la même action) : reproductibilité par graine, ce que le pilote voit et décide à chaque pas, rendu de la vidéo `.mp4` ;
- les statistiques et la répartition des décisions par circonstance, sur des chiffres connus ;
- l'historique SQLite (enregistrement, effacement, persistance) ;
- le client de l'API (chaque méthode appelle la bonne route, les erreurs deviennent des `ApiError`) ;
- la validation des requêtes de l'API.

**Ce qui n'est pas testé automatiquement :** la décision du vrai modèle DQN (`DQNPilot.decide`), l'API (`src/api/main.py`) et l'application Streamlit (`src/app/`), vérifiées à la main, dans un navigateur. La couverture ne porte donc que sur `src/rl_pilot/`, avec un garde-fou à 70 % : c'est un moyen de repérer un oubli, pas un objectif.

## Workflow git

Le dépôt suit un **git-flow** :

| Branche | Rôle |
|---|---|
| `main` | Version publiée. La documentation est construite depuis cette branche |
| `develop` | Intégration des travaux terminés |
| `feature/...` | Un chantier, créé depuis `develop` |
| `release/x.y.z` | Préparation d'une version, fusionnée dans `main` et `develop` |

Les messages de commit suivent le format `type(portée): message`, en anglais, à l'impératif : `feat(notebooks)`, `fix`, `refactor`, `test`, `docs`, `build`, `chore`.

Dans une branche, l'ordre habituel est : le notebook d'abord, puis le code extrait dans `src/`, puis les tests, puis la documentation.
