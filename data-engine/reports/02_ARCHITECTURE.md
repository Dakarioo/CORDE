# Architecture

> État de la phase 01, conservé pour mémoire. Version à jour : [PIPELINE_ARCHITECTURE.md](PIPELINE_ARCHITECTURE.md).

## Vue d'ensemble

```mermaid
flowchart LR
    J[Jolpica] --> C[Collecte]
    O[OpenF1] --> C
    C --> B[(Bronze<br>réponses brutes)]
    B --> S[(Silver<br>Parquet)]
    S --> G[(Gold<br>DuckDB)]
    G --> Q{Contrôles}
    Q -- échec --> X[Arrêt<br>publication intacte]
    Q -- réussite --> P[(Publication<br>JSON versionné)]
    P --> W[GitHub Pages]
```

| Couche | Contenu | Règle d'écriture |
| --- | --- | --- |
| Bronze | Corps exact des réponses, compressé, avec URL, date, empreinte et licence | Jamais modifié ; une réponse différente crée une version |
| Silver | 23 tables typées, clés internes, motifs des valeurs vides | Une partition par Grand Prix ou par saison, remplacée en entier |
| Gold | Dimensions, faits, indicateurs | Base reconstruite à part, puis échangée d'un bloc |
| Publication | Agrégats et tracés réduits en JSON | Nouvelle arborescence complète, pointeur changé en dernier |

Le code suit ces étapes : `connectors`, `ingestion`, `storage`, `transformations`, `analytics`, `quality`, `publication`. `engine.py` les enchaîne et `cli.py` les expose. Les transformations sont des fonctions sans accès réseau ni disque, ce qui permet de les tester sur des réponses enregistrées.

## Choix techniques

| Choix | Raison |
| --- | --- |
| DuckDB pour Gold | Aucun serveur, SQL analytique, un seul fichier |
| Polars pour Silver | Typage strict et écriture Parquet sans pyarrow |
| Pydantic aux deux frontières | Contrôle des réponses reçues et des fichiers publiés |
| httpx | Délais explicites et transport remplaçable dans les tests |
| Temps en millisecondes entières | Les égalités entre sources deviennent exactes |
| Instants en UTC | L'heure locale se déduit de `utc_offset_min` |

## Collecte

Chaque fournisseur a son connecteur et ses quotas, réglés sous les limites annoncées dans `config/sources.toml`.

| Mécanisme | Réglage |
| --- | --- |
| Débit | Jolpica : 2 requêtes/s et 400/h. OpenF1 : 2/s et 25/min |
| Nouvelles tentatives | 5 au plus, attente exponentielle avec part aléatoire, 60 s au maximum |
| `Retry-After` | Respecté jusqu'à 300 s ; au-delà, arrêt propre |
| Accès refusé (401, 403) | Jamais réessayé ni contourné |
| Pagination | Suivie jusqu'au total annoncé ; un total différent est une erreur |
| Cache | 12 h tant que le résultat peut changer, sans limite après 7 jours |
| Reprise | Chaque page est enregistrée dès sa réception ; relancer ne redemande que le reste |
| Journal | Une ligne JSON par requête, contrôle et publication |

Les quotas s'appliquent à un processus. Deux exécutions simultanées sur une même machine les dépasseraient ; dans GitHub Actions, un groupe de concurrence l'empêche.

Un Grand Prix coûte 32 requêtes (17 à OpenF1, 15 à Jolpica), plus 6 pour la saison. La première collecte d'Abu Dhabi a duré 21,8 s. Une saison de 23 Grands Prix demanderait environ 740 requêtes et au moins 16 minutes, limitée par OpenF1. Cette durée est calculée, non mesurée.

### Stratégie historique, puis incrémentale

1. `corde refresh` lit le calendrier et compare avec la publication en cours.
2. Une course devient éligible 4 heures après sa fin théorique, si elle date de moins de 14 jours.
3. Un résultat reste provisoire 7 jours, le temps des décisions des commissaires. Il est recontrôlé à chaque passage espacé d'au moins 12 h, puis devient définitif et n'est plus jamais redemandé.
4. `--backfill` ajoute les Grands Prix plus anciens, par lots de deux par défaut.

L'échec d'un Grand Prix n'empêche pas les autres d'être publiés. Si OpenF1 réserve temporairement l'accès, la collecte est reportée.

## Autorité et réconciliation

Une seule source fait autorité par donnée. L'autre sert à détecter une divergence et ne remplace jamais une valeur en silence. Le tableau complet figure dans [03_DATA_MODEL.md](03_DATA_MODEL.md).

Les courses sont rapprochées par instant UTC de départ. Les pilotes sont rapprochés dans une séance par numéro de voiture, puis confirmés par leur code à trois lettres. Un désaccord arrête le chargement.

Il existe une seule exception au principe d'autorité. Quand OpenF1 réunit deux tours sur une ligne, le temps manquant vient de Jolpica ; la colonne `correction` et une alerte publiée le signalent.

## Publication pour GitHub Pages

```
publication/
  current.json                              pointeur
  releases/20261228T110948Z-4302a3d4/v1/
    manifest.json                           fichiers, empreintes, état de chaque Grand Prix
    seasons/2026/season.json                calendrier, pilotes, écuries, classements
    seasons/2026/evt_20261206/event.json    séances, météo, coéquipiers, qualité
    seasons/2026/evt_20261206/Q/            results.json, laps.json, telemetry.json
    seasons/2026/evt_20261206/R/            results.json, laps.json
```

Chaque fichier porte ses sources, sa licence, la date du dernier changement et les limites à afficher. Les contrats sont en JSON Schema dans `contracts/v1`. Un champ facultatif ajouté augmente la version mineure ; tout autre changement ouvre un dossier `v2`.

### Atomicité

1. La nouvelle arborescence est préparée dans un dossier temporaire, à partir de la publication en cours.
2. Chaque fichier est relu depuis le disque et vérifié : contrat, poids, présence de tous les fichiers annoncés.
3. Le dossier est renommé, puis `current.json` change.

Avant la dernière étape, un échec laisse la publication précédente intacte. Les tests le vérifient pour une panne de collecte, un contrôle en échec, un contrat non respecté, un fichier manquant et un fichier trop lourd. Les cinq dernières publications sont gardées pour `corde rollback`.

### Volumes mesurés

| Élément | Volume |
| --- | --- |
| Un Grand Prix publié | Environ 190 ko, 39 ko compressés |
| Fichier le plus lourd (`R/laps.json`) | 96 ko, 17 ko compressé |
| Bronze pour trois Grands Prix et quatre calendriers | 0,4 Mo |
| Gold | 12 Mo |

Une saison de 24 Grands Prix occuperait environ 5 Mo publiés (extrapolation). La limite interne est de 700 Mo au total et de 250 ko compressés par fichier.

La télémétrie brute n'est jamais publiée. Seul sort un tracé comparé de 300 points pour deux pilotes en qualifications.

### Limites de GitHub Pages

Limites documentées par GitHub, relevées le 28 décembre 2026.

| Limite | Valeur | Effet sur CORDE |
| --- | --- | --- |
| Taille du site | 1 Go | Marge très large |
| Bande passante | 100 Go par mois, indicatif | Environ 500 000 Grands Prix consultés entiers si l'on compte sans compression |
| Durée d'un déploiement | 10 minutes | Sans effet à ce volume |
| Constructions | 10 par heure, hors workflow personnalisé | Deux actualisations par jour prévues |
| Usage | Pas de site commercial | Conforme aux licences des données |
| Offre gratuite | Dépôt public | Le code et les Releases sont visibles de tous |
| Cache | `max-age=600` (testé) | Ajouter `?v=<version>` du manifeste à chaque URL |

GitHub Pages compresse les fichiers JSON en gzip et autorise les requêtes d'autres domaines (testé). Publier des fichiers `.gz` à la main serait inutile.

## Automatisation

Deux workflows se trouvent dans `CORDE/.github/workflows`.

| Workflow | Déclenchement | Rôle |
| --- | --- | --- |
| `data-engine-ci.yml` | Modification du moteur | Style, contrats, dictionnaire, tests |
| `data-refresh.yml` | 5 h 41 et 17 h 41 UTC, ou manuel | Reprise de la publication, actualisation, conservation, déploiement, fraîcheur |

Le déclenchement manuel accepte une saison, le rattrapage et le nombre de Grands Prix. Le déploiement reste inactif tant que la variable de dépôt `CORDE_PAGES` ne vaut pas `true`.

La publication est conservée d'une exécution à l'autre dans la Release `data-publication`. Si cette archive existe mais ne peut pas être lue, le workflow s'arrête, car repartir de zéro remplacerait le site par un jeu amputé.

`corde freshness` échoue si la dernière course terminée depuis plus de 36 h manque. L'échec du workflow déclenche la notification de GitHub.

Trois points à connaître :

- GitHub peut retarder ou abandonner une exécution programmée aux heures chargées.
- Dans un dépôt public, les exécutions programmées sont désactivées après 60 jours sans activité. L'intersaison dépasse cette durée : il faut réactiver le workflow avant la première course.
- Ces workflows n'ont jamais tourné sur GitHub. Leur syntaxe a été vérifiée avec actionlint, et trois étapes (actualisation, préparation du site, fraîcheur) ont été jouées localement dans un clone. Le dialogue avec les Releases est testé avec un faux `gh`.

## Archives volumineuses

| Donnée | Emplacement conseillé | À éviter |
| --- | --- | --- |
| Bronze et Silver | Disque local et copie externe, avec `corde archive` | Le dépôt Git |
| Archives partagées | Release d'un dépôt privé : moins de 2 Gio par fichier, total illimité | Release d'un dépôt public : elle redistribuerait les données brutes |
| Gold | Aucun : se reconstruit depuis Silver | |
| Journaux | Artefact GitHub, 30 jours | |

Le cache GitHub Actions garde Bronze pour reprendre une collecte interrompue. Il n'est pas une archive : il expire, et toute personne pouvant ouvrir une pull request peut le lire. Il ne contient que des réponses d'API publiques, sans secret.

Les fichiers de plus de 100 Mio sont refusés par Git sur GitHub, avec un avertissement dès 50 Mio. `data/` et `publication/` sont donc exclus par `.gitignore`.
