# Validation de la version publiée

La version en ligne sur https://dakarioo.github.io/CORDE/ est le commit `4fa65e7`. L'intégration et la relecture du site public portent sur lui. Les 302 essais lancés depuis ce poste contre le site public datent du commit `064aeda` ; les suivants ne modifient que la publication, pas l'application. Un build local réussi n'a jamais été pris pour une preuve de publication.

## Résultats

| Domaine | Contrôle | Résultat |
| --- | --- | --- |
| Python | Tests du moteur hors réseau | 375 sur 375 |
| Python | Analyse statique et mise en forme | Aucune remarque |
| TypeScript | Vérification des types | Aucune erreur |
| React | Tests unitaires, de pages et de publication | 178 sur 178 sur ce poste ; 175 en intégration, où les 3 tests sur données réelles sont sautés |
| Contrats | Types du site conformes à ceux du moteur | À jour |
| Dépendances | Vulnérabilités connues, production | 0 |
| Navigateurs, intégration | Chrome, Firefox et WebKit, sans carte graphique | 294 réussis, 8 sautés |
| Navigateurs, site public | Les mêmes essais, depuis ce poste | 302 sur 302 |
| Accessibilité | axe, quatre formats | 0 défaut |
| Artefact | Contrôle fichier par fichier | 553 fichiers conformes |
| Site public | Comparaison octet par octet | 552 fichiers identiques |
| Site public | Essais de Chrome rejoués par le workflow | 40 sur 40 |
| Site public | Reprise du code de la version en ligne dans un nouveau build | 29 fichiers repris, artefact conforme |
| Données | Construction avec des données réelles | Refusée, comme attendu |
| Workflow | [Publication complète](https://github.com/Dakarioo/CORDE/actions/runs/52390506167) | Réussie |

Les huit essais sautés sont ceux de la scène 3D sous Firefox, faute de WebGL sur la machine d'intégration. Ils réussissent sur ce poste.

Le fichier `.nojekyll` explique l'écart de 553 à 552 : l'action officielle n'envoie pas les fichiers qui commencent par un point.

## Vérifications à l'adresse publique

| Demande | Réponse |
| --- | --- |
| `/CORDE/` | 200 |
| `/CORDE/telemetrie/` | 200 |
| `/CORDE/paddock?saison=2042` | 301 vers `/CORDE/paddock/?saison=2042` |
| `/CORDE/adresse-inconnue` | 404, page d'erreur de CORDE |
| `/CORDE/data/v1/manifest.json` | 404 |
| `/CORDE/data/local/manifest.json` | 404 |
| `/CORDE/.env` | 404 |
| `http://dakarioo.github.io/CORDE/` | 301 vers HTTPS |

La console du navigateur ne montre aucune erreur sur les huit vues capturées. Elle affiche un avertissement sur l'accueil : React Three Fiber emploie une horloge que Three.js remplacera dans une version future. Sans effet aujourd'hui.

## Critères d'acceptation

| Critère de la spécification | État |
| --- | --- |
| Démonstration accessible au public | Rempli |
| Adresse GitHub Pages fonctionnelle | Rempli |
| Décomposition 3D au défilement | Rempli, trois moteurs |
| Pages d'analyse opérationnelles | Rempli |
| Comparateurs cohérents | Rempli, concordance testée avec le moteur |
| Données simulées identifiées | Rempli, étiquette sur chaque page |
| Aucune donnée réelle non autorisée dans le site | Rempli |
| Liens directs | Rempli, 55 adresses |
| Tests existants valides | Rempli |
| Affichage adaptable | Rempli sur huit configurations simulées |
| Performance mesurée | Rempli |
| Erreurs critiques corrigées | Rempli |
| README professionnel | Rempli |
| Étude de cas Pliodo | Remplie |
| Changements poussés sur `main` | Rempli |
| Aucun assistant désigné comme coauteur | Rempli |

## Incidents pendant la mise en ligne

| Publication | Résultat | Cause | Suite |
| --- | --- | --- | --- |
| [52378671319](https://github.com/Dakarioo/CORDE/actions/runs/52378671319) | Arrêtée avant l'envoi | Firefox n'a pas de WebGL sur la machine d'intégration | Essais 3D sautés dans ce seul cas |
| [52379997459](https://github.com/Dakarioo/CORDE/actions/runs/52379997459) | En ligne, vérification en échec | Un essai attendait le texte « Not Found », absent en HTTP/2 | Essai corrigé |
| [52384177589](https://github.com/Dakarioo/CORDE/actions/runs/52384177589) | Réussie de bout en bout | | |
| [52385952742](https://github.com/Dakarioo/CORDE/actions/runs/52385952742) | Refusée à la première étape | Essai volontaire avec un commit étranger à `main` | |
| [52387720593](https://github.com/Dakarioo/CORDE/actions/runs/52387720593) | En ligne, vérification en échec | Retour arrière volontaire vers `0039726` ; une ancienne page encore en cache demandait des fichiers supprimés | Code des deux versions précédentes gardé en ligne |
| [52389399689](https://github.com/Dakarioo/CORDE/actions/runs/52389399689) | En ligne, vérification en échec | Rétablissement de la version courante ; une page est restée quelques secondes dans l'ancienne version | Nouvelle lecture des fichiers différents pendant trois minutes |
| [52389869519](https://github.com/Dakarioo/CORDE/actions/runs/52389869519) | Réussie de bout en bout | | |
| [52390506167](https://github.com/Dakarioo/CORDE/actions/runs/52390506167) | Réussie de bout en bout | Version en ligne | |

La première montre que rien ne part tant qu'un contrôle échoue. Les trois échecs en ligne viennent du vrai site, et un serveur local ne les aurait pas révélés. Deux tenaient à la vérification elle-même. Celui du retour arrière pouvait laisser un visiteur devant une page vide ; il est corrigé.

## Essais non réalisés

- iPhone, iPad et téléphone Android physiques.
- Safari sur un Mac.
- Lecteur d'écran.
- Retour arrière refait après la correction : la reprise du code est prouvée par un build, pas par une seconde publication d'une version antérieure.
- Forte affluence : GitHub Pages limite un site à environ 100 Go par mois, soit près de 95 000 visites complètes de l'accueil.
