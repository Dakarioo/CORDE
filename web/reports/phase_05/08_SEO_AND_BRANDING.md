# Référencement et image

Seules trois pages demandent à être indexées : l'accueil, la méthode et les mentions. Les 52 autres affichent des résultats inventés et portent la consigne `noindex`. Un moteur de recherche ne doit pas présenter ces chiffres comme de vraies statistiques sportives.

## Métadonnées

| Élément | Contenu |
| --- | --- |
| Titre | Propre à chacune des 55 adresses, avec le nom du pilote, de l'écurie ou du Grand Prix |
| Description | Propre à chaque page, avec la mention « Championnat fictif de démonstration » |
| Langue | Français |
| Adresse canonique | Une par page, avec la barre finale servie par GitHub Pages |
| Open Graph | Titre, description, image, langue et texte de remplacement |
| Icônes | SVG pour les navigateurs, PNG de 180 pixels pour l'écran d'accueil d'un iPhone |
| Données structurées | Site et auteur, sur l'accueil |
| `sitemap.xml` | Les trois pages indexables |
| `robots.txt` | Lecture autorisée, pour que la consigne `noindex` soit lue |

Le fichier `robots.txt` d'un site de projet se trouve sous `/CORDE/`. Les robots ne lisent que celui de la racine du domaine : il a donc une valeur d'information. La consigne placée dans chaque page fait le travail.

## Image de partage

L'image de 1200 × 630 pixels montre la C-01 décomposée, le nom et la phrase de CORDE. Elle est photographiée dans la vraie scène par `npm run share`, et porte la mention « Démonstration sur un championnat fictif ». Elle pèse 58 Ko.

## Identité

La direction « Ligne Pure » n'a pas changé. Aucun fichier du dossier `identite/` n'a été modifié, et un test compare toujours le site aux fichiers d'origine.

## Signature

Le nom de l'auteur s'écrit `CAVORY--DUPUIS`, avec deux tirets. Il figure dans le pied de page, la page de mentions, les métadonnées et les données structurées. Il provient d'une seule constante, [site.ts](../../src/app/site.ts), et un test vérifie son orthographe. L'attribut `translate="no"` évite qu'un traducteur automatique le modifie.

## À faire par le propriétaire

- Renseigner la description, l'adresse du site et les thèmes du dépôt GitHub, vides aujourd'hui.
- Choisir une licence pour le code. Sans elle, le dépôt se lit mais ne se réutilise pas.
- Déclarer le site dans Google Search Console si le référencement compte.
