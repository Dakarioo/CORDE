# Essais sur plusieurs navigateurs

Le site a été parcouru avec les trois moteurs du marché, en huit configurations. Les 302 essais réussissent contre l'adresse publique, depuis ce poste. En intégration, 294 réussissent et 8 sont sautés, pour la raison expliquée plus bas.

## Moteurs et formats

| Projet | Moteur | Format | Essais |
| --- | --- | --- | ---: |
| Ordinateur | Chrome | 1440 × 900 | 58 |
| Portable | Chrome | 1180 × 720 | 24 |
| Tablette | Chrome, tactile | 834 × 1112 | 24 |
| Téléphone | Chrome, profil Pixel 7 | 412 × 839 | 35 |
| Ordinateur | Firefox | 1440 × 900 | 51 |
| Ordinateur | WebKit | 1440 × 900 | 51 |
| iPhone | WebKit, profil iPhone 15 | 393 × 659 | 35 |
| iPad | WebKit, profil iPad Pro 11 | 834 × 1194 | 24 |
| Total | | | 302 |

## Ce que les essais couvrent

- Les 23 adresses testées : contenu, largeur, erreurs de console, requêtes en échec, règles axe sous Chrome.
- La navigation : liens, historique, actualisation, adresses partagées avec leurs paramètres, page 404.
- Les graphiques : curseurs synchronisés, clavier, recherche, filtres, tableaux.
- Le récit 3D : défilement aller et retour, réglette, changement de taille, panne du modèle, perte de la carte graphique, absence de WebGL, mouvement réduit.
- La republication du site pendant une visite.

## Différences trouvées

| Moteur | Constat | Réponse |
| --- | --- | --- |
| WebKit | Le moteur de test 2413 plante pendant le fondu entre deux pages, au format téléphone, si la page contient des graphiques | Fondus retirés sur WebKit ; la page change sans animation |
| WebKit | La touche Tab ignore les liens par défaut, réglage habituel de Safari | Aucune ; comportement choisi par l'utilisateur |
| Firefox | Pas de WebGL sur la machine d'intégration, qui n'a pas de carte graphique | Les huit essais 3D y sont sautés, et exécutés sur ce poste |
| Tous | Sur le site public, la console écrit « 404 () » au lieu de « 404 (Not Found) » pour une page absente | Essai corrigé ; aucun effet pour le visiteur |

Le rendu de l'accueil a été comparé à l'œil dans Chrome, Firefox et WebKit : aucune différence visible.

## Ce qui n'a pas été essayé

WebKit automatisé n'est pas Safari. Il partage son moteur, pas ses réglages, son défilement tactile ni sa gestion de la mémoire.

| Essai restant | Ce qu'il faut regarder |
| --- | --- |
| iPhone physique, Safari | Fluidité du défilement, barre d'adresse qui se replie, mémoire après plusieurs visites |
| iPad physique | Décomposition au doigt, rotation de l'écran |
| Mac, Safari | Fondus absents, navigation au clavier |
| Téléphone Android d'entrée de gamme | Temps avant la voiture, finesse d'image réduite |
| Edge | Même moteur que Chrome, risque faible |

Procédure : ouvrir https://dakarioo.github.io/CORDE/, dérouler le récit deux fois dans chaque sens, tourner l'appareil, ouvrir la télémétrie et déplacer le doigt sur une courbe, puis revenir à l'accueil. Noter le modèle, la version du système et toute saccade.
