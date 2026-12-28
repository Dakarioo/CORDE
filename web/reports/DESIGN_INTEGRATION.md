# Intégration de l'identité

Le site applique la direction « Ligne Pure » sans la modifier. Ce document dit ce qui vient de l'identité, ce qui a été ajouté et comment la fidélité est contrôlée.

## Ce qui est repris

| Élément | Origine | Usage dans le site |
| --- | --- | --- |
| Blanc minéral, graphite, bleu, aluminium | `direction.json` | Fond, titres, action et mesure, filets |
| Encre, gris de texte, blanc froid | `pure.css` | Corps de texte, légendes, surfaces |
| Manrope et IBM Plex Mono | `direction.json`, `pure.css` | Textes, puis unités et repères |
| Rayon de 32 px, durée de 860 ms | `direction.json` | Panneaux du site, apparition de la scène |
| Monogramme ouvert et capitales espacées | `assets/logos/D.svg` | En-tête, pied de page, icône d'onglet |
| Point bleu en fin de titre | Étude 02 | Titres de page et de section |
| Monoplace C-01 et sa livrée | `assets/blender/c01.py`, `studio.ts` | Récit d'ouverture |
| Bandeau de séquence sous la scène | Étude 02 | Réglette, pièces, sortie vers les données |

Les polices sont servies par le site, avec leur licence libre. Aucune requête ne part vers un tiers.

## Ce qui est ajouté

Trois familles de choix n'existaient pas dans l'identité.

- Les composants de lecture de données : tableaux, listes de choix, onglets, avertissements, états d'attente et d'échec.
- Le cadre commun des graphiques, qui impose titre, unité, périmètre, source, méthode et tableau.
- Une rampe de trois bleus calculée depuis `#3055ab`, pour l'ordre de dureté des gommes.

Les graphiques n'emploient ni rouge, ni vert, ni jaune. Un gain et une perte se lisent par la position et le signe, jamais par la seule couleur.

## Composition

La page d'accueil laisse la voiture occuper les deux tiers de l'écran et garde le texte à gauche. Les pages d'analyse suivent un autre rythme : un titre, une phrase qui dit ce que l'on peut conclure, puis les réglages, puis les graphiques. Les panneaux restent blancs sur fond froid, avec un filet fin et aucune ombre portée.

Sur téléphone, le texte passe au-dessus de la voiture, les étiquettes se rapprochent des pièces et les tableaux défilent dans leur cadre.

## Contrôle de la fidélité

Le test `tests/unit/identity.test.ts` lit les fichiers de `identite/` et compare :

- les quatre couleurs et leur rôle ;
- le rayon et la durée ;
- l'encre, le gris et le blanc de la feuille de style validée ;
- la police ;
- toutes les teintes du site, qui doivent être des gris ou des bleus.

Une modification de l'identité ferait donc échouer l'intégration du site au lieu de passer inaperçue. Le dossier `identite/` n'a reçu aucun changement pendant la phase.

## Écarts assumés

| Écart | Raison |
| --- | --- |
| Le modèle 3D a été redécoupé en 26 pièces | L'original ne séparait ni les freins, ni les radiateurs, ni le groupe propulseur |
| Les grandeurs illustratives de l'étude 02 ont disparu | Température de pneu et régime y étaient inventés pour la maquette. Le site ne montre que des valeurs issues du moteur |
| Les couleurs habituelles des gommes ne sont pas utilisées | Elles sortent de la palette. La lettre imprimée sur chaque relais lève l'ambiguïté |
