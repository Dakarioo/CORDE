# Audit d'accessibilité

Le site a été contrôlé au regard des WCAG 2.2, niveau AA, par un outil automatique puis à la main. L'outil ne trouvait aucun défaut. L'examen manuel en a révélé trois, corrigés depuis. Aucune conformité complète n'est annoncée : un lecteur d'écran n'a pas encore été utilisé.

## Contrôles automatiques

La bibliothèque axe examine 23 adresses, dans Chrome, au format ordinateur, portable, tablette et téléphone. Elle applique les règles de niveaux A et AA des WCAG 2.0 à 2.2 et ses bonnes pratiques. Résultat : aucun défaut.

## Défauts trouvés à la main

| Critère | Défaut | Correction |
| --- | --- | --- |
| 1.4.10, redistribution | L'en-tête dépassait de 8 pixels à 320 pixels de large | Espacements réduits sur les écrans étroits |
| 1.4.12, espacement du texte | Le nom d'un sélecteur était coupé quand le lecteur espace les lettres | L'étiquette passe à la ligne |
| 1.4.1, usage de la couleur | Un lien dans une phrase ne se distinguait que par sa couleur | Lien souligné |

Chacun a maintenant un test, dans [a11y.spec.ts](../../tests/e2e/a11y.spec.ts).

## Points vérifiés

| Sujet | Résultat |
| --- | --- |
| Clavier | Menu, onglets, courbes, récit et sélecteurs utilisables sans souris |
| Focus | Visible et jamais caché par l'en-tête sur les pages testées |
| Ordre de lecture | Le focus passe au contenu après un changement de page |
| Mouvement réduit | Le récit avance pas à pas, les fondus disparaissent |
| Absence de 3D | Onze images décrites racontent la même histoire |
| Graphiques | Un tableau des mêmes valeurs accompagne chacun |
| Pannes | Annoncées, avec un bouton pour réessayer |
| Langue et titres | Page en français, un titre principal et un titre d'onglet par adresse |

## Contrastes

Les couleurs de l'identité n'ont pas changé. Les rapports relevés en [phase 04](../ACCESSIBILITY_REPORT.md) restent valables : 16,2 pour le texte, 6,1 pour le texte secondaire. La teinte de la gomme tendre reste à 2,0, sous le seuil de 3 demandé aux éléments graphiques. Une lettre et un tableau portent la même information.

## Ce qui manque

| Essai | Raison |
| --- | --- |
| NVDA, JAWS ou VoiceOver | Demande une écoute humaine |
| Zoom du navigateur et loupe sur un appareil tactile | Aucun appareil disponible |
| Avis d'une personne concernée | Hors de portée d'un contrôle interne |

Ces essais sont à faire avant toute déclaration de conformité.
