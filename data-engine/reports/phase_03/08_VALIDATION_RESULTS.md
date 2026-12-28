# Résultats de validation

## Tests automatisés

| Mesure | Phase 02 | Phase 03 |
| --- | ---: | ---: |
| Tests hors réseau | 241 | 374 |
| Instructions parcourues | 98 % | 99 % |
| Tests contre les vraies API | 2 | 2 |

Aucun des 241 tests d'origine n'a été supprimé. Six ont suivi un changement voulu du contrat : version du schéma, fichiers publiés, fichiers touchés par une correction, colonnes de clé, commandes des workflows et verrou de publication.

| Domaine | Ce que les nouveaux tests vérifient |
| --- | --- |
| Comparaisons | Duel recalculé à part, antisymétrie, forfaits et abandons, saison incomplète |
| Rythme et relais | Tours retenus d'après les règles écrites, pluie, relais courts, course aux tours non confirmés |
| Écart progressif | Circuit synthétique dont l'écart exact est connu, passage par les secteurs réels |
| Alignement | Horloge décalée retrouvée, coordonnée aberrante, trou, mesures figées, capteur muet |
| Statistiques | Intervalles calculés à la main, couverture par simulation, graine fixe |
| Stratégies | Droite de référence, courses mouillées ou suspendues écartées |
| Exports | Duel et écart de deux tours recalculés depuis les fichiers publiés |
| Publication | Grand Prix refusé non publié, lot isolant les échecs, version précédente intacte |
| Droits et workflows | Toute étape publique soumise au verrou |

Les jeux synthétiques donnent des valeurs attendues calculées dans le test, à partir de leur définition, sans passer par le moteur.

## Démonstrations sur données réelles

`uv run python scripts/demonstrate_performance.py` exécute quatre démonstrations et recalcule leurs résultats par un second chemin : fichiers Silver lus en Python, sans Gold ni SQL. Le script s'arrête en erreur au moindre écart. Il a donné 184 recoupements sur 184.

| Démonstration | Question | Recoupements | Durée de l'analyse |
| --- | --- | ---: | ---: |
| A | Antonelli et Russell sur la saison 2026 | 28 | 0,06 s |
| B | Leurs meilleurs tours en qualifications à Abu Dhabi 2026 | 6 | 0,09 s |
| C | Rythme de course à Abu Dhabi 2026 | 22 | 0,19 s |
| C | Relais de la même course | 57 | 0,02 s |
| C | Stratégies de la même course | 22 | 0,02 s |
| D | Russell de 2023 à 2026 | 8 | 0,15 s |
| D | Trajectoires des pilotes et écuries, 2023 à 2026 | 41 | 0,03 s |

Chaque résultat est écrit dans `data/demonstrations/`, avec une empreinte SHA-256 dans `summary.json`. À données et version égales, l'empreinte ne change pas : deux exécutions successives ont donné les sept mêmes empreintes.

## Confrontation aux sources officielles

| Point comparé | Portée | Résultat |
| --- | --- | --- |
| Temps au tour, OpenF1 contre Jolpica, premier tour exclu | 92 courses, Miami 2025 mis à part | 101 594 tours identiques sur 101 598 |
| Meilleur tour en course contre le meilleur tour officiel | 92 courses | 1 815 identiques sur 1 817 |
| Q1, Q2 et Q3 recalculés contre les temps officiels | 92 séances | 4 093 identiques sur 4 099 |
| Points additionnés contre le classement officiel | 4 saisons | 92 lignes de pilotes sur 92 |
| Arrêts repris de Jolpica contre les changements de relais d'OpenF1 | 5 courses de 2023 sans suspension | Tous les pilotes concordent |

## Contrôles de qualité

Les 93 Grands Prix ont passé 111 contrôles chacun en moyenne : 9 721 réussis, 283 constats, 96 alertes et 5 échecs. Les 5 échecs concernent Miami 2025 (quatre) et Las Vegas 2024 (un), tous deux refusés. 218 contrôles n'avaient rien à tester, par exemple la télémétrie d'une séance absente.

| Contrôle | Grands Prix en alerte | Sens |
| --- | ---: | --- |
| `deletion_resolved` | 19 | Un temps annulé que le message ne permet pas de rattacher à un tour |
| `lap_chronology` | 18 | Tours séparés de plus d'une seconde, surtout autour des drapeaux rouges |
| `stint_continuity` | 9 | Relais vide laissé par un changement de gommes sous drapeau rouge |
| `sector_sum` | 7 | Quelques tours dont les secteurs ne font pas le total, sous 1 % |
| `pit_stop_source` | 6 | Arrêts repris de Jolpica |
| `telemetry_frozen` | 5 | Mesures figées ou capteur muet |
| `qualifying_best`, `telemetry_gap` | 4 chacun | Temps officiel différent du tour recalculé ; trou de plus de 1,5 s |
| 13 autres contrôles | 24 au total | Cas isolés |

Une alerte n'empêche pas la publication. Elle est écrite dans `event.json` à côté des données.

## Erreurs trouvées dans le moteur pendant la phase

La confrontation aux données réelles a montré des erreurs que les tests ne voyaient pas. Toutes ont un test depuis.

| Erreur | Découverte | Effet avant correction |
| --- | --- | --- |
| Vitesse figée traitée comme réelle | Mesure de l'alignement | Écart progressif faux jusqu'à 2,4 s |
| Incertitude moyenne appliquée à un virage lent | Recoupement par les coordonnées | Pic de 293 ms présenté comme établi, pour une incertitude locale de 321 ms |
| Intervalles trop étroits dans une course | Simulation de couverture | Incertitude annoncée plus faible que la vraie |
| Meilleur tour pris sur un premier tour ou une entrée aux stands | Silverstone 2025 | Meilleur tour faux pour trois pilotes |
| Course amputée utilisée dans les saisons | Miami 2025 | Médianes de saison calculées sur 33 tours au lieu de 57 |
| Distance fausse sur un secteur entier, non signalée | Mesure de l'alignement sur toutes les séances | Erreur jusqu'à 914 ms ; 258 ms une fois les trois tours signalés écartés |
| Course sans donnée d'arrêt lue comme « 0 arrêt » | Six premières courses de 2023 | 90 résultats rangés à tort dans les stratégies sans arrêt |
| Un seul tour muet bloquait toute la base | Miami 2025 | Aucune reconstruction possible |

## Cas non vérifiables

| Point | Raison |
| --- | --- |
| Écart progressif entre deux repères | Aucune source ne donne la distance parcourue ; seule l'incertitude est mesurée |
| Point de freinage | Fréquence de mesure insuffisante |
| Pneus : usure réelle, trains neufs | Non fournis |
| Temps passé dans la voie des stands sous drapeau rouge | Les deux fournisseurs ne mesurent pas la même chose |
| Exactitude d'OpenF1 et de Jolpica face à la réalité | Les deux partent du même chronométrage officiel |
