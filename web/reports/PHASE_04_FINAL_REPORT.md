# Phase 04 : bilan

## En bref

CORDE a maintenant son site. Il ouvre sur une monoplace en 3D qui se démonte au défilement, puis mène à neuf rubriques d'analyse reliées au moteur Python. Il fonctionne sur ordinateur et au format téléphone, au clavier, sans WebGL et avec des animations réduites.

| Contrôle | Résultat |
| --- | ---: |
| Tests unitaires et de pages | 149 sur 149 |
| Tests dans Chrome, quatre formats | 123 sur 123 |
| Tests du moteur Python, relancés | 374 sur 374 |
| Défauts d'accessibilité relevés par axe | 0 |
| Fichiers réels conformes à leur contrat | 2 048 sur 2 048 |

Verdict : phase validée. Aucune donnée réelle n'est en ligne ni dans le dépôt, et GitHub Pages reste inactif. Deux points demandent encore un essai humain : un téléphone physique et un lecteur d'écran.

## 1. Identité réutilisée

La direction « Ligne Pure » : quatre couleurs, deux polices, le monogramme, la livrée de la C-01, le bandeau de séquence et le point bleu des titres. Un test compare le site aux fichiers d'origine. [Détail](DESIGN_INTEGRATION.md)

## 2. Éléments 3D

Un modèle de 26 pièces et 99 316 triangles, dérivé par script de la C-01 originale, et onze images fixes prises dans la même scène. [Détail](3D_EXPERIENCE_REPORT.md)

## 3. Composants

Huit formes de graphique, un cadre commun qui impose source et méthode, une carte de circuit, un tableau, des sélecteurs, des onglets, des avertissements et un bloc qui isole les pannes. [Détail](VISUALIZATION_CATALOG.md)

## 4. Pages fonctionnelles

Accueil, Paddock, Grands Prix, Pilotes, Duel, Écuries, Télémétrie, Stratégies, Histoire et Méthode, avec une fiche par pilote, par écurie et par course. [Détail](PHASE_04B_REPORT.md)

## 5. Contrats JSON

Les 26 contrats de la version 1.2.0 sont typés et validés avant affichage. [Détail](DATA_INTEGRATION_REPORT.md)

## 6. Interactions

Décomposition au défilement, curseur commun à cinq canaux, lecture du tour, comparaison de deux sujets, recherche sans accents, sélections enregistrées dans l'adresse.

## 7. Tests

| Famille | Nombre | Portée |
| --- | ---: | --- |
| Unitaires et pages | 146 | Identité, contrats, comparateurs, mise en scène, pages, pannes, publication |
| Données réelles du poste | 3 | Contrats, duels, écarts de télémétrie |
| Chrome | 123 | Pages sur quatre formats, sous-chemin, récit, clavier, replis |

L'intégration GitHub exécute tout, sauf les trois tests sur données réelles. Ses machines n'ont pas de carte graphique : les tests du récit y passent en rendu logiciel.

## 8. Problèmes rencontrés

- La recherche perdait des lettres en frappe rapide. Un test l'a révélé.
- Les pages bougeaient au chargement, et leurs fichiers se lisaient l'un après l'autre. Les mesures l'ont montré.
- L'ajout du workflow du site a fait échouer deux tests du moteur, qui contrôlent tous les workflows. L'un a mené à une correction du workflow. L'autre énumère les fichiers attendus : le nouveau nom y a été ajouté. C'est le seul changement dans `data-engine/`, et il ne touche pas au moteur.

## 9. Limites

- Aucun appareil mobile réel, ni Firefox, ni Safari, ni lecteur d'écran n'a été utilisé.
- L'écart entre deux tours reste une estimation. L'allègement des tracés y ajoute jusqu'à 107 ms au pire point observé.
- Une adresse à paramètre répond avec un statut 404 sur GitHub Pages avant de s'afficher.
- Les temps de chargement viennent d'un réseau simulé.

## 10. Améliorations possibles

- Alléger les 321 Ko de code 3D en remplaçant l'environnement de Drei.
- Ajouter une image de partage par page.
- Proposer une version anglaise, utile à un portfolio.

## 11. Risques de publication

Les deux fournisseurs n'ont pas autorisé la redistribution. Le build publié refuse donc de se construire. Le pipeline actuel ne prépare que les données : il faudra y joindre le site avant toute activation. [Détail](GITHUB_PAGES_READINESS.md)

## 12. Préparation de la Phase 05

| Ordre | Action | Qui décide |
| ---: | --- | --- |
| 1 | Mettre en ligne la démonstration, ou attendre | Propriétaire du dépôt |
| 2 | Écrire aux fournisseurs et consigner leur réponse | Propriétaire du dépôt |
| 3 | Réunir site et données dans un même envoi | Développement |
| 4 | Essayer sur téléphone, tablette et lecteur d'écran | Développement et relecteur |
| 5 | Mesurer l'adresse publique | Développement |

## Démarrer

```powershell
cd "C:\Users\anton\Desktop\Data_projets\CORDE\web"
npm install
npm run dev          # démonstration, http://127.0.0.1:5180/CORDE/
npm run dev:local    # données réelles, sur ce poste seulement
```

## Commits

| Commit | Contenu |
| --- | --- |
| `0c695d5` | `feat(web): establish CORDE frontend architecture` |
| `a5ebf9b` | `feat(data): add a synthetic demonstration championship` |
| `7060db2` | `feat(3d): implement scroll-driven race car breakdown` |
| `5d920d8` | `feat(data-viz): integrate race analytics and telemetry comparisons` |
| `5ad5ca1` | `test(web): validate analytical contracts, pages and browser behaviour` |
| `b1dbfad` | `ci(web): verify the site without publishing it` |
| `5840913` | `fix(data-viz): show the trace reduction error under the lap delta` |
| `4891f54` | `ci(web): pass the shard through the environment and declare the workflow` |

Le commit suivant contient ces rapports. Tous portent l'identité Git du propriétaire et ont été poussés sur `main` sans forcer.

## Tous les rapports

[Audit](PHASE_04_INITIAL_AUDIT.md) · [Phase 04A](PHASE_04A_REPORT.md) · [Phase 04B](PHASE_04B_REPORT.md) · [Identité](DESIGN_INTEGRATION.md) · [3D](3D_EXPERIENCE_REPORT.md) · [Animation](ANIMATION_SYSTEM.md) · [Données](DATA_INTEGRATION_REPORT.md) · [Visualisations](VISUALIZATION_CATALOG.md) · [Accessibilité](ACCESSIBILITY_REPORT.md) · [Performance](PERFORMANCE_REPORT.md) · [GitHub Pages](GITHUB_PAGES_READINESS.md)
