# API du pilote

L'API met le pilote automatique Eagle-1 (le DQN retenu) à disposition par HTTP. **Toute la logique d'apprentissage par renforcement est ici** : le modèle, le simulateur et l'historique des parties. L'[application Streamlit](interfaces.md) (interface graphique et tableau de bord) ne fait que des appels HTTP.

## Lancer le service

```bash
make api    # http://127.0.0.1:8000
```

La documentation interactive (Swagger) est à `http://127.0.0.1:8000/docs`. Le modèle est chargé **une seule fois**, au démarrage.

Deux variables d'environnement changent la configuration :

| Variable | Rôle | Défaut |
|---|---|---|
| `RL_PILOT_MODEL` | fichier du modèle `.zip` | `models/dqn_lunarlander_best.zip` |
| `RL_PILOT_DB` | base SQLite de l'historique | `data/processed/runs.db` |

## Les endpoints

| Méthode et chemin | Rôle |
|---|---|
| `GET /health` | le service tourne-t-il ? quel modèle, combien de parties ? |
| `POST /play` | **l'action du pilote pour un état** (sans mémoire, déterministe) |
| `POST /episodes` | joue une partie complète côté serveur, l'enregistre et la renvoie |
| `GET /episodes/{id}` | relit une partie enregistrée, avec tous ses pas |
| `GET /episodes/{id}/video` | la vidéo `.mp4` de la partie |
| `POST /evaluations` | joue plusieurs parties à la suite (graines consécutives, 200 au plus) |
| `GET /runs` | l'historique, les plus récentes d'abord (`limit`, `offset`) |
| `DELETE /runs` | efface l'historique |
| `GET /stats` | moyenne, écart-type, taux de réussite, issues, carburant |
| `GET /stats/decisions` | répartition des actions selon une circonstance de vol |

## Demander une action : `/play`

Le corps est un état du module : les 8 mesures de `LunarLander-v3`.

| Position | Mesure |
|:-:|---|
| 0 | position horizontale `x` |
| 1 | altitude `y` |
| 2 | vitesse horizontale |
| 3 | vitesse verticale |
| 4 | angle |
| 5 | vitesse angulaire |
| 6, 7 | contact des jambes gauche et droite (0 ou 1) |

```bash
curl -X POST http://127.0.0.1:8000/play \
  -H "Content-Type: application/json" \
  -d '{"observation": [0.0, 1.4, 0.0, -0.2, 0.0, 0.0, 0.0, 0.0]}'
```

```json
{
  "action": 0,
  "action_name": "ne rien faire",
  "q_values": [61.84, 61.66, 60.22, 61.71],
  "confidence": 0.13
}
```

`action` vaut 0 (rien), 1 (moteur d'orientation gauche), 2 (moteur principal) ou 3 (moteur d'orientation droit). `q_values` donne la valeur estimée de chaque action et `confidence` l'écart entre les deux meilleures : un écart faible signifie que le pilote hésite.

## Jouer une partie : `/episodes`

```bash
curl -X POST http://127.0.0.1:8000/episodes \
  -H "Content-Type: application/json" -d '{"seed": 1000}'
```

La **graine** fixe l'état initial : la même graine donne toujours la même partie. La réponse contient le résumé (`run`) et tous les pas (`steps`) :

| Champ du résumé | Sens |
|---|---|
| `outcome` | `landed` (posé et immobile), `crashed` ou `timeout` (1000 pas sans se poser) |
| `success` | récompense d'au moins 200 |
| `total_reward`, `n_steps` | score et nombre de pas |
| `main_steps`, `side_steps`, `fuel` | pas de moteur principal, pas de moteur latéral, coût en points |
| `final_x` | écart final à la zone |
| `decision_us` | temps de décision moyen, en microsecondes |

La **vidéo** d'une partie (`GET /episodes/{id}/video`) est **rejouée depuis la graine** au moment de la demande, au lieu d'être stockée : à graine égale, le pilote prend les mêmes décisions.

## Utiliser l'API depuis Python

`rl_pilot.client.ApiClient` enveloppe ces appels, avec une erreur explicite (`ApiError`) si l'API est injoignable ou répond par une erreur :

```python
from rl_pilot.client import ApiClient

api = ApiClient("http://127.0.0.1:8000")
episode = api.create_episode(1000)
print(episode["run"]["outcome"], episode["run"]["total_reward"])
video = api.video(episode["run"]["id"])   # octets d'un fichier .mp4
```

## Les circonstances de vol

`GET /stats/decisions?variable=...` répartit les actions du pilote sur tous les pas enregistrés, selon l'une de ces circonstances :

| `variable` | Intervalles |
|---|---|
| `altitude` | sol (y < 0,1), bas, moyen, haut (y > 1) |
| `inclinaison` | droit (< 0,05 rad), incliné, très incliné (> 0,2 rad) |
| `vitesse_verticale` | chute rapide (< -0,5), descente, stable, montée |
| `ecart_horizontal` | centré (< 0,1), décalé, très décalé (> 0,4) |

Pour chaque intervalle : le nombre de pas, la part de chaque action et la confiance moyenne.

## Erreurs

| Code | Cas |
|:-:|---|
| 404 | partie inconnue |
| 422 | requête invalide : observation qui n'a pas 8 valeurs, contact hors de 0 à 1, graine négative, plus de 200 parties demandées, circonstance inconnue |
