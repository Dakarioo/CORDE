# Connecteur F1DB

**`corde f1db` télécharge la dernière version officielle, la vérifie et construit une chaîne historique complète : 17 saisons, 352 Grands Prix, 8 034 résultats.** Une seconde exécution ne télécharge rien et ne change rien. Aucune requête n'est envoyée à Jolpica ni à OpenF1.

## Commandes

| Commande | Effet |
| --- | --- |
| `corde f1db` | Prend la dernière version stable, la contrôle, construit Silver et Gold |
| `corde f1db --due` | Dit si une version est à traiter. Une seule requête, aucun téléchargement |
| `corde f1db --tag v2026.22.0` | Charge une version précise, même provisoire |
| `corde f1db --offline` | Reconstruit tout depuis l'archive conservée |
| `corde public` | Prépare les exports autorisés à partir de cette chaîne |

## Du fichier officiel au site

```mermaid
flowchart LR
    A[Version GitHub] -->|SHA-256| B[(Bronze<br>archive intacte)]
    B -->|schéma| C[(Silver<br>par saison)]
    C --> D[(Gold<br>DuckDB)]
    D -->|contrôles| E[Exports JSON]
    E -->|droits| F[publication/public]
```

| Étape | Ce qu'elle garantit |
| --- | --- |
| Version | Stable, complète, avec son fichier d'empreintes |
| Archive | Empreinte égale à celle que F1DB publie ; sinon refusée avant toute écriture |
| Licence | Empreinte du texte joint à cette version, comparée à celle du texte relu |
| Bronze | L'archive n'est jamais modifiée. Chaque version chargée est gardée |
| Schéma | 13 tables, colonnes et types vérifiés. Une colonne absente ou vidée arrête tout |
| Silver | Toutes les saisons sont calculées avant la première écriture |
| Contrôles | Échec bloquant : aucun export |
| Exports | Écrits seulement si leur contenu change |

Tout vit dans `data-engine/data/f1db`, ignoré par Git : 15 Mo, dont 4,4 Mo pour l'archive.

## Ce qui se passe si…

| Cas | Comportement vérifié par un test |
| --- | --- |
| La version est déjà chargée | Aucun téléchargement |
| L'archive est remplacée sous le même nom | Nouvelle copie, l'ancienne reste |
| L'archive est abîmée ou ne correspond pas à son empreinte | Refus, version précédente en service |
| GitHub ne répond pas | Refus, version précédente en service |
| Une colonne utile disparaît ou change de type | Arrêt avant Bronze, avec le nom de la colonne |
| Une colonne ou un fichier s'ajoute | Ignoré |
| Un code d'arrivée est inconnu | Arrêt : le ranger au hasard fausserait les abandons |
| La nouvelle version contient moins de courses que le site | Publication refusée |
| Le texte de licence change | Publication refusée jusqu'à relecture |
| Il faut revenir en arrière | `pinned = "v2026.22.0"` dans `pipeline.toml`, ou `--tag` avec `--offline` |

## Transformations

Aucune valeur n'est corrigée. Trois changements de forme sont publiés avec les données, comme la licence le demande :

1. les fichiers CSV sont réorganisés par saison et par Grand Prix, avec les identifiants de CORDE ;
2. les codes d'arrivée sont ramenés à quatre issues : classé, abandon, disqualifié, non-partant ;
3. les victoires, podiums, moyennes, duels et tendances sont calculés par CORDE.

Une valeur absente reste absente. Pendant les essais, cinq disqualifiés apparaissaient avec zéro tour alors que F1DB ne donne aucun nombre : la case est désormais vide.

## Identifiants

Les identifiants internes déjà en service sont gardés. Une [table de correspondance](../../../data-engine/config/f1db_identity.toml) contient les 38 exceptions (27 pilotes, 3 écuries, 8 circuits), chacune prouvée. Toute autre entité reçoit un identifiant tiré de sa clé F1DB : `michael-schumacher` donne `drv_michael_schumacher`.

Si deux entités de F1DB tombent sur le même identifiant la même saison, le chargement s'arrête.

## Durées et volumes

Mesures d'une exécution sur le poste local.

| Opération | Durée ou volume |
| --- | ---: |
| Reconstruction complète, hors ligne | 8 s |
| Préparation et contrôle des exports | 17 s |
| Clone vierge : droits, téléchargement, construction, exports, vérification | 42 s |
| Exports | 161 fichiers, 5,7 Mo, 0,74 Mo compressés |
| Requêtes sans nouvelle version | 1 |
| Requêtes pour une nouvelle version | 5 |

## Code

| Fichier | Rôle |
| --- | --- |
| [connectors/f1db.py](../../../data-engine/src/corde/connectors/f1db.py) | Versions, empreintes, licence, téléchargement |
| [models/f1db.py](../../../data-engine/src/corde/models/f1db.py) | Contrat des tables lues |
| [ingestion/f1db.py](../../../data-engine/src/corde/ingestion/f1db.py) | Bronze, version en service, construction |
| [transformations/f1db.py](../../../data-engine/src/corde/transformations/f1db.py) | F1DB vers les tables Silver existantes |
| [quality/reconcile.py](../../../data-engine/src/corde/quality/reconcile.py) | Preuves d'identité et écarts |

Le calcul de Gold, les contrôles de saison et les exports sont ceux du moteur existant.

## Limites

- Une seule exécution peut écrire à la fois : la commande prend un verrou, comme les autres.
- Sans jeton, GitHub limite à 60 requêtes par heure. Le workflow utilise le jeton fourni par GitHub Actions.
- Les anciennes archives ne sont jamais supprimées : 4,5 Mo par version sur le poste. Dans GitHub Actions, seule la dernière est présente, donc un retour en arrière y télécharge à nouveau l'ancienne version.
