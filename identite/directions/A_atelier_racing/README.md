# A — Atelier Racing

Un carnet d’ingénieur où les reflets du graphite et les filets cuivrés révèlent le travail des pièces.

[Ouvrir la piste locale](http://127.0.0.1:5173/#A) · [Bureau](../../comparisons/A-bureau.png) · [Mobile](../../comparisons/A-mobile.png) · [Éclaté](../../comparisons/A-eclatee.png)

## Identité

Un C gravé dans un cercle fin. L’italique du titre distingue la notion de trajectoire. Bodoni Moda donne le ton des titres et Manrope compose le texte courant. [Monogramme vectoriel](../../assets/logos/A.svg).

| Rôle | sRGB |
|---|---|
| Fond | #e7dfd1 |
| Texte | #24211e |
| Accent | #994b26 |
| Complément | #b97950 |

## Scène et interaction

Studio chaud, lumière latérale sur le graphite. Les filets cuivre suivent l’aile avant, les pontons et les jantes. Le titre tient sur une ligne courte. La légende de figure disparaît et la voiture reste au centre.

Courbe adoucie à points, comme une planche de mesures. Les points indiquent les valeurs simulées. La mesure « vitesse en ligne droite » est fictive, exprimée en km/h.

## Arbitrage

Distingue les analyses longues et les détails de fabrication. Réserver la sérif aux grands titres pour préserver la lecture des chiffres.

## Fichiers

`Landing.tsx` définit la composition. `direction.json` fournit les valeurs utilisées par React, Three.js et le script de rendu Blender. Le sélecteur `.A` isole les styles dans les feuilles partagées du laboratoire.

