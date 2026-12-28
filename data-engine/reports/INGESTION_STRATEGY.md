# Stratégie d'ingestion

## Ce qui déclenche une collecte

| Situation | Détection | Traitement |
| --- | --- | --- |
| Nouvelle saison | L'année en cours est toujours demandée ; un calendrier vide est admis | Résultats et classements chargés dès que le calendrier existe |
| Nouveau Grand Prix | Au calendrier, terminé, absent de la publication | Collecté 4 h après la fin théorique, dans une fenêtre de 14 jours |
| Nouvelle séance | Terminée, mais absente du Grand Prix publié | Les qualifications sortent le jour même, la course complète ensuite |
| Résultat provisoire | Moins de 7 jours après la course | Redemandé au plus toutes les 12 h |
| Résultat corrigé | Un résultat de la saison diffère de celui publié | Grand Prix redemandé sans tenir compte du cache, même des mois plus tard |
| Donnée déjà chargée | Réponse Bronze encore valable | Aucune requête |
| Donnée modifiée | Empreinte différente en Bronze | Nouvelle version conservée à côté de l'ancienne |
| Séance pas encore en ligne | Résultats, engagés, tours ou relais vides | Reportée, redemandée après une heure ; au-delà de 7 jours, signalée comme une erreur |

La détection des corrections ne coûte presque rien : une seule lecture des résultats de la saison surveille toutes ses courses.

Une course ancienne n'est pas chargée d'elle-même. `corde refresh --backfill --season 2025 --max-events 10` remonte le calendrier par lots.

## Reprise d'historique

1. `corde coverage` liste les Grands Prix chargés et manquants, avec les requêtes, la durée et la place estimées d'après ceux déjà chargés.
2. Un lot collecte tous ses Grands Prix, reconstruit Gold une seule fois, puis publie une seule fois.
3. Un Grand Prix en échec ou refusé par les contrôles est écarté du lot. Les autres sont publiés.
4. Une interruption ne perd rien : relancer la commande ne redemande que ce qui manque.

La télémétrie se limite au meilleur tour des dix premiers des qualifications. Un autre tour se demande avec `corde telemetry`, au prix de deux requêtes par tour. Couverture et débits mesurés : [02_HISTORICAL_COVERAGE.md](phase_03/02_HISTORICAL_COVERAGE.md).

## Durée de vie des réponses

| Contenu | Durée | Réglage |
| --- | --- | --- |
| Saison en cours | 12 h | `season_ttl_h` |
| Saison en cours, dernière course sans résultat | 1 h | `retry_ttl_h` |
| Saisons terminées | 30 jours, ou à chaque `corde maintain` | `history_ttl_h` |
| Séance récente non publiée | 1 h | `retry_ttl_h` |
| Séance récente publiée | 12 h | `provisional_ttl_h` |
| Séance de plus de 7 jours | Sans limite | `final_after_days` |

Ces valeurs se trouvent dans `config/pipeline.toml`.

## Requêtes

| Mécanisme | Réglage |
| --- | --- |
| Débit | Jolpica : 1 requête par seconde et 400 par heure. OpenF1 : 2 par seconde et 25 par minute. Toujours sous les limites annoncées |
| Mémoire du débit | Les requêtes récentes sont relues dans le journal : lancer deux commandes de suite ne remet pas le compteur à zéro |
| Délai maximal | 30 s pour Jolpica, 90 s pour OpenF1 |
| Nouvelles tentatives | 5 au plus, attente exponentielle avec part aléatoire, 60 s au maximum |
| `Retry-After` | Respecté jusqu'à 300 s ; au-delà, arrêt propre |
| Réponse 200 illisible | Traitée comme une panne passagère : réessayée |
| Accès refusé (401, 403) | Jamais réessayé ni contourné ; la collecte est reportée |
| Pagination | Suivie jusqu'au total annoncé ; un total différent est une erreur |
| Contrat | Champ disparu ou type changé : arrêt. Champ ajouté : signalé |
| Version du contrat | Empreinte de 8 caractères, enregistrée avec chaque réponse et chaque chargement |
| Reprise | Chaque page est enregistrée dès sa réception ; relancer ne redemande que le reste |

Jolpica peut répondre « trop de requêtes » (HTTP 429) même sous sa limite annoncée : 4 fois sur 85 à 2 requêtes par seconde. Le moteur attend alors le délai demandé. Le débit a été ramené à 1 requête par seconde pour cette raison.

Un Grand Prix coûte 48 requêtes : 15 à Jolpica et 33 à OpenF1, dont 20 pour la télémétrie de dix pilotes. Une saison de résultats en coûte 18 à 20.

## Suivi des chargements

Chaque ressource vers Bronze et chaque table vers Silver laisse une ligne dans `data/journal/loads-AAAA-MM.jsonl`.

| Champ | Sens |
| --- | --- |
| `run_id` | Exécution |
| `layer` | `bronze` ou `silver` |
| `source`, `entity`, `scope` | Fournisseur, ressource ou table, requête ou partition |
| `started_at`, `finished_at` | Instants UTC |
| `status` | `loaded`, `unchanged`, `cached` ou `failed` |
| `records_read`, `records_written`, `records_updated`, `records_deleted`, `records_rejected` | Comptages |
| `source_version` | Version du contrat en Bronze, version du moteur en Silver |
| `checksum` | Empreinte des réponses lues |
| `error_message` | Motif de l'échec |

Deux autres fichiers complètent ce suivi : `AAAA-MM.jsonl` pour les événements (requêtes, contrôles, publications) et `changes-AAAA-MM.jsonl` pour les valeurs modifiées, avec l'ancienne et la nouvelle.

```sql
SELECT entity, scope, records_updated FROM read_json('data/journal/loads-*.jsonl') WHERE records_updated > 0;
```

## Idempotence

Une partition Silver est toujours calculée en entier, triée par sa clé, puis comparée à celle en place. Si elle est identique, le fichier n'est pas réécrit. La date du dernier contrôle peut avancer sans compter comme une modification. Relancer une commande n'ajoute donc aucune ligne et ne crée aucune version.

## Évolution du modèle

Une colonne obligatoire ajoutée rend les partitions déjà écrites illisibles, avec un message qui donne la commande à lancer. `corde export --from-bronze` recalcule alors tous les Grands Prix présents, sans requête.

## Historisation

| Besoin | Réponse |
| --- | --- |
| Provenance | URL, paramètres, date, licence et version du contrat dans chaque `.meta.json` ; tables `provenance` et `season_provenance` |
| Date de collecte | `collected_at` : première fois que ce contenu a été vu. `checked_at` : dernière interrogation |
| Versions | Une par contenu différent ; une réponse identique n'occupe aucune place |
| Modifications | Comptées et détaillées au journal, jusqu'à 50 cellules par table |
| Calcul passé | `corde replay --as-of <instant>` |
| Archive durable | `corde archive`, avec empreinte SHA-256 |

Bronze est rangé par fournisseur, ressource et requête. Silver est partitionné par saison, puis par Grand Prix ; la séance est une colonne, car les tables d'une même course se lisent ensemble.

## Lignes écartées

Rien n'est supprimé en silence. La table `rejected_record` conserve l'enregistrement d'origine et son motif : `identical_duplicate`, `never_started` (relais annoncé mais jamais commencé), `unknown_car` (relais attribué à un numéro absent de la séance), `before_start` (passage aux stands daté d'avant le départ) ou `incomplete` (position sans coordonnée). Une valeur hors domaine est retirée de sa cellule et gardée dans `missing_value`.
