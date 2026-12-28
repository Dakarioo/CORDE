# Système visuel

Les six fichiers `directions/*/direction.json` font autorité. La feuille tokens.css donne une copie des variables de phase 00 pour l’expérimentation. L’application crée les variables à partir des JSON dans src/data.ts. Elle n’importe pas la copie.

| Champ | Usage |
|---|---|
| colors | Couleurs sRGB dans l’ordre fond, texte, accent, complément. Le complément est décoratif. |
| display, font | Famille de titre et de texte, livrées en WOFF2 latin dans assets/fonts avec leurs licences. |
| livery | Peinture, filet, marquage, jante. Les quatre matériaux sont distincts du carbone, du slick, du métal et des creux. |
| camera | Position initiale en mètres dans Blender, Z vertical. Three.js convertit l’axe vertical en Y et ajuste le cadre à chaque pose. |
| metal, rough | Facteurs de métal et de rugosité de la peinture dans l’intervalle 0 à 1. Les couleurs de base sont converties de sRGB vers le linéaire par le script Blender et par Three.js. |
| radius, duration | Rayon en pixels et durée de référence en millisecondes. Le défilement garde sa progression propre. |
| values | Dix relevés fictifs par direction, sans lien avec une équipe ou une session réelle. |

Les monogrammes sont des SVG en currentColor. Le nom CORDE est composé en texte dans chaque page. Les six pistes partagent les commandes du laboratoire pour conserver des repères communs. Les glyphes d’interface proviennent de Lucide.
