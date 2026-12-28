# Performance

Le défilement 3D tient la cadence de l'écran sur le poste de développement, et le contenu principal d'une page s'affiche en moins de 1,5 s sur un téléphone simulé. Toutes les valeurs viennent de `npm run measure` et sont enregistrées dans [performance.json](performance.json). Aucun score Lighthouse n'a été calculé.

## Conditions

| Élément | Valeur |
| --- | --- |
| Machine | Intel Core Ultra 9 185H, carte graphique Intel Arc intégrée |
| Navigateur | Chrome 159, page construite et servie avec compression |
| Profil ordinateur | 1440 × 900, 40 Mbit/s, 20 ms de latence |
| Profil téléphone | 390 × 844, processeur ralenti 4 fois, 10 Mbit/s, 60 ms de latence |
| Répétitions | Médiane de trois chargements, cache vide |

Un téléphone simulé garde la carte graphique du poste. Ces chiffres ne remplacent pas un essai sur un appareil réel.

## Poids

Les budgets sont contrôlés par l'intégration, qui échoue en cas de dépassement.

| Élément | Mesuré (Ko) | Budget (Ko) |
| --- | ---: | ---: |
| JavaScript du premier écran | 133,8 | 145 |
| JavaScript de la 3D et de l'animation, chargé après | 321,3 | 330 |
| Plus gros morceau d'une page de données | 7,9 | 20 |
| Feuilles de style | 8,5 | 20 |
| Modèle 3D | 563 | 600 |
| Plus gros fichier de données de démonstration | 23,4 | 60 |
| Images de repli, les onze | 672,9 | 750 |

Les textes sont comptés après compression. Un visiteur sans 3D ne télécharge ni le modèle, ni Three.js, ni GSAP.

## Fluidité du récit

Le script parcourt toute la séquence de haut en bas puis de bas en haut, en six secondes, et relève le temps entre deux images.

| Profil | Médiane | 95 % des images sous | Pire image | Au-delà de 34 ms |
| --- | ---: | ---: | ---: | ---: |
| Ordinateur | 8,3 ms | 8,4 ms | 9 ms | 0 % |
| Ordinateur, processeur ralenti 4 fois | 8,3 ms | 8,4 ms | 25 ms | 0 % |
| Téléphone simulé | 8,3 ms | 8,4 ms | 25 ms | 0 % |

L'écran du poste affiche 120 images par seconde, d'où la médiane de 8,3 ms.

## Chargement

| Page | Premier affichage | Contenu principal | Blocage | Décalage |
| --- | ---: | ---: | ---: | ---: |
| Accueil, ordinateur | 300 ms | 740 ms | 0 ms | 0 |
| Télémétrie, ordinateur | 332 ms | 648 ms | 0 ms | 0 |
| Accueil, téléphone | 868 ms | 1 368 ms | 255 ms | 0 |
| Paddock, téléphone | 812 ms | 1 464 ms | 134 ms | 0 |
| Télémétrie, téléphone | 860 ms | 1 140 ms | 122 ms | 0 |
| Stratégies, téléphone | 892 ms | 1 200 ms | 97 ms | 0 |

Ces temps varient avec l'état de la machine. Une série prise juste après de longs tests a donné jusqu'à 1 944 ms pour l'accueil sur téléphone, 1 094 ms de blocage et 3,5 % d'images au-delà de 34 ms. La mesure retenue a été faite machine au repos.

## Ce que les mesures ont changé

| Constat | Correction | Effet |
| --- | --- | --- |
| Les pages bougeaient à l'arrivée des données | Hauteur réservée pendant la lecture | Décalage de 0,34 à 0,66 sur téléphone, ramené à 0 |
| Le premier écran dépassait son budget | GSAP chargé avec la 3D | 176,8 Ko, puis 133,8 Ko |
| Les fichiers se lisaient l'un après l'autre | Lectures annoncées en parallèle | Paddock sur téléphone : 2,2 s, puis 1,2 à 1,5 s |
| Un rendu 3D sans carte graphique dure plusieurs secondes par geste | Images fixes dans ce cas | La page reste utilisable |

## Mémoire

Le script entre et sort six fois de la page d'accueil. La mémoire passe de 9,8 à 11,4 Mo et se stabilise sur les deux dernières visites.

## Marges restantes

- Three.js et Drei forment l'essentiel des 321 Ko. Remplacer l'environnement de Drei par une version écrite pour ce studio en retirerait une partie.
- Les fichiers réels sont plus nombreux que ceux de la démonstration : 39 Mo pour 2 048 fichiers. Une page n'en lit que quelques-uns, mais les temps seront à remesurer en ligne.

## Refaire les mesures

```powershell
cd "C:\Users\anton\Desktop\Data_projets\CORDE\web"
npm run build
npm run measure
```
