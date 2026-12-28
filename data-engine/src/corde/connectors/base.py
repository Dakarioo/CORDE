"""Contrat commun aux connecteurs."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any, Protocol

from corde.connectors.http import HttpResult


@dataclass(frozen=True)
class ApiRequest:
    """Une requête identifiée par son contenu : même requête, même emplacement Bronze."""

    provider: str
    resource: str
    path: str
    params: tuple[tuple[str, str], ...] = field(default=())

    @property
    def slug(self) -> str:
        """Nom de dossier lisible, valide sous Windows, et sans collision grâce à l'empreinte."""
        text = "&".join([self.path.strip("/"), *(f"{key}={value}" for key, value in self.params)])
        digest = hashlib.sha256(text.encode()).hexdigest()[:8]
        readable = re.sub(r"[^A-Za-z0-9=_-]+", "-", text).strip("-")[:60]
        return f"{readable}-{digest}"


class Connector(Protocol):
    """Chaque fournisseur cache derrière ces cinq méthodes ses chemins, ses pages et ses bizarreries."""

    name: str

    def request(self, resource: str, **scope: Any) -> ApiRequest: ...

    def send(self, request: ApiRequest) -> HttpResult: ...

    def records(self, resource: str, payload: Any) -> list[dict[str, Any]]: ...

    def next_page(self, request: ApiRequest, payload: Any) -> ApiRequest | None: ...

    def announced_total(self, payload: Any) -> int | None:
        """Nombre d'enregistrements annoncé par le fournisseur, s'il en annonce un."""
