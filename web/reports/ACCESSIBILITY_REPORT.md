# Accessibilité

L'objectif est le niveau AA des WCAG 2.2. Les contrôles automatiques ne trouvent plus aucun défaut sur les 23 adresses testées, au format ordinateur et au format téléphone. Ils ne prouvent pas une conformité complète : aucun lecteur d'écran n'a été utilisé.

## Contrôles automatiques

La bibliothèque axe analyse chaque page construite, dans Chrome, avec les règles WCAG 2.0, 2.1 et 2.2 de niveaux A et AA et ses bonnes pratiques. Elle s'exécute à chaque envoi.

| Défaut trouvé pendant la phase | Correction |
| --- | --- |
| Titres de graphiques qui sautaient un niveau sur dix adresses | Le niveau dépend maintenant de la place du graphique dans la page |
| Lien « Aux données » sans nom sur téléphone | Nom ajouté |
| Page sans titre principal quand toutes ses données échouent | Le message d'échec devient ce titre |

## Clavier

- Un lien « Aller au contenu » apparaît à la première tabulation.
- Le focus passe au contenu après un changement de page.
- Le menu du téléphone se ferme avec Échap et rend le focus à son bouton.
- Chaque courbe se parcourt aux flèches, et la valeur est annoncée en toutes lettres.
- Le bouton « Suite » du récit garde le focus d'un chapitre au suivant.

Tous ces points ont un test. Le contour de focus reprend le bleu de la marque, à 2 px.

## Contrastes

| Texte ou tracé | Fond | Rapport |
| --- | --- | ---: |
| Encre | Blanc froid | 16,2 |
| Texte secondaire | Blanc froid | 6,1 |
| Texte secondaire | Bandeau d'avertissement | 5,7 |
| Bleu | Blanc | 7,0 |
| Gris du second sujet | Blanc | 4,5 |
| Gomme tendre, teinte la plus claire | Blanc | 2,0 |

La dernière ligne reste sous le seuil de 3 demandé aux éléments graphiques. La lettre de la gomme est imprimée en foncé dans le relais et la valeur figure dans le tableau : la teinte n'est jamais seule à porter l'information.

## Équivalents

| Contenu | Équivalent |
| --- | --- |
| Graphique | Tableau des mêmes valeurs, sous chaque graphique |
| Scène 3D | Texte et liens en HTML, puis images décrites si la 3D manque |
| Couleur d'un pilote | Trait plein ou pointillé, et nom |
| Gain ou perte | Signe et position |

## Mouvement et attente

Le réglage « réduire les animations » du système est respecté partout, comme l'explique [ANIMATION_SYSTEM.md](ANIMATION_SYSTEM.md). Les lectures de données et les échecs sont annoncés aux technologies d'assistance.

## Formats vérifiés

Les 23 adresses ont été ouvertes en 1440 × 900, 1180 × 720, 834 × 1112 et au format d'un Pixel 7. Aucune ne déborde en largeur.

## Reste à faire

- Un essai avec NVDA ou VoiceOver.
- Un essai sur un téléphone et une tablette physiques.
- Une relecture humaine du texte des volets « Méthode » par une personne qui ne connaît pas le projet.
