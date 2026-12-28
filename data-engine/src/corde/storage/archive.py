"""Archive de Bronze, Silver et du journal, à conserver hors du dépôt public."""

from __future__ import annotations

import hashlib
import tarfile
from datetime import UTC, datetime
from pathlib import Path

from corde.config import Settings


def write_archive(settings: Settings) -> tuple[Path, str]:
    folder = settings.data_dir / "archive"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"corde-data-{datetime.now(UTC):%Y%m%dT%H%M%SZ}.tar.gz"
    draft = path.with_suffix(".tmp")
    with tarfile.open(draft, "w:gz") as archive:
        for source in (settings.bronze_dir, settings.silver_dir, settings.journal_dir):
            if source.exists():
                archive.add(source, arcname=source.name)
    draft.replace(path)
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    path.with_name(f"{path.name}.sha256").write_text(f"{digest}  {path.name}\n", encoding="utf-8", newline="\n")
    return path, digest
