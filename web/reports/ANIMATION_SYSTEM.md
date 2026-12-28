# Système d'animation

Une règle gouverne tout le mouvement du site : il doit relier deux états ou montrer où l'on se trouve. Rien ne bouge en boucle, sauf le filet d'attente pendant une lecture de données.

## Le récit d'ouverture

La mise en scène tient dans [choreography.ts](../src/experiences/motorsport-3d/choreography.ts). Chaque fonction reçoit la progression `p`, entre 0 et 1, et rend une position, un cadrage ou une opacité. Aucune ne garde de mémoire. La même progression donne donc toujours la même image, dans les deux sens.

| Couche | Fichier | Rôle |
| --- | --- | --- |
| Défilement | `scrollLink.ts` | Lit la position réelle avec ScrollTrigger |
| Progression | `progress.ts` | La transmet sans provoquer de rendu React |
| Mise en scène | `choreography.ts` | Calcule pièces, caméra, repères, textes |
| Rendu | `Stage.tsx` | Applique ces valeurs à Three.js |
| Interface | `Experience.tsx` | Affiche le chapitre et les commandes |

La page n'est ni épinglée ni ralentie. ScrollTrigger ajoute une demi-seconde d'inertie à l'image, pas au défilement.

### Décomposition

Chaque pièce a un déplacement et une fenêtre de temps. Ce qui bloque une pièce part avant elle : les roues, puis les freins, les suspensions, le museau, le capot, et enfin le moteur et la boîte. La recomposition suit le même chemin à l'envers.

### Caméra

Vingt plans se succèdent. Chacun est atteint à vitesse nulle, et les changements de cadre suivent une progression géométrique, ce qui rend le zoom régulier. La souris fait pivoter la vue de deux degrés et demi au plus.

## Les autres mouvements

| Mouvement | Durée | Raison |
| --- | --- | --- |
| Montée de la lumière à l'arrivée | 1,9 s, une fois | Présenter la voiture |
| Apparition de la scène | 860 ms, durée de l'identité | Remplacer le message d'attente |
| Changement de texte d'un chapitre | 0,4 s | Marquer le passage |
| Transition entre deux pages | Native au navigateur, si disponible | Garder le repère de l'en-tête |
| Curseur de télémétrie | Immédiat | Lire une valeur |
| Lecture du tour | Sept fois la vitesse réelle, à la demande | Voir où les deux tours diffèrent |

## Mouvements réduits

Quand le système demande moins de mouvement, le récit devient une suite de chapitres commandés par deux boutons. La section ne mesure plus que la hauteur de l'écran, la lumière est posée d'emblée et les transitions deviennent instantanées. Un test vérifie qu'aucune animation ne tourne dans ce mode.

## Ce que les tests garantissent

| Exigence | Preuve |
| --- | --- |
| Réversible | La progression, les étiquettes et l'image sont comparées à l'aller et au retour, sur cinq positions |
| Sans saut | Parcours par petits pas : aucune pièce ni caméra ne dépasse un déplacement borné |
| Sans rechargement | Une seule requête pour le modèle pendant tout le parcours |
| Sans boucle permanente | Le nombre d'appels de dessin n'augmente plus au repos |
| Clavier | Le bouton « Suite » garde le focus d'un chapitre à l'autre |

Un défaut réel a été trouvé par ce dernier test : les boutons étaient recréés à chaque chapitre et le focus disparaissait. Ils ont été sortis du bloc animé.

La comparaison d'images masque les étiquettes, car Chrome lisse leur texte différemment d'une fois à l'autre. Leur position est comparée en valeur exacte.
