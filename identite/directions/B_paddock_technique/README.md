# B — Paddock Technique

Un mur de chronométrage resserré autour du tour, avec un jaune signal réservé à la trace active.

[Ouvrir la piste locale](http://127.0.0.1:5173/#B) · [Bureau](../../comparisons/B-bureau.png) · [Mobile](../../comparisons/B-mobile.png) · [Éclaté](../../comparisons/B-eclatee.png)

## Identité

Un C découpé en deux plans et une capitale inclinée. La chasse fixe sert au chronomètre. Archivo donne le ton des titres et IBM Plex Mono compose le texte courant. [Monogramme vectoriel](../../assets/logos/B.svg).

| Rôle | sRGB |
|---|---|
| Fond | #101316 |
| Texte | #f2f4ee |
| Accent | #daff28 |
| Complément | #626a70 |

## Scène et interaction

Profil presque orthogonal, caisse acier, contre-jour froid et bande jaune aux points de lecture. Le chronomètre reste à proximité de la commande et la grande courbe devient lisible dans la fiche.

Aire jaune sous une trace brisée. Le fond quadrillé suggère la régularité des relevés. La mesure « ouverture des gaz » est fictive, exprimée en %.

## Arbitrage

Permet la comparaison rapide de séries simultanées. Sur petit écran, isoler un canal pour éviter la saturation visuelle.

## Fichiers

`Landing.tsx` définit la composition. `direction.json` fournit les valeurs utilisées par React, Three.js et le script de rendu Blender. Le sélecteur `.B` isole les styles dans les feuilles partagées du laboratoire.

