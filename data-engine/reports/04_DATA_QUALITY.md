# Qualité des données

> État de la phase 01, conservé pour mémoire. Version à jour : [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md).

## Principe

Chaque Grand Prix passe 113 contrôles avant publication. 90 découlent du modèle (clés, champs obligatoires, références, plages, motifs des vides) et 23 portent sur le sens des données.

| Statut | Sens | Effet |
| --- | --- | --- |
| `pass` | Aucun écart | |
| `info` | Particularité connue de la source | Consignée |
| `warn` | Écart toléré | Publié avec les données |
| `fail` | Erreur | Publication refusée |
| `not_tested` | Rien à contrôler | Jamais compté comme un succès |

Certains contrôles acceptent une petite part d'écarts, qui deviennent alors une alerte. Le seuil est de 1 % pour les temps au tour et de 10 % pour les comparaisons par pilote.

Le rapport complet est écrit dans `data/quality/<grand prix>.json`. Un résumé accompagne chaque `event.json`.

## Contrôles métier

| Contrôle | Question posée | En cas d'écart |
| --- | --- | --- |
| `session_complete` | Résultats, engagés, tours, relais et météo sont-ils présents ? | Bloque |
| `lap_sequence` | Les tours sont-ils numérotés sans trou ? | Bloque |
| `lap_window` | Les tours commencent-ils pendant la séance ? | Bloque |
| `lap_chronology` | Un tour commence-t-il quand le précédent finit, à 1 s près ? | Alerte |
| `sector_sum` | La somme des secteurs donne-t-elle le tour, à 2 ms près ? | Bloque |
| `official_laps` | OpenF1 compte-t-il le nombre officiel de tours terminés ? | Bloque au-delà de 10 % |
| `lap_time_reference` | OpenF1 et Jolpica donnent-ils le même temps, à 1 ms près ? | Bloque au-delà de 1 % |
| `corrected_laps` | Des tours ont-ils été rétablis ? | Alerte |
| `first_lap_reference` | Quel est l'écart au premier tour ? | Constat |
| `race_total` | Le total est-il la somme des tours, plus des secondes entières de pénalité ? | Alerte |
| `result_reference` | Les deux sources donnent-elles le même résultat ? | Bloque au-delà de 10 % |
| `points_reference` | OpenF1 donne-t-il les mêmes points ? | Alerte |
| `qualifying_best` | Le meilleur tour valide est-il le temps officiel ? | Bloque au-delà de 10 % |
| `fastest_lap` | Même question en course | Bloque au-delà de 10 % |
| `pit_lane_reference` | Les temps de voie des stands concordent-ils ? | Alerte |
| `deletion_resolved` | Chaque temps annulé est-il rattaché à un tour ? | Alerte |
| `deletions_read` | Chaque message d'annulation est-il compris ? | Alerte |
| `neutralised_share` | Moins de la moitié des tours sont-ils neutralisés ? | Alerte |
| `weather_cadence` | Y a-t-il un relevé météo toutes les 5 minutes ? | Alerte |
| `pit_stop_source` | OpenF1 donne-t-il les arrêts aux stands de la course ? | Alerte |
| `telemetry_available` | La comparaison de télémétrie existe-t-elle ? | Alerte |
| `telemetry_gap` | Y a-t-il un trou de plus de 1,5 s ? | Alerte |
| `telemetry_distance` | Les longueurs estimées concordent-elles à 1 % près ? | Alerte |
| `telemetry_sector_length` | La longueur estimée de chaque secteur est-elle à moins de 2 % de la médiane ? | Alerte |
| `invalid_values` | Combien de mesures ont été retirées ? | Constat |
| `pace_outliers` | Reste-t-il des tours très atypiques dans le rythme ? | Constat |

## Résultats

| Contrôle | Silverstone (5 juillet) | Qatar (29 novembre) | Abu Dhabi (6 décembre) |
| --- | --- | --- | --- |
| Réussis | 110 | 109 | 108 |
| Alertes | 2 | 3 | 2 |
| Constats | 1 | 1 | 3 |
| Échecs | 0 | 0 | 0 |
| Temps au tour identiques, tour 1 exclu | 1 089 sur 1 089 | 1 101 sur 1 101 | 1 133 sur 1 133 |
| Sommes de secteurs exactes | 1 306 sur 1 306 | 1 290 sur 1 290 | 1 335 sur 1 335 |
| Temps de qualifications retrouvés | 48 sur 48 | 48 sur 48 | 47 sur 47 |
| Meilleurs tours en course retrouvés | 22 sur 22 | 22 sur 22 | 21 sur 21 |
| Résultats identiques | 44 sur 44 | 44 sur 44 | 44 sur 44 |
| Arrêts identiques | 48 sur 51 | 41 sur 41 | 36 sur 36 |

Au Qatar, les 16 tours rétablis sont exclus de la comparaison des temps, puisque Jolpica a servi à les rétablir. Silverstone a été chargé pour ce contrôle et n'est pas publié.

### Alertes ouvertes

| Grand Prix | Alerte | Explication |
| --- | --- | --- |
| Abu Dhabi | Une annulation non rattachée (Hülkenberg) | Le message ne donne ni temps ni numéro de tour |
| Abu Dhabi | Trou de 1 919 ms dans la télémétrie d'Antonelli | 7 points sur 300 publiés vides, sans interpolation |
| Qatar | 16 tours rétablis | Voir ci-dessous |
| Qatar | Deux départs de tour décalés de plus de 1 s | Non expliqué |
| Qatar | Une annulation non rattachée (Sainz) | Même cause qu'à Abu Dhabi |
| Silverstone | 52 tours chronométrés pour Sainz, 51 au classement | Les deux sources voient 52 tours ; cause non établie |
| Silverstone | Trois arrêts de Hadjar décalés de 8 à 72 ms | OpenF1 semble arrondir ces valeurs |

## Défauts découverts en chargeant des données réelles

Abu Dhabi seul n'aurait pas suffi. Les deux Grands Prix suivants ont révélé trois défauts, et une relecture un quatrième. Tous sont corrigés et couverts par un test.

**Deux tours réunis par OpenF1 (Qatar).** Pour huit pilotes, le tour 22 manque et la ligne du tour 21 porte les mesures du 22. Les contrôles ont refusé la publication. La réparation n'agit que sur cette signature exacte : tour suivant absent et temps égal à celui du tour suivant chez Jolpica. Le tour 21 reçoit le temps de Jolpica et des secteurs vides. Les départs donnés par OpenF1 confirment le résultat de façon indépendante : les écarts de chronologie de ces huit pilotes ont disparu.

**Rétablissement mal lu (Silverstone).** Un temps de Pérez, annulé puis rétabli, restait annulé, car le message le désigne par son temps et non par son numéro de tour. Les messages non compris étaient de plus ignorés en silence. Le contrôle `deletions_read` les signale désormais.

**Évolution du modèle.** Une colonne ajoutée rendait illisibles les partitions déjà écrites. Une colonne facultative se lit maintenant vide ; une colonne obligatoire produit une erreur qui indique la commande de reconstruction.

**Télémétrie vide.** Une réponse vide aurait arrêté la construction de Gold pour tous les Grands Prix. La comparaison est maintenant omise et signalée. Ce cas n'a pas été observé chez OpenF1.

## Particularités connues

- En qualifications, le numéro de tour de la FIA vaut celui d'OpenF1 plus un. Les annulations sont donc retrouvées par le temps, puis par l'heure de l'infraction.
- Un minimum naïf serait faux : Antonelli a réalisé 1:24.940 en Q1 à Abu Dhabi, temps annulé. Son temps officiel est 1:25.142.
- Au premier tour, OpenF1 dépasse Jolpica de 236 à 533 ms. Les totaux officiels donnent raison à Jolpica. Le premier tour est exclu du rythme.

## Preuve que les contrôles fonctionnent

`tests/test_quality.py` injecte 16 défauts dans des données réelles, un par contrôle visé, et vérifie que le bon contrôle réagit. D'autres tests vérifient qu'un échec ne modifie aucun fichier publié.

## Unités

Les durées sont en millisecondes, les vitesses en km/h, les températures en degrés Celsius, la pression en millibars, le vent en m/s. Les noms de colonnes portent l'unité. Les coordonnées de télémétrie n'ont pas d'unité documentée par OpenF1 et ne servent qu'à dessiner un tracé.
