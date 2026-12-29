"""Journal d'exploitation : trois fichiers JSON Lines par mois, complétés à chaque exécution et jamais réécrits.

    AAAA-MM.jsonl           une ligne par événement : requête, cache, échec, contrôle, publication
    loads-AAAA-MM.jsonl     une ligne par chargement, en Bronze puis en Silver, avec ses comptages
    changes-AAAA-MM.jsonl   une ligne par table modifiée : anciennes et nouvelles valeurs

Ils se lisent sans outil particulier, ou en SQL : `SELECT * FROM read_json('data/journal/loads-*.jsonl')`.
"""

from __future__ import annotations

import json
import time
import uuid
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from corde import __version__
from corde.storage.lake import Change

LOADED, UNCHANGED, CACHED, FAILED = "loaded", "unchanged", "cached", "failed"
SENT = ("fetched_new", "fetched_unchanged", "failed")  # événements qui correspondent à une requête envoyée


@dataclass(frozen=True)
class Load:
    """Un chargement : une ressource vers Bronze, ou une table vers Silver."""

    layer: str  # "bronze" ou "silver"
    source: str  # fournisseur, ou "bronze" pour une table Silver
    entity: str  # ressource ou table
    scope: str  # requête ou partition
    started_at: datetime
    status: str
    records_read: int = 0
    records_written: int = 0
    records_updated: int = 0
    records_deleted: int = 0
    records_rejected: int = 0
    source_version: str | None = None  # contrat appliqué ; en Silver, version du moteur
    checksum: str | None = None
    error_message: str | None = None


class Journal:
    def __init__(self, folder: Path) -> None:
        self.started_at = datetime.now(UTC)
        self.run_id = f"{self.started_at:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:6]}"
        self.folder = folder
        self.outcomes: Counter[str] = Counter()
        self.loads: list[Load] = []

    def write(self, event: str, **details: Any) -> None:
        self.outcomes[event] += 1
        self._append("", {"at": datetime.now(UTC).isoformat(), "run_id": self.run_id, "event": event, **details})

    def sent_ago(self, provider: str, within_s: float) -> list[float]:
        """Ancienneté en secondes des requêtes récentes à ce fournisseur, toutes exécutions confondues."""
        now = datetime.now(UTC)
        ages: list[float] = []
        for path in sorted(self.folder.glob("????-??.jsonl"))[-2:]:  # deux mois : l'heure écoulée peut les chevaucher
            for line in reversed(path.read_text(encoding="utf-8").splitlines()):
                entry = json.loads(line)
                age = (now - datetime.fromisoformat(entry["at"])).total_seconds()
                if age > within_s:
                    break
                if entry.get("provider") == provider and entry["event"] in SENT:
                    ages += [age] * entry.get("attempts", 1)
        return sorted(ages, reverse=True)

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        """Durée d'une étape de calcul. Les requêtes ont déjà la leur."""
        start = time.perf_counter()
        yield
        self.write("stage", name=name, elapsed_ms=round((time.perf_counter() - start) * 1000))

    def load(self, load: Load) -> None:
        self.loads.append(load)
        self._append("loads-", {"run_id": self.run_id, **asdict(load), "finished_at": datetime.now(UTC).isoformat()})

    def change(self, table: str, partition: str, cells: list[dict[str, Any]], total: int) -> None:
        """`cells` : premières cellules modifiées ; `total` : nombre de lignes concernées."""
        entry = {"at": datetime.now(UTC).isoformat(), "run_id": self.run_id, "table": table, "partition": partition}
        self._append("changes-", entry | {"rows": total, "cells": cells})

    def _append(self, prefix: str, entry: dict[str, Any]) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        with (self.folder / f"{prefix}{self.started_at:%Y-%m}.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False, default=_text) + "\n")


def record_silver(
    journal: Journal,
    change: Change,
    table: str,
    partition: str,
    started: datetime,
    *,
    source: str = "bronze",
    rejected: int = 0,
) -> None:
    """Consigne l'écriture d'une table Silver : ce qui a été ajouté, modifié, retiré ou rejeté."""
    touched = change.inserted + change.updated + change.deleted
    if touched and not change.is_first:
        journal.change(table, partition, change.cells, touched)
    journal.load(
        Load(
            layer="silver",
            source=source,
            entity=table,
            scope=partition,
            started_at=started,
            status=LOADED if touched else UNCHANGED,
            records_read=change.rows + rejected,
            records_written=change.inserted,
            records_updated=change.updated,
            records_deleted=change.deleted,
            records_rejected=rejected,
            source_version=__version__,
        )
    )


def _text(value: Any) -> str:
    return value.isoformat() if isinstance(value, datetime) else str(value)
