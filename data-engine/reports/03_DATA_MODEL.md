# Modèle de données

## Identifiants

| Entité | Forme | Exemple | Construction |
| --- | --- | --- | --- |
| Pilote | `drv_…` | `drv_antonelli` | Clé Jolpica |
| Écurie | `con_…` | `con_mercedes` | Clé Jolpica |
| Circuit | `cir_…` | `cir_yas_marina` | Clé Jolpica |
| Grand Prix | `evt_AAAAMMJJ` | `evt_20261206` | Date UTC de la course |
| Séance | `<grand prix>_<code>` | `evt_20261206_Q` | Q pour les qualifications, R pour la course |

Si un fournisseur change une clé, `config/identity_overrides.toml` fixe l'identifiant interne et l'historique reste relié. La table `xref` conserve chaque correspondance avec la règle qui l'a établie.

Trois informations ne servent jamais de clé : le numéro de voiture, le numéro de manche et le nom du Grand Prix. Toutes ont changé ou induit en erreur en 2025 ou 2026.

Une écurie qui change de nom reste une entité distincte. Alfa Romeo (2023), Sauber (2024 et 2025) et Audi (2026) forment trois identifiants, car aucune source testée ne décrit cette filiation.

Un report de course à une autre date changerait l'identifiant du Grand Prix. Ce cas n'a pas été rencontré et demanderait une correction manuelle.

## Relations principales

```mermaid
erDiagram
    circuit ||--o{ event : accueille
    event ||--o{ session : comprend
    session ||--o{ entry : engage
    driver ||--o{ entry : participe
    constructor ||--o{ entry : aligne
    session ||--o{ lap : contient
    driver ||--o{ lap : parcourt
    session ||--o{ stint : contient
    session ||--o{ pit_stop : contient
    session ||--o{ race_result : classe
    session ||--o{ qualifying_result : classe
    session ||--o{ telemetry_car : echantillonne
```

## Valeurs vides

Une valeur vide dans une colonne marquée « motivé » a toujours une ligne dans `missing_value`. Sans motif, le contrôle de qualité bloque la publication.

| Motif | Sens | Exemple |
| --- | --- | --- |
| `absent` | Attendue et vide cette fois | Vitesse au radar non transmise |
| `not_applicable` | Sans objet | Q2 d'un pilote éliminé en Q1 ; secteur 1 d'un tour commencé aux stands |
| `not_provided` | Le fournisseur ne la propose pas pour cette période | Immobilisation avant octobre 2024 |
| `invalid` | Reçue hors de son domaine, retirée, valeur d'origine conservée | Accélérateur à 104 % |

Pour Abu Dhabi 2026 : 258 valeurs `absent`, 237 `not_applicable`, 1 `invalid`.

## Tables Gold

| Table | Une ligne | Rôle |
| --- | --- | --- |
| `dim_season`, `dim_circuit`, `dim_driver`, `dim_constructor`, `dim_event`, `dim_session` | Une entité | Dimensions |
| `fact_entry` | Pilote et séance | Numéro et écurie du jour |
| `fact_race_result`, `fact_qualifying_result` | Pilote et séance | Résultats officiels |
| `fact_lap` | Tour | Temps, secteurs, pneus, état de piste, motif d'exclusion du rythme |
| `fact_stint`, `fact_pit_stop`, `fact_weather` | Relais, arrêt, relevé | Faits de course |
| `fact_season_result`, `fact_season_qualifying` | Pilote et course, sur toutes les saisons chargées | Résultats officiels de l'historique |
| `fact_telemetry_sample` | Mesure d'un tour échantillonné | Points reçus, avec leur distance estimée |
| `fact_telemetry_trace` | Point d'un tour comparé | 300 points par tour |
| `mart_qualifying` | Pilote et phase | Temps officiel, recalculé, écart |
| `mart_race_pace` | Pilote | Rythme et régularité |
| `mart_stint` | Relais | Médiane et tendance |
| `mart_teammates` | Écurie et séance | Écart entre coéquipiers |
| `mart_weekend` | Pilote | Des qualifications à l'arrivée |
| `mart_sector` | Pilote et séance | Meilleurs secteurs, tour théorique |
| `mart_strategy`, `mart_strategy_group` | Pilote ; enchaînement de gommes | Relais, arrêts, places gagnées |
| `mart_driver_season`, `mart_driver_career` | Pilote et saison ; pilote | Victoires, podiums, abandons, qualifications |
| `mart_teammate_season` | Paire de coéquipiers, écurie et saison | Duels en course et en qualifications |
| `mart_constructor_season` | Écurie et saison | Part des points, fiabilité |
| `mart_circuit_event` | Édition d'un Grand Prix | Vainqueur, meilleurs temps, évolution |
| `mart_circuit`, `mart_constructor_circuit` | Pilote et circuit ; écurie et circuit | Performance par circuit |
| `mart_telemetry_lap` | Tour échantillonné | Vitesses, pleine charge, freinage, rapports |
| `mart_telemetry_comparison`, `mart_telemetry_delta` | Paire de pilotes, point | Écart de télémétrie |

La table `setting` conserve les seuils utilisés pour construire la base. Le sens des indicateurs est décrit dans [05_ANALYTICS_CATALOG.md](05_ANALYTICS_CATALOG.md).

## Contrats de publication

| Fichier | Schéma | Contenu |
| --- | --- | --- |
| `manifest.json` | `manifest.schema.json` | Fichiers, empreintes, état des Grands Prix |
| `metrics.json` | `metrics.schema.json` | Définition et limites de chaque indicateur |
| `seasons/index.json` | `seasons_index.schema.json` | Saisons chargées, avancement, leaders |
| `season.json` | `season.schema.json` | Calendrier, identités, classements |
| `drivers.json` | `season_drivers.schema.json` | Pilotes de la saison, duels de coéquipiers |
| `constructors.json` | `season_constructors.schema.json` | Écuries de la saison |
| `results.json` de la saison | `season_results.schema.json` | Résultats de chaque course et sprint |
| `drivers/index.json` | `drivers_index.schema.json` | Totaux des saisons chargées par pilote |
| `constructors/index.json` | `constructors_index.schema.json` | Historique par écurie |
| `circuits/index.json` | `circuits_index.schema.json` | Liste des circuits |
| `circuits/<circuit>.json` | `circuit.schema.json` | Éditions, pilotes et écuries sur ce circuit |
| `event.json` | `event.schema.json` | Séances, météo, week-end, coéquipiers, qualité |
| `Q/results.json` | `qualifying_results.schema.json` | Temps, écarts, motifs des vides |
| `R/results.json` | `race_results.schema.json` | Résultats, rythme, relais, arrêts |
| `Q/laps.json`, `R/laps.json` | `laps.schema.json` | Tours en colonnes parallèles |
| `Q/sectors.json`, `R/sectors.json` | `sectors.schema.json` | Meilleurs secteurs, tour théorique |
| `R/strategy.json` | `strategy.schema.json` | Relais, arrêts, groupes de stratégies |
| `Q/telemetry.json` | `telemetry_comparison.schema.json` | Tracés comparés, marqués comme estimation |
| `Q/telemetry/<pilote>.json` | `lap_trace.schema.json` | Un tour par pilote, réduit sans lissage |

## Dictionnaire

Cette partie est générée depuis `src/corde/models/silver.py` et `config/authority.toml` par `scripts/make_data_dictionary.py`. Un test échoue si elle ne correspond plus au code.

<!-- dictionnaire : début (généré) -->

### Autorité par donnée

| Donnée | Autorité | Contrôle | Règle |
| --- | --- | --- | --- |
| `calendar` | Jolpica | OpenF1 | Rapprochement par instant UTC de départ de la course, jamais par nom ni par numéro de manche. |
| `identity` | Jolpica | OpenF1 | Numéro de voiture valable pour une séance seulement, confirmé par le code à trois lettres. |
| `race_result` | Jolpica | OpenF1 | Position, points et temps total comparés pour chaque pilote. |
| `qualifying_result` | Jolpica | OpenF1 | Q1, Q2 et Q3 officiels comparés au meilleur tour valide recalculé. |
| `standings` | Jolpica | aucun | Classements repris tels quels, jamais recalculés. |
| `lap` | OpenF1 | Jolpica | Avant 2023, OpenF1 ne couvre pas : Jolpica deviendrait l'autorité (tours depuis 1996, sans secteurs). |
| `pit_stop` | OpenF1 | Jolpica | OpenF1 distingue voie des stands et immobilisation ; Jolpica ne donne que la voie des stands. Jolpica prend le relais pour une course dont OpenF1 ne donne aucun arrêt (six premières de 2023) : la colonne `source` le dit. |
| `stint` | OpenF1 | aucun | Seule source gratuite testée pour les pneumatiques. |
| `weather` | OpenF1 | aucun | Seule source gratuite testée. |
| `race_control` | OpenF1 | aucun | Sert aussi à reconnaître les tours annulés et les neutralisations. |
| `telemetry` | OpenF1 | aucun | FastF1 exige un abonnement F1TV depuis la version 3.9 : non utilisé. |
| `history` | F1DB | Jolpica | Calendriers, résultats, qualifications, arrêts et classements de la chaîne historique, depuis 2010. Seule base des exports publics tant qu'aucun accord n'ouvre Jolpica et OpenF1. |

### Tables Silver

#### `circuit`

Une ligne : un circuit utilisé dans la saison. Partition : saison. Clé : `season`, `circuit_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `circuit_id` | String | | non | | Identifiant interne `cir_…` |
| `name` | String | | non | | Nom du circuit |
| `locality` | String | | non | | Ville |
| `country` | String | | non | | Pays |
| `latitude` | Float64 | degrés | non | -90 à 90 | Latitude |
| `longitude` | Float64 | degrés | non | -180 à 180 | Longitude |

#### `driver`

Une ligne : un pilote inscrit dans la saison. Partition : saison. Clé : `season`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `driver_id` | String | | non | | Identifiant interne `drv_…`, stable d'une saison à l'autre |
| `given_name` | String | | non | | Prénom |
| `family_name` | String | | non | | Nom |
| `code` | String | | oui | | Code à trois lettres |
| `date_of_birth` | Date | | oui | | Date de naissance |
| `nationality` | String | | oui | | Nationalité (libellé anglais de la source) |

#### `constructor`

Une ligne : une écurie engagée dans la saison. Partition : saison. Clé : `season`, `constructor_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `constructor_id` | String | | non | | Identifiant interne `con_…` |
| `name` | String | | non | | Nom de l'écurie |
| `nationality` | String | | oui | | Nationalité (libellé anglais de la source) |

#### `event`

Une ligne : un Grand Prix du calendrier. Partition : saison. Clé : `event_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `event_id` | String | | non | | `evt_AAAAMMJJ`, date UTC de la course |
| `season` | Int32 | | non | | Saison |
| `round` | Int32 | | non | | Numéro de manche : attribut modifiable, jamais une clé |
| `name` | String | | non | | Nom du Grand Prix |
| `circuit_id` | String | | non | | Circuit |
| `race_start_utc` | instant UTC | UTC | non | | Départ prévu de la course |
| `has_sprint` | Boolean | | non | | Week-end avec sprint |
| `qualifying_start_utc` | instant UTC | UTC | oui | | Départ prévu des qualifications |

#### `driver_standing`

Une ligne : un pilote au classement de la saison. Partition : saison. Clé : `season`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `driver_id` | String | | non | | Pilote |
| `position` | Int32 | | oui | | Rang au championnat |
| `points` | Float64 | points | non | 0 à 1000 | Points |
| `wins` | Int32 | | non | 0 à 30 | Victoires |

#### `constructor_standing`

Une ligne : une écurie au classement de la saison. Partition : saison. Clé : `season`, `constructor_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `constructor_id` | String | | non | | Écurie |
| `position` | Int32 | | oui | | Rang au championnat |
| `points` | Float64 | points | non | 0 à 2000 | Points |
| `wins` | Int32 | | non | 0 à 30 | Victoires |

#### `season_result`

Une ligne : un pilote dans une course ou un sprint de la saison. Partition : saison. Clé : `event_id`, `session_code`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `event_id` | String | | non | | Grand Prix |
| `session_code` | String | | non | | R (course) ou S (sprint) |
| `driver_id` | String | | non | | Pilote |
| `constructor_id` | String | | non | | Écurie |
| `position` | Int32 | | non | 1 à 40 | Rang d'affichage, abandons compris |
| `position_text` | String | | non | | Rang officiel ou R, D, W… |
| `grid` | Int32 | | oui | 0 à 40 | Place sur la grille, 0 = départ des stands |
| `laps` | Int32 | tours | oui | 0 à 200 | Tours terminés ; pour certains disqualifiés, 0 chez Jolpica et vide chez F1DB |
| `status` | String | | non | | Finished, Lapped, Retired… ou motif d'abandon de la source |
| `points` | Float64 | points | non | 0 à 60 | Points de la séance |
| `total_time_ms` | Int64 | ms | oui | | Temps total ; vide si non classé, ou attardé chez F1DB |
| `fastest_lap_ms` | Int32 | ms | oui | 45000 à 7200000 | Meilleur temps officiel |

#### `season_qualifying`

Une ligne : un pilote aux qualifications d'un Grand Prix de la saison. Partition : saison. Clé : `event_id`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `event_id` | String | | non | | Grand Prix |
| `driver_id` | String | | non | | Pilote |
| `constructor_id` | String | | non | | Écurie |
| `position` | Int32 | | non | 1 à 40 | Rang en qualifications, avant pénalités |
| `q1_ms` | Int32 | ms | oui | 45000 à 7200000 | Meilleur temps officiel de Q1 |
| `q2_ms` | Int32 | ms | oui | 45000 à 7200000 | Meilleur temps officiel de Q2 |
| `q3_ms` | Int32 | ms | oui | 45000 à 7200000 | Meilleur temps officiel de Q3 |

#### `season_pit_stop`

Une ligne : un passage aux stands d'une course de la saison. Partition : saison. Clé : `event_id`, `driver_id`, `stop`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `event_id` | String | | non | | Grand Prix |
| `driver_id` | String | | non | | Pilote |
| `stop` | Int32 | | non | 1 à 100 | Numéro du passage pour ce pilote |
| `lap` | Int32 | | non | 0 à 200 | Tour du passage |
| `pit_lane_ms` | Int32 | ms | oui | 1000 à 14400000 | Temps dans la voie des stands, attente comprise si la course est suspendue |

#### `season_provenance`

Une ligne : une ressource utilisée pour une saison. Partition : saison. Clé : `season`, `provider`, `resource`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison |
| `provider` | String | | non | | Fournisseur |
| `resource` | String | | non | | Endpoint |
| `record_count` | Int32 | | non | | Enregistrements lus |
| `collected_at` | instant UTC | UTC | non | | Première collecte de ce contenu |
| `checked_at` | instant UTC | UTC | non | | Dernière interrogation du fournisseur |
| `version` | String | | oui | | Version publiée par le fournisseur, s'il en publie |
| `url` | String | | oui | | Adresse de cette version |

#### `xref`

Une ligne : une clé de fournisseur. Partition : saison. Clé : `season`, `entity`, `provider`, `provider_key`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `season` | Int32 | | non | | Saison de validité de la correspondance |
| `entity` | String | | non | | `driver`, `constructor`, `circuit` ou `event` |
| `provider` | String | | non | | `jolpica`, `openf1` ou `f1db` |
| `provider_key` | String | | non | | Clé chez le fournisseur |
| `internal_id` | String | | non | | Identifiant interne correspondant |
| `method` | String | | non | | Règle de rapprochement appliquée |

#### `session`

Une ligne : une séance. Partition : Grand Prix. Clé : `session_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | `<event_id>_<code>`, code Q ou R |
| `event_id` | String | | non | | Grand Prix |
| `season` | Int32 | | non | | Saison |
| `code` | String | | non | | Q (qualifications) ou R (course) |
| `openf1_session_key` | Int64 | | non | | Clé OpenF1 |
| `starts_at` | instant UTC | UTC | non | | Début prévu |
| `ends_at` | instant UTC | UTC | non | | Fin prévue |
| `utc_offset_min` | Int32 | minutes | non | -720 à 840 | Décalage de l'heure locale |

#### `entry`

Une ligne : un pilote dans une séance. Partition : Grand Prix. Clé : `session_id`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `constructor_id` | String | | non | | Écurie pour cette séance |
| `car_number` | Int32 | | non | 1 à 99 | Numéro porté pendant cette séance uniquement |
| `code` | String | | non | | Code affiché |
| `team_colour` | String | | oui | | Couleur RRGGBB |

#### `race_result`

Une ligne : un pilote classé ou non en course. Partition : Grand Prix. Clé : `session_id`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `constructor_id` | String | | non | | Écurie |
| `position` | Int32 | | non | 1 à 40 | Rang d'affichage, abandons compris |
| `position_text` | String | | non | | Rang officiel ou R, D, W… |
| `grid` | Int32 | | non | 0 à 40 | Place sur la grille |
| `laps` | Int32 | tours | non | 0 à 200 | Tours terminés ; 0 pour certains disqualifiés |
| `status` | String | | non | | Finished, Lapped, Retired… |
| `points` | Float64 | points | non | 0 à 60 | Points de la course |
| `total_time_ms` | Int64 | ms | motivé | | Temps total |
| `fastest_lap_number` | Int32 | | motivé | | Tour du meilleur temps officiel |
| `fastest_lap_ms` | Int32 | ms | motivé | 45000 à 7200000 | Meilleur temps officiel |

#### `qualifying_result`

Une ligne : un pilote en qualifications. Partition : Grand Prix. Clé : `session_id`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `constructor_id` | String | | non | | Écurie |
| `position` | Int32 | | non | 1 à 40 | Rang en qualifications, avant pénalités |
| `q1_ms` | Int32 | ms | motivé | 45000 à 7200000 | Meilleur temps officiel de Q1 |
| `q2_ms` | Int32 | ms | motivé | 45000 à 7200000 | Meilleur temps officiel de Q2 |
| `q3_ms` | Int32 | ms | motivé | 45000 à 7200000 | Meilleur temps officiel de Q3 |

#### `lap`

Une ligne : un tour d'un pilote. Partition : Grand Prix. Clé : `session_id`, `driver_id`, `lap_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `lap_number` | Int32 | | non | | Numéro du tour dans la séance (numérotation OpenF1) |
| `started_at` | instant UTC | UTC | motivé | | Début du tour, approximatif selon OpenF1 |
| `lap_time_ms` | Int32 | ms | motivé | 45000 à 7200000 | Durée du tour |
| `sector1_ms` | Int32 | ms | motivé | 10000 à 7200000 | Secteur 1 |
| `sector2_ms` | Int32 | ms | motivé | 10000 à 7200000 | Secteur 2 |
| `sector3_ms` | Int32 | ms | motivé | 10000 à 7200000 | Secteur 3 |
| `speed_i1_kmh` | Int32 | km/h | motivé | 0 à 400 | Vitesse au premier point intermédiaire |
| `speed_i2_kmh` | Int32 | km/h | motivé | 0 à 400 | Vitesse au second point intermédiaire |
| `speed_trap_kmh` | Int32 | km/h | motivé | 0 à 400 | Vitesse au radar |
| `is_out_lap` | Boolean | | non | | Tour commencé depuis les stands |
| `is_in_lap` | Boolean | | non | | Tour terminé aux stands (déduit) |
| `is_deleted` | Boolean | | non | | Temps annulé par la direction de course |
| `track_status` | String | | non | | `green`, `vsc`, `sc` ou `red` : pire état pendant le tour |
| `qualifying_phase` | Int32 | | oui | 1 à 3 | 1, 2 ou 3 en qualifications |
| `compound` | String | | motivé | | Gomme montée |
| `tyre_age_laps` | Int32 | tours | motivé | 0 à 100 | Âge du train au début du tour |
| `stint_number` | Int32 | | motivé | | Relais |
| `correction` | String | | oui | | Vide, sauf si OpenF1 a confondu deux tours : `time_from_jolpica` ou `renumbered` |

#### `lap_reference`

Une ligne : un tour de course selon Jolpica. Partition : Grand Prix. Clé : `session_id`, `driver_id`, `lap_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `lap_number` | Int32 | | non | | Numéro du tour |
| `lap_time_ms` | Int32 | ms | non | 45000 à 7200000 | Durée du tour |
| `position` | Int32 | | non | 1 à 40 | Position à la fin du tour |

#### `result_reference`

Une ligne : un pilote classé selon OpenF1 (contrôle). Partition : Grand Prix. Clé : `session_id`, `driver_id`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `position` | Int32 | | oui | | Rang ; vide si non classé |
| `laps` | Int32 | tours | oui | | Tours terminés |
| `points` | Float64 | points | oui | | Points, en course seulement |
| `total_time_ms` | Int64 | ms | oui | | Temps total ; vide pour un pilote à un tour ou plus |
| `outcome` | String | | oui | | `dnf`, `dns` ou `dsq` ; vide si le pilote est classé |

#### `stint`

Une ligne : un relais pneumatique. Partition : Grand Prix. Clé : `session_id`, `driver_id`, `stint_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `stint_number` | Int32 | | non | | Ordre du relais |
| `compound` | String | | oui | | SOFT, MEDIUM, HARD, INTERMEDIATE ou WET |
| `first_lap` | Int32 | | non | | Premier tour |
| `last_lap` | Int32 | | non | | Dernier tour |
| `tyre_age_at_start_laps` | Int32 | tours | oui | | Âge du train au départ du relais |

#### `pit_stop`

Une ligne : un passage aux stands. Partition : Grand Prix. Clé : `session_id`, `driver_id`, `lap_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `lap_number` | Int32 | | non | | Tour de rentrée |
| `recorded_at` | instant UTC | UTC | non | | Sortie de la voie des stands |
| `pit_lane_ms` | Int32 | ms | motivé | | Temps passé dans la voie des stands |
| `stationary_ms` | Int32 | ms | motivé | | Temps d'immobilisation |
| `reference_pit_lane_ms` | Int32 | ms | oui | | Voie des stands selon Jolpica (contrôle) |
| `track_status` | String | | non | | État de piste au milieu du passage ; `red` : course suspendue |
| `source` | String | | non | | `openf1`, ou `jolpica` quand OpenF1 ne donne aucun arrêt de la course |

#### `weather`

Une ligne : un relevé météo (environ un par minute). Partition : Grand Prix. Clé : `session_id`, `recorded_at`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `recorded_at` | instant UTC | UTC | non | | Instant du relevé |
| `air_temperature_c` | Float64 | °C | oui | -10 à 60 | Air |
| `track_temperature_c` | Float64 | °C | oui | -10 à 80 | Piste |
| `humidity_pct` | Float64 | % | oui | 0 à 100 | Humidité relative |
| `pressure_mbar` | Float64 | mbar | oui | 700 à 1100 | Pression |
| `wind_speed_ms` | Float64 | m/s | oui | 0 à 50 | Vent |
| `wind_direction_deg` | Int32 | degrés | oui | 0 à 360 | Direction du vent |
| `is_raining` | Boolean | | oui | | Pluie détectée |

#### `race_control`

Une ligne : un message de la direction de course. Partition : Grand Prix. Clé : `session_id`, `message_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `message_number` | Int32 | | non | | Rang du message dans la séance |
| `recorded_at` | instant UTC | UTC | non | | Instant du message |
| `category` | String | | oui | | Flag, SafetyCar, SessionStatus, Other… |
| `flag` | String | | oui | | Drapeau |
| `scope` | String | | oui | | Track, Sector ou Driver |
| `lap_number` | Int32 | | oui | | Tour (course seulement) |
| `message` | String | | oui | | Texte d'origine |

#### `deleted_lap`

Une ligne : une annulation de temps annoncée. Partition : Grand Prix. Clé : `session_id`, `message_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `message_number` | Int32 | | non | | Message d'origine dans `race_control` |
| `driver_id` | String | | non | | Pilote |
| `fia_lap_number` | Int32 | | oui | | Numéro de tour écrit par la FIA |
| `lap_number` | Int32 | | oui | | Tour OpenF1 retrouvé |
| `method` | String | | non | | `time`, `clock`, `reinstated` ou `unresolved` |

#### `telemetry_lap`

Une ligne : un tour dont la télémétrie est échantillonnée. Partition : Grand Prix. Clé : `session_id`, `driver_id`, `lap_number`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `lap_number` | Int32 | | non | | Tour échantillonné : meilleur tour valide du pilote, ou tour demandé |
| `is_featured` | Boolean | | non | | Tour retenu pour la comparaison publiée |
| `is_requested` | Boolean | | oui | | Tour ajouté à la demande et conservé ensuite |

#### `telemetry_car`

Une ligne : un échantillon voiture (environ 4 Hz). Partition : Grand Prix. Clé : `session_id`, `driver_id`, `lap_number`, `recorded_at`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `lap_number` | Int32 | | non | | Tour échantillonné |
| `recorded_at` | instant UTC | UTC | non | | Instant de la mesure |
| `speed_kmh` | Int32 | km/h | motivé | 0 à 400 | Vitesse |
| `engine_rpm` | Int32 | tr/min | motivé | 0 à 16000 | Régime moteur |
| `gear` | Int32 | | motivé | 0 à 8 | Rapport engagé, 0 = point mort |
| `throttle_pct` | Int32 | % | motivé | 0 à 100 | Accélérateur |
| `brake_pct` | Int32 | % | motivé | 0 à 100 | Frein : 0 ou 100, pas une pression |
| `drs_code` | Int32 | | motivé | | Code DRS brut, sans objet depuis 2026 |

#### `telemetry_position`

Une ligne : une position sur la piste (environ 4 Hz). Partition : Grand Prix. Clé : `session_id`, `driver_id`, `lap_number`, `recorded_at`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `session_id` | String | | non | | Séance |
| `driver_id` | String | | non | | Pilote |
| `lap_number` | Int32 | | non | | Tour échantillonné |
| `recorded_at` | instant UTC | UTC | non | | Instant de la mesure |
| `x` | Int32 | unité non documentée | non | | Abscisse, repère propre au circuit |
| `y` | Int32 | unité non documentée | non | | Ordonnée |
| `z` | Int32 | unité non documentée | non | | Altitude |

#### `missing_value`

Une ligne : une valeur vide et son motif. Partition : Grand Prix. Clé : `table_name`, `record_key`, `column_name`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `event_id` | String | | non | | Grand Prix |
| `table_name` | String | | non | | Table concernée |
| `record_key` | String | | non | | Clé de la ligne, composantes séparées par `|` |
| `column_name` | String | | non | | Colonne concernée |
| `reason` | String | | non | | `absent`, `not_applicable`, `not_provided` ou `invalid` |
| `rule` | String | | non | | Règle qui a attribué le motif |
| `raw_value` | String | | oui | | Valeur d'origine si elle a été retirée |

#### `rejected_record`

Une ligne : un enregistrement reçu mais écarté de Silver. Partition : Grand Prix. Clé : `event_id`, `table_name`, `record_key`, `reason`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `event_id` | String | | non | | Grand Prix |
| `table_name` | String | | non | | Table qui l'aurait reçu |
| `record_key` | String | | non | | Clé de la ligne, composantes séparées par `|` |
| `reason` | String | | non | | `identical_duplicate`, `never_started`, `unknown_car`, `before_start` ou `incomplete` |
| `occurrences` | Int32 | | non | | Nombre d'enregistrements écartés |
| `raw_value` | String | | non | | Enregistrement d'origine, en JSON |

#### `provenance`

Une ligne : une ressource utilisée pour un Grand Prix. Partition : Grand Prix. Clé : `event_id`, `provider`, `resource`, `scope`.

| Colonne | Type | Unité | Vide admis | Plage | Description |
| --- | --- | --- | --- | --- | --- |
| `event_id` | String | | non | | Grand Prix |
| `provider` | String | | non | | Fournisseur |
| `resource` | String | | non | | Endpoint |
| `scope` | String | | non | | `season`, `Q`, `R`, ou un tour : `Q:pilote`, `R:pilote:tour` |
| `record_count` | Int32 | | non | | Enregistrements lus |
| `collected_at` | instant UTC | UTC | non | | Première collecte de ce contenu |
| `checked_at` | instant UTC | UTC | non | | Dernière interrogation du fournisseur |

<!-- dictionnaire : fin -->
