# Décisions

Les choix faits pendant le projet, avec leur justification.

## La logique vit dans `src/`, pas dans les notebooks

**Décision.** Le code réutilisable est dans `rl_pilot`, testé par `pytest`. Les notebooks importent ces fonctions.

**Raison.** Une même logique n'est écrite qu'une fois, elle est testable, et les notebooks restent des supports d'analyse.

## L'API porte toute la logique de reinforcement learning

**Décision.** Le modèle, le simulateur et l'historique vivent dans l'API (`src/api`). L'interface graphique et le tableau de bord n'appellent que des endpoints HTTP, via `rl_pilot.client`. Ce sont deux applications (`src/api` et `src/app`) ; la logique partagée (pilote, simulation, historique, statistiques, client) reste dans la bibliothèque `src/rl_pilot`.

**Raison.** La mission l'exige (toute la logique RL côté backend), et un seul point d'entrée garantit que l'interface, le tableau de bord et les notebooks voient le même pilote. Une conséquence : afficher une partie suppose de la jouer, donc l'API expose `/episodes` en plus de `/play`.

## La vidéo d'une partie est rejouée depuis sa graine

**Décision.** L'API ne stocke pas les images. `GET /episodes/{id}/video` rejoue la partie depuis sa graine et écrit la vidéo image par image.

**Raison.** À graine égale, le pilote est déterministe : la partie rejouée est identique. On évite de stocker des vidéos, et la mémoire reste bornée (les images ne sont jamais toutes gardées).

## Les parties sont enregistrées dans SQLite

**Décision.** L'historique (résumé de chaque partie et tous ses pas, avec les valeurs Q) est dans une base SQLite, `data/processed/runs.db`.

**Raison.** Le tableau de bord a besoin d'agréger (moyennes, distributions, décisions par circonstance) : une base interrogeable convient mieux qu'un fichier de lignes JSON, sans ajouter de serveur. SQLite est dans la bibliothèque standard.

## Un seul pilote est exposé : le DQN retenu

**Décision.** L'API ne sert que `models/dqn_lunarlander_best.zip`.

**Raison.** C'est le modèle de la mission. La baseline et le pilote PID restent dans les notebooks `04.01` à `04.04`, où on les compare.

## Le meilleur modèle est versionné, pas les autres

**Décision.** `models/` est ignoré par git, sauf `dqn_lunarlander_best.zip` et son `.json` (108 Ko).

**Raison.** L'API a besoin du modèle pour démarrer et pour ses tests. Les 150 autres modèles des expériences se régénèrent avec le notebook `04.03`.

## Une seule application Streamlit, deux pages

**Décision.** L'interface graphique (page « Partie ») et le tableau de bord (page « Tableau de bord ») sont deux pages d'une même application, `src/app/`, lancée par `make app`.

**Raison.** Les deux consomment la même API et partagent la connexion, le style et l'état affiché dans la barre latérale : les séparer dupliquait ce socle et obligeait à lancer deux serveurs. Streamlit offre des graphiques et la lecture vidéo, et les pages se testent avec `streamlit.testing`.
