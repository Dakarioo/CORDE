# F — Anatomie Mécanique

Les lignes de cote suivent la séparation des pièces et relient la mécanique aux mesures.

[Ouvrir la piste locale](http://127.0.0.1:5173/#F) · [Bureau](../../comparisons/F-bureau.png) · [Mobile](../../comparisons/F-mobile.png) · [Éclaté](../../comparisons/F-eclatee.png)

## Identité

C hexagonal et ligne de cote. La nomenclature contrôle la mise en évidence de quatre familles. IBM Plex Mono donne le ton des titres et Manrope compose le texte courant. [Monogramme vectoriel](../../assets/logos/F.svg).

| Rôle | sRGB |
|---|---|
| Fond | #20354b |
| Texte | #eff4f2 |
| Accent | #ffa353 |
| Complément | #829bb0 |

## Scène et interaction

Métal satiné, projection haute et éclatement précoce pour lire le dessus du châssis. Le sélecteur passe sur deux colonnes. Un appui ouvre la vue éclatée et colore le groupe choisi.

Escalier de valeurs échantillonnées sur des guides horizontaux. La mesure « débattement avant » est fictive, exprimée en mm.

## Arbitrage

Rend le lien entre composant et signal concret dès la première interaction. Il faut une légende courte et stable lorsque plusieurs pièces se déplacent.

## Fichiers

`Landing.tsx` définit la composition. `direction.json` fournit les valeurs utilisées par React, Three.js et le script de rendu Blender. Le sélecteur `.F` isole les styles dans les feuilles partagées du laboratoire.

