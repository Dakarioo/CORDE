# Spécification des exports web

Contrat des fichiers que le futur site React devra lire. Version du schéma : 1.1.0. Les JSON Schema se trouvent dans `contracts/v1`.

## Arborescence

```
publication/
  current.json                                   pointeur local vers la version en service
  releases/<identifiant>/v1/
    manifest.json                                fichiers, empreintes, état de chaque Grand Prix
    metrics.json                                 définition et limites de chaque indicateur
    seasons/index.json                           saisons chargées, avancement, leaders
    seasons/2026/season.json                     calendrier, pilotes, écuries, circuits, classements
    seasons/2026/drivers.json                    statistiques des pilotes, duels de coéquipiers
    seasons/2026/constructors.json               statistiques des écuries
    seasons/2026/results.json                    résultats de chaque course et sprint
    seasons/2026/evt_20261206/event.json         séances, météo, week-end, coéquipiers, qualité
    seasons/2026/evt_20261206/Q/results.json     qualifications par phase
    seasons/2026/evt_20261206/Q/laps.json        tours, secteurs, gommes
    seasons/2026/evt_20261206/Q/sectors.json     meilleurs secteurs, tour théorique
    seasons/2026/evt_20261206/Q/telemetry.json   comparaison de deux tours, 300 points communs
    seasons/2026/evt_20261206/Q/telemetry/<pilote>.json   un tour par pilote
    seasons/2026/evt_20261206/R/…                results, laps, sectors
    seasons/2026/evt_20261206/R/strategy.json    relais, arrêts, groupes de stratégies
    drivers/index.json                           totaux des saisons chargées
    constructors/index.json                      historique par saison
    circuits/index.json
    circuits/<circuit>.json                      éditions, pilotes, écuries
```

Un Grand Prix sans détail collecté figure au calendrier avec une liste de séances vide. Le site doit donc lire `sessions` avant de proposer un lien.

## Parcours de lecture

| Page | Fichiers |
| --- | --- |
| Accueil | `manifest.json`, `seasons/index.json` |
| Saison | `season.json`, puis `drivers.json`, `constructors.json` ou `results.json` à l'ouverture de l'onglet |
| Grand Prix | `event.json`, puis les fichiers de la séance choisie |
| Télémétrie | `telemetry.json`, ou un fichier par pilote sélectionné |
| Circuit | `circuits/index.json`, puis `circuits/<circuit>.json` |

Le manifeste donne le chemin relatif de chaque fichier. Ajouter `?v=<version>` à l'adresse évite de relire une ancienne copie, car GitHub Pages impose un cache de 10 minutes. Seul `manifest.json` se demande sans version.

Tous les chemins sont relatifs. Un test sert la publication sous `/CORDE/data/v1/`, parcourt le manifeste et vérifie chaque empreinte.

## Règles communes

| Élément | Convention |
| --- | --- |
| Identifiants | `drv_`, `con_`, `cir_`, `evt_AAAAMMJJ` ; stables d'une saison à l'autre |
| Durées | Millisecondes entières |
| Instants | UTC, ISO 8601 |
| Provenance | Sources, date de collecte, licence et attribution dans chaque fichier |
| Limites | `notes`, à afficher près des valeurs |
| Valeur vide | `null`, jamais zéro ; le motif figure dans `missing` pour les résultats |

Chaque identifiant cité dans un fichier existe dans l'un des trois index. Un test parcourt toute la publication pour le vérifier.

## Télémétrie

La télémétrie brute ne sort jamais. Deux formes sont publiées pour les qualifications.

| Forme | Usage | Contenu |
| --- | --- | --- |
| `Q/telemetry.json` | Comparer deux tours | 300 positions communes, écart de temps calé sur les secteurs |
| `Q/telemetry/<pilote>.json` | Étudier un tour, en superposer plusieurs | Mesures d'origine, réduites sans lissage |

Dix pilotes sont échantillonnés, dans l'ordre du classement.

### Réduction d'un tour

Aucune valeur n'est déplacée ni moyennée : la réduction choisit parmi les mesures reçues.

1. Points toujours gardés : premier et dernier, vitesses extrêmes, chaque changement de frein ou de rapport, les deux côtés d'une ouverture ou d'un lâcher d'accélérateur, chaque creux et sommet de vitesse, les bords d'un trou de mesure.
2. Points ajoutés un par un, là où la courbe de vitesse s'écarte le plus de la réalité, jusqu'à une erreur de 3 km/h ou un total de 220 points.

Le fichier indique les mesures reçues, celles qui restent et l'erreur maximale réelle. Le frein et le rapport valent jusqu'au point suivant ; la vitesse et la distance s'interpolent en ligne droite. Un intervalle listé dans `gaps` ne doit pas être relié.

Le profil du tour (vitesses, part à pleine charge, freinage, changements de rapport) est calculé avant réduction.

## Publication

1. Contrôles des saisons et des Grands Prix concernés. Un seul échec bloque tout.
2. Préparation d'une arborescence complète dans un dossier temporaire, à partir de la version en service.
3. Relecture de chaque fichier depuis le disque : contrat, poids, empreinte.
4. Vérification croisée : fichiers annoncés présents, calendrier et manifeste d'accord, aucune saison perdue.
5. Écriture du manifeste, renommage du dossier, changement du pointeur.

Avant la dernière étape, une erreur laisse la version précédente intacte. Le catalogue est toujours remplacé en entier : deux générations d'index ne peuvent pas se mélanger. Les cinq dernières versions sont gardées pour `corde rollback`, et chaque manifeste nomme celle qu'il remplace.

## Volumes mesurés

Publication du 28 décembre 2026 : 6 Grands Prix détaillés, 4 saisons, 162 fichiers avec le manifeste, 2,6 Mo, 0,6 Mo compressés.

| Fichier | Taille compressée, au plus |
| --- | ---: |
| Tours d'une course | 21 ko |
| Manifeste | 11 ko |
| Comparaison de deux tours | 9 ko |
| Définition des indicateurs | 5 ko |
| Tracé d'un tour | 5 ko |
| Résultats d'une saison, calendrier, résultats d'une course | 4 ko chacun |
| Fiche d'un circuit, index | 2 ko chacun |

| Ensemble | Taille | Compressée |
| --- | ---: | ---: |
| Un Grand Prix, 19 fichiers | 304 ko | 82 ko |
| Une saison entière de 24 Grands Prix (extrapolation) | 7,4 Mo | 2,0 Mo |

À ce rythme, plus de 90 saisons détaillées tiendraient dans la limite interne de 700 Mo, elle-même sous le gigaoctet admis par GitHub Pages. Le trafic comptera avant la place : la page d'un Grand Prix ouverte en entier pèse 82 ko.

## Évolution du contrat

| Changement | Effet |
| --- | --- |
| Champ facultatif ou nouveau type de fichier | Version mineure, même dossier `v1` |
| Tout autre changement | Nouveau dossier `v2`, l'ancien restant en ligne le temps de la migration |

La version 1.1.0 ajoute 12 types de fichiers et cinq champs facultatifs à la 1.0.0. Les fichiers publiés en phase 01 restent lisibles et peuvent cohabiter avec les nouveaux. Un test le vérifie.

