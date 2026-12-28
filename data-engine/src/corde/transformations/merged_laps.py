"""Réparation d'un défaut observé chez OpenF1 : deux tours consécutifs réunis sur une seule ligne.

Au Qatar 2026, le tour 22 de huit pilotes manque et la ligne du tour 21 porte les mesures du tour 22, avec
l'heure de départ du tour 21. Le défaut se reconnaît sans ambiguïté grâce aux temps de Jolpica. Tout autre
manque est laissé tel quel : les contrôles de qualité le bloqueront.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from corde.transformations.parsing import instant, seconds_to_ms

TIME_FROM_JOLPICA = "time_from_jolpica"
RENUMBERED = "renumbered"
MEASURES = ("duration_sector_1", "duration_sector_2", "duration_sector_3", "i1_speed", "i2_speed", "st_speed")


def separate_merged_laps(laps: list[dict[str, Any]], reference_ms: dict[int, int]) -> list[dict[str, Any]]:
    """Tours bruts d'un pilote, complétés d'une clé `correction`. `reference_ms` : temps Jolpica par numéro de tour."""
    present = {row["lap_number"] for row in laps}
    separated = []
    for row in laps:
        number, measured = row["lap_number"], seconds_to_ms(row["lap_duration"])
        own, following = reference_ms.get(number), reference_ms.get(number + 1)
        merged = number + 1 not in present and None not in (measured, own) and measured == following != own
        if not merged or row["date_start"] is None:
            separated.append(row | {"correction": None})
            continue
        next_start = instant(row["date_start"]) + timedelta(milliseconds=own)
        separated += [
            row | dict.fromkeys(MEASURES) | {"lap_duration": own / 1000, "correction": TIME_FROM_JOLPICA},
            row
            | {
                "lap_number": number + 1,
                "date_start": next_start.isoformat(),
                "is_pit_out_lap": False,
                "correction": RENUMBERED,
            },
        ]
    return separated
