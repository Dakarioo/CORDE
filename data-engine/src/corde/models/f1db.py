"""Contrat des fichiers de F1DB : les colonnes dont le moteur dépend, et elles seules.

Une version de F1DB ajoute des fichiers et des colonnes sans prévenir : ils sont ignorés. Une colonne attendue qui
disparaît, change de type ou se vide arrête le chargement, et la dernière publication valide reste en ligne.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import tarfile
from collections.abc import Mapping

import polars as pl

from corde.models.raw import SchemaChanged

ARCHIVE = "f1db-csv.tgz"
PACKAGE = "package/package.json"
KINDS: dict[str, type[pl.DataType]] = {"int": pl.Int64, "real": pl.Float64, "text": pl.String}  # et « date »

_RESULT = {
    "raceId": "int", "positionDisplayOrder": "int", "positionText": "text", "driverId": "text",
    "constructorId": "text",
}  # fmt: skip
_RACE = _RESULT | {
    "laps": "int?", "timeMillis": "int?", "gapLaps": "int?", "reasonRetired": "text?", "points": "real?",
    "gridPositionNumber": "int?", "gridPositionText": "text?",
}  # fmt: skip

# « ? » : la colonne peut être vide.
FILES: dict[str, dict[str, str]] = {
    "races": {
        "id": "int", "year": "int", "round": "int", "date": "date", "time": "text?", "grandPrixId": "text",
        "circuitId": "text", "qualifyingDate": "date?", "qualifyingTime": "text?", "sprintRaceDate": "date?",
    },
    "grands-prix": {"id": "text", "fullName": "text"},
    "circuits": {
        "id": "text", "fullName": "text", "placeName": "text", "countryId": "text", "latitude": "real",
        "longitude": "real",
    },
    "countries": {"id": "text", "name": "text", "demonym": "text?"},
    "drivers": {
        "id": "text", "firstName": "text", "lastName": "text", "abbreviation": "text", "dateOfBirth": "date",
        "nationalityCountryId": "text",
    },
    "constructors": {"id": "text", "name": "text", "countryId": "text"},
    "races-race-results": _RACE,
    "races-sprint-race-results": _RACE,
    "races-qualifying-results": _RESULT | {"q1Millis": "int?", "q2Millis": "int?", "q3Millis": "int?"},
    "races-fastest-laps": {"raceId": "int", "driverId": "text", "timeMillis": "int?"},
    "races-pit-stops": {"raceId": "int", "driverId": "text", "stop": "int", "lap": "int", "timeMillis": "int?"},
    "seasons-driver-standings": {"year": "int", "positionNumber": "int?", "driverId": "text", "points": "real"},
    "seasons-constructor-standings": {
        "year": "int", "positionNumber": "int?", "positionText": "text", "constructorId": "text", "points": "real",
    },
}  # fmt: skip

CONTRACT_VERSION = hashlib.sha256(json.dumps(FILES, sort_keys=True).encode()).hexdigest()[:8]
Tables = Mapping[str, pl.DataFrame]


def read_archive(archive: bytes) -> tuple[str, dict[str, pl.DataFrame]]:
    """Version annoncée par l'archive et tables utiles, typées. Rien n'est extrait sur le disque."""
    try:
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as bundle:
            version = json.loads(_member(bundle, PACKAGE))["version"]
            tables = {name: read_table(name, _member(bundle, f"package/data/f1db-{name}.csv")) for name in FILES}
    except (tarfile.TarError, EOFError, OSError, json.JSONDecodeError, TypeError) as error:
        raise SchemaChanged(f"Archive F1DB illisible : {error}") from error
    return version, tables


def _member(bundle: tarfile.TarFile, name: str) -> bytes:
    try:
        handle = bundle.extractfile(name)
    except KeyError:
        handle = None
    if handle is None:
        raise SchemaChanged(f"F1DB : {name} est absent de l'archive")
    return handle.read()


def read_table(name: str, body: bytes) -> pl.DataFrame:
    columns = FILES[name]
    header = next(csv.reader(io.StringIO(body.decode("utf-8"))), [])
    if missing := sorted(columns.keys() - set(header)):
        raise SchemaChanged(f"F1DB, {name} : colonnes absentes {missing}")
    text = pl.read_csv(body, columns=list(columns), infer_schema=False)
    try:
        table = text.select(_typed(column, kind) for column, kind in columns.items())
    except pl.exceptions.PolarsError as error:
        raise SchemaChanged(f"F1DB, {name} : {error}") from error
    empty = [column for column, kind in columns.items() if not kind.endswith("?") and table[column].null_count()]
    if empty:
        raise SchemaChanged(f"F1DB, {name} : valeurs vides inattendues dans {empty}")
    return table


def _typed(column: str, kind: str) -> pl.Expr:
    kind = kind.removesuffix("?")
    return pl.col(column).str.to_date("%Y-%m-%d") if kind == "date" else pl.col(column).cast(KINDS[kind], strict=True)
