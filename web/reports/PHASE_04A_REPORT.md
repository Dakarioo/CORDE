# Phase 04A : fondation et expérience 3D

La fondation est validée. L'application démarre, suit l'identité et raconte la monoplace au rythme du défilement, avec une version complète pour les visiteurs sans 3D.

## Livré

| Domaine | Contenu |
| --- | --- |
| Socle | React 19, TypeScript 7 strict, Vite 8, React Router 8 |
| 3D | Three.js, React Three Fiber, Drei, GSAP et ScrollTrigger |
| Identité | Jetons, typographies, composants et cadre des graphiques |
| Modèle | C-01 en 26 pièces, 563 Ko |
| Récit | Onze chapitres, vingt plans de caméra, cinq liens vers les données et un vers le Paddock |
| Replis | Onze images fixes, mode pas à pas, reprise après une perte de contexte |

D3 a été préféré à ECharts. Le site a besoin de formes propres à CORDE, et les modules utilisés pèsent peu.

## Critères d'acceptation

| Critère | Résultat | Preuve |
| --- | --- | --- |
| Lancement local sans erreur | Atteint | Aucune erreur de console sur 23 adresses |
| Identité respectée | Atteint | `identity.test.ts` et relecture des captures |
| Vraie scène 3D, pièces séparées | Atteint | 26 pièces, contrôle du modèle livré |
| Animation liée au défilement | Atteint | Progression lue sur la position réelle |
| Réversible, sans saut | Atteint | Même progression et même image à l'aller et au retour |
| Pas de rechargement du modèle | Atteint | Une requête pendant tout le parcours |
| Redimensionnement et mobile | Atteint | Tests aux deux formats |
| Mouvements réduits et absence de WebGL | Atteint | Tests dédiés |
| Pas d'animation permanente | Atteint | Aucun appel de dessin au repos |
| Accès direct aux données | Atteint | Un clic depuis le premier écran |
| Sous-chemin `/CORDE/` | Atteint | Serveur de test imitant GitHub Pages |

## Validation intermédiaire

Le récit a été ouvert et relu dans Chrome avant d'engager la Phase 04B : ordinateur, téléphone, sans WebGL et mouvements réduits. Deux défauts ont été corrigés à cette étape. Le focus du clavier se perdait à chaque chapitre, et les bords des images de repli se voyaient sur le fond.

## Détails

[Identité](DESIGN_INTEGRATION.md) · [Expérience 3D](3D_EXPERIENCE_REPORT.md) · [Animation](ANIMATION_SYSTEM.md) · [Performance](PERFORMANCE_REPORT.md)
