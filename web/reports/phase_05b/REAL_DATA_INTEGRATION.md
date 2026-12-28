# Intégrer les données réelles

Le site sait afficher les données réelles. Il le fait sur le poste local. En ligne, il attend une autorisation consignée dans le dépôt.

## Trois modes

| Mode | Commande | Données | Condition |
| --- | --- | --- | --- |
| Démonstration, par défaut | `npm run build` | Championnat simulé | Aucune |
| Réel, en local | `npm run dev:local` | Publication complète du moteur | Serveur de développement, sur ce poste |
| Réel, public et autorisé | `npm run build:published` | Exports triés par `corde public` | Droits consignés, sinon la construction s'arrête |

Un quatrième mode, `npm run build:rehearsal`, sert à répéter la bascule avec des accords fictifs. Son résultat reste dans un dossier ignoré par Git, porte l'étiquette « Répétition, poste local » et est refusé par le contrôle de mise en ligne.

## Deux clés par source

Le registre se trouve dans [sources.toml](../../../data-engine/config/sources.toml). Une source n'ouvre un droit que si les deux clés sont présentes :

1. l'interrupteur `public_redistribution = true` ;
2. la preuve, dans une table `authorization` : catégories couvertes, nature, référence, date, relecteur et conditions.

Un interrupteur sans preuve arrête le moteur. Une preuve incomplète, une catégorie inconnue ou une écriture inattendue n'ouvre rien.

Un fichier est publiable si **chacune** de ses sources autorise sa catégorie. Un fichier de tours tiré de Jolpica et d'OpenF1 demande donc les deux accords.

## Le tri, puis deux relectures

| Étape | Outil | Ce qu'elle garantit |
| --- | --- | --- |
| Recalcul | `corde public` | Sans accord d'OpenF1, les indicateurs sont recalculés sans aucune de ses tables |
| Tri | `corde public` | Chaque fichier écrit est relu et comparé au registre |
| Construction | `vite build --mode published` | Le site relit le registre avec son propre code et refuse de se construire sans droits |
| Contrôle | `npm run inspect -- --data published` | Chaque fichier du site est jugé : source, catégorie, licence, attribution, empreinte |

Le moteur est écrit en Python et le contrôle du site en TypeScript. Une erreur dans l'un ne suffit pas à publier.

L'ensemble autorisé vit dans `data-engine/publication/public`, hors de Git et hors de `web/public`. Il ne garde qu'une version : une ancienne pourrait contenir des fichiers dont le droit a été retiré.

## Ce que le site affiche

| Page | Fichiers utilisés | Jolpica seul | Les deux sources |
| --- | --- | --- | --- |
| Paddock, pilotes, écuries | Saisons, index, statistiques | Complète | Complète |
| Grands Prix, calendrier et résultats de saison | Saisons | Complète | Complète |
| Détail d'un Grand Prix | Résultats, tours, secteurs, relais | Non autorisée | Complète |
| Duel de pilotes | Statistiques, puis temps de qualification | Résultats seulement | Complète |
| Stratégies | Relais et arrêts | Non autorisée | Complète |
| Télémétrie | Index et tracés | Non autorisée | Complète |
| Histoire | Tendances | Sans le rythme de course | Complète |
| Date d'actualisation | Manifeste et provenance de chaque fichier | Affichée | Affichée |

Les contrats restent en version 1.2.0. Les types TypeScript sont générés depuis les JSON Schema du moteur, et l'intégration vérifie qu'ils concordent.

## Trois absences, trois messages

| Situation | Message |
| --- | --- |
| La donnée n'existe pas, par exemple une séance jamais fournie | Titre propre au cas, par exemple « Qualifications absentes », avec la raison |
| La donnée existe, mais son fournisseur n'a pas donné son accord | « Donnée non autorisée » |
| Le fichier est abîmé ou d'une autre version | « Donnée indisponible », avec le fichier en cause et un bouton pour réessayer |

Une valeur manquante n'est jamais remplacée par une valeur simulée. Le site ne lit qu'un dossier de données, fixé à la construction. Un site qui contiendrait les deux jeux est refusé.

## Sources et méthodologie

La page Méthode a une section « Sources et méthodologie », présente dans tous les modes. Elle indique les fournisseurs, la date de dernière collecte, les licences et leurs conditions, les transformations, les indicateurs calculés, les limites des mesures et le statut non officiel du projet. La licence des données et celle du code y sont séparées. Aucun logo officiel n'est utilisé.

## Passer aux données réelles

À faire seulement après une réponse écrite, relue par le propriétaire.

1. Compléter `sources.toml` pour chaque source, avec les seules catégories accordées. Un modèle commenté figure en tête du fichier.
2. Réécrire les deux tests qui affirment qu'aucun accord n'existe : `test_aucune_source_n_est_autorisee_dans_la_configuration_versionnee` ([test_rights.py](../../../data-engine/tests/test_rights.py)) et « n'ouvre rien avec la configuration versionnée » ([rights.test.ts](../../tests/unit/rights.test.ts)). Tant que le second n'est pas réécrit, le workflow du site refuse de publier.
3. Préparer et vérifier sur le poste :

   ```powershell
   cd data-engine
   uv run corde rights
   uv run corde public
   cd ../web
   npm run build:published
   npm run inspect -- --data published
   ```

4. Déposer l'ensemble dans la Release `data-public`. Cette étape le rend public :

   ```powershell
   cd ../data-engine
   uv run python scripts/publication_store.py save --public
   ```

5. Créer la variable de dépôt `CORDE_PAGES` avec la valeur `true`, puis pousser le commit des étapes 1 et 2.
6. Suivre le workflow « Publier le site » jusqu'à sa vérification finale.
7. Mettre à jour les textes qui annoncent un championnat simulé : README, description du dépôt.

Pendant dix minutes environ après la bascule, une page gardée par le réseau de diffusion peut rester vide : l'ancien code n'est pas repris, car il chercherait des données disparues.

## Revenir en arrière ou retirer un droit

1. Remettre `public_redistribution = false`, ou réduire la liste des catégories.
2. Pour revenir à la démonstration : supprimer la variable `CORDE_PAGES`, puis lancer « Publier le site ».
3. Supprimer la Release : `gh release delete data-public --yes`, et `data-publication` si elle existe.
4. Prévenir le fournisseur que ses données ne sont plus en ligne.

Si le droit est seulement réduit, relancer `corde public` et l'étape 4 ci-dessus : la nouvelle archive remplace l'ancienne.
