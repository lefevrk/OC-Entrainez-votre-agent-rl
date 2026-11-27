# Application : partie et tableau de bord

L'interface graphique et le tableau de bord sont **deux pages d'une même application [Streamlit](https://streamlit.io/)** (`src/app/`), qui consomme l'[API](api.md). Elle **ne contient aucune logique d'apprentissage par renforcement** : elle demande des parties à l'API et affiche ce qu'elle renvoie.

```bash
make app    # http://localhost:8501
```

!!! note
    L'API doit tourner (`make api`) avant de lancer l'application. Si elle est injoignable, la page l'indique et donne la commande. Pour viser une autre adresse que `http://127.0.0.1:8000`, définir `RL_PILOT_API_URL`.

Un menu dans la barre latérale passe d'une page à l'autre. La barre latérale rappelle aussi l'adresse de l'API, le modèle chargé et le nombre de parties enregistrées.

## Page « Partie » : l'interface graphique

Le menu « Que faire ? » de la barre latérale propose deux modes :

- **Nouvelle partie** : on choisit une **graine** et on lance l'atterrissage ;
- **Parties jouées** : on parcourt l'**historique** de l'API et on rouvre n'importe quelle partie, jouée depuis cette page, depuis le tableau de bord ou par un appel direct à l'API. La liste est triée de la plus récente à la plus ancienne et se filtre par issue (atterri, crash, temps écoulé). Chaque entrée indique le numéro, la graine, l'issue et le score.

Dans les deux cas, la page affiche :

- la **vidéo** de la partie, légendée avec le pilote, la graine, l'issue et le score, avec un bouton pour la télécharger ;
- l'**issue** (atterrissage réussi, crash, temps écoulé) et les mesures : récompense, durée, carburant, écart à la zone, temps de décision ;
- la **trajectoire** : altitude, position horizontale et angle au cours du vol ;
- les **décisions du pilote** : le nombre de pas par action et, pour un pas choisi avec le curseur, l'état du module, l'action prise et les valeurs Q des quatre actions.

![Trajectoire d'une partie](assets/figures/partie-trajectoire.png)

![Décisions du pilote](assets/figures/partie-decisions.png)

Une partie ratée se rouvre comme les autres : ici le crash de la graine 1024, retrouvé dans l'historique avec sa vidéo légendée « FAILED ».

![Parcourir les parties jouées](assets/figures/partie-parcourir.png)

!!! tip "Si la vidéo ne se lit pas"
    Le fichier est un `.mp4` H.264 dont l'index est placé **en tête**, ce qui permet aux navigateurs de commencer la lecture avant d'avoir tout reçu. Le bouton de téléchargement permet aussi de l'ouvrir dans un lecteur local.

## Page « Tableau de bord »

Dans la barre latérale, on joue **N parties** d'un coup (de 5 à 200, graines consécutives) ou on efface l'historique. La page suit les performances de **toutes les parties enregistrées** :

| Onglet | Contenu |
|---|---|
| Récompenses | la récompense de chaque partie, sa moyenne glissante et le seuil de 200 ; la distribution des récompenses |
| Issues et carburant | le nombre de parties par issue ; la récompense selon le carburant consommé |
| Décisions selon les circonstances | la part de chaque action selon l'altitude, l'inclinaison, la vitesse verticale ou l'écart horizontal, et la confiance moyenne du pilote |
| Parties | la liste des parties, filtrable par issue, avec un lien vers la page « Partie » pour revoir l'une d'elles |

Les indicateurs du haut (parties jouées, récompense moyenne et écart-type, taux de réussite, carburant moyen, temps de décision) se calculent sur toutes les parties : celles jouées depuis la page « Partie » comptent aussi.

![Récompenses](assets/figures/tableau-de-bord-recompenses.png)

![Décisions selon les circonstances](assets/figures/tableau-de-bord-decisions.png)

La **confiance** est l'écart entre les valeurs Q des deux meilleures actions. Plus il est faible, plus le pilote hésite : elle varie avec la circonstance, et elle aide à repérer les situations où il décide au plus juste.
