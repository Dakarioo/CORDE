# Étude de cas pour Pliodo

Ce document fournit les textes et les faits à reprendre dans le portfolio. Le projet Pliodo n'a pas été modifié.

## Fiche

| Champ | Contenu |
| --- | --- |
| Nom | CORDE |
| Phrase | Le sport automobile, à la donnée près. |
| Auteur | CAVORY--DUPUIS, seul sur le projet |
| Nature | Projet personnel et non commercial |
| Domaines | Data engineering, statistique, visualisation, 3D web |
| Démonstration | https://dakarioo.github.io/CORDE/ |
| Code | https://github.com/Dakarioo/CORDE |

## Description courte

> CORDE analyse la course automobile, de la collecte au site web. Un moteur Python réunit deux sources, contrôle 93 Grands Prix et compare pilotes, tours et stratégies avec leurs incertitudes. Un site en React et en 3D rend ces analyses lisibles.

## Description détaillée

> Les données de Formule 1 sont abondantes, mais souvent lues trop vite. Un écart de quelques millièmes peut venir de la mesure, et un pilote mieux classé conduit parfois la meilleure voiture.
>
> CORDE répond par une chaîne complète. Le moteur garde les réponses d'origine, les normalise, écarte les mesures fausses et calcule onze analyses. Chacune donne son résultat, son incertitude, ses exclusions et ses sources. Le site les présente sous forme de courbes, de cartes de circuit et de duels, après une ouverture où une monoplace en 3D se démonte au défilement.
>
> La démonstration publique repose sur un championnat simulé. Les fournisseurs n'ont pas confirmé que des données dérivées des leurs pouvaient être mises en ligne : elles restent donc sur le poste de l'auteur, et trois verrous empêchent leur publication.

## Problématique

Comment comparer des performances en course sans faire dire aux données plus qu'elles ne savent, et comment le montrer à quelqu'un qui n'est pas statisticien ?

## Solution

| Besoin | Réponse |
| --- | --- |
| Des données fiables | Deux sources recoupées, réponses brutes conservées, contrôles bloquants |
| Des comparaisons justes | Duels appariés, écarts mesurés au même tour, intervalles et tailles d'échantillon |
| Un résultat vérifiable | Méthode, exclusions et sources jointes à chaque réponse |
| Une lecture agréable | Graphiques sobres, tableau équivalent, curseur commun à cinq courbes |
| Un site léger | Fichiers JSON statiques, sans serveur ni base en ligne |

## Architecture

```mermaid
flowchart LR
    A[Deux API publiques] --> B[(Bronze)]
    B --> C[(Silver)]
    C --> D[(Gold, DuckDB)]
    D --> E[Analyses]
    E --> F[JSON sous contrat]
    F --> G[React, D3, Three.js]
    G --> H[GitHub Actions, puis Pages]
```

## Compétences démontrées

| Compétence | Preuve dans le projet |
| --- | --- |
| Data engineering | Couches Bronze, Silver et Gold, reprise d'historique, collecte incrémentale, retour arrière |
| Python | Moteur en ligne de commande, 375 tests, analyse statique sans remarque |
| SQL et DuckDB | Base d'analyse interrogeable, reconstruite à partir des couches précédentes |
| ETL | Collecte sous quota, dédoublonnage, recalcul complet sans réseau |
| Qualité des données | Mesures figées, tours perdus et statuts incohérents détectés ; 101 594 temps au tour sur 101 598 confirmés par une seconde source |
| Statistiques | Médianes, intervalles par groupes, test des signes, pente robuste |
| Télémétrie | Alignement de deux tours par la distance, écart progressif avec incertitude locale |
| Visualisation interactive | Huit formes de graphique, curseurs synchronisés, sélection conservée dans l'adresse |
| React et TypeScript | Types tirés des contrats du moteur, validation avant affichage |
| WebGL et 3D | Modèle construit par script, récit piloté par le défilement, image adaptée à la machine |
| Livraison | Déploiement automatique, contrôle fichier par fichier, vérification du site public |

## Résultats

| Résultat | Valeur |
| --- | ---: |
| Grands Prix chargés, saisons 2023 à 2026 | 93 |
| Grands Prix qui passent tous les contrôles | 91 |
| Analyses et indicateurs documentés | 11 et 35 |
| Recalcul complet, contrôles et exports compris | 2 min 43 s |
| Tests automatiques, moteur et site | 855 |
| Code 3D envoyé au visiteur, avant et après optimisation | 321 Ko, puis 254 Ko |

## Ce qui distingue le projet

| Choix | Ce qu'il apporte |
| --- | --- |
| Montrer l'incertitude avec le résultat | Une courbe d'écart affiche sa marge, et le site dit quand un duel ne départage personne |
| Partager un même contrat | Le moteur publie des schémas ; le site en tire ses types et refuse un fichier non conforme |
| Donner un rôle à la 3D | La voiture se sépare en pièces comme une course se sépare en mesures |
| Ne pas tromper avec la démonstration | Elle se situe en 2043, porte une étiquette sur chaque page et demande à ne pas être indexée |

## Difficultés rencontrées

| Difficulté | Réponse |
| --- | --- |
| Une source fige parfois la vitesse ou perd des tours sans le signaler | Détection et mise à l'écart, avec un avertissement visible |
| Une absence d'arrêt aux stands était lue comme zéro arrêt | Reprise dans la seconde source et signalement |
| Une incertitude moyenne faisait passer du bruit pour un écart réel | Incertitude calculée à chaque endroit du circuit |
| Les droits de mise en ligne ne sont pas établis | Championnat simulé et verrous de publication |
| Un moteur de navigateur plantait pendant les transitions | Cause isolée, transitions retirées pour ce seul moteur |

## Limites à mentionner

- Les analyses décrivent un ensemble formé par le pilote, la voiture et la stratégie.
- Entre deux lignes de chronométrage, l'écart de télémétrie reste une estimation.
- Le site n'a pas été essayé sur un iPhone physique, ni avec un lecteur d'écran.

## Captures proposées

Elles proviennent toutes du site public et ne contiennent que des données simulées.

| Ordre | Fichier | Légende |
| ---: | --- | --- |
| 1 | [accueil.jpg](captures/accueil.jpg) | La C-01 à l'ouverture du site |
| 2 | [decomposition.jpg](captures/decomposition.jpg) | La même voiture, démontée au défilement |
| 3 | [telemetrie.jpg](captures/telemetrie.jpg) | Deux tours comparés, curseur commun |
| 4 | [strategies.jpg](captures/strategies.jpg) | Les relais de chaque pilote |
| 5 | [duel.jpg](captures/duel.jpg) | Un duel, avec ce que l'échantillon permet de conclure |
| 6 | [telephone.jpg](captures/telephone.jpg) | Le récit au format téléphone |

Une courte vidéo de l'accueil au défilement serait la meilleure ouverture. Elle reste à filmer.

## Présentation orale, en une minute

Proposition à adapter à votre façon de parler.

> CORDE part d'une question : qu'est-ce que des données de course permettent vraiment d'affirmer ? J'ai construit la chaîne entière, de la collecte au site : contrôles, base d'analyse, statistiques, visualisation. Les erreurs les plus gênantes des sources n'étaient pas signalées ; le moteur les détecte et les écarte. Le site public utilise un championnat simulé, car les fournisseurs n'ont pas confirmé que leurs données pouvaient être publiées. Les deux mondes sont donc séparés, et chaque fichier est contrôlé avant sa mise en ligne.
