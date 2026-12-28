# Audit de l'intégration des données réelles

État constaté le 28 décembre 2026, sur le commit `8cec9b2`, avant toute modification. Aucun verrou n'a été touché pendant cet audit.

## Pourquoi les données réelles sont absentes du site public

La cause est juridique, pas technique. Le moteur sait produire tous les fichiers, et le site sait les lire. Mais aucun des deux fournisseurs n'a confirmé par écrit que CORDE pouvait mettre en ligne des fichiers tirés de ses données. Le détail des conditions se trouve dans [SOURCE_RIGHTS_MATRIX.md](SOURCE_RIGHTS_MATRIX.md).

## Les contrôles qui empêchent la publication

| Niveau | Contrôle | Emplacement |
| --- | --- | --- |
| Registre | `public_redistribution = false` pour les deux sources | [sources.toml](../../../data-engine/config/sources.toml) |
| Moteur | `corde rights` transmet la réponse aux workflows | `data-engine/src/corde/cli.py` |
| Collecte sur GitHub | Release et Pages sautées sans droits établis | [data-pipeline.yml](../../../.github/workflows/data-pipeline.yml) |
| Dépôt | Variable `CORDE_PAGES`, absente à ce jour | Réglages GitHub |
| Construction | Le mode `published` s'arrête en erreur, le mode local aussi | [vite.config.ts](../../vite.config.ts) |
| Artefact | Liste fermée de fichiers, fournisseurs, dates, noms réels, secrets | [inspect.ts](../../vite-plugins/inspect.ts) |
| Intégration | Un build réel accepté ferait échouer le workflow | [web-ci.yml](../../../.github/workflows/web-ci.yml) |
| Après l'envoi | `data/v1/manifest.json` doit répondre 404 | [verify-live.mjs](../../scripts/verify-live.mjs) |
| Git | `data/`, `publication/` et `web/dist/` ignorés, test sur les fichiers suivis | `.gitignore` |

Ces contrôles fonctionnaient. Leur limite était de raisonner en tout ou rien : impossible d'ouvrir une seule source, ou une seule catégorie de fichiers.

## Ce que contiennent les exports

La publication locale compte 2 048 fichiers, soit 34,9 Mo (8,6 Mo compressés). Elle couvre 91 Grands Prix détaillés, de 2023 à 2026.

| Catégorie | Fichiers | Taille | Nature | Jolpica seul | Les deux | OpenF1 seul |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| Résultats | 282 | 4,2 Mo | Faits repris presque tels quels : calendrier, positions, points, temps de qualification | 10 | 272 | 0 |
| Statistiques | 49 | 0,7 Mo | Agrégations calculées par CORDE : duels, moyennes, tendances | 10 | 39 | 0 |
| Tours | 635 | 18,2 Mo | Mesures détaillées : chaque tour, secteur et relais, plus les rythmes calculés | 0 | 635 | 0 |
| Télémétrie | 1 081 | 11,8 Mo | Mesures détaillées : vitesse, pédales et position le long d'un tour, allégées | 0 | 180 | 901 |
| Définitions | 1 | 0,03 Mo | Textes écrits par CORDE | 1 | 0 | 0 |

Deux catégories sur quatre redistribuent donc des mesures détaillées. Elles pèsent 86 % du volume. Les statistiques sont les seules à relever de la simple agrégation.

La liste des 25 types de fichiers et de leur catégorie est tenue dans [export_categories.json](../../../data-engine/config/export_categories.json). Le moteur et le site la lisent tous les deux.

## Comment le site charge ses données

Le site est statique. Il lit un manifeste, puis chaque fichier JSON à la demande, et vérifie son contrat (version 1.2.0) avant de l'afficher. L'adresse des fichiers dépend du mode choisi au build.

| Mode | Dossier lu | Où |
| --- | --- | --- |
| Démonstration | `data/demo/v1` | Site public |
| Données réelles locales | `data/local`, servi depuis `data-engine/publication` | Serveur de développement seulement |
| Données réelles publiques | `data/v1` | Prévu, refusé à la construction |

Conséquence pour les droits : afficher un graphique en ligne revient à rendre son fichier téléchargeable. Une « simple visualisation » est donc aussi une redistribution.

## Comment fonctionnent les actualisations

Quatre workflows appellent `data-pipeline.yml` : quotidien, week-end de course, entretien et manuel. Les trois premiers attendent la variable `CORDE_SCHEDULE`, qui n'existe pas. Seules deux exécutions manuelles ont eu lieu, le 28 décembre 2026.

## Défauts trouvés

| Défaut | Preuve | Traitement |
| --- | --- | --- |
| Provenance inexacte des fichiers de saison | 0 fichier déclaré Jolpica seul, alors que 21 le sont | Corrigé : chaque fichier déclare ses sources exactes |
| Perte silencieuse au prochain passage sur GitHub : le cache gardait Bronze, pas Silver | Essai sur une copie : le rythme relatif de 2026 passait de 490 valeurs à 0, sans erreur | Corrigé : le moteur refuse, et le cache garde Silver |
| Le pipeline aurait remplacé le site par un dossier de données, sans page | Lecture du job `deploy` | Corrigé : un seul workflow écrit le site |
| Le workflow du week-end ne se serait jamais déclenché | Le calendrier publié n'était lu que dans une Release, absente tant que les droits sont bloqués | Corrigé : il lit le cache |
| Un cache expiré aurait réduit le site aux derniers Grands Prix | Lecture du code, puis test | Corrigé : un ensemble plus pauvre que celui en ligne est refusé |

## Données réelles déjà présentes dans le dépôt public

Ce constat date des phases précédentes et demande une décision du propriétaire.

| Élément | Contenu | Risque |
| --- | --- | --- |
| [abu_dhabi_2026](../../../data-engine/tests/fixtures/abu_dhabi_2026/ORIGIN.json) | 39 réponses réelles réduites, 167 Ko, pour les tests du moteur : 20 de Jolpica, 19 d'OpenF1. Licence et adresses d'origine citées | Contraire à la demande publique de Jolpica du 19 décembre 2026 |
| Rapports du moteur, phases 01 à 03 | Noms, temps et classements cités dans les démonstrations | Faible : quelques faits, avec leur source |
| Caches GitHub Actions | Deux caches de 0,7 Mo issus des essais de la phase 02 | Faible : non téléchargeables depuis le site GitHub, supprimés après 7 jours sans usage |

Rien n'a été supprimé. Les 39 réponses servent à presque tous les tests du moteur, et les retirer du dernier commit ne les effacerait pas de l'historique. Les demandes d'autorisation les mentionnent.

Pour les caches, une branche proposée par un inconnu pourrait lire celui de `main` si son workflow s'exécutait. Le dépôt exige déjà une approbation pour un premier contributeur : ne pas approuver sans avoir relu les changements de workflow.
