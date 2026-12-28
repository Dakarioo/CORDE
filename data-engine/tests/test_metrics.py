"""Indicateurs de saison, de circuit et de stratégie.

Deux saisons synthétiques, assez petites pour que chaque valeur attendue se calcule de tête, puis des recoupements sur
les données réelles d'Abu Dhabi et des saisons 2025 et 2026.
"""

import gzip
import json
import re
from collections import Counter
from datetime import UTC, datetime
from itertools import pairwise

import polars as pl
import pytest
from conftest import ABU_DHABI, _settings

from corde.analytics.gold import build_gold, connect
from corde.models.silver import TABLES
from corde.storage.lake import Lake

# Séance, pilote, rang, code officiel, grille, points
RESULTS = [
    ("evt_20250601", "R", "a1", 1, "1", 2, 25), ("evt_20250601", "R", "b1", 2, "2", 4, 18),
    ("evt_20250601", "R", "b2", 3, "R", 3, 0), ("evt_20250601", "R", "a2", 4, "D", 1, 0),
    ("evt_20250601", "S", "b1", 1, "1", 1, 8),
    ("evt_20260601", "R", "a2", 1, "1", 1, 25), ("evt_20260601", "R", "b2", 2, "2", 4, 18),
    ("evt_20260601", "R", "a1", 3, "3", 3, 15), ("evt_20260601", "R", "b1", 4, "W", 0, 0),
]  # fmt: skip
# Grand Prix, pilote, rang, Q1, Q2, Q3
QUALIFYING = [
    ("evt_20250601", "a2", 1, 80_100, 78_900, 77_000), ("evt_20250601", "a1", 2, 80_000, 79_000, 78_000),
    ("evt_20250601", "b1", 3, 80_800, None, None), ("evt_20250601", "b2", 4, 81_600, None, None),
    ("evt_20260601", "a2", 1, 78_000, 77_000, 75_000), ("evt_20260601", "a1", 2, 78_390, 77_500, 76_000),
]  # fmt: skip
STANDINGS = [(2025, "b", 1, 26, 0), (2025, "a", 2, 25, 1), (2026, "a", 1, 40, 1), (2026, "b", 2, 18, 0)]


@pytest.fixture(scope="module")
def gold(tmp_path_factory):
    settings = _settings(tmp_path_factory.mktemp("synthetic"))
    lake = Lake(settings.silver_dir)
    names = {"driver": ["a1", "a2", "b1", "b2"], "constructor": ["a", "b"]}
    for season in (2025, 2026):
        event = f"evt_{season}0601"
        totals = Counter()
        for row in (row for row in RESULTS if row[0] == event):
            totals[row[2]] += row[6]
        ranked = sorted(totals, key=totals.get, reverse=True)
        tables = {
            "circuit": [{"circuit_id": "cir_x", "name": "X", "locality": "X", "country": "X", "latitude": 0.0,
                         "longitude": 0.0}],
            "driver": [{"driver_id": f"drv_{d}", "given_name": d, "family_name": d} for d in names["driver"]],
            "constructor": [{"constructor_id": f"con_{c}", "name": c} for c in names["constructor"]],
            "event": [{"event_id": event, "round": 1, "name": "GP", "circuit_id": "cir_x", "has_sprint": season == 2025,
                       "race_start_utc": datetime(season, 6, 1, 13, tzinfo=UTC)}],
            "driver_standing": [
                {"driver_id": f"drv_{d}", "position": n, "points": float(totals[d]), "wins": 0}
                for n, d in enumerate(ranked, 1)
            ],
            "constructor_standing": [
                {"constructor_id": f"con_{c}", "position": rank, "points": float(points), "wins": wins}
                for year, c, rank, points, wins in STANDINGS if year == season
            ],
            "season_result": [
                {"event_id": e, "session_code": code, "driver_id": f"drv_{d}", "constructor_id": f"con_{d[0]}",
                 "position": rank, "position_text": text, "grid": grid, "laps": 50, "status": "-",
                 "points": float(points), "fastest_lap_ms": 82_000 - 1000 * (season - 2025) + rank}
                for e, code, d, rank, text, grid, points in RESULTS if e == event
            ],
            "season_qualifying": [
                {"event_id": e, "driver_id": f"drv_{d}", "constructor_id": f"con_{d[0]}", "position": rank,
                 "q1_ms": q1, "q2_ms": q2, "q3_ms": q3}
                for e, d, rank, q1, q2, q3 in QUALIFYING if e == event
            ],
        }  # fmt: skip
        for name, rows in tables.items():
            frame = pl.DataFrame([{"season": season} | row for row in rows], schema=TABLES[name].schema, orient="row")
            lake.write(name, frame, season=season)
    build_gold(settings)
    with connect(settings.gold_path, read_only=True) as connection:
        yield connection


def one(gold, sql):
    cursor = gold.execute(sql)
    [row] = cursor.fetchall()
    return dict(zip([column[0] for column in cursor.description], row, strict=True))


def test_saison_d_un_pilote(gold):
    row = one(gold, "SELECT * FROM mart_driver_season WHERE season = 2025 AND driver_id = 'drv_a1'")
    assert (row["starts"], row["wins"], row["podiums"], row["race_points"], row["best_finish"]) == (1, 1, 1, 25, 1)
    assert row["mean_positions_gained"] == 1
    assert (row["q3_appearances"], row["qualifying_first_places"]) == (1, 0)
    assert row["median_qualifying_gap_pct"] == round(100 * (78_000 / 77_000 - 1), 3)


def test_abandon_disqualification_et_forfait_ne_se_confondent_pas(gold):
    rows = gold.execute(
        """SELECT season, driver_id, starts, retirements, disqualifications, did_not_start, best_finish, podiums
        FROM mart_driver_season WHERE (season, driver_id) IN ((2025, 'drv_b2'), (2025, 'drv_a2'), (2026, 'drv_b1'))
        ORDER BY season, driver_id"""
    ).fetchall()
    assert rows == [
        (2025, "drv_a2", 1, 0, 1, 0, None, 0),
        (2025, "drv_b2", 1, 1, 0, 0, None, 0),  # troisième rang d'affichage, mais non classé : pas de podium
        (2026, "drv_b1", 0, 0, 0, 1, None, 0),
    ]


def test_les_sprints_sont_comptes_a_part(gold):
    row = one(gold, "SELECT * FROM mart_driver_season WHERE season = 2025 AND driver_id = 'drv_b1'")
    assert (row["wins"], row["sprint_wins"], row["race_points"], row["sprint_points"]) == (0, 1, 18, 8)


def test_l_ecart_en_qualifications_se_mesure_dans_la_derniere_phase_disputee(gold):
    row = one(gold, "SELECT * FROM fact_season_qualifying WHERE event_id = 'evt_20250601' AND driver_id = 'drv_b2'")
    assert (row["last_phase"], row["gap_pct"]) == (1, 2.0)  # 81,6 s contre 80,0 s, meilleur temps de Q1


def test_coequipiers_sur_une_saison(gold):
    first, second = (
        one(gold, f"SELECT * FROM mart_teammate_season WHERE season = {season} AND constructor_id = 'con_a'")
        for season in (2025, 2026)
    )
    # 2025 : A2 est disqualifié, l'arrivée ne compte donc pas comme un duel.
    assert (first["races"], first["both_classified"], first["race_a_ahead"]) == (1, 0, 0)
    assert first["median_qualifying_delta_pct"] == round(100 * (77_000 / 78_000 - 1), 3)
    assert (second["both_classified"], second["race_a_ahead"], second["points_a"], second["points_b"]) == (1, 0, 15, 25)


def test_saison_d_une_ecurie(gold):
    a, b = (
        one(gold, f"SELECT * FROM mart_constructor_season WHERE season = {season} AND constructor_id = '{name}'")
        for season, name in ((2026, "con_a"), (2025, "con_b"))
    )
    assert (a["position"], a["places_gained_on_previous_season"], a["podiums"]) == (1, 1, 2)
    assert a["points_share_pct"] == round(100 * 40 / 58, 2)
    assert (b["starts"], b["retirements"], b["retirement_rate_pct"]) == (2, 1, 50)
    assert b["places_gained_on_previous_season"] is None


def test_historique_d_un_circuit(gold):
    rows = gold.execute(
        """SELECT season, winner_id, qualifying_first_id, won_from_first_qualifying_place, best_qualifying_ms,
        qualifying_gap_to_record_pct, starts, retirements FROM mart_circuit_event ORDER BY season"""
    ).fetchall()
    assert rows == [
        (2025, "drv_a1", "drv_a2", False, 77_000, round(100 * (77 / 75 - 1), 3), 4, 1),
        (2026, "drv_a2", "drv_a2", True, 75_000, 0.0, 3, 0),
    ]
    row = one(gold, "SELECT * FROM mart_constructor_circuit WHERE constructor_id = 'con_a'")
    assert (row["events"], row["wins"], row["podiums"], row["points"]) == (2, 2, 3, 65)


def test_les_totaux_reunissent_les_saisons_chargees(gold):
    row = one(gold, "SELECT * FROM mart_driver_career WHERE driver_id = 'drv_a1'")
    assert (row["seasons"], row["wins"], row["points"], row["best_championship_position"]) == (2, 1, 40, 2)


# --- Recoupements sur des données réelles --------------------------------------------------------------


@pytest.fixture(scope="module")
def real(built):
    with connect(built.settings.gold_path, read_only=True) as connection:
        yield connection


def fixture(name):
    return json.loads(gzip.decompress((ABU_DHABI / f"{name}.json.gz").read_bytes()))


def test_points_et_victoires_recalcules_sont_ceux_du_classement_officiel(real):
    rows = real.execute(
        """SELECT season, driver_id, race_points + sprint_points, wins FROM mart_driver_season
        WHERE driver_id IN ('drv_norris', 'drv_antonelli')"""
    ).fetchall()
    computed = {(season, driver): (points, wins) for season, driver, points, wins in rows}
    for season, suffix in ((2025, "-2025"), (2026, "")):
        [table] = fixture(f"jolpica-driver_standings{suffix}")["MRData"]["StandingsTable"]["StandingsLists"]
        for row in table["DriverStandings"]:
            key = (season, f"drv_{row['Driver']['driverId']}")
            if key in computed:
                assert computed[key] == (float(row["points"]), int(row["wins"]))
    assert len(computed) == 4


def test_les_arrets_sont_ceux_de_jolpica(real):
    [race] = fixture("jolpica-pitstops")["MRData"]["RaceTable"]["Races"]
    expected = Counter(f"drv_{stop['driverId']}" for stop in race["PitStops"])
    rows = real.execute("SELECT driver_id, stops, stints, stint_laps, sequence FROM mart_strategy").fetchall()
    assert {driver: stops for driver, stops, *_ in rows} == {driver: expected[driver] for driver, *_ in rows}
    assert all(len(laps) == stints == len(sequence.split("-")) for _, _, stints, laps, sequence in rows)


def test_le_tour_theorique_ne_depasse_jamais_le_meilleur_tour(real):
    rows = real.execute("SELECT theoretical_best_ms, best_lap_ms, unrealised_ms FROM mart_sector").fetchall()
    assert len(rows) == 10
    assert all(ideal <= best and ideal + left == best for ideal, best, left in rows)


def test_le_profil_de_telemetrie_se_retrouve_a_partir_des_mesures(real):
    samples = real.execute(
        """SELECT at_ms, speed_kmh, throttle_pct, gear FROM fact_telemetry_sample
        WHERE driver_id = 'drv_russell' ORDER BY sample"""
    ).fetchall()
    spans = [(b[0] - a[0], a, b) for a, b in pairwise(samples)]
    known = [(span, a[2]) for span, a, _ in spans if a[2] is not None]
    row = one(real, "SELECT * FROM mart_telemetry_lap WHERE driver_id = 'drv_russell'")
    assert max(span for span, *_ in spans) <= 1500  # aucun trou sur ce tour : tout compte
    assert row["top_speed_kmh"] == max(speed for _, speed, *_ in samples)
    assert row["gear_changes"] == sum(a[3] != b[3] for _, a, b in spans)
    # OpenF1 a transmis un accélérateur à 104 % : cette mesure ne compte ni d'un côté ni de l'autre.
    assert len(known) == len(spans) - 1
    full = sum(span for span, throttle in known if throttle >= 99) / sum(span for span, _ in known)
    assert row["full_throttle_pct"] == round(100 * full, 1)


# --- Documentation --------------------------------------------------------------------------------------

IDENTITY = {
    "season", "event_id", "session_id", "circuit_id", "driver_id", "constructor_id", "driver_a", "driver_b", "name",
    "phase", "fastest_driver_id", "slower_driver_id", "lap_number", "stint_number", "first_season", "last_season",
    "constructors", "winner_id", "winner_constructor_id", "fastest_lap_driver_id", "qualifying_first_id",
    "best_qualifying_driver_id", "point", "sector",
}  # fmt: skip


def test_chaque_colonne_calculee_est_definie_et_chaque_definition_existe(built, real):
    columns = {
        f"{table}.{column}"
        for table, column in real.execute(
            "SELECT table_name, column_name FROM duckdb_columns() WHERE starts_with(table_name, 'mart_')"
        ).fetchall()
        if column not in IDENTITY
    }
    described = [field for text in built.settings.metrics.values() for field in text["fields"]]
    assert sorted(described) == sorted(set(described))
    assert columns - set(described) == set()
    assert set(described) - columns == set()


def test_aucune_definition_ne_pretend_a_une_cause(built):
    """Les textes publiés parlent d'écarts et d'associations. `effet` n'y est admis que pour être écarté."""
    for name, text in built.settings.metrics.items():
        assert all(text[key].strip() for key in ("title", "unit", "definition", "exclusions", "limits")), name
        wording = " ".join(text[key] for key in ("definition", "limits")).replace("pas effet", "")
        assert not re.search(r"\b(grâce à|à cause de|provoque|entraîne|effet)\b", wording), name
    assert built.settings.metrics["strategy"]["limits"].startswith("Association, pas effet")
