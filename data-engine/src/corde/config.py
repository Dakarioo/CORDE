"""Chargement de la configuration TOML et emplacement des dossiers."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict


class SourceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    base_url: str
    documentation: str
    rate_limits: tuple[tuple[int, float], ...]
    timeout_s: float
    licence: str
    licence_url: str
    attribution: str
    public_redistribution: bool
    redistribution: str


@dataclass(frozen=True)
class Settings:
    """Point d'entrée unique vers les réglages et les chemins.

    `CORDE_DATA_DIR` et `CORDE_PUBLICATION_DIR` déplacent les données (CI, essais isolés).
    """

    root: Path
    data_dir: Path
    publication_dir: Path
    # Rejeu : Bronze est lu à sa place habituelle, tout le reste s'écrit ailleurs.
    bronze_source: Path | None = None

    @classmethod
    def load(cls, root: Path | None = None) -> Settings:
        root = root or Path(os.environ.get("CORDE_HOME", Path(__file__).resolve().parents[2]))
        return cls(
            root=root,
            data_dir=Path(os.environ.get("CORDE_DATA_DIR", root / "data")),
            publication_dir=Path(os.environ.get("CORDE_PUBLICATION_DIR", root / "publication")),
        )

    def _toml(self, name: str) -> dict[str, Any]:
        with (self.root / "config" / name).open("rb") as handle:
            return tomllib.load(handle)

    @cached_property
    def sources(self) -> dict[str, SourceConfig]:
        return {name: SourceConfig(**values) for name, values in self._toml("sources.toml").items()}

    @property
    def can_publish_data(self) -> bool:
        """Droits établis pour toutes les sources : condition de toute mise en ligne de données."""
        return all(source.public_redistribution for source in self.sources.values())

    @cached_property
    def pipeline(self) -> dict[str, Any]:
        return self._toml("pipeline.toml")

    @cached_property
    def authority(self) -> dict[str, dict[str, str]]:
        return self._toml("authority.toml")

    @cached_property
    def identity_overrides(self) -> dict[str, Any]:
        return self._toml("identity_overrides.toml")

    @cached_property
    def metrics(self) -> dict[str, dict[str, Any]]:
        return self._toml("metrics.toml")

    @cached_property
    def demo(self) -> dict[str, Any]:
        return self._toml("demo.toml")

    @property
    def bronze_dir(self) -> Path:
        return self.bronze_source or self.data_dir / "bronze"

    @property
    def silver_dir(self) -> Path:
        return self.data_dir / "silver"

    @property
    def gold_path(self) -> Path:
        return self.data_dir / "gold" / "corde.duckdb"

    @property
    def journal_dir(self) -> Path:
        return self.data_dir / "journal"

    @property
    def quality_dir(self) -> Path:
        return self.data_dir / "quality"

    @property
    def report_dir(self) -> Path:
        return self.data_dir / "reports"
