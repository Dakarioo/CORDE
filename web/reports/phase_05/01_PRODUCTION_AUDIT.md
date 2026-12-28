# Audit de préproduction

Cet audit a été fait avant toute modification, sur le commit `eb71102`, dernier de la phase 04. La seconde colonne d'état donne la situation à la fin de la phase 05.

## État de référence

| Contrôle | Résultat au départ |
| --- | --- |
| Branche et dépôt distant | `main`, sans écart avec `origin/main`, aucune modification en attente |
| Moteur Python | Tous les tests passent, ruff sans remarque |
| Tests unitaires du site | 149 sur 149 |
| Mise en forme et contrats | Conformes |
| Dépendances de production | Aucune vulnérabilité signalée par npm |
| Secrets | Aucun dans les fichiers ni dans l'historique |
| GitHub Pages | Inactif, l'adresse publique répondait 404 |

## Matrice de conformité

| Point contrôlé | Au départ | Constat | À la fin |
| --- | --- | --- | --- |
| Structure du dépôt | Conforme | Identité, moteur et site séparés | Conforme |
| État Git | Conforme | Identité du propriétaire, aucune signature d'assistant | Conforme |
| Dépendances | À améliorer | Drei pesait 68 Ko compressés pour deux composants | Conforme |
| Configuration Vite | À améliorer | Les deux modes de développement partageaient un cache et se gênaient | Conforme |
| Routage | À améliorer | 44 adresses de fiches répondaient par un statut 404 | Conforme |
| Chemins des ressources | Conforme | Tout reste sous `/CORDE/` | Conforme |
| Workflows | Bloquant | Aucun ne publiait le site | Conforme |
| GitHub Pages | Bloquant | Non activé | Conforme, voir [02](02_GITHUB_PAGES_DEPLOYMENT.md) |
| Données réelles et démonstration | À améliorer | Séparées au build, mais sans contrôle du contenu livré | Conforme |
| Sécurité des fichiers suivis | À améliorer | Deux constats détaillés plus bas | Décision du propriétaire |
| Tests | À améliorer | Chrome seulement | Conforme, trois moteurs |
| Performances 3D | À améliorer | Modèle demandé après le code, 321 Ko de JavaScript | Conforme |
| Accessibilité | À améliorer | Aucun défaut selon axe, trois trouvés à la main | Conforme aux contrôles effectués |
| Métadonnées | À améliorer | Ni image de partage, ni adresse canonique, ni plan du site | Conforme |
| README et documentation | À améliorer | Page d'accueil centrée sur le laboratoire d'identité | Conforme |

Restent « non vérifiés » : un téléphone et une tablette physiques, Safari sur un appareil Apple, un lecteur d'écran.

## Constats sur les fichiers suivis

**Réponses réelles dans les tests du moteur.** Le dossier `data-engine/tests/fixtures/abu_dhabi_2026/` contient des réponses de Jolpica et d'OpenF1, réduites à cinq pilotes, pour 171 Ko. Elles sont publiques depuis la phase 01, avec leur licence (CC BY-NC-SA 4.0) et leur origine. Elles n'entrent pas dans le site. Elles n'ont pas été retirées, car les tests du moteur en dépendent et l'historique Git les garderait de toute façon. Leur maintien relève du propriétaire : le plus simple est de les citer dans la demande adressée aux fournisseurs.

**Chemins du poste de travail.** Des chemins complets figuraient dans le README, dans des rapports de phase et dans `identite/assets/blender/C01.blend`. Ils révèlent un nom de session Windows, sans donner d'accès. Le README et celui du site utilisent maintenant des chemins relatifs. Les rapports antérieurs et le dossier `identite/` restent intacts, comme demandé. Le site publié n'en contient aucun, et son contrôle les refuse.

## Compétences locales utilisées

| Compétence | Usage pendant cette phase |
| --- | --- |
| `web-security-compliance-guardian` | Relevé des risques avant publication, page de mentions |
| `reportwriter-pro` | Rédaction et contrôle des rapports |
| `web3darchitect`, `motioncraft` | Chargées en phase 04 ; leurs règles de mesure et de mouvement ont été suivies |

Un seul intervenant a modifié les fichiers.
