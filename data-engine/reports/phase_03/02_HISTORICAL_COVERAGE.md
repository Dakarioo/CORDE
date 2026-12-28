# Couverture historique

État après la reprise d'historique du 28 décembre 2026. « Chargé » signifie collecté, normalisé et contrôlé en local. Rien n'est en ligne.

## Résultat

| Saison | Courses | Avant la phase 03 | Chargées en détail | Publiées en local | Séances de qualifications | Tours de course | Tours avec télémétrie |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023 | 22 | 0 | 22 | 22 | 22 | 24 486 | 220 |
| 2024 | 24 | 0 | 24 | 23 | 24 | 26 629 | 240 |
| 2025 | 24 | 0 | 24 | 23 | 23 | 26 265 | 230 |
| 2026 | 23 | 7 | 23 | 23 | 23 | 26 915 | 232 |
| Total | 93 | 7 | 93 | 91 | 92 | 104 295 | 922 |

Résultats, qualifications et classements couvrent les 93 courses des quatre saisons depuis la phase 02.

Les 93 courses disputées depuis 2023 ont leurs tours, relais, arrêts, messages et météo. La complétude des valeurs attendues vaut 99,15 % en médiane, 97,21 % au plus bas (Las Vegas 2025). Deux Grands Prix sont chargés mais refusés à la publication par les contrôles. `corde coverage` n'annonce plus rien à charger.

## Grands Prix incomplets ou refusés

| Grand Prix | Constat | Traitement |
| --- | --- | --- |
| Miami 2025 | OpenF1 a perdu les tours 2 à 25 de la course. Une nouvelle requête directe le confirme : 537 tours retrouvés sur 983 | Non publié, exclu de toutes les comparaisons de rythme et de stratégie |
| Las Vegas 2024 | 17 tours sur 1 196 dont les secteurs ne font pas le temps du tour, pour 1 % admis | Non publié ; ses temps au tour, confirmés par Jolpica, servent aux comparaisons |
| Bakou 2025, qualifications | Absentes chez OpenF1 | Course seule publiée ; résultats officiels de Jolpica conservés |
| Suzuka 2026, tour de pole | Mesures figées 26,6 s à la fin du tour | Pas d'écart progressif avec ce tour |

Aucun seuil de contrôle n'a été relevé pour faire passer une course. Quatre contrôles ont changé de définition parce qu'ils jugeaient mal un cas réel : le décompte des tours terminés, les points absents d'OpenF1, les forfaits annoncés avant la course et la durée dans la voie des stands, que la source arrondit au dixième.

## Méthode de reprise

1. **Mesurer.** `corde coverage` a donné 86 Grands Prix sans détail et environ 48 requêtes pour chacun.
2. **Commencer petit.** Deux Grands Prix, puis quatre, puis des lots plus longs. Les anomalies du premier lot ont été corrigées avant de continuer.
3. **Séparer collecte et publication.** Les lots ont rempli Bronze et Silver. Gold a été reconstruit ensuite, puis publié en une fois.
4. **Limiter la télémétrie.** Seul le meilleur tour des dix premiers des qualifications est demandé, soit deux requêtes par tour. Tous les tours d'une course en demanderaient plus de deux mille.
5. **Reprendre.** Les réponses reçues restent en Bronze. Une collecte interrompue ne redemande que ce qui manque : pour l'Autriche 2025, 28 requêtes sur 48 venaient du cache à la reprise.

## Coût mesuré

| Mesure | Valeur |
| --- | ---: |
| Réponses reçues pendant la phase | 4 107, dont 1 269 de Jolpica |
| Requêtes par Grand Prix | 45,6, dont 14,8 à Jolpica |
| Durée par Grand Prix, hors attente du quota | 78 s en médiane, de 64 à 173 s |
| Réponses brutes, compressées | 18,5 Mo, contre 1,7 Mo avant |
| Données normalisées | 14,3 Mo |
| Base d'analyse | 61,6 Mo |
| Reconstruction des 93 Grands Prix depuis les réponses brutes | 32 s, sans requête |

Le quota horaire de Jolpica fixe le rythme : 400 requêtes par heure au plus, soit environ 25 Grands Prix. OpenF1 laisserait aller plus vite. Le moteur attend de lui-même quand le quota est atteint.

## Anomalies découvertes par la reprise

Chaque saison ancienne a apporté un cas que les données de 2026 ne montraient pas.

| Grand Prix | Anomalie de la source | Réponse du moteur |
| --- | --- | --- |
| Autriche 2025, qualifications | Un relais attribué à douze numéros absents de la séance | Lignes mises de côté avec leur motif |
| Chine et Bahreïn 2025 | 0 tour annoncé pour des pilotes disqualifiés après l'arrivée | Valeur traitée comme non renseignée |
| Silverstone 2025 | Tour raccourci par l'entrée des stands | Exclu du meilleur tour, comme chez la FIA |
| Miami 2025, qualifications | Capteur de vitesse muet sur un tour | Tour écarté de la télémétrie, alerte |
| Las Vegas | Date locale annoncée comme date UTC | Trois dates corrigées |
| Monaco 2024 | Drapeau rouge au premier tour : tour listé sans temps pour les 16 pilotes classés | Un tour suivi d'un autre compte comme terminé |
| Austin 2023 | 0 point chez OpenF1 pour les pilotes classés de la 2e à la 10e place | Ces zéros n'entrent plus dans le contrôle bloquant ; alerte dédiée |
| Austin 2023, Belgique 2024 | Rang laissé à des pilotes disqualifiés | Le statut prime sur le rang |
| Singapour 2023 | Stroll, forfait après les qualifications, au classement sans être dans la séance de course | Forfait reconnu, course acceptée |
| Monza 2023 | 14 tours confondus deux à deux par OpenF1 | Tours rétablis grâce à Jolpica, alerte |
| Six premières courses de 2023 | Aucun arrêt aux stands chez OpenF1 | Arrêts repris de Jolpica, colonne `source`, alerte ; immobilisation inconnue |
| Melbourne 2023, qualifications | Heure d'hiver appliquée un jour trop tôt | Horaire ramené à 5 h UTC, comme chez Jolpica |

Le cas des arrêts était le plus trompeur : sans donnée, le moteur lisait « 0 arrêt » et 90 résultats entraient à tort dans le bilan des stratégies de 2023. La reprise a été vérifiée de deux façons. Sur 3 184 arrêts présents dans les deux sources, l'heure d'entrée de Jolpica plus la durée donne l'heure de sortie d'OpenF1 à 1,1 s près en médiane. Et dans cinq des six courses, le nombre d'arrêts de chaque pilote égale son nombre de changements de relais chez OpenF1. La sixième, Melbourne, a été suspendue plusieurs fois.

## Reprendre ou étendre

```powershell
uv run corde coverage
uv run corde refresh --backfill --season 2025 --max-events 10
```

`coverage` liste les Grands Prix manquants ; il n'en reste aucun. Miami 2025 et Las Vegas 2024, refusés par les contrôles, sont réexaminés à chaque reprise depuis les réponses déjà reçues.

Les saisons antérieures à 2023 ne peuvent pas recevoir de tours détaillés : OpenF1 ne les couvre pas. Jolpica fournit leurs résultats, mais ils n'ont pas été chargés.
