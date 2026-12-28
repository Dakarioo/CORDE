"""Règles de lecture des sources. Les messages et les temps cités sont ceux d'Abu Dhabi 2026."""

from datetime import UTC, datetime, timedelta

import pytest

from corde.transformations.identity import (
    IdentityConflict,
    IdentityMap,
    event_id,
    match_drivers,
    match_race_session,
    race_start,
)
from corde.transformations.merged_laps import separate_merged_laps
from corde.transformations.parsing import duration_ms, instant, utc_offset_minutes
from corde.transformations.silver import _phase_starts, locate_event
from corde.transformations.track import neutralisations, resolve_deletions, worst_status


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("21.464", 21_464),
        ("1:24.544", 84_544),
        ("1:27:36.635", 5_256_635),
        ("1:30.1", 90_100),
        ("", None),
        (None, None),
    ],
)
def test_durees(text, expected):
    assert duration_ms(text) == expected


def test_decalages_horaires():
    assert utc_offset_minutes("04:00:00") == 240
    assert utc_offset_minutes("-05:30:00") == -330


def test_un_horodatage_sans_fuseau_est_refuse():
    with pytest.raises(ValueError, match="sans fuseau"):
        instant("2026-12-06T13:00:00")


# --- Identité ---------------------------------------------------------------------------------------


def official(number, code, driver="x"):
    return {"number": str(number), "Driver": {"driverId": driver, "code": code}}


def test_un_numero_reattribue_ne_confond_pas_deux_pilotes():
    """Le n° 1 est Verstappen en 2025 et Norris en 2026."""
    openf1 = [{"driver_number": 1, "name_acronym": "NOR"}]
    assert match_drivers(openf1, [official(1, "NOR", "norris")], "R")[1]["Driver"]["driverId"] == "norris"
    with pytest.raises(IdentityConflict, match="NOR chez OpenF1 et VER chez Jolpica"):
        match_drivers(openf1, [official(1, "VER", "max_verstappen")], "R")


def test_une_exception_declaree_preserve_l_identifiant_interne():
    identity = IdentityMap({"driver": {"jolpica": {"nouvelle_cle": "drv_ancienne"}}})
    assert identity.internal("driver", "nouvelle_cle") == "drv_ancienne"
    assert identity.internal("driver", "norris") == "drv_norris"


def race_session(key, start, cancelled=False):
    return {"session_key": key, "session_name": "Race", "date_start": start, "is_cancelled": cancelled}


def test_une_course_se_retrouve_par_son_heure_de_depart():
    sessions = [
        race_session(1, "2026-10-04T07:00:00+00:00"),
        race_session(2, "2026-04-12T15:00:00+00:00", cancelled=True),
        race_session(3, "2026-10-11T12:00:00+00:00"),
    ]
    start = datetime(2026, 10, 4, 7, tzinfo=UTC)
    assert match_race_session(start, sessions)["session_key"] == 1
    assert match_race_session(datetime(2026, 4, 12, 15, tzinfo=UTC), sessions) is None
    assert event_id(start) == "evt_20261004"


# --- Temps annulés ----------------------------------------------------------------------------------

Q = datetime(2026, 12, 5, 14, tzinfo=UTC)


def message(number, at, text, **fields):
    return {"message_number": number, "recorded_at": at, "message": text, "category": "Other", "flag": None,
            "scope": None} | fields  # fmt: skip


def lap(number, start, time_ms):
    return {"lap_number": number, "started_at": start, "lap_time_ms": time_ms}


def test_l_annulation_vise_le_tour_au_bon_temps_malgre_le_decalage_de_numero():
    laps = {
        12: [
            lap(4, Q + timedelta(minutes=13, seconds=30), 314_098),
            lap(5, Q + timedelta(minutes=15, seconds=19), 84_940),
            lap(6, Q + timedelta(minutes=16, seconds=43), 104_642),
        ]
    }
    text = "CAR 12 (ANT) TIME 1:24.940 DELETED - TRACK LIMITS AT TURN 1 LAP 6 18:15:27"
    [deletion] = resolve_deletions([message(1, Q + timedelta(minutes=16, seconds=47), text)], laps, 240)
    assert (deletion.lap_number, deletion.fia_lap_number, deletion.method) == (5, 6, "time")


def test_sans_temps_l_heure_locale_de_l_infraction_designe_le_tour():
    laps = {27: [lap(2, Q + timedelta(minutes=5), 86_000), lap(3, Q + timedelta(minutes=8), 86_100)]}
    text = "CAR 27 (HUL) LAP DELETED - TRACK LIMITS AT TURN 1 LAP 4 18:08:25"
    [deletion] = resolve_deletions([message(1, Q + timedelta(minutes=10), text)], laps, 240)
    assert (deletion.lap_number, deletion.method) == (3, "clock")


@pytest.mark.parametrize(
    ("deleted", "reinstated", "expected"),
    [
        ("LAP DELETED - TRACK LIMITS AT TURN 1 LAP 4 18:08:25", "LAP 4 WILL BE REINSTATED", "reinstated"),
        # Pérez, Silverstone 2026 : le tour est désigné par son temps.
        ("TIME 1:26.100 DELETED - TRACK LIMITS LAP 4 18:08:25", "TIME 1:26.100 WILL BE REINSTATED", "reinstated"),
        ("TIME 1:26.100 DELETED - TRACK LIMITS LAP 4 18:08:25", "TIME 1:26.101 WILL BE REINSTATED", "time"),
    ],
)  # fmt: skip
def test_un_tour_retabli_n_est_plus_annule(deleted, reinstated, expected):
    laps = {27: [lap(3, Q + timedelta(minutes=8), 86_100)]}
    messages = [
        message(1, Q + timedelta(minutes=10), f"CAR 27 (HUL) {deleted}"),
        message(2, Q + timedelta(minutes=12), f"CAR 27 (HUL) {reinstated}"),
    ]
    [deletion] = resolve_deletions(messages, laps, 240)
    assert deletion.method == expected


def test_une_annulation_sans_indice_est_declaree_non_resolue():
    text = "CAR 27 (HUL) LAP DELETED - TRACK LIMITS AT TURN 16 (NEXT LAP PIT)"
    [deletion] = resolve_deletions([message(1, Q, text)], {27: [lap(3, Q, 86_100)]}, 240)
    assert (deletion.lap_number, deletion.method) == (None, "unresolved")


def test_une_infraction_juste_avant_minuit_local_reste_la_veille():
    """Course de nuit : infraction à 23:59:50 heure locale, message envoyé à 00:01."""
    sent = datetime(2026, 11, 22, 8, 1, tzinfo=UTC)
    laps = {1: [lap(1, sent - timedelta(minutes=3), 95_000), lap(2, sent - timedelta(minutes=1, seconds=25), 95_000)]}
    text = "CAR 1 (NOR) LAP DELETED - TRACK LIMITS AT TURN 1 LAP 1 23:59:20"
    [deletion] = resolve_deletions([message(1, sent, text)], laps, -480)
    assert deletion.lap_number == 1


# --- Neutralisations --------------------------------------------------------------------------------


def test_la_voiture_de_securite_virtuelle_dure_jusqu_a_piste_degagee():
    start = datetime(2026, 12, 6, 14, 0, 43, tzinfo=UTC)
    clear = datetime(2026, 12, 6, 14, 2, 13, tzinfo=UTC)
    [period] = neutralisations(
        [
            message(1, start, "VSC DEPLOYED", category="SafetyCar"),
            message(2, start + timedelta(seconds=76), "VSC ENDING", category="SafetyCar"),
            message(3, start + timedelta(seconds=80), "CLEAR IN TRACK SECTOR 21", flag="CLEAR", scope="Sector"),
            message(4, clear, "TRACK CLEAR", flag="CLEAR", scope="Track"),
        ]
    )
    assert (period.status, period.start, period.end) == ("vsc", start, clear)
    assert worst_status(start - timedelta(seconds=90), start + timedelta(seconds=1), [period]) == "vsc"
    assert worst_status(clear, clear + timedelta(seconds=90), [period]) == "green"


def test_le_drapeau_rouge_ne_finit_pas_quand_la_piste_est_degagee():
    red = Q + timedelta(minutes=31)
    resumed = Q + timedelta(minutes=38)
    [period] = neutralisations(
        [
            message(1, red, "RED FLAG", category="Flag", flag="RED", scope="Track"),
            message(2, red + timedelta(minutes=2), "TRACK CLEAR", category="Flag", flag="CLEAR", scope="Track"),
            message(3, resumed, "SESSION STARTED", category="SessionStatus"),
        ]
    )
    assert (period.status, period.end) == ("red", resumed)


def test_en_course_le_drapeau_rouge_n_est_annonce_que_par_son_texte():
    """Mexico 2026 : catégorie « Other » et couleur absente, contrairement aux qualifications."""
    red = datetime(2026, 11, 1, 21, 6, 2, tzinfo=UTC)
    resumed = datetime(2026, 11, 1, 21, 45, tzinfo=UTC)
    infringement = "TURN 5 INCIDENT INVOLVING CAR 12 (ANT) NOTED - RED FLAG INFRINGEMENT (18:31:03)"
    [period] = neutralisations(
        [
            message(1, red, "RED FLAG - RACE SUSPENDED", category="Other"),
            message(2, resumed, "SESSION STARTED", category="SessionStatus"),
            message(3, resumed + timedelta(minutes=5), infringement, category="Other"),
        ]
    )
    assert (period.status, period.start, period.end) == ("red", red, resumed)


# --- Tours confondus : lignes réelles de Bearman au Qatar 2026 (OpenF1, séance 11428) ------------------


def _qatar_lap(number, start, duration, sectors):
    names = ("duration_sector_1", "duration_sector_2", "duration_sector_3")
    row = {"lap_number": number, "date_start": start, "lap_duration": duration, "is_pit_out_lap": False}
    return row | {"i1_speed": 212, "i2_speed": 250, "st_speed": 324} | dict(zip(names, sectors, strict=True))


QATAR = [
    _qatar_lap(20, "2026-11-29T16:32:47.805000+00:00", 89.907, (33.007, 30.494, 26.406)),
    _qatar_lap(21, "2026-11-29T16:34:17.851000+00:00", 89.737, (32.986, 30.29, 26.461)),
    _qatar_lap(23, "2026-11-29T16:37:17.018000+00:00", 90.105, (33.021, 30.42, 26.664)),
]
QATAR_REFERENCE = {20: 89_907, 21: 89_443, 22: 89_737, 23: 90_105}


def test_deux_tours_confondus_sont_separes():
    laps = {row["lap_number"]: row for row in separate_merged_laps(QATAR, QATAR_REFERENCE)}
    assert list(laps) == [20, 21, 22, 23]
    assert (laps[21]["lap_duration"], laps[21]["duration_sector_1"], laps[21]["st_speed"]) == (89.443, None, None)
    assert (laps[22]["lap_duration"], laps[22]["duration_sector_1"], laps[22]["st_speed"]) == (89.737, 32.986, 324)
    assert [laps[number]["correction"] for number in laps] == [None, "time_from_jolpica", "renumbered", None]
    # Preuve indépendante : le tour 22 reconstitué finit quand OpenF1 fait partir le tour 23.
    end = datetime.fromisoformat(laps[22]["date_start"]) + timedelta(seconds=89.737)
    assert abs(end - datetime.fromisoformat(laps[23]["date_start"])) < timedelta(milliseconds=50)


@pytest.mark.parametrize(
    "reference",
    [{}, {**QATAR_REFERENCE, 21: 89_737}, {**QATAR_REFERENCE, 22: 89_738}],
    ids=["sans référence", "temps du tour 21 correct", "tour 22 différent"],
)
def test_un_autre_manque_n_est_jamais_invente(reference):
    rows = separate_merged_laps(QATAR, reference)
    assert [row["lap_number"] for row in rows] == [20, 21, 23]
    assert all(row["correction"] is None for row in rows)


# --- Écarts des sources relevés pendant la reprise d'historique ------------------------------------------------------


def test_un_pilote_absent_du_classement_de_qualifications_est_identifie_par_la_course():
    """Jolpica omet STR et BEA dans les qualifications du 12/09/2026 : leur course suffit à les reconnaître."""
    received = [{"driver_number": 18, "name_acronym": "STR"}]
    with pytest.raises(IdentityConflict):
        match_drivers(received, [], "evt_Q")
    assert match_drivers(received, [], "evt_Q", [official(18, "STR", "stroll")])[18]["Driver"]["driverId"] == "stroll"


def started(at, phase):
    return {
        "category": "SessionStatus", "message": "SESSION STARTED", "date": f"2026-05-02T{at}+00:00",
        "qualifying_phase": phase,
    }  # fmt: skip


@pytest.mark.parametrize(
    ("phases", "expected"),
    [
        ((1, 2, 3), [1, 2, 3]),
        ((None, 2, 3), [1, 2, 3]),  # Miami 2026 : Q1 non annoncée
        ((None, None, 2, 3), [1, 1, 2, 3]),  # Q1 interrompue puis reprise
        ((1, 2, None, 3), [1, 2, 2, 3]),  # reprise de Q2 sans phase
        ((None, None), []),  # rien d'annoncé : aucune phase inventée
    ],
)
def test_une_phase_non_annoncee_se_deduit_de_ses_voisines(phases, expected):
    messages = [started(f"20:{10 * index:02}:00", phase) for index, phase in enumerate(phases)]
    assert [phase for _, phase in _phase_starts(messages)] == expected


def test_a_las_vegas_la_date_locale_annoncee_est_ramenee_a_l_instant_reel():
    start = race_start({"date": "2024-11-23", "time": "06:00:00Z"})
    assert match_race_session(start, [race_session(9644, "2024-11-24T06:00:00+00:00")])["session_key"] == 9644
    assert race_start({"date": "2025-11-23", "time": "04:00:00Z"}) == datetime(2025, 11, 23, 4, tzinfo=UTC)


def test_les_qualifications_de_melbourne_2023_retrouvent_leur_heure():
    """OpenF1 applique l'heure d'hiver dès le samedi, un jour trop tôt. Jolpica et les tours commencent à 5 h UTC."""
    rows = [
        race_session(key, f"2023-04-0{day}T0{hour}:00:00+00:00")
        | {"session_name": name, "date_end": f"2023-04-0{day}T07:00:00+00:00", "gmt_offset": "10:00:00"}
        for key, name, day, hour in ((7783, "Qualifying", 1, 6), (7787, "Race", 2, 5))
    ]
    rows = [row | {"meeting_key": 1143} for row in rows]
    race = {"date": "2023-04-02", "time": "05:00:00Z", "season": "2023", "round": "3", "raceName": "Australian"}
    found = locate_event(race, rows, ["Q", "R"]).sessions
    assert [(s.starts_at.hour, s.ends_at.hour, s.utc_offset_min) for s in found.values()] == [(5, 6, 660), (5, 7, 600)]
