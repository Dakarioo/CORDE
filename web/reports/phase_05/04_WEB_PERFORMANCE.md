# Performances du site

Le premier écran s'affiche plus tôt, la voiture aussi, et le site envoie moins de code. Le coût restant est la préparation de la scène 3D sur un processeur lent.

## Poids

| Élément, compressé | Phase 04 | Phase 05 | Budget |
| --- | ---: | ---: | ---: |
| JavaScript du premier écran | 133,8 Ko | 134,5 Ko | 145 Ko |
| JavaScript de la 3D et de l'animation | 321,3 Ko | 253,7 Ko | 270 Ko |
| Plus gros morceau d'une page de données | 7,9 Ko | 7,9 Ko | 20 Ko |
| Feuilles de style | 8,5 Ko | 8,6 Ko | 20 Ko |
| Modèle 3D | 563 Ko | 563 Ko | 600 Ko |
| Plus gros fichier de données | 23,4 Ko | 23,4 Ko | 60 Ko |
| Reçu pour ouvrir l'accueil | 1 123,9 Ko | 1 057,5 Ko | |

Le site complet compte 553 fichiers et 8,5 Mo, contre 502 fichiers et 8,6 Mo. Les 45 pages supplémentaires pèsent peu. L'intégration arrête un build qui dépasse un budget.

## Affichage de l'accueil sur mobile

Lighthouse 13.9.1, profil mobile par défaut : processeur ralenti quatre fois et réseau 4G lent simulé. Les deux versions ont été servies depuis ce poste et mesurées en alternance, quatre fois chacune.

| Mesure, médiane | Phase 04 | Phase 05 |
| --- | ---: | ---: |
| Note de performance | 52 | 75 |
| Plus grand élément affiché, observé | 1 035 ms | 293 ms |
| Plus grand élément affiché, estimé en 4G lente | 7,9 s | 0,8 s |
| Blocage du processeur | 1 194 ms | 1 353 ms |

Le gain vient d'une petite cause. Le premier titre arrivait en fondu : le navigateur ne le comptait comme affiché qu'au dessin suivant, après le chargement de la 3D. Il apparaît maintenant d'emblée. Les titres suivants gardent leur fondu.

Le blocage ne baisse pas. Il correspond à la préparation de la scène : lecture du modèle, éclairage, programmes de la carte graphique.

## Site public

Même outil, sur l'adresse publique, trois passages par page. Le tableau donne les médianes.

| Page | Note | Plus grand élément | Blocage | Décalage visuel |
| --- | ---: | ---: | ---: | ---: |
| Accueil, mobile | 74 | 0,9 s | 1 486 ms | 0 |
| Accueil, ordinateur | 89 | 0,4 s | 277 ms | 0 |
| Paddock, mobile | 99 | 2,2 s | 31 ms | 0 |
| Paddock, ordinateur | 100 | 0,5 s | 0 ms | 0 |
| Télémétrie, mobile | 99 | 2,1 s | 50 ms | 0 |
| Télémétrie, ordinateur | 100 | 0,5 s | 0 ms | 0 |

Accessibilité et bonnes pratiques obtiennent 100 partout. Le référencement obtient 100 sur l'accueil et 63 sur les pages de données. Un passage sur les dix-huit est descendu à 58, le fichier `robots.txt` n'ayant pas répondu. L'écart avec l'accueil est voulu : ces pages demandent à ne pas être indexées, car leurs résultats sont simulés.

Une première série, prise avec un processeur occupé à plus de 85 %, a été écartée. PageSpeed Insights n'a pas répondu : quota atteint. Aucune mesure ne vient donc des serveurs de Google.

## Pages de données

| Geste, processeur ralenti quatre fois | Médiane | Pire |
| --- | ---: | ---: |
| Curseur de télémétrie au clavier | 40 ms | 56 ms |
| Recherche, une lettre | 24 ms | 32 ms |
| Changer de pilote | 32 ms | 64 ms |
| Changer de Grand Prix | 24 ms | 40 ms |
| Changer d'onglet | 24 ms | 32 ms |

Le seuil jugé bon par Google pour la réactivité est de 200 ms.

| Page, processeur ralenti quatre fois | Fichiers lus | Premier graphique |
| --- | ---: | ---: |
| Paddock | 7 | 1,4 s |
| Télémétrie | 8 | 1,5 s |
| Stratégies | 11 | 1,3 s |
| Histoire | 5 | 1,1 s |
| Grand Prix, rythme | 10 | 1,5 s |

Le détail est dans [interactions.json](interactions.json).

## Curseur de télémétrie

Déplacer la souris sur une courbe redessinait les cinq graphiques. La partie fixe est maintenant gardée en mémoire, et seul le curseur change.

| Pour un déplacement, processeur ralenti quatre fois | Avant | Après |
| --- | ---: | ---: |
| Temps de calcul du script | 25,7 ms | 11,3 ms |
| Intervalle médian entre deux images | 50 ms | 33,3 ms |

Sans ralentissement, le curseur suit la souris à 120 images par seconde dans les deux cas.

## Lecture des données

- Les fichiers d'une page sont demandés ensemble, pas l'un après l'autre.
- Un fichier lu reste en mémoire pendant la visite et n'est jamais redemandé.
- Son adresse porte une empreinte : le cache du navigateur reste valable tant que la donnée n'a pas changé.
- Six visites successives de l'accueil font passer la mémoire de 8,7 à 10,2 Mo, sans fuite marquée.

Sources, unités, incertitudes, exclusions, méthodes et date des données restent affichées. Rien n'a été retiré pour gagner du temps.

## Pistes écartées

| Piste | Raison |
| --- | --- |
| Placer le curseur dans un calque séparé | 30,4 ms contre 29,4 ms par déplacement : aucun gain |
| Compiler la scène en arrière-plan | Aucun gain, voir [03](03_3D_OPTIMIZATION.md) |
| Attendre un geste avant de charger la 3D sur mobile | Le blocage serait déplacé au premier défilement, au pire moment |

## Conditions

Intel Core Ultra 9 185H, carte Intel Arc, Chrome 159, le 28 décembre 2026. Le poste était partagé avec d'autres travaux. Les comparaisons avant et après ont donc été faites en alternance. Ces mesures sont des simulations : aucun visiteur réel n'est observé, puisque le site n'a pas de mesure d'audience.
