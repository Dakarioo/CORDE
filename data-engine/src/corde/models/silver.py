"""Modèle Silver : seule définition des tables, des clés, des unités et des plages plausibles.

Les écritures, les contrôles de qualité et le dictionnaire de `reports/03_DATA_MODEL.md` en découlent.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

import polars as pl

UTC_INSTANT = pl.Datetime("us", "UTC")


class Missing(StrEnum):
    """Pourquoi une valeur est vide. Une cellule nulle sans motif est une erreur de qualité."""

    ABSENT = "absent"  # attendue, fournie d'ordinaire, vide cette fois
    NOT_APPLICABLE = "not_applicable"  # n'a pas de sens ici (tour non terminé, pilote éliminé avant Q2)
    NOT_PROVIDED = "not_provided"  # le fournisseur ne la propose pas pour cette période
    INVALID = "invalid"  # reçue mais hors de son domaine : retirée, valeur d'origine conservée


@dataclass(frozen=True)
class Column:
    dtype: pl.DataType | type[pl.DataType]
    description: str
    unit: str = ""
    nullable: bool = False
    # Les valeurs nulles de cette colonne doivent être justifiées dans `missing_value`.
    explain_nulls: bool = False
    bounds: tuple[float, float] | None = None


@dataclass(frozen=True)
class Table:
    name: str
    scope: str  # "season" ou "event" : une partition est toujours remplacée en entier
    grain: str
    key: tuple[str, ...]
    columns: dict[str, Column]
    references: tuple[tuple[tuple[str, ...], str, tuple[str, ...]], ...] = ()

    @property
    def schema(self) -> dict[str, pl.DataType | type[pl.DataType]]:
        return {name: column.dtype for name, column in self.columns.items()}


def _id(description: str) -> Column:
    return Column(pl.String, description)


SESSION = ((("session_id",), "session", ("session_id",)),)
SESSION_DRIVER = (*SESSION, (("driver_id",), "driver", ("driver_id",)))
SEASON_ROW = (
    (("event_id",), "event", ("event_id",)),
    (("season", "driver_id"), "driver", ("season", "driver_id")),
    (("season", "constructor_id"), "constructor", ("season", "constructor_id")),
)
KMH = (0, 400)
LAP_MS = (45_000, 7_200_000)
SECTOR_MS = (10_000, 7_200_000)

TABLES: dict[str, Table] = {
    table.name: table
    for table in [
        Table(
            "circuit", "season", "un circuit utilisé dans la saison", ("season", "circuit_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "circuit_id": _id("Identifiant interne `cir_…`"),
                "name": Column(pl.String, "Nom du circuit"),
                "locality": Column(pl.String, "Ville"),
                "country": Column(pl.String, "Pays"),
                "latitude": Column(pl.Float64, "Latitude", "degrés", bounds=(-90, 90)),
                "longitude": Column(pl.Float64, "Longitude", "degrés", bounds=(-180, 180)),
            },
        ),
        Table(
            "driver", "season", "un pilote inscrit dans la saison", ("season", "driver_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "driver_id": _id("Identifiant interne `drv_…`, stable d'une saison à l'autre"),
                "given_name": Column(pl.String, "Prénom"),
                "family_name": Column(pl.String, "Nom"),
                "code": Column(pl.String, "Code à trois lettres", nullable=True),
                "date_of_birth": Column(pl.Date, "Date de naissance", nullable=True),
                "nationality": Column(pl.String, "Nationalité (libellé anglais de la source)", nullable=True),
            },
        ),
        Table(
            "constructor", "season", "une écurie engagée dans la saison", ("season", "constructor_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "constructor_id": _id("Identifiant interne `con_…`"),
                "name": Column(pl.String, "Nom de l'écurie"),
                "nationality": Column(pl.String, "Nationalité (libellé anglais de la source)", nullable=True),
            },
        ),
        Table(
            "event", "season", "un Grand Prix du calendrier", ("event_id",),
            {
                "event_id": _id("`evt_AAAAMMJJ`, date UTC de la course"),
                "season": Column(pl.Int32, "Saison"),
                "round": Column(pl.Int32, "Numéro de manche : attribut modifiable, jamais une clé"),
                "name": Column(pl.String, "Nom du Grand Prix"),
                "circuit_id": _id("Circuit"),
                "race_start_utc": Column(UTC_INSTANT, "Départ prévu de la course", "UTC"),
                "has_sprint": Column(pl.Boolean, "Week-end avec sprint"),
                "qualifying_start_utc": Column(UTC_INSTANT, "Départ prévu des qualifications", "UTC", True),
            },
            ((("season", "circuit_id"), "circuit", ("season", "circuit_id")),),
        ),
        Table(
            "driver_standing", "season", "un pilote au classement de la saison", ("season", "driver_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "driver_id": _id("Pilote"),
                "position": Column(pl.Int32, "Rang au championnat", nullable=True),
                "points": Column(pl.Float64, "Points", "points", bounds=(0, 1000)),
                "wins": Column(pl.Int32, "Victoires", bounds=(0, 30)),
            },
            ((("season", "driver_id"), "driver", ("season", "driver_id")),),
        ),
        Table(
            "constructor_standing", "season", "une écurie au classement de la saison", ("season", "constructor_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "constructor_id": _id("Écurie"),
                "position": Column(pl.Int32, "Rang au championnat", nullable=True),
                "points": Column(pl.Float64, "Points", "points", bounds=(0, 2000)),
                "wins": Column(pl.Int32, "Victoires", bounds=(0, 30)),
            },
            ((("season", "constructor_id"), "constructor", ("season", "constructor_id")),),
        ),
        Table(
            "season_result", "season", "un pilote dans une course ou un sprint de la saison",
            ("event_id", "session_code", "driver_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "event_id": _id("Grand Prix"),
                "session_code": Column(pl.String, "R (course) ou S (sprint)"),
                "driver_id": _id("Pilote"),
                "constructor_id": _id("Écurie"),
                "position": Column(pl.Int32, "Rang d'affichage, abandons compris", bounds=(1, 40)),
                "position_text": Column(pl.String, "Rang officiel ou R, D, W…"),
                "grid": Column(pl.Int32, "Place sur la grille, 0 = départ des stands", nullable=True, bounds=(0, 40)),
                "laps": Column(
                    pl.Int32, "Tours terminés ; pour certains disqualifiés, 0 chez Jolpica et vide chez F1DB", "tours",
                    nullable=True, bounds=(0, 200),
                ),
                "status": Column(pl.String, "Finished, Lapped, Retired… ou motif d'abandon de la source"),
                "points": Column(pl.Float64, "Points de la séance", "points", bounds=(0, 60)),
                "total_time_ms": Column(pl.Int64, "Temps total ; vide si non classé, ou attardé chez F1DB", "ms", True),
                "fastest_lap_ms": Column(pl.Int32, "Meilleur temps officiel", "ms", True, bounds=LAP_MS),
            },
            SEASON_ROW,
        ),
        Table(
            "season_qualifying", "season", "un pilote aux qualifications d'un Grand Prix de la saison",
            ("event_id", "driver_id"),
            {
                "season": Column(pl.Int32, "Saison"),
                "event_id": _id("Grand Prix"),
                "driver_id": _id("Pilote"),
                "constructor_id": _id("Écurie"),
                "position": Column(pl.Int32, "Rang en qualifications, avant pénalités", bounds=(1, 40)),
                "q1_ms": Column(pl.Int32, "Meilleur temps officiel de Q1", "ms", True, bounds=LAP_MS),
                "q2_ms": Column(pl.Int32, "Meilleur temps officiel de Q2", "ms", True, bounds=LAP_MS),
                "q3_ms": Column(pl.Int32, "Meilleur temps officiel de Q3", "ms", True, bounds=LAP_MS),
            },
            SEASON_ROW,
        ),
        Table(
            "season_pit_stop", "season", "un passage aux stands d'une course de la saison",
            ("event_id", "driver_id", "stop"),
            {
                "season": Column(pl.Int32, "Saison"),
                "event_id": _id("Grand Prix"),
                "driver_id": _id("Pilote"),
                "stop": Column(pl.Int32, "Numéro du passage pour ce pilote", bounds=(1, 100)),
                "lap": Column(pl.Int32, "Tour du passage", bounds=(0, 200)),
                "pit_lane_ms": Column(
                    pl.Int32, "Temps dans la voie des stands, attente comprise si la course est suspendue", "ms", True,
                    bounds=(1_000, 14_400_000),
                ),
            },
            (
                (("event_id",), "event", ("event_id",)),
                (("season", "driver_id"), "driver", ("season", "driver_id")),
            ),
        ),
        Table(
            "season_provenance", "season", "une ressource utilisée pour une saison", ("season", "provider", "resource"),
            {
                "season": Column(pl.Int32, "Saison"),
                "provider": Column(pl.String, "Fournisseur"),
                "resource": Column(pl.String, "Endpoint"),
                "record_count": Column(pl.Int32, "Enregistrements lus"),
                "collected_at": Column(UTC_INSTANT, "Première collecte de ce contenu", "UTC"),
                "checked_at": Column(UTC_INSTANT, "Dernière interrogation du fournisseur", "UTC"),
                "version": Column(pl.String, "Version publiée par le fournisseur, s'il en publie", "", True),
                "url": Column(pl.String, "Adresse de cette version", "", True),
            },
        ),
        Table(
            "xref", "season", "une clé de fournisseur", ("season", "entity", "provider", "provider_key"),
            {
                "season": Column(pl.Int32, "Saison de validité de la correspondance"),
                "entity": Column(pl.String, "`driver`, `constructor`, `circuit` ou `event`"),
                "provider": Column(pl.String, "`jolpica`, `openf1` ou `f1db`"),
                "provider_key": Column(pl.String, "Clé chez le fournisseur"),
                "internal_id": _id("Identifiant interne correspondant"),
                "method": Column(pl.String, "Règle de rapprochement appliquée"),
            },
        ),
        Table(
            "session", "event", "une séance", ("session_id",),
            {
                "session_id": _id("`<event_id>_<code>`, code Q ou R"),
                "event_id": _id("Grand Prix"),
                "season": Column(pl.Int32, "Saison"),
                "code": Column(pl.String, "Q (qualifications) ou R (course)"),
                "openf1_session_key": Column(pl.Int64, "Clé OpenF1"),
                "starts_at": Column(UTC_INSTANT, "Début prévu", "UTC"),
                "ends_at": Column(UTC_INSTANT, "Fin prévue", "UTC"),
                "utc_offset_min": Column(pl.Int32, "Décalage de l'heure locale", "minutes", bounds=(-720, 840)),
            },
            ((("event_id",), "event", ("event_id",)),),
        ),
        Table(
            "entry", "event", "un pilote dans une séance", ("session_id", "driver_id"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "constructor_id": _id("Écurie pour cette séance"),
                "car_number": Column(pl.Int32, "Numéro porté pendant cette séance uniquement", bounds=(1, 99)),
                "code": Column(pl.String, "Code affiché"),
                "team_colour": Column(pl.String, "Couleur RRGGBB", nullable=True),
            },
            SESSION_DRIVER,
        ),
        Table(
            "race_result", "event", "un pilote classé ou non en course", ("session_id", "driver_id"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "constructor_id": _id("Écurie"),
                "position": Column(pl.Int32, "Rang d'affichage, abandons compris", bounds=(1, 40)),
                "position_text": Column(pl.String, "Rang officiel ou R, D, W…"),
                "grid": Column(pl.Int32, "Place sur la grille", bounds=(0, 40)),
                "laps": Column(pl.Int32, "Tours terminés ; 0 pour certains disqualifiés", "tours", bounds=(0, 200)),
                "status": Column(pl.String, "Finished, Lapped, Retired…"),
                "points": Column(pl.Float64, "Points de la course", "points", bounds=(0, 60)),
                "total_time_ms": Column(pl.Int64, "Temps total", "ms", True, True),
                "fastest_lap_number": Column(pl.Int32, "Tour du meilleur temps officiel", "", True, True),
                "fastest_lap_ms": Column(pl.Int32, "Meilleur temps officiel", "ms", True, True, LAP_MS),
            },
            SESSION_DRIVER,
        ),
        Table(
            "qualifying_result", "event", "un pilote en qualifications", ("session_id", "driver_id"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "constructor_id": _id("Écurie"),
                "position": Column(pl.Int32, "Rang en qualifications, avant pénalités", bounds=(1, 40)),
                "q1_ms": Column(pl.Int32, "Meilleur temps officiel de Q1", "ms", True, True, LAP_MS),
                "q2_ms": Column(pl.Int32, "Meilleur temps officiel de Q2", "ms", True, True, LAP_MS),
                "q3_ms": Column(pl.Int32, "Meilleur temps officiel de Q3", "ms", True, True, LAP_MS),
            },
            SESSION_DRIVER,
        ),
        Table(
            "lap", "event", "un tour d'un pilote", ("session_id", "driver_id", "lap_number"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "lap_number": Column(pl.Int32, "Numéro du tour dans la séance (numérotation OpenF1)"),
                "started_at": Column(UTC_INSTANT, "Début du tour, approximatif selon OpenF1", "UTC", True, True),
                "lap_time_ms": Column(pl.Int32, "Durée du tour", "ms", True, True, LAP_MS),
                "sector1_ms": Column(pl.Int32, "Secteur 1", "ms", True, True, SECTOR_MS),
                "sector2_ms": Column(pl.Int32, "Secteur 2", "ms", True, True, SECTOR_MS),
                "sector3_ms": Column(pl.Int32, "Secteur 3", "ms", True, True, SECTOR_MS),
                "speed_i1_kmh": Column(pl.Int32, "Vitesse au premier point intermédiaire", "km/h", True, True, KMH),
                "speed_i2_kmh": Column(pl.Int32, "Vitesse au second point intermédiaire", "km/h", True, True, KMH),
                "speed_trap_kmh": Column(pl.Int32, "Vitesse au radar", "km/h", True, True, KMH),
                "is_out_lap": Column(pl.Boolean, "Tour commencé depuis les stands"),
                "is_in_lap": Column(pl.Boolean, "Tour terminé aux stands (déduit)"),
                "is_deleted": Column(pl.Boolean, "Temps annulé par la direction de course"),
                "track_status": Column(pl.String, "`green`, `vsc`, `sc` ou `red` : pire état pendant le tour"),
                "qualifying_phase": Column(pl.Int32, "1, 2 ou 3 en qualifications", "", True, False, (1, 3)),
                "compound": Column(pl.String, "Gomme montée", "", True, True),
                "tyre_age_laps": Column(pl.Int32, "Âge du train au début du tour", "tours", True, True, (0, 100)),
                "stint_number": Column(pl.Int32, "Relais", "", True, True),
                "correction": Column(
                    pl.String,
                    "Vide, sauf si OpenF1 a confondu deux tours : `time_from_jolpica` ou `renumbered`",
                    nullable=True,
                ),
            },
            SESSION_DRIVER,
        ),
        Table(
            "lap_reference", "event", "un tour de course selon Jolpica", ("session_id", "driver_id", "lap_number"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "lap_number": Column(pl.Int32, "Numéro du tour"),
                "lap_time_ms": Column(pl.Int32, "Durée du tour", "ms", bounds=LAP_MS),
                "position": Column(pl.Int32, "Position à la fin du tour", bounds=(1, 40)),
            },
            SESSION_DRIVER,
        ),
        Table(
            "result_reference", "event", "un pilote classé selon OpenF1 (contrôle)", ("session_id", "driver_id"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "position": Column(pl.Int32, "Rang ; vide si non classé", nullable=True),
                "laps": Column(pl.Int32, "Tours terminés", "tours", nullable=True),
                "points": Column(pl.Float64, "Points, en course seulement", "points", nullable=True),
                "total_time_ms": Column(pl.Int64, "Temps total ; vide pour un pilote à un tour ou plus", "ms", True),
                "outcome": Column(pl.String, "`dnf`, `dns` ou `dsq` ; vide si le pilote est classé", nullable=True),
            },
            SESSION_DRIVER,
        ),
        Table(
            "stint", "event", "un relais pneumatique", ("session_id", "driver_id", "stint_number"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "stint_number": Column(pl.Int32, "Ordre du relais"),
                "compound": Column(pl.String, "SOFT, MEDIUM, HARD, INTERMEDIATE ou WET", nullable=True),
                "first_lap": Column(pl.Int32, "Premier tour"),
                "last_lap": Column(pl.Int32, "Dernier tour"),
                "tyre_age_at_start_laps": Column(pl.Int32, "Âge du train au départ du relais", "tours", True),
            },
            SESSION_DRIVER,
        ),
        Table(
            "pit_stop", "event", "un passage aux stands", ("session_id", "driver_id", "lap_number"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "lap_number": Column(pl.Int32, "Tour de rentrée"),
                "recorded_at": Column(UTC_INSTANT, "Sortie de la voie des stands", "UTC"),
                "pit_lane_ms": Column(pl.Int32, "Temps passé dans la voie des stands", "ms", True, True),
                "stationary_ms": Column(pl.Int32, "Temps d'immobilisation", "ms", True, True),
                "reference_pit_lane_ms": Column(pl.Int32, "Voie des stands selon Jolpica (contrôle)", "ms", True),
                "track_status": Column(pl.String, "État de piste au milieu du passage ; `red` : course suspendue"),
                "source": Column(pl.String, "`openf1`, ou `jolpica` quand OpenF1 ne donne aucun arrêt de la course"),
            },
            SESSION_DRIVER,
        ),
        Table(
            "weather", "event", "un relevé météo (environ un par minute)", ("session_id", "recorded_at"),
            {
                "session_id": _id("Séance"),
                "recorded_at": Column(UTC_INSTANT, "Instant du relevé", "UTC"),
                "air_temperature_c": Column(pl.Float64, "Air", "°C", True, False, (-10, 60)),
                "track_temperature_c": Column(pl.Float64, "Piste", "°C", True, False, (-10, 80)),
                "humidity_pct": Column(pl.Float64, "Humidité relative", "%", True, False, (0, 100)),
                "pressure_mbar": Column(pl.Float64, "Pression", "mbar", True, False, (700, 1100)),
                "wind_speed_ms": Column(pl.Float64, "Vent", "m/s", True, False, (0, 50)),
                "wind_direction_deg": Column(pl.Int32, "Direction du vent", "degrés", True, False, (0, 360)),
                "is_raining": Column(pl.Boolean, "Pluie détectée", nullable=True),
            },
            SESSION,
        ),
        Table(
            "race_control", "event", "un message de la direction de course", ("session_id", "message_number"),
            {
                "session_id": _id("Séance"),
                "message_number": Column(pl.Int32, "Rang du message dans la séance"),
                "recorded_at": Column(UTC_INSTANT, "Instant du message", "UTC"),
                "category": Column(pl.String, "Flag, SafetyCar, SessionStatus, Other…", nullable=True),
                "flag": Column(pl.String, "Drapeau", nullable=True),
                "scope": Column(pl.String, "Track, Sector ou Driver", nullable=True),
                "lap_number": Column(pl.Int32, "Tour (course seulement)", nullable=True),
                "message": Column(pl.String, "Texte d'origine", nullable=True),
            },
            SESSION,
        ),
        Table(
            "deleted_lap", "event", "une annulation de temps annoncée", ("session_id", "message_number"),
            {
                "session_id": _id("Séance"),
                "message_number": Column(pl.Int32, "Message d'origine dans `race_control`"),
                "driver_id": _id("Pilote"),
                "fia_lap_number": Column(pl.Int32, "Numéro de tour écrit par la FIA", nullable=True),
                "lap_number": Column(pl.Int32, "Tour OpenF1 retrouvé", nullable=True),
                "method": Column(pl.String, "`time`, `clock`, `reinstated` ou `unresolved`"),
            },
            SESSION_DRIVER,
        ),
        Table(
            "telemetry_lap", "event", "un tour dont la télémétrie est échantillonnée",
            ("session_id", "driver_id", "lap_number"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "lap_number": Column(pl.Int32, "Tour échantillonné : meilleur tour valide du pilote, ou tour demandé"),
                "is_featured": Column(pl.Boolean, "Tour retenu pour la comparaison publiée"),
                "is_requested": Column(pl.Boolean, "Tour ajouté à la demande et conservé ensuite", nullable=True),
            },
            SESSION_DRIVER,
        ),
        Table(
            "telemetry_car", "event", "un échantillon voiture (environ 4 Hz)",
            ("session_id", "driver_id", "lap_number", "recorded_at"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "lap_number": Column(pl.Int32, "Tour échantillonné"),
                "recorded_at": Column(UTC_INSTANT, "Instant de la mesure", "UTC"),
                "speed_kmh": Column(pl.Int32, "Vitesse", "km/h", True, True, KMH),
                "engine_rpm": Column(pl.Int32, "Régime moteur", "tr/min", True, True, (0, 16_000)),
                "gear": Column(pl.Int32, "Rapport engagé, 0 = point mort", "", True, True, (0, 8)),
                "throttle_pct": Column(pl.Int32, "Accélérateur", "%", True, True, (0, 100)),
                "brake_pct": Column(pl.Int32, "Frein : 0 ou 100, pas une pression", "%", True, True, (0, 100)),
                "drs_code": Column(pl.Int32, "Code DRS brut, sans objet depuis 2026", "", True, True),
            },
            SESSION_DRIVER,
        ),
        Table(
            "telemetry_position", "event", "une position sur la piste (environ 4 Hz)",
            ("session_id", "driver_id", "lap_number", "recorded_at"),
            {
                "session_id": _id("Séance"),
                "driver_id": _id("Pilote"),
                "lap_number": Column(pl.Int32, "Tour échantillonné"),
                "recorded_at": Column(UTC_INSTANT, "Instant de la mesure", "UTC"),
                "x": Column(pl.Int32, "Abscisse, repère propre au circuit", "unité non documentée"),
                "y": Column(pl.Int32, "Ordonnée", "unité non documentée"),
                "z": Column(pl.Int32, "Altitude", "unité non documentée"),
            },
            SESSION_DRIVER,
        ),
        Table(
            "missing_value", "event", "une valeur vide et son motif", ("table_name", "record_key", "column_name"),
            {
                "event_id": _id("Grand Prix"),
                "table_name": Column(pl.String, "Table concernée"),
                "record_key": Column(pl.String, "Clé de la ligne, composantes séparées par `|`"),
                "column_name": Column(pl.String, "Colonne concernée"),
                "reason": Column(pl.String, "`absent`, `not_applicable`, `not_provided` ou `invalid`"),
                "rule": Column(pl.String, "Règle qui a attribué le motif"),
                "raw_value": Column(pl.String, "Valeur d'origine si elle a été retirée", nullable=True),
            },
        ),
        Table(
            "rejected_record", "event", "un enregistrement reçu mais écarté de Silver",
            ("event_id", "table_name", "record_key", "reason"),
            {
                "event_id": _id("Grand Prix"),
                "table_name": Column(pl.String, "Table qui l'aurait reçu"),
                "record_key": Column(pl.String, "Clé de la ligne, composantes séparées par `|`"),
                "reason": Column(
                    pl.String, "`identical_duplicate`, `never_started`, `unknown_car`, `before_start` ou `incomplete`"
                ),
                "occurrences": Column(pl.Int32, "Nombre d'enregistrements écartés"),
                "raw_value": Column(pl.String, "Enregistrement d'origine, en JSON"),
            },
        ),
        Table(
            "provenance", "event", "une ressource utilisée pour un Grand Prix",
            ("event_id", "provider", "resource", "scope"),
            {
                "event_id": _id("Grand Prix"),
                "provider": Column(pl.String, "Fournisseur"),
                "resource": Column(pl.String, "Endpoint"),
                "scope": Column(pl.String, "`season`, `Q`, `R`, ou un tour : `Q:pilote`, `R:pilote:tour`"),
                "record_count": Column(pl.Int32, "Enregistrements lus"),
                "collected_at": Column(UTC_INSTANT, "Première collecte de ce contenu", "UTC"),
                "checked_at": Column(UTC_INSTANT, "Dernière interrogation du fournisseur", "UTC"),
            },
        ),
    ]
}  # fmt: skip
