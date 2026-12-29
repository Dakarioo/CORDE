"""Chargement de la configuration TOML et emplacement des dossiers."""

from __future__ import annotations

import json
import os
import tomllib
from collections.abc import Collection
from dataclasses import dataclass, fields, replace
from datetime import date
from functools import cached_property
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

OWN_WORK = "definitions"  # catégorie des textes de CORDE : aucun fournisseur n'a à l'autoriser


class Authorization(BaseModel):
    """Preuve d'un droit de mise en ligne, telle que le propriétaire du dépôt l'a lue et acceptée."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    categories: Annotated[tuple[str, ...], Field(min_length=1)]  # clés de config/export_categories.json
    basis: Literal["reply", "licence"]  # réponse du fournisseur, ou clause de licence jugée suffisante
    reference: Annotated[str, Field(min_length=10)]  # adresse publique ou document où la preuve se relit
    obtained_on: date
    verified_by: Annotated[str, Field(min_length=3)]
    conditions: Annotated[str, Field(min_length=10)]
    # Exigés pour une clause de licence : il n'y a pas de réponse à relire, il faut donc savoir quel texte l'a été.
    justification: str | None = None
    restrictions: str | None = None
    text_version: Annotated[str | None, Field(pattern=r"^[0-9a-f]{40}$")] = None  # empreinte Git du texte de licence

    @model_validator(mode="after")
    def _is_justified(self) -> Self:
        if self.basis == "licence":
            required = {"justification": self.justification, "restrictions": self.restrictions}
            if short := [name for name, text in required.items() if len(text or "") < 10]:
                raise ValueError(f'`basis = "licence"` demande aussi : {", ".join(short)}')
            if self.text_version is None:
                raise ValueError('`basis = "licence"` demande `text_version`, l\'empreinte Git du texte relu')
        return self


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
    changes: tuple[str, ...] = ()  # modifications à déclarer avec les données, si la licence le demande
    authorization: Authorization | None = None

    @model_validator(mode="after")
    def _is_documented(self) -> Self:
        if self.public_redistribution and self.authorization is None:
            raise ValueError("`public_redistribution = true` demande une table `authorization` complète")
        return self

    def allows(self, category: str) -> bool:
        """Deux clés : l'interrupteur est à `true`, et la preuve consignée couvre cette catégorie."""
        return (
            self.public_redistribution and self.authorization is not None and category in self.authorization.categories
        )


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

    def moved(self, **folders: Path) -> Settings:
        """Mêmes réglages, déjà chargés ou modifiés, avec d'autres dossiers."""
        other = replace(self, **folders)
        other.__dict__.update({name: value for name, value in self.__dict__.items() if name not in _FOLDERS})
        return other

    @property
    def f1db(self) -> Settings:
        """Chaîne historique : ses propres Bronze, Silver, Gold et journal, sans aucun fichier des autres sources."""
        return self.moved(data_dir=self.data_dir / "f1db")

    def _toml(self, name: str) -> dict[str, Any]:
        with (self.root / "config" / name).open("rb") as handle:
            return tomllib.load(handle)

    @cached_property
    def sources(self) -> dict[str, SourceConfig]:
        sources = {name: SourceConfig(**values) for name, values in self._toml("sources.toml").items()}
        for name, source in sources.items():
            granted = set(source.authorization.categories) if source.authorization else set()
            if unknown := granted - (self.categories.keys() - {OWN_WORK}):
                raise ValueError(f"sources.toml, {name} : catégories inconnues {sorted(unknown)}")
        return sources

    @cached_property
    def categories(self) -> dict[str, dict[str, Any]]:
        """Types de fichiers publiés, regroupés par ce qu'ils redistribuent. Le site lit la même liste."""
        return json.loads((self.root / "config" / "export_categories.json").read_text(encoding="utf-8"))

    def category_of(self, kind: str) -> str | None:
        return next((name for name, category in self.categories.items() if kind in category["kinds"]), None)

    @property
    def authorized_sources(self) -> list[str]:
        """Sources autorisées pour une catégorie au moins."""
        return [name for name, source in self.sources.items() if any(source.allows(item) for item in self.categories)]

    @property
    def f1db_pinned(self) -> str | None:
        """Version de F1DB figée par la configuration, ou rien pour suivre la dernière version stable."""
        return self.pipeline["f1db"].get("pinned") or None

    @property
    def public_base(self) -> Literal["complete", "f1db", "jolpica"] | None:
        """Ce qui sert de base aux exports autorisés. F1DB passe avant Jolpica seule : sa licence est plus claire
        et ses saisons plus nombreuses. Jolpica et OpenF1 réunies l'emportent : elles seules ont tours et télémétrie.
        """
        authorized = set(self.authorized_sources)
        if {"jolpica", "openf1"} <= authorized:
            return "complete"
        return "f1db" if "f1db" in authorized else "jolpica" if "jolpica" in authorized else None

    @property
    def can_publish_data(self) -> bool:
        """Droits établis pour les deux sources de la publication entière : elle peut quitter le poste."""
        return all(
            self.sources[name].allows(category)
            for name in ("jolpica", "openf1")
            for category in self.categories.keys() - {OWN_WORK}
        )

    def may_publish(self, kind: str, providers: Collection[str]) -> bool:
        """Un fichier est publiable si chacune de ses sources l'autorise pour sa catégorie. Dans le doute, non."""
        category = self.category_of(kind)
        if category is None or not providers:
            return False
        if category == OWN_WORK:
            return True
        return all(name in self.sources and self.sources[name].allows(category) for name in providers)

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
    def f1db_identity(self) -> dict[str, dict[str, str]]:
        return self._toml("f1db_identity.toml")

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


_FOLDERS = {field.name for field in fields(Settings)}
