# F1DB face à Jolpica, de 2023 à 2026

**Sur 93 Grands Prix, les deux sources donnent les mêmes points, les mêmes classements et les mêmes victoires, sans une seule exception.** Les écarts portent surtout sur la façon d'écrire une situation : départ des stands, disqualification, motif d'abandon. S'y ajoutent des noms différents et quelques valeurs où l'une des deux se trompe.

Mesure faite le 29 décembre 2026 par `scripts/compare_f1db.py`, avec F1DB v2026.23.0. Aucune valeur n'est corrigée, d'aucun côté. Le détail reste sur le poste, dans un fichier ignoré par Git, car il contient des valeurs de Jolpica. Ce rapport ne donne que des comptes et quelques exemples.

## Identités

Le nom ne sert jamais de preuve.

| Entité | Preuve exigée | Rapprochées | Sans correspondance |
| --- | --- | ---: | ---: |
| Pilotes | Date de naissance, code et au moins 90 % d'arrivées identiques | 31 | 20 |
| Constructeurs | Mêmes voitures, saison par saison, sans partage avec une autre écurie | 14 | 0 |
| Circuits | Mêmes Grands Prix, à moins de 25 km | 26 | 0 |

Les 20 pilotes restants n'ont disputé aucune course sur la période : ce sont des réservistes et des pilotes d'essais, que Jolpica liste et que CORDE ne cherche pas dans F1DB. Le script les signale au lieu de les deviner.

La tolérance de 25 km vient de deux circuits que F1DB situe au centre-ville : Djeddah (12 km) et Las Vegas (8 km).

## Lignes

| Table | Communes | Jolpica seule | F1DB seule |
| --- | ---: | ---: | ---: |
| Grands Prix | 93 | 0 | 0 |
| Résultats, courses et sprints | 2 396 | 0 | 1 |
| Qualifications | 1 898 | 1 | 0 |
| Classement des pilotes | 92 | 0 | 0 |
| Classement des constructeurs | 41 | 0 | 0 |

F1DB inscrit un forfait que Jolpica omet (Stroll, Espagne 2025). Jolpica inscrit aux qualifications un pilote absent de F1DB (Sargeant, Pays-Bas 2024).

## Valeurs

| Donnée | Comparées | Égales | Différentes | Jolpica seule | F1DB seule |
| --- | ---: | ---: | ---: | ---: | ---: |
| Manche, circuit, présence d'un sprint | 93 chacune | 93 | 0 | 0 | 0 |
| Points | 2 396 | 2 396 | 0 | 0 | 0 |
| Écurie de chaque voiture | 2 396 | 2 396 | 0 | 0 | 0 |
| Position à l'arrivée | 2 396 | 2 393 | 3 | 0 | 0 |
| Code d'arrivée | 2 396 | 2 388 | 8 | 0 | 0 |
| Place sur la grille | 2 396 | 2 292 | 97 | 7 | 0 |
| Tours terminés | 2 396 | 2 388 | 3 | 5 | 0 |
| Statut ou motif d'abandon | 2 396 | 2 088 | 308 | 0 | 0 |
| Temps total | 2 114 | 1 620 | 4 | 490 | 0 |
| Meilleur tour en course ou sprint | 2 313 | 1 835 | 1 | 472 | 5 |
| Position en qualifications | 1 898 | 1 892 | 6 | 0 | 0 |
| Q1 | 1 881 | 1 860 | 0 | 0 | 21 |
| Q2 | 1 400 | 1 376 | 3 | 2 | 19 |
| Q3 | 911 | 898 | 0 | 1 | 12 |
| Position, points et victoires au classement | 133 | 133 | 0 | 0 | 0 |
| Départ de la course | 93 | 69 | 24 | 0 | 0 |

## Lire les écarts

| Écart | Explication | Ce que fait CORDE |
| --- | --- | --- |
| 97 places de grille | 95 départs des stands : Jolpica garde l'emplacement prévu, F1DB note `PL`. Deux vrais désaccords | Écrit « Stands » |
| 308 statuts | F1DB donne le motif d'abandon, Jolpica écrit « Retired » | Affiche le motif, traduit |
| 490 temps totaux | F1DB ne chronomètre pas les attardés | Affiche l'écart en tours |
| 472 meilleurs tours | F1DB ne les donne pas pour les sprints | Case vide |
| 3 positions | Sprint du Qatar 2023, trois pilotes entre la 13e et la 15e place | Garde F1DB, écart signalé ici |
| 8 codes d'arrivée | Les trois précédents, puis « forfait » ou « non classé » là où Jolpica dit « abandon » | Garde F1DB |
| 6 positions en qualifications | Pilotes déclassés : F1DB les place en fin de liste | Garde F1DB |
| 52 temps de qualifications en plus | Miami 2025, sans temps chez Jolpica | Gagne une séance |
| 3 temps de Q2 | São Paulo 2024 : OpenF1 donne raison à Jolpica | Garde F1DB, erreur probable de la source |
| 24 heures de départ | 22 en 2023, où F1DB ne donne que le jour ; 2 où F1DB a l'horaire avancé réel | N'affiche que le jour |
| 8 nombres de tours | Disqualifiés : l'une des deux sources ne sait pas | Case vide si F1DB ne sait pas |
| Noms | « Mexican » ou « Mexico City », « Sainz Jr. », accents, RB et Racing Bulls | Noms de F1DB, identifiants inchangés |

## Arrêts aux stands

Comparés à OpenF1 et à Jolpica sur les Grands Prix chargés localement.

| Mesure | Résultat |
| --- | ---: |
| Arrêts donnés par F1DB | 3 307 |
| Retrouvés chez OpenF1 | 3 294 |
| Durée égale à 0,1 s près | 3 293 |
| Durée identique à celle de Jolpica, quand elle existe | 3 073 sur 3 073 |

## Remplacer ou traiter à part

| Directement remplaçable | À traiter à part |
| --- | --- |
| Calendrier, manches, circuits, sprints | Heure de départ avant 2024 |
| Points, classements, victoires | Grille : départ des stands |
| Écuries et pilotes, avec la table de correspondance | Statut : quatre issues communes, puis le motif |
| Position à l'arrivée | Temps total des attardés |
| Q1, Q2 et Q3 | Meilleur tour en sprint |
| Arrêts, depuis 2010 | Tours des disqualifiés |

## Ce que la comparaison ne dit pas

- Les saisons de 2010 à 2022 n'ont pas été comparées : elles ne sont pas chargées depuis Jolpica, dont le mainteneur déconseille de relire tout l'historique par l'API.
- Les délais de publication de Jolpica n'ont pas été mesurés. Seuls ceux de F1DB le sont, dans [l'étude de la source](F1DB_SOURCE_STUDY.md#rythme-de-publication).
- Deux sources d'accord peuvent partager la même erreur : elles recopient souvent les mêmes documents officiels.

## Refaire la mesure

```powershell
cd data-engine
uv run corde f1db
uv run python scripts/compare_f1db.py
```

La commande lit les tables déjà présentes sur le poste et n'envoie aucune requête à Jolpica.
