# Méthodes statistiques

Le moteur décrit et compare. Il ne prédit rien et n'attribue aucune cause. Aucun modèle d'apprentissage n'est utilisé : aucune question posée ici n'en a besoin, et 93 courses n'en feraient pas un échantillon suffisant.

Les fonctions se trouvent dans `src/corde/analytics/statistics.py`. Elles sont pures, sans dépendance, et chaque tirage aléatoire a une graine fixe.

## Outils

| Outil | Usage | Réglage |
| --- | --- | --- |
| Médiane, écart interquartile, quantiles | Rythme, dispersion, profils | Interpolation entre rangs, identique à celle de DuckDB |
| Écart type | Régularité d'un pilote, avant et après filtrage | Tendance de chaque relais retirée pour `detrended_stddev_ms` |
| Écart apparié | Deux pilotes au même numéro de tour, deux écuries dans la même course | Même état de piste des deux côtés |
| Intervalle par rééchantillonnage | Écarts entre pilotes, coéquipiers, saisons | 95 %, 2 000 tirages, graine 20261228 |
| Test des signes | Duels en qualifications et en course | Bilatéral, une observation par Grand Prix |
| Pente de Theil-Sen | Évolution du rythme dans un relais | Médiane des pentes de toutes les paires de tours |
| Corrélation de rangs | Qualifications et arrivée, grille et arrivée | Au moins trois pilotes, exploratoire |
| Écart absolu médian | Signalement des valeurs atypiques | Au-delà de 5 écarts types robustes ; signalées, jamais retirées |
| Taille effective | Valeur réelle d'une série de tours | Autocorrélation d'ordre 1 |

## Les tours ne sont pas indépendants

Un pilote bloqué derrière un autre l'est pendant plusieurs tours. La piste et les gommes évoluent lentement. Deux tours voisins se ressemblent donc, et traiter cinquante tours comme cinquante observations donnerait des intervalles trop étroits.

Trois règles en découlent.

1. **Sur une saison, l'unité est le Grand Prix.** On calcule un écart par course, puis on rééchantillonne les courses.
2. **Dans une course, l'unité est un bloc de cinq tours consécutifs d'un même couple de relais.** Un bloc ne réunit jamais deux relais.
3. **Sous cinq groupes, aucun intervalle n'est donné.** L'estimation sort seule et l'analyse le signale.

`effective_observations` indique combien de tours indépendants porteraient la même information. Voir les valeurs mesurées dans [04_RACE_PACE_AND_STRATEGY.md](04_RACE_PACE_AND_STRATEGY.md).

## Vérification des intervalles

Un intervalle à 95 % doit contenir la vraie valeur 95 fois sur 100. `scripts/measure_intervals.py` le vérifie sur 300 séries simulées par situation, dont la médiane est connue. Une part mesurée est précise à 1 ou 2 points près.

| Situation simulée | Tirage simple | Méthode retenue |
| --- | ---: | ---: |
| 5 Grands Prix indépendants | 93 % | 93 % |
| 7 Grands Prix indépendants | 87 % | 98 % |
| 10 Grands Prix indépendants | 93 % | 96 % |
| 20 Grands Prix indépendants | 94 % | 96 % |
| 50 tours, autocorrélation 0 | 93 % | 92 % |
| 50 tours, autocorrélation 0,3 | 85 % | 92 % |
| 50 tours, autocorrélation 0,5 | 76 % | 90 % |
| 50 tours, autocorrélation 0,7 | 64 % | 86 % |

Le tirage simple traite chaque observation comme un groupe et prend les centiles 2,5 et 97,5. La méthode retenue tire des blocs de cinq tours et élargit les bornes selon la loi de Student, comme le recommande Hesterberg (2015) pour les petits échantillons.

Entre Grands Prix, le niveau annoncé est tenu. À l'intérieur d'une course, l'intervalle reste un peu étroit : sur 295 duels de coéquipiers réels, l'autocorrélation des écarts de tours vaut 0,39 en médiane et 0,64 au neuvième décile. Un intervalle de course annoncé à 95 % vaut donc plutôt 90 %. Un test automatisé refait une version courte de cette simulation.

## Lire un résultat

| Champ | Sens |
| --- | --- |
| `estimate` | Écart B moins A, en % ; positif si B est plus lent |
| `low`, `high` | Bornes de l'intervalle ; vides sous cinq groupes |
| `excludes_zero` | L'intervalle ne contient pas zéro |
| `groups` | Grands Prix ou blocs rééchantillonnés |
| `sign_probability` | Probabilité d'un partage au moins aussi déséquilibré si chaque pilote avait une chance sur deux |

`excludes_zero` ne vaut pas une preuve. Avec onze paires de coéquipiers testées, un intervalle à 95 % s'écarte de zéro par hasard une fois sur vingt environ. L'analyse le rappelle dès que plusieurs paires sont comparées. Aucune correction pour comparaisons multiples n'est appliquée : les intervalles se lisent un par un, pas comme une liste de découvertes.

## Ce qui n'est pas fait

| Méthode | Raison |
| --- | --- |
| Séparer la voiture et le pilote | Un pilote ne change presque jamais de voiture en cours de saison : les données ne permettent pas de trancher |
| Correction du carburant | Masse embarquée inconnue. La comparaison au même numéro de tour en neutralise l'essentiel |
| Modèle de dégradation des gommes | Usure, carburant, piste et gestion varient ensemble |
| Prévision de résultat | Hors du périmètre de la phase |

## Références

Hesterberg, T. C. (2015). What Teachers Should Know About the Bootstrap: Resampling in the Undergraduate Statistics Curriculum. *The American Statistician*, 69(4), 371-386. https://doi.org/10.1080/00031305.2015.1089789
