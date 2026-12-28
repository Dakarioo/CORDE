# Phase 05B : intégration des données réelles

**CORDE est prêt à afficher ses données réelles en ligne, mais n'en a pas encore le droit.** Le site public reste sur le championnat simulé. Sur le poste local, le site affiche les 91 Grands Prix validés. La bascule a été répétée de bout en bout avec des accords fictifs.

## Autorisations encore nécessaires

| Fournisseur | Ce qu'il faut obtenir | Ce que cela ouvre |
| --- | --- | --- |
| Jolpica | Accord écrit pour publier des résultats remis en forme et des statistiques dérivées, sous forme de fichiers téléchargeables | 60 fichiers : classements, saisons, duels, circuits |
| OpenF1 | Accord écrit pour les statistiques, les temps au tour, et la télémétrie d'une sélection de tours | Avec Jolpica : 2 048 fichiers, site complet |
| Les deux | Confirmation qu'un portfolio personnel reste un usage non commercial | La mention du projet dans une candidature |

La licence des deux sources, CC BY-NC-SA 4.0, permet en principe un partage non commercial. Mais le mainteneur de Jolpica a demandé publiquement, le 19 décembre 2026, de ne pas publier ses données ni une base qui en est tirée. OpenF1 ne traite pas la question. Dans le doute, CORDE ne publie pas. Détail : [SOURCE_RIGHTS_MATRIX.md](SOURCE_RIGHTS_MATRIX.md).

L'accord d'OpenF1 seul ne suffit pas : le calendrier et les identités viennent de Jolpica.

## Conditions techniques de la bascule

| Condition | État |
| --- | --- |
| Accord consigné dans `sources.toml`, avec sa preuve et ses catégories | En attente de réponse |
| Deux tests réécrits dans le même commit | À faire ce jour-là |
| Exports autorisés préparés et déposés dans la Release `data-public` | Commandes prêtes et répétées, dépôt non essayé |
| Variable de dépôt `CORDE_PAGES` à `true` | Absente. À créer en dernier, par le propriétaire |

La procédure, retour arrière compris, tient en sept étapes : [REAL_DATA_INTEGRATION.md](REAL_DATA_INTEGRATION.md#passer-aux-données-réelles).

## Ce qui a changé

| Domaine | Changement |
| --- | --- |
| Droits | Un registre à deux clés, par source et par catégorie, relu séparément par le moteur et par le site |
| Moteur | Commande `corde public`, qui prépare les seuls fichiers autorisés ; provenance exacte de chaque fichier |
| Site | Mode public réel, états « non autorisé », section « Sources et méthodologie », répétition locale de la bascule |
| Actualisation | Une chaîne unique, de la collecte au site ; un seul workflow écrit GitHub Pages |
| Quotas | Jolpica limité à 18 requêtes par minute, selon le conseil de son mainteneur |

Le site et le moteur n'ont pas été reconstruits. Les contrats restent en version 1.2.0, et l'identité visuelle est inchangée.

## Défauts corrigés en chemin

L'audit a trouvé cinq défauts, dont un grave : une actualisation lancée sur GitHub aurait effacé, sans erreur, le rythme de course de toute la saison. Ils sont décrits dans [REAL_DATA_AUDIT.md](REAL_DATA_AUDIT.md#défauts-trouvés).

## Preuves

| Preuve | Résultat |
| --- | --- |
| Tests du moteur | 406 réussis |
| Tests du site, unitaires puis navigateurs | 192 et 302 réussis |
| Site local avec les données réelles | 10 essais sur 10, 91 Grands Prix |
| Trois répétitions d'accord, total ou partiel | 10 essais sur 10 pour chacune |
| Build public avec les droits actuels | Refusé |
| Contrôle du site de répétition avec les droits actuels | 2 047 fichiers rejetés sur 2 048, le dernier étant le dictionnaire écrit par CORDE |

Détail : [REAL_DATA_VALIDATION.md](REAL_DATA_VALIDATION.md).

## Décisions du propriétaire

| Décision | Recommandation |
| --- | --- |
| Envoyer les deux demandes | Oui, après relecture. [Messages prêts](PROVIDER_PERMISSION_REQUESTS.md) |
| Garder les 39 réponses réelles des tests, publiques depuis la phase 01 | Attendre la réponse des fournisseurs. En cas de refus, les remplacer par des données simulées. L'historique Git les conserverait |
| Choisir une licence pour le code | Oui, limitée au code. Sans elle, personne ne peut le réutiliser |
| Actualiser depuis le poste ou depuis GitHub | Depuis le poste au début : voir [AUTOMATIC_REFRESH_PLAN.md](AUTOMATIC_REFRESH_PLAN.md#amorcer-la-chaîne-sur-github) |
| Créer `CORDE_SCHEDULE` ou `CORDE_PAGES` | Pas maintenant |

## Limites

- Un accord des fournisseurs ne règle pas les droits éventuels de la Formule 1 sur ses données. Aucun des deux ne prétend les détenir.
- Les étapes qui demandent des droits ou une variable de dépôt n'ont jamais tourné sur GitHub.
- La lecture des conditions est attentive, mais ce n'est pas un avis juridique.
- Les conditions peuvent changer. Les relire avant la bascule.

## Livrables

| Document | Contenu |
| --- | --- |
| [REAL_DATA_AUDIT.md](REAL_DATA_AUDIT.md) | Verrous, nature des exports, défauts trouvés |
| [SOURCE_RIGHTS_MATRIX.md](SOURCE_RIGHTS_MATRIX.md) | Droits par fournisseur, usage et catégorie |
| [PROVIDER_PERMISSION_REQUESTS.md](PROVIDER_PERMISSION_REQUESTS.md) | Messages à envoyer et lecture des réponses |
| [REAL_DATA_INTEGRATION.md](REAL_DATA_INTEGRATION.md) | Modes, registre, bascule et retrait |
| [AUTOMATIC_REFRESH_PLAN.md](AUTOMATIC_REFRESH_PLAN.md) | Chaîne automatique, quotas, saison 2027 |
| [REAL_DATA_VALIDATION.md](REAL_DATA_VALIDATION.md) | Essais et tentatives de fuite |
