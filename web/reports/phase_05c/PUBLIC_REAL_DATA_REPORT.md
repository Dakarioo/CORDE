# Site public de données historiques

**Un site CORDE entier, rempli de vrais résultats de 2010 à 2026, est construit, contrôlé et testé. Il n'est pas en ligne.** L'adresse publique montre toujours le championnat simulé, car la mise en ligne attend l'accord explicite du propriétaire.

## Ce que contient le site prêt à publier

| Élément | Quantité |
| --- | ---: |
| Saisons | 17 |
| Grands Prix | 352 |
| Pilotes, écuries, circuits | 86, 25 et 36 |
| Fichiers de données | 161, plus le manifeste |
| Site complet | 725 fichiers, 9,7 Mo |
| Fichier de données le plus lourd | 241 ko, 23 ko compressés |

## Pages

| Page | État |
| --- | --- |
| Paddock, Grands Prix, Pilotes, Écuries, Histoire | Données réelles |
| Grand Prix | Classement, sprint, qualifications, arrêts, motifs d'abandon, circuit |
| Duel | Résultats de saison et temps officiels de qualifications |
| Stratégies, Télémétrie | « Donnée non autorisée » |
| Méthode, Mentions | Source, version, licence, modifications, date, statut non officiel |

Une page de Grand Prix se termine par « Ce que cette page ne montre pas ». Une valeur absente s'écrit « n. d. ». Rien n'est remplacé par une valeur simulée, et un site qui mêlerait les deux jeux est refusé à la construction.

L'identité visuelle, la voiture C-01 et ses animations n'ont pas été modifiées.

## Démonstration A : migration des résultats

Le rapport d'écarts est produit par une commande et lu sans correction. Résultat : 2 396 résultats communs, points et classements identiques. Voir [F1DB_JOLPICA_COMPARISON.md](F1DB_JOLPICA_COMPARISON.md).

## Démonstration B : site historique local

```powershell
cd data-engine
uv run corde f1db
uv run corde public
cd ../web
npm run build:published
npm run inspect -- --data published
node scripts/serve-pages.mjs
```

Ouvrir http://127.0.0.1:4180/CORDE/. Relancer `npm run build` ensuite pour revenir à la démonstration.

| Vérification | Résultat |
| --- | --- |
| Essais sur données réelles, ordinateur et téléphone | 16 sur 16 |
| Pages de la première et de la dernière saison | Résultats, sprint et arrêts présents |
| Valeurs affichées face aux fichiers exportés | Identiques |
| Accessibilité, sources et page d'un pilote | Aucun défaut relevé par axe |

`npm run dev:local` montre toujours la chaîne détaillée, avec tours et télémétrie.

## Démonstration C : artefact sécurisé

Chaque fichier du site construit a été ouvert.

| Recherche | Résultat |
| --- | --- |
| Fournisseurs cités dans la provenance des 162 fichiers | F1DB dans tous, aucune autre source |
| Fichiers de tours, secteurs, relais, rythme ou télémétrie | Aucun |
| Fichiers de démonstration | Aucun |
| Requêtes hors du site pendant la navigation | Aucune |
| Mentions de Jolpica et d'OpenF1 | Textes du site qui expliquent les sources, et `metrics.json`, qui définit aussi des indicateurs absents |

Les fichiers `strategies.json` de chaque saison existent, mais ne contiennent que ce que F1DB permet : aucun relais ni pneu.

## Saison 2027

Le calendrier provisoire de 2027 a été chargé dans un clone, pour essai.

| Constat | Suite |
| --- | --- |
| Le calendrier s'affiche, avec 24 Grands Prix à venir | Rien à faire |
| Paddock, Écuries, Duel et Stratégies échouaient pour cette saison sans course | Corrigé : ces pages restent sur la dernière saison courue. Seul le calendrier propose la suivante, notée « à venir » |

Sept tests unitaires couvrent ce cas, et dix pages ont été ouvertes sur la saison 2027 dans un navigateur.

## Mettre en ligne

À faire par le propriétaire, après avoir relu [les droits](PUBLIC_DATA_RIGHTS.md) :

1. inscrire son nom dans `verified_by`, sous `[f1db.authorization]` ;
2. créer la variable de dépôt `CORDE_PAGES` avec la valeur `true` ;
3. lancer une fois le workflow « Résultats historiques » ;
4. vérifier l'adresse publique, puis mettre à jour les textes qui annoncent un championnat simulé (README, description du dépôt).

Pour revenir à la démonstration : supprimer `CORDE_PAGES`, lancer « Publier le site », puis supprimer la Release `data-public`.
