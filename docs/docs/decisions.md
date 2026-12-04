# Décisions

Les choix faits pendant le projet, avec leur justification.

## Périmètre

### Un prototype local, sans déploiement

**Décision.** L'API et l'application se lancent sur la machine (`make api`, `make app`). Rien n'est hébergé ; seule la documentation est publiée.

**Raison.** Le brief demande un prototype exécutable localement, sans dépendance à des serveurs externes.

### `LunarLander-v3`

**Décision.** Le projet utilise `LunarLander-v3`, alors que le brief mentionne `v2`.

**Raison.** La version de Gymnasium utilisée remplace `v2` par `v3`. La fiche d'évaluation cite `v3`.

## Modélisation

### DQN avec Stable-Baselines3

**Décision.** L'agent est un DQN. PPO n'a pas été testé.

**Raison.** L'espace d'actions est discret (4 actions), ce qui convient à un réseau avec une sortie par action. Le brief propose PPO comme alternative, surtout pour des actions continues, et le DQN dépasse le seuil demandé.

### Un hyperparamètre à la fois, sur plusieurs graines

**Décision.** Chaque expérience change un seul réglage. Les finalistes sont confirmés sur 8 graines d'entraînement (notebook `04.03`).

**Raison.** Le DQN varie fortement d'une graine à l'autre : sur 3 graines, les deux meilleurs réglages semblaient dépasser 230 ; sur 8 graines, ils tombent à 176 et 170.

### Meilleur checkpoint et learning rate décroissant

**Décision.** Le réglage retenu (`E39`) garde le meilleur modèle mesuré pendant l'entraînement et fait décroître le learning rate.

**Raison.** La performance oscille pendant l'entraînement : le dernier modèle n'est pas le meilleur. Avec ces deux leviers, les 8 graines dépassent 200.

### Le modèle livré est la meilleure des 8 graines

**Décision.** La graine 2 de `E39` est sauvegardée dans `models/dqn_lunarlander_best.zip`.

**Raison.** C'est le pilote le plus performant. Ce choix flatte son score : 268 contre 242 en moyenne sur les 8 graines. Les deux chiffres sont donnés.

### La mesure finale porte sur des épisodes réservés

**Décision.** Le modèle est jugé sur 100 épisodes, graines 1000 à 1099, qui n'ont servi à choisir aucun réglage. Un épisode est réussi à partir de 200 points.

**Raison.** Juger sur les épisodes qui ont servi à choisir surestimerait le résultat. La mission fixe son critère sur la récompense moyenne ; le taux de réussite par épisode le complète, car une moyenne cache les échecs.

Les notebooks rapportent plusieurs mesures proches, qui ne portent pas sur les mêmes épisodes : 268 ± 34 (graines 1000 à 1099) et 264 ± 55 (`evaluate_policy`, autre suite d'épisodes). De même, la baseline fait -28 sur les épisodes du `04.02` et -18 sur ceux du `04.04`.

### Un pilote PID comme référence

**Décision.** Un pilote par asservissement classique (notebook `04.01`) est comparé au DQN, sans être exposé par l'API.

**Raison.** Il montre comment un ingénieur en aéronautique traiterait le problème. Il fait mieux (281 contre 268) parce qu'il intègre un modèle de la physique, que le DQN n'a pas.

## Architecture

### La logique vit dans `src/`

**Décision.** Le code partagé par les applications est dans `rl_pilot`, testé par `pytest`.

**Raison.** Une logique partagée n'est écrite qu'une fois et elle est testable. Les notebooks d'étude (`04.01` à `04.04`) gardent leur code d'analyse pour se lire seuls ; le notebook `05.01` passe par le client de l'API.

### L'API porte toute la logique de reinforcement learning

**Décision.** Le modèle, le simulateur et l'historique vivent côté API (`src/api`). L'interface graphique et le tableau de bord n'appellent que des endpoints HTTP, via `rl_pilot.client`.

**Raison.** La mission l'exige (toute la logique RL côté backend), et un seul point d'entrée garantit que l'interface, le tableau de bord et les notebooks voient le même pilote. Une conséquence : afficher une partie suppose de la jouer, donc l'API expose `/episodes` en plus de `/play`.

### FastAPI

**Décision.** L'API est écrite avec FastAPI ; le modèle est chargé une seule fois, au démarrage.

**Raison.** Les entrées sont validées par des schémas Pydantic et la documentation interactive est générée.

### L'observation est transmise telle quelle

**Décision.** `/play` reçoit une liste JSON de 8 nombres, dans l'ordre de l'environnement, sans normalisation. Les valeurs non finies et les contacts hors de 0 à 1 sont refusés.

**Raison.** Le modèle a été entraîné sur ce vecteur brut : le transformer à l'inférence fausserait ses décisions. La validation évite qu'une requête mal formée atteigne le réseau.

### Un seul pilote est exposé

**Décision.** L'API sert `models/dqn_lunarlander_best.zip` (un autre fichier peut être désigné par `RL_PILOT_MODEL`).

**Raison.** C'est le modèle de la mission. La baseline et le pilote PID se comparent dans les notebooks.

### Les parties sont enregistrées dans SQLite

**Décision.** L'historique (résumé de chaque partie et tous ses pas, avec les valeurs Q) est dans `data/processed/runs.db`.

**Raison.** Le tableau de bord agrège (moyennes, distributions, décisions par circonstance) : une base interrogeable convient mieux qu'un fichier de lignes JSON, sans ajouter de serveur. SQLite est dans la bibliothèque standard.

### Le meilleur modèle est versionné, pas les autres

**Décision.** `models/` est ignoré par git, sauf `dqn_lunarlander_best.zip` et son `.json` (environ 110 Ko).

**Raison.** L'API en a besoin pour démarrer sur un clone du dépôt. Les modèles des expériences se régénèrent avec les notebooks `04.02` et `04.03`.

## Exposition des résultats

### Une application Streamlit, deux pages

**Décision.** L'interface graphique (page « Partie ») et le tableau de bord sont deux pages d'une même application, `src/app/`.

**Raison.** Streamlit reste en Python, tourne en local et offre graphiques, filtres et lecture vidéo, là où Looker Studio dépend d'un service externe. Les deux pages partagent la connexion à l'API : les séparer obligeait à lancer deux serveurs.

### Un tableau de bord qui va du résumé au détail

**Décision.** Les indicateurs clés sont en haut, puis quatre onglets : récompenses, issues et carburant, décisions selon les circonstances, liste des parties.

**Raison.** Le niveau et la régularité se lisent d'abord. Le carburant répond à l'objectif de consommation du brief, et les décisions par circonstance montrent ce que fait le pilote, pas seulement son score.

### La vidéo d'une partie est rejouée depuis sa graine

**Décision.** L'API ne stocke pas les images. `GET /episodes/{id}/video` rejoue la partie et écrit la vidéo image par image.

**Raison.** À graine égale, le pilote est déterministe : la partie rejouée est identique. On évite de stocker des vidéos, et les images ne sont jamais toutes gardées en mémoire.

### La vidéo livrée montre aussi un échec

**Décision.** La vidéo du notebook `04.04`, montée avec `imageio`, enchaîne trois atterrissages réussis et le premier crash des 100 épisodes finaux, avec graine, issue et score incrustés.

**Raison.** Elle montre le pilote tel qu'il est. `imageio` permet de choisir les vols, de les réunir en un seul fichier de 20 à 30 secondes et d'incruster la légende, là où le brief suggérait `RecordVideo`.
