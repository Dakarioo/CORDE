# Expérience 3D

La page d'accueil raconte la monoplace C-01, l'ouvre pièce par pièce, puis mène aux données. Ce rapport décrit l'objet, la scène et ce qui se passe quand la 3D n'est pas disponible.

## Le modèle

| Mesure | Valeur |
| --- | ---: |
| Pièces séparées | 26 |
| Triangles | 99 316 |
| Appels de dessin pour la voiture | 26 |
| Poids avant optimisation | 2 175 604 octets |
| Poids livré | 576 520 octets |

Le script [c01_web.py](../blender/c01_web.py) lit `identite/assets/blender/c01.py`, garde ses fonctions et remplace seulement ce que la décomposition rendait visible : cloison derrière le pilote, moteur, boîte, radiateurs, disques et étriers. [optimize-model.mjs](../scripts/optimize-model.mjs) réunit ensuite les matières de chaque pièce en une seule, puis compresse la géométrie.

La C-01 est un dessin original. Elle ne reprend ni voiture, ni écurie, ni livrée existante. Ses organes internes sont plausibles et stylisés : ce n'est pas un plan technique, et aucune valeur mécanique n'est affichée.

Le fichier Blender de travail reste hors du dépôt, car il contient un chemin du poste. Une commande le régénère :

```powershell
blender -b --factory-startup --python-exit-code 1 -P web/blender/c01_web.py -- export
```

## Le récit

Onze chapitres se suivent selon la position de défilement.

| Position | Chapitre | Ce que l'on voit | Lien |
| ---: | --- | --- | --- |
| 0 % | Monoplace | Apparition dans la lumière | |
| 12 à 35 % | Train avant, habitacle, train arrière | Trois plans rapprochés, avec repères | |
| 45 % | Vue éclatée | Roues, freins, carrosserie, mécanique | |
| 63 % | Roues | Pneumatiques et relais | Stratégies |
| 70 % | Freins | Le disque avant se dégage | Télémétrie |
| 75 % | Cockpit | Casque et poste de pilotage | Pilotes |
| 80 % | Ailerons | Profil des circuits | Grands Prix |
| 85 % | Châssis | Cellule, plancher, groupe propulseur | Écuries |
| 90 à 100 % | Prête à repartir | Recomposition, puis la voiture avance | Paddock |

Le lien entre une pièce et un univers de données est éditorial. Le texte des ailerons le dit : « L'appui n'est pas mesuré : aucune valeur n'en est donnée. » Celui des roues précise que l'usure n'est pas mesurée. Un test vérifie que ces phrases restent en place.

## La scène

- La lumière reprend le studio de l'étude 02 : un plafonnier blanc et des réglettes qui dessinent les arêtes.
- Les ombres sont des taches dégradées, déplacées avec les pièces. Aucune carte d'ombre n'est recalculée.
- La caméra cadre une zone de l'écran, mesurée dans la page. Un changement de taille recadre la voiture sans la déformer.
- Une image n'est calculée que si quelque chose change. Au repos, le nombre d'appels de dessin reste constant, ce qu'un test contrôle.

## Sans 3D

| Situation | Comportement |
| --- | --- |
| Pas de WebGL 2 | Onze images fixes, prises dans la vraie scène, et une lecture pas à pas |
| Carte graphique absente, rendu par le processeur | Même solution : la scène y tournerait à quelques images par seconde |
| Économie de données activée | Même solution |
| Contexte graphique perdu en cours de route | L'image du chapitre s'affiche, avec un bouton « Relancer la 3D » |
| Mouvements réduits | La 3D reste, sans défilement animé : on avance chapitre par chapitre |

Le texte et les liens vers les données sont du HTML dans tous les cas. Le lien « Aux données » mène au Paddock dès la première seconde.

## Vérifications

Les captures ont été ouvertes et relues dans Chrome sur ordinateur et au format téléphone, pour les onze chapitres. Les tests de `tests/e2e/story.spec.ts` contrôlent l'aller et le retour, le repos, le redimensionnement, la perte de contexte et les replis. Ils passent avec la carte graphique du poste et avec le rendu logiciel de l'intégration.

## Limites

- Aucun téléphone physique n'a été utilisé. Le format mobile a été vérifié dans Chrome, avec un processeur ralenti.
- Firefox et Safari n'ont pas été testés.
- Three.js affiche un avertissement sur `THREE.Clock`, émis par React Three Fiber. Il est sans effet.
