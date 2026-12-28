# Rapport de qualité des données

Contrôles et résultats au 28 décembre 2026. Ce document remplace [04_DATA_QUALITY.md](04_DATA_QUALITY.md), conservé pour mémoire.

## Principe

Aucune donnée n'est publiée sans contrôle, et aucune anomalie n'est supprimée en silence.

| Situation | Traitement | Trace |
| --- | --- | --- |
| Valeur attendue et absente | Cellule vide, jamais zéro | `missing_value`, motif `absent` |
| Valeur hors de son domaine | Cellule vidée, valeur d'origine gardée | `missing_value`, motif `invalid` |
| Enregistrement en double ou incomplet | Écarté de Silver | `rejected_record`, avec son contenu et son motif |
| Deux sources en désaccord | L'autorité est gardée, l'écart est mesuré | Contrôle de réconciliation |
| Tour rétabli grâce à une seconde source | Corrigé et marqué | Colonne `correction`, contrôle `corrected_laps` |

| Statut | Sens | Effet |
| --- | --- | --- |
| `pass` | Aucun écart | Aucun |
| `info` | Particularité connue de la source | Consignée |
| `warn` | Écart toléré | Publié avec les données |
| `fail` | Erreur | Publication refusée, version précédente en place |
| `not_tested` | Rien à contrôler | Jamais compté comme un succès |

Le résultat complet se trouve dans `data/quality/<sujet>.json`. Chaque `event.json` publié contient un résumé et la liste des alertes.

## Contrôles

| Portée | Déduits du modèle | Métier | Total |
| --- | ---: | ---: | ---: |
| Un Grand Prix | 76 | 30 | 106 |
| Une saison | 34 | 7 | 41 |

Les contrôles déduits du modèle vérifient les clés uniques, les colonnes obligatoires, les références, les plages plausibles et le motif de chaque valeur vide. Ils suivent le modèle : une table ajoutée est contrôlée sans code supplémentaire. La phase 01 en comptait 90 par Grand Prix, car elle répétait pour chacun ceux de la saison, désormais faits une seule fois.

### Contrôles métier ajoutés

Les 23 contrôles de la phase 01 sont conservés et décrits dans [04_DATA_QUALITY.md](04_DATA_QUALITY.md). Quatorze s'y ajoutent.

| Contrôle | Question posée | En cas d'écart |
| --- | --- | --- |
| `outcome_reference` | Les deux sources donnent-elles les mêmes disqualifications et forfaits ? | Alerte |
| `classification_order` | Le classement suit-il les tours, puis le temps, sans rang en double ? | Bloque |
| `season_reference` | Les résultats du Grand Prix sont-ils ceux de la saison ? | Alerte |
| `stint_continuity` | Les relais se suivent-ils sans trou ni recouvrement ? | Alerte |
| `stops_match_stints` | Y a-t-il autant d'arrêts que de changements de relais ? | Constat |
| `telemetry_cadence` | Les mesures sont-elles espacées de moins de 600 ms ? | Constat |
| `rejected_records` | Combien d'enregistrements ont été écartés ? | Constat |
| `season_points` | Les points additionnés redonnent-ils le classement officiel ? | Bloque au-delà de 10 % |
| `season_wins` | Même question pour les victoires | Bloque au-delà de 10 % |
| `season_coverage` | Manque-t-il les résultats d'une course déjà courue ? | Alerte |
| `season_positions` | Un rang de course ou de sprint est-il attribué deux fois ? | Bloque |
| `season_qualifying_ranks` | Même question en qualifications | Alerte |
| `season_ranks` | Manque-t-il un rang ? | Alerte |
| `season_order` | Le classement est-il trié par points ? | Bloque |

Un contrôle bloquant peut accepter une petite part d'écarts, qui devient alors une alerte. Le seuil figure dans le code, à côté de chaque contrôle.

### Complétude

Le taux de complétude rapporte les valeurs reçues aux valeurs attendues. Une case vide par nature, comme le temps de Q2 d'un pilote éliminé en Q1, n'est pas attendue et ne compte pas.

## Résultats

### Grands Prix

Sept Grands Prix de 2026 ont été chargés. Silverstone sert au contrôle et n'est pas publié.

| Grand Prix | Réussis | Alertes | Constats | Échecs | Complétude |
| --- | ---: | ---: | ---: | ---: | ---: |
| Silverstone, 5 juillet | 100 | 2 | 2 | 0 | 99,39 % |
| Austin, 25 octobre | 100 | 1 | 3 | 0 | 99,52 % |
| Mexico, 1er novembre | 101 | 2 | 3 | 0 | 98,75 % |
| São Paulo, 8 novembre | 99 | 2 | 3 | 0 | 98,85 % |
| Las Vegas, 22 novembre | 99 | 1 | 4 | 0 | 99,26 % |
| Qatar, 29 novembre | 99 | 3 | 2 | 0 | 98,49 % |
| Abu Dhabi, 6 décembre | 98 | 2 | 4 | 0 | 99,19 % |

Les contrôles restants, deux au plus, n'avaient rien à examiner.

| Comparaison, sur les sept Grands Prix | Concordance |
| --- | --- |
| Temps au tour OpenF1 et Jolpica, tour 1 et tours rétablis exclus | 8 184 sur 8 184 |
| Somme des secteurs égale au temps du tour | 9 891 sur 9 892 |
| Résultats de course et de qualifications | 308 sur 308 |
| Temps de qualifications recalculés | 330 sur 330 |
| Meilleurs tours en course | 151 sur 151 |
| Temps dans la voie des stands | 268 sur 299 |

### Saisons

| Contrôle | 2023 | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- |
| Résultats de course et de sprint contrôlés | 560 | 599 | 599 | 638 |
| Résultats de qualifications contrôlés | 440 | 479 | 479 | 501 |
| Points additionnés égaux au classement officiel | 32 sur 32 | 34 sur 34 | 31 sur 31 | 36 sur 36 |
| Victoires égales au classement officiel | 32 sur 32 | 34 sur 34 | 31 sur 31 | 36 sur 36 |
| Alertes | 2 | 2 | 1 | 0 |

Pilotes et écuries sont comptés ensemble dans les deux lignes de classement.

## Alertes ouvertes

| Sujet | Alerte | Explication |
| --- | --- | --- |
| Silverstone | 52 tours chronométrés pour Sainz, 51 au classement | Les deux sources voient 52 tours ; cause non établie |
| Las Vegas | 49 tours chronométrés pour Lawson, 50 au classement | Cause non établie |
| Austin | Un tour de Lindblad dure 465 s, ses secteurs 113 s | Dernier tour en qualifications ; son temps ne compte pas dans les secteurs |
| Mexico | 25 passages aux stands décalés de 2 à 92 ms | Course suspendue 39 minutes ; OpenF1 semble arrondir les longues attentes |
| Mexico | Deux annulations non rattachées, pour Gasly | Infractions datées de 11 h 35, heure locale, soit avant la course |
| São Paulo | Six départs de tour décalés de plus de 1 s | Non expliqué |
| Silverstone, São Paulo | Trois arrêts décalés dans chaque course | OpenF1 semble arrondir ces valeurs |
| Qatar | 16 tours rétablis, deux départs décalés, une annulation non rattachée | Décrits dans [04_DATA_QUALITY.md](04_DATA_QUALITY.md) |
| Abu Dhabi | Une annulation non rattachée, un trou de 1 919 ms dans la télémétrie | Points publiés vides, sans interpolation |
| Saisons 2023 à 2025 | Rangs en double ou manquants en qualifications | Voir ci-dessous |

### Rangs en double chez Jolpica

Six paires de pilotes partagent un rang en qualifications, soit 12 lignes sur 1 899.

| Date | Rang en double |
| --- | --- |
| 9 juillet 2023 | 15 |
| 26 mai 2024 | 14 et 15 |
| 25 août 2024 | 10 |
| 15 septembre 2024 | 15 |
| 18 mai 2025 | 16 |

Explication probable : un pilote sanctionné après la séance garde son ancien rang, tandis que les suivants ont avancé d'une place. Les données le suggèrent, sans le prouver. Le 25 août 2024, Albon partage le rang 10 avec Sainz et le rang 19 manque : Albon devrait sans doute figurer en fin de classement.

CORDE publie ces rangs tels quels et les signale. Le rang moyen en qualifications des pilotes concernés est donc approximatif pour ces séances. Les résultats de course ne présentent aucun doublon, et ce contrôle-là reste bloquant.

## Défauts du moteur trouvés pendant la phase

Les données réelles ont révélé cinq défauts de calcul ou de contrôle. Tous sont corrigés et couverts par un test.

**Drapeau rouge de course non reconnu (Mexico).** En qualifications, OpenF1 renseigne la couleur du drapeau. En course, seul le texte « RED FLAG - RACE SUSPENDED » l'indique. La suspension passait pour une période de voiture de sécurité.

**Attente comptée comme un arrêt (Mexico).** Les voitures ont patienté de 36 à 39 minutes dans la voie des stands. Cette attente reste publiée, marquée `red`, mais n'entre plus dans le nombre d'arrêts ni dans le temps cumulé.

**Passages antérieurs au départ (Mexico).** Neuf passages étaient datés de 51 minutes avant la course, sans durée. Ils sont écartés dans `rejected_record` avec le motif `before_start`.

**Refus disproportionné (Austin).** Un seul tour incohérent sur 1 351 bloquait tout le Grand Prix. Jusqu'à 1 % de tours, l'écart devient une alerte, et les temps de ces tours ne comptent plus dans les secteurs.

**Accélérateur invalide.** Une valeur d'accélérateur invalide (104 %) était retirée du numérateur, mais restait dans le dénominateur des parts de temps. La part à pleine charge de Russell à Abu Dhabi passait ainsi de 62,8 % à 62,5 %.

## Preuve que les contrôles réagissent

`tests/test_quality.py` part de données réelles qui passent les contrôles, injecte un défaut, puis vérifie que le contrôle visé réagit et cite un exemple. 29 défauts sont couverts : 20 pour un Grand Prix, 9 pour une saison.

Quatre des contrôles ajoutés n'ont pas de défaut injecté : `stops_match_stints`, `telemetry_cadence`, `rejected_records` et `season_ranks`. Aucun ne bloque la publication. Les lignes écartées sont vérifiées par un test séparé.

## Limites

- Un accord entre OpenF1 et Jolpica ne prouve pas l'exactitude : les deux reprennent en partie les mêmes documents officiels.
- Pneumatiques, météo et télémétrie n'ont qu'une source gratuite. Leur contrôle porte sur la cohérence, pas sur la valeur.
- Les plages plausibles détectent une valeur absurde, pas une valeur fausse mais vraisemblable.
- Les causes d'abandon ne sont plus détaillées par la source depuis 2025.

## Unités

Durées en millisecondes, vitesses en km/h, températures en degrés Celsius, pression en millibars, vent en m/s. Les noms de colonnes portent l'unité. Les coordonnées de télémétrie n'ont pas d'unité documentée par OpenF1.
