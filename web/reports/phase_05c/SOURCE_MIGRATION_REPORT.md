# Migration des données historiques vers F1DB

**Les pages publiques n'ont plus besoin de Jolpica : calendriers, résultats, classements et statistiques viennent de F1DB, depuis 2010.** Sur le poste local, la chaîne d'origine reste entière, avec ses 91 Grands Prix validés et leur télémétrie. Le connecteur Jolpica est conservé.

## Deux chaînes, une seule règle

| | Chaîne détaillée | Chaîne historique |
| --- | --- | --- |
| Sources | Jolpica et OpenF1 | F1DB seule |
| Saisons | 2023 à 2026 | 2010 à 2026 |
| Contenu | Résultats, tours, relais, télémétrie | Résultats, qualifications, arrêts, classements |
| Dossier | `data-engine/data` | `data-engine/data/f1db` |
| Mise en ligne | Bloquée | Permise par la licence |
| Commande | `corde refresh` | `corde f1db` |

Un fichier ne mêle jamais les deux. Le moteur refuse d'écrire un fichier dont les sources portent des licences différentes.

## Qui fait autorité

| Donnée | Chaîne détaillée | Chaîne historique | Contrôle |
| --- | --- | --- | --- |
| Calendrier, pilotes, écuries, circuits | Jolpica | F1DB | Comparaison mutuelle |
| Résultats, qualifications, classements | Jolpica | F1DB | Comparaison mutuelle |
| Arrêts aux stands | OpenF1, puis Jolpica | F1DB | OpenF1 |
| Tours, secteurs, relais, météo, télémétrie | OpenF1 | Aucune | Jolpica pour les tours |

Un écart est signalé, jamais corrigé en silence. Règles : [authority.toml](../../../data-engine/config/authority.toml).

## Ce qui a migré

| Priorité | État | Remarque |
| --- | --- | --- |
| Calendriers | Fait | Le jour seulement avant 2024 |
| Pilotes et écuries | Fait | Mêmes identifiants que dans la chaîne détaillée |
| Circuits | Fait | 36 circuits |
| Résultats et sprints | Fait | 8 034 lignes |
| Qualifications | Fait | 7 401 lignes |
| Classements | Fait | Repris tels quels |
| Statistiques propres à F1DB | Fait | Motifs d'abandon, arrêts aux stands depuis 2010 |

Ne sont pas repris, faute de page pour les montrer : châssis, moteurs, pilote du jour, essais libres, liens de famille.

## Contrats

Les exports passent de la version 1.2.0 à la version 1.3.0. Les champs ajoutés sont facultatifs : un fichier 1.2.0 reste lisible par le site.

| Ajout | Fichier | Raison |
| --- | --- | --- |
| `version`, `url` sur chaque source | Tous | Dire quelle version de F1DB a servi |
| `changes` | Tous, et manifeste | Signaler les modifications, comme la licence le demande |
| `status`, `laps`, `total_time_ms`, `fastest_lap_ms` | Résultats de saison | Page de Grand Prix sans fichier détaillé |
| Q1, Q2, Q3 et écurie en qualifications | Résultats de saison | Même raison |
| Arrêts aux stands | Résultats de saison | Même raison |
| Liste des sources utilisées | Manifeste | Page des mentions et section Sources |

Deux sens ont été précisés. `grid` peut être vide, pour un pilote sans place sur la grille. `race_start_utc` vaut minuit UTC quand la source ne donne que le jour.

React ne connaît aucun fichier de F1DB. Le site lit les mêmes contrats qu'avant ; l'adaptation est faite en Python.

## Indicateurs

Le moteur définit 35 indicateurs. Avec F1DB seule, 12 se calculent d'après les résultats, et 3 en partie : l'écart en qualifications, les duels de coéquipiers et l'évolution d'une saison à l'autre. Les 20 autres demandent des tours ou de la télémétrie : ils restent vides.

Le dictionnaire publié attribue les valeurs à F1DB. Une première version y laissait le nom de Jolpica : l'erreur a été corrigée, et un test l'empêche de revenir.

## Preuve d'indépendance

| Essai | Résultat |
| --- | --- |
| Dossier vierge, réseau limité à GitHub, puis `corde f1db` et `corde public` | 161 fichiers produits |
| Fournisseurs cités par ces fichiers | F1DB, et elle seule |
| Clients Jolpica ou OpenF1 construits | Aucun : la chaîne n'appelle pas leur code |

L'essai est un test automatique (`test_la_chaine_n_a_besoin_d_aucune_autre_source`). Il a aussi été fait à la main sur un clone neuf du dépôt.

## Ce que le site montre avec F1DB seule

| Page | Contenu |
| --- | --- |
| Paddock, pilotes, écuries, histoire, circuits | Complètes depuis 2010, sans rythme de course |
| Grand Prix | Classement, sprint, qualifications, arrêts, circuit |
| Duel | Points, arrivées et temps officiels de qualifications |
| Stratégies | « Donnée non autorisée », avec un renvoi vers les arrêts de chaque Grand Prix |
| Télémétrie | « Donnée non autorisée », sans rien à la place |

Les onglets et les colonnes qui seraient toujours vides disparaissent au lieu d'afficher des tirets.
