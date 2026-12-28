# Architecture de la chaîne de données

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
    Q -- réussite --> E[web_exports]
    E --> P[(Publication<br>JSON versionné)]
    C -.-> L[(Journal)]
    S -.-> L
    L --> R[Bilan]
```

| Couche | Contenu | Règle d'écriture |
| --- | --- | --- |
| Bronze | Corps exact des réponses, compressé, avec URL, date, empreinte, licence et version du contrat | Jamais modifié ; une réponse différente crée une version |
| Silver | 28 tables typées : 10 par saison, 18 par Grand Prix | Une partition est remplacée en entier, et seulement si son contenu change |
| Gold | Dimensions, faits et 18 tables d'indicateurs | Base reconstruite à part, puis échangée d'un bloc |
| Publication | Agrégats et tracés réduits en JSON | Nouvelle arborescence complète, pointeur changé en dernier |

## Modules

| Module | Rôle | Dépend de |
| --- | --- | --- |
| `connectors` | Requêtes, quotas, nouvelles tentatives, pagination | Rien d'autre dans le moteur |
| `ingestion` | Que collecter, quand, et avec quelle trace | `connectors`, `storage` |
| `storage` | Bronze, Silver, archive, verrou d'exécution | Rien |
| `transformations` | Réponses brutes vers tables typées ; fonctions sans réseau ni disque | `models` |
| `analytics` | Indicateurs, en SQL et en Python pour la télémétrie | Silver |
| `quality` | Contrôles d'un Grand Prix et d'une saison | Gold |
| `web_exports` | Fichiers destinés au site | Gold, jamais la collecte |
| `reporting` | Bilan d'exploitation | Journal, contrôles, publication |

`engine.py` enchaîne ces modules et `cli.py` les expose. `web_exports` ne lit que Gold : il peut être réécrit pour un autre format sans toucher au reste. Le moteur ne contient aucun élément d'interface.

## Commandes et enchaînement

```mermaid
flowchart TD
    A[corde refresh] --> H[Saisons passées<br>puis saison en cours]
    H --> D{Que faut-il traiter ?}
    D -- manquant, nouvelle séance,<br>provisoire, corrigé --> E[Un Grand Prix]
    E --> F[Bronze, Silver, Gold]
    F --> K{Contrôles}
    K -- réussite --> P[Publication]
    K -- échec --> N[Consigné,<br>on passe au suivant]
    D -- rien --> P2[Catalogue seul]
```

Chaque Grand Prix est traité et publié séparément. L'échec de l'un n'empêche pas les autres d'être mis en ligne.

Un verrou de fichier interdit deux écritures simultanées dans le même dossier de données. Le système d'exploitation le libère si le processus s'arrête brutalement.

## Choix techniques

| Choix | Raison |
| --- | --- |
| DuckDB pour Gold | Aucun serveur, SQL analytique, un seul fichier |
| Polars pour Silver | Typage strict et écriture Parquet sans pyarrow |
| Pydantic aux deux frontières | Contrôle des réponses reçues et des fichiers publiés |
| Reconstruction complète de Gold | Environ 2 s pour sept Grands Prix et quatre saisons ; aucun état intermédiaire à maintenir |
| Journal en JSON Lines | Lisible sans outil, interrogeable en SQL avec DuckDB |
| Pas d'orchestrateur | Une commande par déclencheur suffit ; GitHub Actions et le planificateur de Windows savent la lancer |

La reconstruction complète de Gold restera tenable tant que le volume est modeste. Avec 24 Grands Prix par saison et quatre saisons détaillées, il faudra remesurer cette durée.

## Reproductibilité

- `uv.lock` fige toutes les dépendances.
- Les mêmes réponses Bronze produisent les mêmes fichiers, octet pour octet. Un test le vérifie, et la démonstration réelle aussi.
- `corde replay --as-of` refait un calcul avec les réponses connues à une date donnée, dans un dossier séparé.
- Après la refonte de cette phase, les 10 fichiers de résultats, de tours et de télémétrie publiés en phase 01 ont été recalculés : leur contenu est identique.
