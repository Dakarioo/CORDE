# CORDE — Phase 00 · Identity Lab

> **Mise à jour · Ligne Pure retenue pour approfondissement.** La suite de cette exploration est décrite dans le [dossier D](directions/D_ligne_pure/README.md). [Ouvrir la deuxième étude](http://127.0.0.1:5173/#D) ou [la première esquisse](http://127.0.0.1:5173/#D-original). Le rapport ci-dessous consigne la comparaison initiale. La grille et les trois planches comparatives restent des références de cette première phase.

*Le sport automobile, à la donnée près.*

[Ouvrir les directions](http://127.0.0.1:5173/) · [Comparer](http://127.0.0.1:5173/#comparer) · [Retrouver les favoris](http://127.0.0.1:5173/#favoris)

![Les six propositions](comparisons/Grille.png)

## Périmètre et prise en main

L’exploration porte sur la marque, le mouvement et les possibilités de lecture des données. Chiffres, relevés et courbes sont fictifs. Aucun service de données, compte, dépôt distant ou déploiement n’a été créé. Le dossier CORDE était vide à l’inspection initiale.

```powershell
cd "C:\Users\anton\Desktop\Data_projets\CORDE\identite\identity-lab"
npm install
npm run dev
```

Utiliser le port affiché par Vite, normalement 5173. Les évaluations et les sélections restent dans le stockage local du navigateur pour cette adresse et ce port. L’export JSON permet d’en conserver une copie. Le laboratoire ne propose pas de synchronisation ou de réimport.

Pour comparer, commencer par les six cartes. Choisir ensuite deux lettres dans le comparateur et attribuer des étoiles à chacune. Ouvrir les pistes, tourner la voiture et faire défiler jusqu’au moteur. Dans **Identité**, conserver séparément un logo, une palette, une typographie, une interface, un graphique ou une scène. La sélection sert de cahier de choix pour une future combinaison.

[Planche bureau](comparisons/planche-bureau.jpg) · [Planche mobile](comparisons/planche-mobile.jpg) · [Vues éclatées](comparisons/planche-eclatee.jpg)

## Comparaison argumentée

| Piste | Caractère et mise en scène | Usage pour l’analyse et compromis |
|---|---|---|
| [A · Atelier Racing](directions/A_atelier_racing/README.md) | Un carnet d’ingénieur où les reflets du graphite et les filets cuivrés révèlent le travail des pièces. | Distingue les analyses longues et les détails de fabrication. Réserver la sérif aux grands titres pour préserver la lecture des chiffres. |
| [B · Paddock Technique](directions/B_paddock_technique/README.md) | Un mur de chronométrage resserré autour du tour, avec un jaune signal réservé à la trace active. | Permet la comparaison rapide de séries simultanées. Sur petit écran, isoler un canal pour éviter la saturation visuelle. |
| [C · Héritage Compétition](directions/C_heritage_competition/README.md) | La mise en page reprend le rythme d’un programme de Grand Prix, entre vert anglais, dorure et papier crème. | Donne du caractère aux récits de course et aux comparaisons entre époques. Le décor patrimonial peut prendre le pas sur la précision d’une grille dense. |
| [D · Ligne Pure](directions/D_ligne_pure/README.md) | La lumière blanche découpe l’aluminium. Le silence autour des chiffres guide le regard vers une seule mesure. | Met en valeur la géométrie et les indicateurs clés sur mobile. La faible densité impose plus de défilement pour un examen détaillé. |
| [E · Impact Course](directions/E_impact_course/README.md) | Une diagonale tendue, des titres condensés et une carrosserie vermillon donnent au départ son intensité. | Accroche immédiatement le regard sur les moments décisifs. Limiter le rouge aux temps forts pour ne pas brouiller les alertes. |
| [F · Anatomie Mécanique](directions/F_anatomie_mecanique/README.md) | Les lignes de cote suivent la séparation des pièces et relient la mécanique aux mesures. | Rend le lien entre composant et signal concret dès la première interaction. Il faut une légende courte et stable lorsque plusieurs pièces se déplacent. |

Ces appréciations sont qualitatives. Aucune note n’est préremplie dans le laboratoire.

## Trois hybridations à essayer

1. **A + B**. Garder la couverture ivoire, le graphite et la hiérarchie éditoriale de A. Passer aux chiffres à chasse fixe et aux traces de B dans les panneaux d’analyse. Réserver le jaune à la série active.
2. **D + F**. Conserver l’espace et le cadrage d’entrée de D. Introduire les repères et la nomenclature de F quand la voiture commence à se décomposer. Employer l’orange uniquement pour la pièce sélectionnée.
3. **C + E**. Ancrer les archives dans la palette, le blason et les marges de C. Emprunter à E le titre condensé et la diagonale pour une séquence de course, puis revenir au calme du récit.

## Architecture et fabrication

- React, TypeScript et Vite gèrent la navigation par fragment, les fiches et les préférences. Chaque sous-dossier de directions contient sa propre composition Landing.tsx, son fichier direction.json et une fiche. Les [tokens](design-system/README.md) alimentent la scène et l’interface.
- Three.js est importé à la demande. Un seul rendu WebGL est actif. Les cartes utilisent des rendus locaux de la C01 sous Cycles. Les décors, les grilles, les monogrammes et les graphiques utilisent du CSS et du SVG. Les polices locales sont accompagnées de leurs licences.
- Le défilement natif pilote une progression absolue entre 0 et 1. Chaque sous-ensemble possède une position de repos et un déplacement propre. La projection des sommets échantillonnés définit le cadre. Les courbes de progression, la vue initiale, les matériaux et la lumière varient selon la lettre. Les commandes de rotation restent accessibles au clavier, au pointeur et au toucher.
- Un observateur de visibilité et un rendu à la demande limitent les images calculées. La préférence de mouvement réduit retire l’animation automatique et conserve le curseur. Si WebGL est indisponible, deux rendus fixes prennent le relais, avec bascule à mi-course. La rotation interactive nécessite WebGL.
- Le [script Blender](assets/blender/README.md) construit le nez et la carrosserie par sections, les roues par révolution, les ailes par profils et les liaisons par tirants. Le premier volume manquait de profondeur au niveau des pontons et du cockpit. Le second contrôle a révélé des culasses traversant le capot. Elles ont été resserrées et abaissées. La dernière correction réduit le biseau des miroirs pour supprimer les arêtes nulles. Les affiches de galerie ont été produites avant cette dernière microcorrection.
- [Source active](assets/blender/C01.blend) et [export actif](assets/models/C01.glb). Les variantes v1 gardent l’état précédent. Dimensions modélisées de 5,3121 × 2,052 × 1,0127 m, 17 pivots et 67 252 triangles avant et après [réimport](comparisons/geometry.json). Le [GLB](comparisons/model.json) contient huit matériaux, 71 appels de dessin estimés et pèse 1 507 564 octets. L’animation est calculée dans l’application.

## Compétences locales mobilisées

| Skill | Application concrète |
|---|---|
| blender-skills, module vehicle-artist | Empattement, symétrie, séparation fonctionnelle et exécution Blender en arrière-plan. |
| 3d-geometry-architect | Sections paramétriques, contrôle du volume et audit de la géométrie GLB. |
| 3d-studio-pro | Diagnostic Blender, studio Cycles, contrôle de silhouette, vérification après réimport. |
| 3d-color-director | Affectation par pièce, conversions sRGB et linéaire, comparaison en niveaux de gris. |
| web3darchitect | Diagnostic WebGL 2, profil de poids et de géométrie, affichage de secours et cycle de vie du rendu. |
| motioncraft | Défilement réversible, progressions par direction, mouvement réduit et vérifications dans Chrome. |

Le catalogue local ne proposait pas de skill nommé identity-lab. La marque, les compositions UI et les graphes de démonstration ont été conçus pour le brief. Les outils de conception de tableaux de bord et de publication ne sont pas intervenus.

## Contrôles effectués

- Node 26.13.0, npm 11.20.0 et Blender 5.2.3. Installation, vérification TypeScript et compilation Vite réussies. Vite avertit que les directives « use client » de Lucide peuvent être ignorées dans ce bundle purement client. Le module 3D différé représente environ 158 ko gzip hors modèle.
- [Parcours Chrome](comparisons/tests.json) dans une session isolée. Test des boutons, notes, commentaires, filtres, favoris et export, des six scènes, du clavier, du défilement dans les deux sens, de la restauration de contexte et de l’absence de WebGL. Aucune erreur de page, alerte de console ou ressource HTTP en échec dans le dernier parcours.
- Inspection visuelle des trois planches, de la grille, des fiches de contrôle et des rendus Blender. Cadrages principaux de 1 440 × 940 et 390 × 844. Contrôles complémentaires de largeur à 320, 768, 1 024 et 1 366 px sur la grille et B/F. Correction des espaces de titre mobiles, de l’exposition de D et de la libération des ressources lors d’une perte WebGL.
- Le test de retour mesure les composantes RVB des captures et la valeur exacte du curseur. Des essais précédents ont montré de faibles variations de composition GPU sur E et F. Le seuil accepté est de 1 sur 255 sur moins de 0,1 % des composantes. Lors du dernier passage, les six comparaisons ont donné zéro écart.
- [Mesure locale](comparisons/performance.json) sur le build, Chrome sans interface, Intel Arc via ANGLE, scène A à 1 366 × 768. Sur 120 intervalles requestAnimationFrame pendant un aller-retour programmé, médiane de 8,3 ms et 95e centile de 8,4 ms. Cette mesure décrit la cadence des rappels du navigateur. Elle ne mesure pas directement les images 3D présentées par le GPU.

## Limites et suite

La C01 est une création stylisée. Les organes internes sont simplifiés. Le modèle n’est ni une reconstruction homologuée ni une géométrie d’usinage. L’[audit de maillage](comparisons/audit.json) reste au statut needs-work avec 30 alertes majeures et aucun blocage. Il relève notamment des sommets coïncidents aux séparations de surfaces et des intersections entre éléments joints. Les pièces peuvent se masquer selon l’angle choisi. Les textures photographiques et les données de compétition réelles sont absentes.

Les appareils mobiles physiques, Safari, Firefox et les lecteurs d’écran n’ont pas été testés. Les prochaines vérifications utiles seraient une séance de choix sur téléphone réel, puis un essai d’hybridation des éléments retenus et un contrôle de lisibilité avec des relevés fictifs plus denses. Aucune direction n’a été retenue d’office.


