"""F1DB : base historique publiée en versions sur GitHub, sous licence CC BY 4.0.

Le connecteur ne lit que les versions officielles du projet : pas de dépôt cloné, pas de page parcourue. L'archive est
acceptée si son empreinte est celle du fichier `checksums_sha256.txt` publié avec elle.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from corde.connectors.http import HttpClient, SourceError
from corde.models.f1db import ARCHIVE

PROVIDER = "f1db"
CHECKSUMS = "checksums_sha256.txt"
TAG = re.compile(r"v\d{4}\.\d+\.\d+")  # stable : `v2026.23.0`, sans suffixe `-beta1`


class ReleaseRejected(SourceError):
    """Version absente, incomplète, provisoire, ou dont l'archive ne correspond pas à son empreinte."""


@dataclass(frozen=True)
class Release:
    tag: str
    url: str
    published_at: datetime
    assets: dict[str, int]  # nom du fichier → identifiant GitHub

    @property
    def version(self) -> str:
        return self.tag.removeprefix("v")


@dataclass(frozen=True)
class LicenceText:
    blob: str  # empreinte Git du texte : change au moindre caractère modifié
    url: str


class F1dbConnector:
    def __init__(self, http: HttpClient) -> None:
        self._http = http

    def release(self, tag: str | None = None) -> Release:
        """Dernière version stable, ou version demandée. Une version provisoire ne se charge que nommément."""
        path = f"/releases/tags/{tag}" if tag else "/releases/latest"
        found: dict[str, Any] = self._http.get(path).json()
        name = found["tag_name"]
        if not tag and (found["draft"] or found["prerelease"] or not TAG.fullmatch(name)):
            raise ReleaseRejected(f"F1DB : {name} n'est pas une version stable")
        assets = {asset["name"]: asset["id"] for asset in found["assets"] if asset["state"] == "uploaded"}
        if missing := {ARCHIVE, CHECKSUMS} - assets.keys():
            raise ReleaseRejected(f"F1DB {name} : fichiers absents de la version {sorted(missing)}")
        return Release(name, found["html_url"], datetime.fromisoformat(found["published_at"]), assets)

    def licence(self, tag: str) -> LicenceText:
        """Texte de licence tel qu'il accompagne cette version."""
        found = self._http.get("/contents/LICENSE", {"ref": tag}).json()
        return LicenceText(found["sha"], found["html_url"])

    def archive(self, release: Release) -> bytes:
        published = self._asset(release, CHECKSUMS).decode("utf-8")
        sums = {name.lstrip("*"): digest for digest, name in (line.split() for line in published.splitlines() if line)}
        body = self._asset(release, ARCHIVE)
        if hashlib.sha256(body).hexdigest() != sums.get(ARCHIVE):
            raise ReleaseRejected(f"F1DB {release.tag} : {ARCHIVE} ne correspond pas à l'empreinte publiée")
        return body

    def _asset(self, release: Release, name: str) -> bytes:
        return self._http.get(
            f"/releases/assets/{release.assets[name]}", accept="application/octet-stream", as_json=False
        ).body
