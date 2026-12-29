# Essais de la phase 05C

**Tous les essais exécutés réussissent. Trois vérifications n'ont pas pu l'être, parce qu'elles demandent la mise en ligne.** Elles sont listées à la fin.

Exécutés le 29 décembre 2026 sur le poste local (Windows 11), sauf mention contraire.

## Bilan

| Suite | Avant la phase | Après | Résultat |
| --- | ---: | ---: | --- |
| Moteur, hors réseau | 406 | 465 | Réussis |
| Moteur, réseau, essai F1DB | sans objet | 1 | Réussi, sur la dernière version réelle |
| Site, tests unitaires | 192 | 210 | Réussis |
| Site, navigateurs, démonstration | 302 | 302 | Réussis : Chrome, Firefox, WebKit |
| Site, navigateurs, données réelles F1DB | sans objet | 16 | Réussis : ordinateur et téléphone |

Les deux essais réseau de Jolpica et d'OpenF1 n'ont pas été relancés : ils n'ont pas changé, et la phase ne devait pas les solliciter. Sur GitHub, 3 des 210 tests unitaires du site sont ignorés, comme avant : ils lisent les exports présents sur le poste. Aucun test existant n'a été supprimé. Ceux qui affirmaient « rien n'est autorisé » vérifient désormais que seule F1DB l'est.

## Moteur

| Exigence | Preuve |
| --- | --- |
| Contrat et schéma F1DB | Colonne absente, type changé, valeur vidée, fichier manquant : arrêt |
| Téléchargement et version | Empreinte, version incomplète ou provisoire, archive remplacée |
| Correspondance | Identités prouvées ; ambiguïté signalée ; collision refusée |
| Résultats, points, classements | Égaux à ceux de Jolpica sur l'extrait 2025 et 2026 |
| Reproductibilité et répétition | Reconstruire ne change rien ; même version, aucune publication |
| Droits | Une licence n'ouvre que sa source ; texte modifié : arrêt ; catégorie non couverte : dehors |
| Provenance | Chaque export porte source, version, licence, adresse, date, modifications |
| Panne et régression | Version en service gardée ; courses perdues : refus |
| Nouveau Grand Prix, nouvelle version | Détectés ; retour arrière par version figée |

## Site

| Exigence | Preuve |
| --- | --- |
| Données F1DB valides, licence et provenance affichées | Essais réels |
| Données OpenF1 absentes | Pages Stratégies et Télémétrie annoncées comme non autorisées |
| Page vide ou hors ligne, saison sans course | Tests unitaires |
| Ancienne version des contrats | 1.0.0 à 1.3.0 acceptées, version majeure inconnue refusée |
| Aucun mélange entre données réelles et simulées | Refus à la construction et à l'inspection |
| Téléphone, accessibilité | Essais réels sur Pixel 7 simulé, contrôle axe |
| Artefact | 725 fichiers contrôlés |

## Tentatives de publication interdites

| Tentative | Réponse |
| --- | --- |
| Construire sans exports autorisés | Refus |
| Glisser des exports étiquetés Jolpica | Refus, fichier et source nommés |
| Glisser des exports étiquetés OpenF1 | Refus, fichier et source nommés |
| Inspecter un site réel comme s'il s'agissait de la démonstration | Refus |

Les trois premiers refus ont été obtenus deux fois : dans un clone local, puis dans l'intégration continue de GitHub.

## Défauts trouvés par les essais

| Défaut | Trouvé par | Correction |
| --- | --- | --- |
| `corde public` échoue sous Windows sans outils de développement | Clone neuf | Fuseaux horaires déclarés comme dépendance |
| Pages en erreur pour une saison sans course | Calendrier 2027 | Ces pages gardent la dernière saison courue |
| Zéro tour affiché pour cinq disqualifiés | Relecture des écarts | Case vide |
| Dictionnaire publié citant Jolpica pour des valeurs de F1DB | Inspection de l'artefact | Source corrigée, test ajouté |
| Essai réseau F1DB mal écrit | Première exécution | Corrigé, puis réussi |

## Performance

| Mesure | Valeur |
| --- | ---: |
| Chaîne complète depuis un clone, téléchargement compris | 42 s |
| Reconstruction hors ligne, puis exports | 8 s, puis 17 s |
| Construction du site | Moins de 5 s |
| Résultats d'une saison, compressés | 23 ko |

Ces durées viennent d'une seule exécution. La fluidité et le chargement de l'accueil n'ont pas été remesurés, car la scène 3D n'a pas changé.

## Non démontré

| Point | Raison |
| --- | --- |
| Workflow « Résultats historiques » sur GitHub | Demande la variable `CORDE_PAGES` |
| Dépôt de la Release `data-public` et site réel en ligne | Demandent l'accord du propriétaire |
| Exactitude des saisons 2010 à 2022 face à une seconde source | Jolpica n'est pas chargée sur ces années |
