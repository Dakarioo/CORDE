# Audit de départ de la phase 03

État du moteur avant la première modification, relevé par exécution le 28 décembre 2026.

## Dépôt

| Point | Constat |
| --- | --- |
| Branche | `main`, à jour avec `origin/main` au commit `ee67231` |
| Dossier de travail | Aucune modification en attente |
| Visibilité | Dépôt public, sans licence de code |
| Identité visuelle | Le dossier `identite/` n'a pas été ouvert en écriture ; il ne figure dans aucun commit de la phase |
| Variables de dépôt | Aucune : `CORDE_SCHEDULE` et `CORDE_PAGES` n'existent pas |
| Releases, Pages | Aucune |
| Workflows | Vérification du code exécutée une fois avec succès ; aucun workflow de données exécuté |

## Moteur

| Vérification | Résultat |
| --- | --- |
| Tests | 241 réussis en 69,5 s, 98 % des instructions parcourues |
| Style, contrats, documentation générée | Conformes |
| Publication locale | 6 Grands Prix détaillés de 2026, 161 fichiers, 2 571 ko, 596 ko compressés, contrat 1.1.0 |
| Historique | Résultats, qualifications et classements de 2023 à 2026 |
| Indicateurs | 19 définitions |

Les données du projet ont été copiées avant toute collecte. Le code de la phase 02 a été figé dans un dossier séparé pour comparer les deux versions.

## Couverture

Quatre saisons comptent 93 courses, toutes disputées. Six Grands Prix avaient leurs tours et leur télémétrie en ligne. Un septième, le Qatar, était chargé en local depuis la même phase. Les autres n'avaient que des résultats. Aucune comparaison de rythme sur une saison n'était donc possible.

Le coût d'un Grand Prix, mesuré sur les réponses conservées, était de 48 requêtes et d'environ 80 s. Le quota horaire de Jolpica limite le débit bien avant celui d'OpenF1.

## Ce qui manquait

| Besoin | Situation en phase 02 | Réponse en phase 03 |
| --- | --- | --- |
| Comparer deux pilotes quelconques | Duels de coéquipiers seulement | Moteur `PerformanceEngine` |
| Comparer deux tours choisis | Deux pilotes en qualifications, leur meilleur tour | Tout tour échantillonné, en course aussi |
| Savoir ce que vaut un écart entre deux secteurs | Dérive avant calage seulement | Deux contrôles d'erreur par séance |
| Comparer le rythme de deux courses | Médiane en millisecondes, propre à chaque circuit | Rythme en % de la médiane du peloton au même tour |
| Expliquer un tour écarté | Un motif pour toutes les neutralisations | Motif détaillé, vues avant et après filtrage |
| Situer une stratégie | Groupes par course | Arrivée attendue depuis la grille, coéquipiers aux choix différents |
| Suivre plusieurs saisons | Points officiels, dont le barème change | Barème commun et écarts en % |
| Annoncer une incertitude | Aucune | Rééchantillonnage par groupes, test des signes |
| Charger un historique | Un Grand Prix, une reconstruction et une publication à la fois | Collecte par lot, une seule reconstruction |

## Défauts trouvés pendant l'audit et la reprise d'historique

| Défaut | Effet | Traitement |
| --- | --- | --- |
| La Release `data-publication` n'était pas bloquée alors que le dépôt est public | Une exécution manuelle aurait mis des données en ligne | Verrou de droits dans le code et les workflows |
| Horloge de télémétrie décalée, jusqu'à 1 s | Mesures placées jusqu'à 70 m trop loin | Correction par les coordonnées aux lignes de chronométrage |
| Vitesse figée par OpenF1 pendant que la voiture roule, jusqu'à 26 s | Écart progressif faux de 2,4 s au pire | Mesures figées traitées comme un trou |
| Distance estimée fausse de plus de 2 % sur un secteur, 3 tours | Écart progressif faux de 0,9 s au pire | Longueur de chaque secteur comparée à celle des autres tours, alerte |
| Incertitude moyenne appliquée aux virages lents | Écart de 293 ms présenté à tort comme établi | Incertitude en mètres, convertie à la vitesse de l'endroit |
| Capteur muet pendant tout un tour, Miami 2025 | Reconstruction de Gold impossible | Tour écarté de la télémétrie, alerte |
| 24 tours de course absents d'OpenF1, Miami 2025 | Médianes de saison faussées | Course exclue des comparaisons sous 99 % de tours confirmés |
| Rang ou nombre de tours laissé à des pilotes disqualifiés | Pilote traité comme classé, ou contrôle en échec | Le statut prime sur le rang |
| Relais attribués à des voitures absentes, Autriche 2025 | Construction de Silver impossible | Relais mis de côté avec leur motif |
| Meilleur tour en course pris sur un premier tour ou une entrée aux stands | Désaccord avec le meilleur tour officiel | Règle de la FIA appliquée |
| Aucun arrêt chez OpenF1 pour les six premières courses de 2023 | « 0 arrêt » lu à tort | Arrêts repris de Jolpica, provenance conservée, alerte |
| Qualifications de Melbourne 2023 annoncées une heure trop tard | Grand Prix refusé | Horaire corrigé d'après Jolpica et les tours |
| Phase Q1 non annoncée à Suzuka, Miami et Montréal 2026 | Meilleurs temps de qualifications contredits par la source officielle | Phase déduite des départs voisins |
| Pilote absent des qualifications chez Jolpica | Collecte refusée | Identification par les résultats de la course |
| Position « RT » en qualifications à Singapour 2026 | Contrat de source rompu | Valeur admise et documentée |
| Date locale annoncée comme date UTC à Las Vegas | Séance introuvable | Trois dates corrigées, sources à l'appui |

Aucun de ces défauts n'apparaissait dans les tests. Chacun est désormais couvert par un test.

## Skills appliqués

| Skill | Ce qui a servi |
| --- | --- |
| `ponytail` | Plus petite modification complète ; suppression des fonctions sans usage |
| `mattpocock-skills` | Tests aux interfaces publiques, valeurs attendues calculées à part |
| `machine-learning-expert` | Références sur les intervalles, l'appariement et les observations dépendantes ; aucun modèle entraîné |
| `reportwriter-pro` | Rédaction et contrôle des rapports |

Aucun skill installé ne traite du sport automobile, de la télémétrie ou de DuckDB. Aucune dépendance n'a été ajoutée : les statistiques nécessaires tiennent dans un module de fonctions pures, sans NumPy ni SciPy.
