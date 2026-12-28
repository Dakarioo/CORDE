"""Extrait de Bronze un petit jeu de réponses réelles pour les tests.

Cinq pilotes : Abu Dhabi 2026 en détail, et tous leurs résultats des saisons 2025 et 2026, pour que leurs points
additionnés redonnent bien le classement officiel.

Les lignes gardées sont celles des fournisseurs, sans retouche. Seul le cadre de pagination Jolpica est réécrit,
puisque les pages sont réunies et que le total annoncé doit correspondre aux lignes conservées.

    uv run python scripts/make_fixtures.py
"""

from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

from corde.config import Settings
from corde.connectors.jolpica import NESTED, RESOURCES
from corde.storage.files import read_json

# ANT et RUS : comparaison. HUL : tour annulé puis rétabli. BOT : abandon. NOR : pénalité après course.
CARS = {1, 12, 27, 63, 77}
DRIVERS = {"norris", "antonelli", "hulkenberg", "russell", "bottas"}
CONSTRUCTORS = {"mercedes"}  # seule écurie dont l'extrait garde les deux pilotes : ses points restent complets
SEASON, HISTORY, ROUND = "2026", "2025", "23"
SESSIONS = {11432: "Q", 11436: "R"}
TARGET = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "abu_dhabi_2026"


def keep_openf1(row: dict) -> bool:
    if "session_name" in row:  # calendrier : Abu Dhabi, la course de Sepang et une manche annulée
        return row["meeting_key"] in (1302, 1308, 1282)
    if "message" in row:
        cars = {int(car) for car in re.findall(r"CARS? (\d+)", row["message"] or "")}
        return cars <= CARS and row["driver_number"] in (CARS | {None})
    return row.get("driver_number", 1) in CARS or "driver_number" not in row


def filter_jolpica(resource: str, parents: list[dict]) -> tuple[list[dict], int]:
    if resource in ("races", "constructors"):
        return parents, len(parents)
    if resource == "drivers":
        kept = [driver for driver in parents if driver["driverId"] in DRIVERS]
        return kept, len(kept)
    count = 0
    for parent in parents:
        if resource == "laps":
            for lap in parent["Laps"]:
                lap["Timings"] = [timing for timing in lap["Timings"] if timing["driverId"] in DRIVERS]
                count += len(lap["Timings"])
            continue
        name = NESTED[resource]
        if resource == "constructor_standings":
            parent[name] = [r for r in parent[name] if r["Constructor"]["constructorId"] in CONSTRUCTORS]
        else:
            parent[name] = [r for r in parent[name] if (r.get("driverId") or r["Driver"]["driverId"]) in DRIVERS]
        count += len(parent[name])
    return parents, count


def main() -> None:
    groups: dict[str, list[tuple[int, object]]] = defaultdict(list)
    origin: dict[str, dict] = {}
    for state in Settings.load().bronze_dir.rglob("state.json"):
        stem = read_json(state)["current"]
        meta = read_json(state.parent / f"{stem}.meta.json")
        body = json.loads(gzip.decompress((state.parent / f"{stem}.json.gz").read_bytes()))
        params, name = meta["params"], f"{meta['provider']}-{meta['resource']}"
        if key := params.get("session_key"):
            if int(key) not in SESSIONS:
                continue
            name += f"-{SESSIONS[int(key)]}"
            if car := params.get("driver_number"):
                name += f"-{car}"
        else:
            # `/ergast/f1/2026/23/results.json` : saison, puis manche pour les ressources d'un Grand Prix.
            place = re.search(r"/f1/(\d{4})/(?:(\d+)/)?", meta["url"])
            season, number = place.groups() if place else (str(params["year"]), None)
            if season not in (SEASON, HISTORY) or number not in (None, ROUND):
                continue
            if season == HISTORY:
                name += f"-{HISTORY}"
        groups[name].append((int(params.get("offset", 0)), body))
        origin[name] = {"url": meta["url"], "collected_at": meta["collected_at"], "licence": meta["licence"]}
    TARGET.mkdir(parents=True, exist_ok=True)
    for name, pages in sorted(groups.items()):
        pages.sort(key=lambda page: page[0])
        provider, resource = name.split("-")[:2]
        if provider == "openf1":
            payload = [row for row in pages[0][1] if keep_openf1(row)]
        else:
            table, collection = RESOURCES[resource][1]
            payload = pages[0][1]
            for _, page in pages[1:]:
                payload["MRData"][table][collection] += page["MRData"][table][collection]
            parents, total = filter_jolpica(resource, payload["MRData"][table][collection])
            payload["MRData"][table][collection] = parents
            payload["MRData"] |= {"limit": "100000", "offset": "0", "total": str(total)}
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()
        (TARGET / f"{name}.json.gz").write_bytes(gzip.compress(body, mtime=0))
    (TARGET / "ORIGIN.json").write_text(json.dumps(origin, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(groups)} fichiers, {sum(p.stat().st_size for p in TARGET.iterdir()) / 1000:.0f} ko")


if __name__ == "__main__":
    main()
