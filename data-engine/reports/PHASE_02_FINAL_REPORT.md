# Rapport final de la phase 02

Industrialisation du moteur de données, automatisation et préparation des fichiers statiques. État au 28 décembre 2026.

## Verdict

**La phase est validée sur le poste de travail. L'actualisation sur GitHub est prête, mais n'a jamais été exécutée.**

La chaîne complète a fonctionné sur des Grands Prix réels, de la requête au fichier JSON. Une seconde exécution n'ajoute rien, une panne des fournisseurs laisse les fichiers en place et un calcul passé se refait à l'identique.

| Critère de réussite | État | Preuve |
| --- | --- | --- |
| Chaîne exécutée de bout en bout | Atteint | Démonstration réelle, 122 requêtes, 66 fichiers |
| Incrémentale et idempotente | Atteint | Seconde exécution : aucune requête, aucune ligne écrite |
| Sources contrôlées | Atteint | Contrat vérifié à chaque réponse, réconciliation entre sources |
| Reproductible | Atteint | Rejeu identique octet pour octet |
| Données historisées | Atteint | Versions en Bronze, modifications au journal, saisons 2023 à 2026 |
| Indicateurs testés | Atteint | 19 définitions, valeurs calculées à la main et réconciliation officielle |
| Exports utilisables | Atteint | Lecture complète depuis un sous-chemin, validation indépendante des schémas |
| Automatisation préparée | Atteint localement | Analyse statique, étape principale jouée dans bash |
| Actualisation distante opérationnelle | **Non démontrée** | Aucun workflow de données n'a tourné sur GitHub |
| Moteur indépendant du site | Atteint | `web_exports` ne lit que Gold ; aucun élément d'interface |
| Performances et limites documentées | Atteint | Voir plus bas |

## Ce qui existait

La phase 01 avait livré des connecteurs OpenF1 et Jolpica, les couches Bronze, Silver et Gold, 113 contrôles, une publication atomique de deux Grands Prix, un workflow d'actualisation et 121 tests. Tout cela fonctionnait et a été conservé. Le détail et les manques figurent dans [PHASE_02_AUDIT.md](PHASE_02_AUDIT.md).

Ce qui manquait : l'historique des saisons, la détection des corrections tardives, un suivi des chargements, des contrôles à l'échelle d'une saison, les index nécessaires à un site, des rythmes d'actualisation adaptés et un bilan après chaque exécution.

## Ce qui a été réalisé

| Domaine | Réalisation |
| --- | --- |
| Collecte | Résultats, sprints, qualifications et classements des saisons 2023 à 2026 ; télémétrie de dix pilotes au lieu de deux ; réponses illisibles réessayées ; séance absente distinguée d'une séance vide |
| Incrémental | Corrections repérées dans les résultats de la saison, sans interroger chaque course |
| Suivi | 16 champs par chargement en Bronze et en Silver ; ancienne et nouvelle valeur de chaque modification |
| Historique | Rejeu à une date passée, vérification des empreintes de Bronze |
| Qualité | 14 contrôles métier de plus, contrôles de saison, taux de complétude, enregistrements écartés conservés |
| Indicateurs | Saisons, carrières sur la période, duels de coéquipiers, circuits, secteurs, stratégies, profil de télémétrie |
| Exports | Module `web_exports` indépendant, 12 nouveaux types de fichiers, réduction des tracés à erreur connue |
| Publication | Vérification croisée des fichiers, refus de perdre une saison, retour en arrière |
| Exploitation | Verrou d'exécution, bilan en JSON et en Markdown, commande `status` |
| Automatisation | Quatre déclencheurs et une chaîne commune |

Le moteur de la phase 01 a été étendu. Aucun second moteur n'a été créé et aucune dépendance d'exécution n'a été ajoutée. Le workflow `data-refresh.yml` a été remplacé par `data-daily.yml` et `data-pipeline.yml`.

## Méthode

1. Audit par exécution, puis archive des données.
2. Tests écrits au niveau des interfaces : commande, moteur, fichiers publiés.
3. Vérification sur données réelles à chaque étape, avec comparaison aux fichiers de la phase 01.
4. Démonstration dans un dossier vide, puis actualisation des données du projet. Sept défauts invisibles dans les tests ont été trouvés pendant la phase, corrigés et couverts par un test.

Trois skills locaux ont été appliqués : `ponytail` (solution la plus simple qui suffit), `mattpocock-skills` (tests et découpage en modules) et `reportwriter-pro` (rapports). Les points de test n'ont pas été validés avec le commanditaire, comme le module `tdd` le recommande.

## Sources réellement testées

| Source | Test | Résultat |
| --- | --- | --- |
| Jolpica | Quatre saisons, sept Grands Prix | Opérationnelle ; 4 réponses « trop de requêtes » sur 85 à 2 requêtes par seconde, aucune sur 63 à 1 par seconde |
| OpenF1 | Calendriers de quatre saisons, sept Grands Prix, télémétrie de dix pilotes | Opérationnelle pour l'historique ; le direct est payant et n'a pas été testé |
| FastF1 3.10.0 | Calendrier, résultats, tours, télémétrie | Écartée : tours et télémétrie exigent un compte F1TV |

## Résultats

| Exécution réelle | Durée | Requêtes | Effet |
| --- | ---: | ---: | --- |
| Démonstration : quatre saisons et un Grand Prix, dossier vide | 233 s | 122 | 15 189 enregistrements en Bronze, 15 931 lignes en Silver, 66 fichiers |
| Seconde exécution | 7 s | 0 | Aucune ligne écrite, publication identique |
| Fournisseurs injoignables | 17 s | 0 aboutie | Code 1, publication intacte |
| Rejeu à la date de la collecte | 4 s | 0 | Fichiers identiques, octet pour octet |
| Actualisation incrémentale des données du projet | 70 à 80 s par Grand Prix | 48 à 50 | Quatre Grands Prix ajoutés |
| Recalcul complet depuis Bronze | 10 s | 0 | Sept Grands Prix, quatre saisons |

La publication du projet compte 161 fichiers, 2,6 Mo et 0,6 Mo compressés, pour 6 Grands Prix détaillés et quatre saisons.

Un Grand Prix réel, Austin, a d'abord été refusé par un contrôle. La publication est restée en place, la commande a renvoyé le code 1, et le Grand Prix a été publié après correction, sans nouvelle requête.

Autres mesures dans [AUTOMATION_TEST_RESULTS.md](AUTOMATION_TEST_RESULTS.md).

## Indicateurs produits

19 indicateurs sont définis dans `config/metrics.toml`, avec leurs exclusions, leurs sources et leurs limites. Ces définitions accompagnent les données dans `metrics.json`. Aucun n'est présenté comme une cause.

| Portée | Indicateurs |
| --- | --- |
| Pilote | Victoires, podiums, points, arrivées, abandons, places gagnées, qualifications, rythme, régularité |
| Écurie | Part des points, abandons par voiture, duels de coéquipiers |
| Course | Relais, tendance des pneus, stratégies, arrêts |
| Circuit | Vainqueurs, meilleurs temps, évolution d'une année à l'autre |
| Tour | Secteurs, tour théorique, vitesses, pleine charge, freinage, écart entre deux tours |

Trois exemples, vérifiés sur les données du projet :

- Antonelli est champion 2026 avec 442 points, 10 victoires et 18 podiums.
- Mercedes marque 28,99 % des points distribués en 2026.
- À Abu Dhabi, douze des pilotes classés ont suivi l'enchaînement tendre, médium, tendre. Leur place médiane est la neuvième, ce qui ne dit rien de l'effet de la stratégie : les voitures diffèrent.

Les points et les victoires recalculés sont égaux aux classements officiels pour tous les pilotes et toutes les écuries, de 2023 à 2026.

## Tests

241 tests sans réseau réussis, 98 % des instructions parcourues, contre 121 tests en phase 01. Les workflows et la ligne de commande sont désormais testés.

## Limites connues

| Limite | Conséquence |
| --- | --- |
| Workflows de données jamais exécutés sur GitHub | Cache, droits, verrou et déploiement restent à constater |
| Offre gratuite d'OpenF1 « Personal use » | Accord à demander avant tout site public |
| Licence CC BY-NC-SA 4.0 des deux sources | Usage non commercial, attribution, partage à l'identique |
| Quotas de Jolpica en baisse annoncée | Débit à surveiller dans le bilan |
| Phase menée hors saison | Aucune séance récente n'a pu être suivie en conditions réelles |
| 6 Grands Prix détaillés en ligne sur 93 depuis 2023 | Les autres ont leurs résultats, sans tours ni télémétrie |
| Télémétrie à 240 ms d'intervalle médian | Suffisante pour un profil, pas pour un point de freinage exact |
| Rangs en double chez Jolpica en qualifications | Signalés, non corrigés |
| Causes d'abandon absentes depuis 2025 | Panne et accident confondus |

## Améliorations possibles

1. Exécuter les workflows sur GitHub en suivant la liste de mise en service de [GITHUB_ACTIONS_STRATEGY.md](GITHUB_ACTIONS_STRATEGY.md).
2. Charger les autres Grands Prix par petits lots, avec `corde refresh --backfill`.
3. Remesurer la durée de reconstruction de Gold après une saison complète. Au-delà d'une minute, passer à une reconstruction par saison.
4. Suivre un premier week-end de course en 2027 et ajuster les délais d'attente si besoin.

## Documents

| Sujet | Rapport |
| --- | --- |
| État initial | [PHASE_02_AUDIT.md](PHASE_02_AUDIT.md) |
| Architecture | [PIPELINE_ARCHITECTURE.md](PIPELINE_ARCHITECTURE.md) |
| Ingestion et historique | [INGESTION_STRATEGY.md](INGESTION_STRATEGY.md) |
| Qualité | [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md) |
| Fichiers du site | [WEB_EXPORT_SPECIFICATION.md](WEB_EXPORT_SPECIFICATION.md) |
| Automatisation | [GITHUB_ACTIONS_STRATEGY.md](GITHUB_ACTIONS_STRATEGY.md) |
| Tests et mesures | [AUTOMATION_TEST_RESULTS.md](AUTOMATION_TEST_RESULTS.md) |
| Indicateurs | [05_ANALYTICS_CATALOG.md](05_ANALYTICS_CATALOG.md) |
