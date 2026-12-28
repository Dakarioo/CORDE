# Contrats des analyses et des exports

## Performance Engine

`PerformanceEngine` lit la base Gold et rend des objets structurés. Il ne contient aucune logique d'affichage et n'envoie aucune requête.

```python
from corde.config import Settings
from corde.performance import PerformanceEngine

with PerformanceEngine.open(Settings.load()) as engine:
    duel = engine.compare_drivers(2026, "ANT", "RUS")
    print(duel.results["race_pace_delta_pct"], duel.warnings)
```

La même analyse s'obtient en JSON depuis un terminal :

```powershell
uv run corde analyze drivers season=2026 driver_a=ANT driver_b=RUS
```

| Méthode | Commande | Question |
| --- | --- | --- |
| `compare_drivers` | `drivers` | Deux pilotes sur une saison, un circuit, une course ou plusieurs saisons |
| `compare_teammates` | `teammates` | Toutes les paires d'une écurie pendant une saison |
| `compare_driver_seasons` | `driver-seasons` | Un pilote d'une saison à l'autre |
| `compare_constructors` | `constructors` | Deux écuries, par leur meilleure voiture de chaque course |
| `compare_laps` | `laps` | Deux tours d'une séance : secteurs, écart progressif, profils |
| `analyze_race_pace` | `race-pace` | Rythme de chaque pilote d'une course |
| `analyze_stints` | `stints` | Relais et gommes d'une course |
| `compare_strategies` | `strategies` | Stratégies d'une course |
| `analyze_circuit` | `circuit` | Éditions d'un circuit |
| `analyze_season` | `season` | Forme, écuries et stratégies d'une saison |
| `analyze_history` | `history` | Trajectoires sur plusieurs saisons |

Un pilote se désigne par son identifiant (`drv_russell`), sa clé (`russell`) ou son code (`RUS`). Un nom inconnu ou ambigu lève `UnknownSubject` ; des données non chargées lèvent `NoData`.

## Enveloppe d'un résultat

| Champ | Contenu |
| --- | --- |
| `kind`, `calculation_version`, `engine_version` | Nom de l'analyse et versions du calcul et du moteur |
| `data_updated_at`, `sources` | Dernier changement constaté des données, fournisseurs, licence, attribution |
| `scope`, `subjects` | Saison, Grands Prix, séance ; identifiants et noms |
| `parameters` | Seuils qui changent le résultat |
| `results` | Résultats |
| `units` | Unité de chaque nombre de `results` |
| `method` | Règles appliquées |
| `observations` | Nombre de courses, de tours ou de relais utilisés |
| `exclusions` | Motif, nombre et sujet de chaque exclusion |
| `warnings` | Limites propres à ce résultat |

Un nombre sans unité déclarée lève une erreur : il ne peut pas sortir. `calculation_version` change dès qu'une formule, un seuil par défaut ou une règle d'exclusion modifie un résultat. Elle vaut 1.5.0.

## Exports statiques

Contrat 1.2.0. Sept types de fichiers s'ajoutent ; les fichiers des versions 1.0.0 et 1.1.0 restent valides.

| Fichier | Type | Contenu |
| --- | --- | --- |
| `seasons/<année>/<gp>/Q/telemetry/index.json` | `telemetry_index` | Tours comparables, horloge, incertitude, freinages, profils |
| `seasons/<année>/<gp>/R/telemetry/index.json` | `telemetry_index` | Même chose pour les tours de course demandés |
| `seasons/<année>/<gp>/<séance>/telemetry/<pilote>-<tour>.json` | `lap_trace` | Tracé d'un tour demandé |
| `seasons/<année>/<gp>/R/pace.json` | `race_pace` | Rythme relatif tour par tour, motif de chaque tour écarté |
| `seasons/<année>/<gp>/R/stints.json` | `stint_evolution` | Relais, gommes, comparaison des gommes |
| `seasons/<année>/performance.json` | `season_performance` | Une colonne par course et par pilote |
| `seasons/<année>/teammates.json` | `season_teammates` | Duels de coéquipiers avec leurs intervalles |
| `seasons/<année>/strategies.json` | `season_strategies` | Bilan par nombre d'arrêts, arrivée attendue |
| `history/trends.json` | `trends` | Pilotes et écuries par saison |

`circuits/<circuit>.json` reçoit un champ `profiles`, `R/strategy.json` quatre champs, et chaque tracé réduit annonce `max_time_error_ms`.

### Données atomiques plutôt que combinaisons

Une saison compte plus de 200 paires de pilotes. Aucun fichier n'est produit par paire. `performance.json` suffit à recalculer un duel ; deux tracés suffisent à recalculer un écart. Seuls les intervalles des coéquipiers sont précalculés, car ils demandent 2 000 tirages.

Un test refait le duel d'une saison à partir de `performance.json` et retrouve le résultat du moteur. Un autre relit l'écart de deux tours dans les tracés réduits.

### Comparer deux tours côté lecteur

1. Lire `telemetry/index.json` pour connaître les tours disponibles et l'incertitude de la séance. Si `is_distance_consistent` vaut faux pour l'un des deux tours, n'afficher que les secteurs.
2. Charger les deux fichiers désignés par `path`.
3. À chaque `position`, interpoler `at_ms` dans les deux tracés et soustraire.
4. Ne rien tracer dans un intervalle de `gaps`.
5. Afficher à côté de l'écart son incertitude locale : `coordinate_gap_p90_m` × 3 600 ÷ vitesse de la voiture la plus lente en km/h, en millisecondes.

La réduction ajoute au plus la somme des deux `max_time_error_ms`. Sur le meilleur tour d'Antonelli et celui de Russell à Abu Dhabi, cette somme est de 74 ms, sous l'incertitude de la méthode.

### Ce que la réduction conserve

Extrêmes de vitesse, changements de frein et de rapport, ouvertures et lâchers d'accélérateur, creux et sommets, bords des trous. La règle date de la phase 02 et n'a pas changé. L'erreur de temps est désormais mesurée et publiée.

## Évolution du modèle Silver

| Changement | Effet |
| --- | --- |
| Clé des mesures de télémétrie : numéro du tour ajouté | Un pilote peut avoir plusieurs tours échantillonnés dans une séance |
| `telemetry_lap.is_requested` | Distingue un tour demandé du meilleur tour |

Des données Silver écrites en phase 02 échouent au contrôle `explained_telemetry_car`. La commande suivante les refait depuis Bronze, sans requête :

```powershell
uv run corde export --from-bronze
```

## Droits sur les données

Relevé des conditions le 28 décembre 2026.

| Source | Conditions |
| --- | --- |
| Jolpica | CC BY-NC-SA 4.0, conditions datées du 5 décembre 2026 : usage non commercial |
| OpenF1 | CC BY-NC-SA 4.0 ; offre gratuite « intended for educational purposes, personal learning projects, research, and non-commercial fan engagement ». Pour tout autre usage, contacter le fournisseur |

Cinq usages sont distingués.

| Catégorie | Contenu | Situation |
| --- | --- | --- |
| Données utilisées seulement en local | Bronze, Silver, Gold, démonstrations | Dossier `data/`, hors Git |
| Données dérivées | Écarts progressifs, tracés réduits, rythme par tour | Produites en local ; mise en ligne bloquée |
| Agrégations statistiques | Médianes, duels, tendances | Quelques valeurs citées dans ces rapports, avec leur source ; fichiers bloqués |
| Données redistribuées | Résultats, tours et secteurs dans les exports | Mise en ligne bloquée |
| Exports publics | Site, Release, artefact téléchargeable | Aucun |

La licence autorise le partage non commercial avec attribution et partage à l'identique. OpenF1 décrit pourtant une liste d'usages plus étroite, et la mise en ligne d'un jeu dérivé n'y figure pas clairement. La gratuité ne suffit pas à conclure : la mise en ligne reste bloquée jusqu'à une réponse des fournisseurs.

Le blocage est appliqué, pas seulement écrit :

- `config/sources.toml` déclare `public_redistribution = false` pour chaque source ;
- `corde rights` transmet la décision aux workflows ;
- la Release, les pages et le déploiement exigent cette autorisation, en plus de la variable `CORDE_PAGES` ;
- l'artefact d'exécution exclut le journal des valeurs modifiées ;
- un test échoue si une étape de publication perd cette condition.

Il reste une exposition limitée. Le cache d'Actions contient Bronze et la dernière publication. Il ne se télécharge pas depuis l'interface, mais un workflow lancé depuis une proposition de modification externe peut le lire une fois approuvé par le propriétaire. Les journaux d'exécution, publics, citent quelques valeurs isolées comme exemples d'alerte.

La publication du code source ne dépend pas de ce blocage.
