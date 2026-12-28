# Optimisation de la scène 3D

La monoplace C-01 et sa décomposition au défilement n'ont pas changé d'aspect. Vingt-quatre images prises aux mêmes points du récit, sur ordinateur et au format téléphone, sont identiques avant et après : aucun pixel ne s'écarte de plus de 1 niveau sur 255.

## Contenu de la scène

| Élément | Mesure |
| --- | ---: |
| Triangles | 99 316 |
| Pièces, soit autant d'appels de dessin | 26 |
| Appels supplémentaires pour l'ombre | 6 |
| Modèle GLB, géométrie compressée | 563 Ko |
| Images de repli, les onze | 673 Ko |

## Ce qui a changé

| Changement | Effet mesuré |
| --- | --- |
| Drei remplacé par un studio et un canevas écrits pour ce projet | 321 Ko de JavaScript compressé ramenés à 254 Ko |
| Modèle demandé en même temps que le code 3D, au lieu d'après lui | Modèle reçu à 1,9 s au lieu de 2,4 s |
| Finesse de l'image ajustée à la machine | Baisse par paliers quand la cadence passe sous 26 images par seconde, jamais sous la définition de base |
| Panne de chargement du modèle récupérable | Le bouton relance la 3D sans recharger la page |

Drei fournissait l'éclairage de studio et la lecture du modèle. Les mêmes panneaux lumineux sont maintenant photographiés par [studio.ts](../../src/experiences/motorsport-3d/studio.ts), et [model.ts](../../src/experiences/motorsport-3d/model.ts) lit le modèle.

## Temps avant de voir la voiture

Téléphone simulé en 390 × 844, processeur ralenti quatre fois, réseau à 10 Mbit/s et 60 ms de latence. Les deux versions ont été chargées en alternance, neuf fois chacune.

| Médiane | Phase 04 | Phase 05 |
| --- | ---: | ---: |
| Voiture visible | 3 155 ms | 2 789 ms |
| Modèle reçu | 2 396 ms | 1 912 ms |
| Blocage du processeur | 1 113 ms | 987 ms |

La voiture arrive environ 0,4 seconde plus tôt. L'avance dépend de la charge du poste : 0,7 seconde dans une série de cinq alternances, 0,3 seconde dans une autre de neuf. Elle est présente à chaque fois.

Le blocage du processeur baisse de 10 à 15 % sur les séries de neuf, mais Lighthouse ne le confirme pas. Il ne faut pas compter dessus. Préparer une scène 3D sur un processeur lent garde ce coût, réparti en quelques tâches de 0,2 à 0,6 seconde.

## Fluidité au défilement

| Réglage | Image médiane | 95 % des images sous | Pire image |
| --- | ---: | ---: | ---: |
| Ordinateur, 1440 × 900 | 8,3 ms | 8,4 ms | 17 ms |
| Ordinateur, processeur ralenti quatre fois | 8,5 ms | 25 ms | 42 ms |
| Téléphone simulé, processeur ralenti quatre fois | 16,7 ms | 33,2 ms | 50 ms |

L'écran de mesure tourne à 120 images par seconde, soit 8,3 ms par image. Au format téléphone, 1,7 % des images dépassent 34 ms.

Ces chiffres varient d'une mesure à l'autre. Pour savoir si la phase 05 ralentit le défilement, les deux versions ont été parcourues en alternance, quatre fois chacune, au format téléphone.

| Quatre passages | Phase 04 | Phase 05 |
| --- | ---: | ---: |
| Image médiane | 8,4 à 16,6 ms | 8,4 à 8,5 ms |
| 95 % des images sous | 25 à 33 ms | 25 ms |
| Pire image | 42 à 50 ms | 33 à 42 ms |

Le défilement n'a pas perdu en fluidité. Le ralentissement ne touche que le processeur : la carte graphique reste celle de l'ordinateur, une Intel Arc. Un vrai téléphone peut donc se comporter autrement.

## Déroulement du récit

Les essais automatiques contrôlent chaque point sur Chrome, Firefox et WebKit.

| Exigence | Contrôle |
| --- | --- |
| Voiture assemblée au départ, décomposition progressive | Chapitres lus à onze positions |
| Retour en arrière exact | Même position, même image à l'aller et au retour |
| Recomposition à la fin | Dernier chapitre atteint et comparé |
| Défilement libre, sans attente | « Aux données » mène aux analyses en un clic |
| Aucun dessin au repos | Compteur d'appels WebGL à l'arrêt |
| Carte graphique perdue, WebGL absent, mouvement réduit | Images fixes ou avance pas à pas |

Un défaut mineur demeure. Entre « Vue éclatée » et « Roues », à 1440 × 900, le bord de l'aileron passe un instant derrière la fin du paragraphe. Le texte reste lisible, et rien ne se touche une fois le chapitre établi, dans les six formats regardés.

## Pistes écartées

- Compiler les programmes graphiques en arrière-plan : essayé deux fois, voiture visible à 3 260 ms contre 3 277 ms, soit aucun gain. Retiré.
- Réduire le nombre de triangles : la fluidité ne le demande pas, et les bords de carrosserie y perdraient.
- Remplacer la scène par une vidéo ou une image sur ordinateur : interdit par la spécification.
