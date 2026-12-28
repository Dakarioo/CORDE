# Validation des données réelles

Essais menés les 28 et 29 décembre 2026 sur le poste local, Windows 11. Le site fonctionne avec les données réelles en local. En public, il reste sur la démonstration.

## Résultats

| Contrôle | Résultat |
| --- | --- |
| Tests du moteur | 406 réussis, dont 31 nouveaux |
| Tests unitaires et de pages du site | 192 réussis, dont 14 nouveaux |
| Parcours de la démonstration : Chrome, Firefox et WebKit | 302 réussis |
| Contrats JSON et types TypeScript | À jour, version 1.2.0 |
| Style du code, types, dépendances de production | Aucun défaut, aucune vulnérabilité élevée |
| Workflows, avec actionlint et shellcheck | Une remarque sur `queue`, clé plus récente que l'outil, et deux découpages de mots volontaires |
| Build et contrôle de la démonstration | 554 fichiers conformes, 8,5 Mo, données fictives |
| Build public avec données réelles, droits actuels | Refusé |

## Le site avec des données réelles

Cinq essais, dans deux tailles d'écran, parcourent toutes les pages fixes, un pilote, une écurie, un duel, les six vues du dernier Grand Prix, la télémétrie, les stratégies et la section des sources. Ils vérifient aussi l'accessibilité de trois pages, l'absence d'erreur dans la console et l'absence de toute source simulée.

| Site essayé | Fichiers | Grands Prix détaillés | Essais réussis |
| --- | ---: | ---: | ---: |
| Local, publication complète | 2 048 | 91 | 10 sur 10 |
| Répétition, accord des deux sources | 2 048 | 91 | 10 sur 10 |
| Répétition, OpenF1 sans la télémétrie | 967 | 91 | 10 sur 10 |
| Répétition, Jolpica seul | 60 | 0 | 10 sur 10 |

Les accords de ces répétitions sont fictifs. Aucun de ces sites n'a quitté le poste.

## La bascule, répétée de bout en bout

Une copie isolée du dépôt a reçu deux accords fictifs, puis les vraies commandes de publication.

| Étape | Résultat |
| --- | --- |
| `corde rights` | « Mise en ligne : complète » |
| `corde public` | 2 048 fichiers, en 26 s |
| `npm run build:published` | Site construit |
| `npm run inspect -- --data published` | 2 287 fichiers conformes, 38,7 Mo |
| `npm run inspect`, règle de la démonstration | Refusé |
| Essais navigateur | 10 sur 10 |
| Tests du dépôt | Deux échecs attendus : ceux qui affirment qu'aucun accord n'existe. Un troisième vient de la copie, qui n'est pas un dépôt Git |
| Retrait des accords | `corde public` et le build refusent ; le contrôle rejette 2 047 fichiers du site déjà construit |

La copie a ensuite été supprimée.

## Les fuites essayées

| Tentative | Réponse |
| --- | --- |
| Interrupteur ouvert sans preuve, preuve sans interrupteur, preuve incomplète | Aucun droit |
| Catégorie inconnue dans un accord | Chargement arrêté |
| Accord d'OpenF1 seul | Refusé : le calendrier vient de Jolpica |
| Fichier de tours glissé dans un ensemble autorisé pour Jolpica seul | Refusé |
| Indicateur de saison calculé avec OpenF1, accord de Jolpica seul | Recalculé sans OpenF1, à l'octet près identique à un calcul où ses tables n'existent pas |
| Droit réduit après une première publication | L'ancien ensemble est effacé, la nouvelle archive remplace l'ancienne |
| Fichier sans licence, sans attribution ou de type inconnu | Refusé |
| Démonstration et données réelles dans le même site | Refusé |
| Site de répétition présenté au contrôle public | Refusé |
| Nom réel, jeton ou courriel dans le code du site | Refusé |
| Donnée réelle dans un artefact GitHub Actions | Test sur le contenu des workflows |

## Sur GitHub, après l'envoi

| Contrôle du commit `7a2d867` | Résultat |
| --- | --- |
| [Vérifier le moteur](https://github.com/Dakarioo/CORDE/actions/runs/52410469798) | Réussi |
| [Publier le site](https://github.com/Dakarioo/CORDE/actions/runs/52410469822) : tests, trois moteurs de navigateur, build, contrôle, envoi, relecture en ligne | Réussi |
| Données annoncées par le site en ligne | `demo`, saisons 2041 à 2043, licence CC0 1.0 |
| `data/v1/manifest.json`, `data/v1/seasons/index.json`, `data/local/manifest.json` | 404 |
| Variables et Releases du dépôt | Aucune |

## Limites

- Aucune Release, aucune variable et aucun horaire n'ont été essayés sur GitHub avec des données réelles : cela demande des droits.
- Firefox et WebKit n'ont pas été essayés avec les données réelles, seulement avec la démonstration.
- Les deux répétitions partielles ont été relues sur captures d'écran pour Jolpica seul, et par les essais automatiques pour l'autre.
- Le contrôle juge ce que chaque fichier déclare de ses sources. Cette déclaration est elle-même testée, fichier par fichier, sur les données de test.
