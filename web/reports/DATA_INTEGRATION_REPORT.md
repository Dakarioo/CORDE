# Intégration des données

Le site lit des fichiers JSON produits par le moteur Python. Le navigateur n'exécute jamais Python et ne recalcule aucune statistique complexe. Ce rapport décrit les modes de données, la lecture des contrats et les contrôles de concordance.

## Deux modes, et un troisième en attente

| Mode | Commande | Données | Où elles se trouvent |
| --- | --- | --- | --- |
| Démonstration | `npm run dev`, `npm run build` | Championnat fictif de 2041 à 2043 | `public/data/demo/v1`, dans le dépôt |
| Local analytique | `npm run dev:local` | Exports réels, 91 Grands Prix de 2023 à 2026 | `data-engine/publication`, hors du dépôt |
| Publié | `npm run build -- --mode published` | Exports réels en ligne | Refusé tant que les droits ne sont pas établis |

Une étiquette visible sur chaque page dit de quel mode il s'agit. En démonstration, le pied de page rappelle que tout est inventé.

## Aucune donnée réelle en ligne

Quatre barrières se complètent.

1. Le mode local lit les fichiers à leur emplacement, par le serveur de développement. Rien n'est copié dans `public/`.
2. `vite build` refuse le mode local.
3. Le mode publié lit `config/sources.toml` et refuse de construire si une seule source n'autorise pas la redistribution. C'est la règle déjà appliquée par `corde rights`.
4. Après chaque build, tout fichier de données dont la source n'est pas la simulation fait échouer la commande.

Des tests vérifient ces refus. Un autre contrôle que Git ne suit aucun export réel, et l'intégration tente à chaque envoi un build publié, qui doit échouer.

## Le jeu de démonstration

Il compte 409 fichiers et un manifeste : trois saisons, 17 Grands Prix courus, 16 pilotes, 8 écuries, 7 circuits et 160 tours de télémétrie.

La simulation écrit des tables d'entrée au format du moteur. Le vrai moteur fait ensuite tout le reste : contrôles, analyses, incertitudes, exports. Les fichiers fictifs ont donc la même forme et les mêmes limites que les réels. On y trouve une qualification manquante, un forfait, des abandons, des voitures de sécurité, une course sous la pluie, des trous de mesure et un capteur mal étalonné. Chaque cas difficile est donc visible.

Les noms, les pays et les années sont inventés. Une même graine redonne les mêmes fichiers : deux exécutions complètes ont été comparées, sans différence.

## Lecture des contrats

| Besoin | Solution |
| --- | --- |
| Types | Tirés des 26 schémas du moteur par `npm run contracts` ; l'intégration vérifie qu'ils sont à jour |
| Validation | Chaque fichier est contrôlé contre son schéma avant d'être affiché |
| Compatibilité | Version mineure plus récente acceptée, version majeure différente refusée avec un message |
| Chargement | À la demande, page par page |
| Cache | Une seule lecture par fichier ; l'adresse porte la version du manifeste |
| Parallélisme | Chaque page annonce ses fichiers avant de les lire |
| Absence prévue | Distinguée d'une panne : une séance non publiée est annoncée comme telle |
| Panne | Limitée au bloc concerné, avec un bouton « Réessayer » |
| Fraîcheur | Date de publication, version du moteur et des contrats en pied de page |

Le chargement annoncé est venu d'une mesure. Le Paddock lisait ses sept fichiers l'un après l'autre. Sur un téléphone simulé, son contenu principal est passé de 2,2 s à environ 1,2 s.

## Ce que le navigateur calcule

Quatre opérations simples dépendent d'un choix du visiteur et ne peuvent pas être préparées pour toutes les paires. Les intervalles de confiance, eux, viennent toujours du moteur.

| Calcul | Règle du moteur reprise |
| --- | --- |
| Score d'un duel et test des signes | `compare_drivers` |
| Rythme sur les tours communs | Médiane d'au moins cinq tours |
| Écart de qualifications | Dernière phase commune |
| Écart le long d'un tour | Même position, sur les tracés publiés |

## Concordance avec le moteur

Les réponses du moteur Python sur la démonstration sont enregistrées dans `tests/fixtures/analyses.json`. Le site doit les retrouver.

| Contrôle | Données fictives | Données réelles du poste |
| --- | --- | --- |
| Fichiers conformes à leur schéma | 409 sur 409, plus le manifeste | 2 048 sur 2 048 |
| Scores de duels | Tous les duels enregistrés | 47 duels de coéquipiers sur 55 |
| Écart le long du tour | Toutes les paires enregistrées | 89 séances sur 89 |

Huit duels réels ne sont pas comparés : les deux pilotes n'ont pas partagé la même voiture à chaque rencontre, et le moteur ne retient alors qu'une partie des courses.

Le contrôle sur données réelles s'exécute seulement sur le poste qui les possède. Le fichier de test ne contient ni nom ni valeur.

## Une limite mesurée

Les tracés publiés sont allégés pour rester légers. La courbe d'écart reconstruite dans le navigateur peut donc s'éloigner de celle du moteur. Sur les 89 séances réelles, le pire point d'une paire s'en écarte de 45 ms en médiane et de 107 ms au maximum. Cet écart reste dans la limite annoncée par le moteur pour chaque tracé, à 12 ms près, qui est aussi la tolérance de ses propres tests.

La valeur propre aux deux tours choisis est affichée sous le graphique, en plus de la bande d'incertitude. Les temps de secteur et le temps au tour restent exacts.
