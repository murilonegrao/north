"""CSO RIQ02 (RTB Average Monthly Rent Report) -> ``rent_benchmarks`` (FR-33, record 0008/T7).

The table comes from the open CSO PxStat API as JSON-stat 2.0, no key
(``docs/sources/rtb-rent-index.md``). One step per file, idempotent on its hash (NFR-03); only
the **latest quarter** that has values is loaded, and it replaces the previous ``cso_riq02``
rows (older quarters stay in the raw files under ``<raw>/ie/riq02/``).

For each RIQ02 location and bedroom count 1, 2, 3, 4+ ("Four plus bed" is stored as 4), all
property types: one row on the locality of scheme ``ie_cso_riq02`` whose code is the RIQ02
label (RIQ02 has no codes for places). The 26 county labels are also stored on the ``ie_county``
locality (``IE-CO`` ...) the campuses link to, which is the fallback for a town with no value.
A null cell, or RTB's "nil return" 0.00 (insufficient data), is no row: never a zero (BR-02).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from north.domain.countries.ie.places import (
    COUNTY_BY_NAME,
    RENT_COUNTY_SCHEME,
    RENT_LOCATION_SCHEME,
)
from north.ingest.common import RunContext, StepResult, run_step
from north.ingest.ie.load import _locality, ensure_country
from north.repository.models import Locality, RentBenchmark

SOURCE = "cso_riq02"
SCOPE = "IE"
COUNTRY = "IE"
CURRENCY = "EUR"
MATRIX = "RIQ02"
API_URL = ("https://ws.cso.ie/public/api.restful/PxStat.Data.Cube_API.ReadDataset/RIQ02/"
           "JSON-stat/2.0/en")
PAGE_URL = "https://data.cso.ie/table/RIQ02"  # stored as the file's source_url (K10)
BEDROOMS = {"One bed": 1, "Two bed": 2, "Three bed": 3, "Four plus bed": 4}
ALL_TYPES = "All property types"
DIM_BEDROOMS = "Number of Bedrooms"
DIM_TYPE = "Property Type"
DIM_LOCATION = "Location"


@dataclass(frozen=True)
class Cell:
    location: str
    bedrooms: int
    amount: float


@dataclass(frozen=True)
class Quarter:
    period: str  # "2025Q4"
    updated: str  # release date of the table, from the file
    cells: list[Cell]
    locations: int  # labels in the table
    missing: dict[int, int]  # bedrooms -> locations with no value


def _labels(dim: dict[str, Any]) -> list[str]:
    cat = dim["category"]
    index = cat["index"]
    codes = index if isinstance(index, list) else sorted(index, key=index.__getitem__)
    labels = cat.get("label") or {}
    return [labels.get(c, c) for c in codes]


def read_riq02(path: Path) -> Quarter:
    """The latest quarter of a RIQ02 JSON-stat 2.0 file with at least one value."""
    with path.open("rb") as fh:
        doc = json.load(fh)
    if not isinstance(doc, dict) or doc.get("class") != "dataset":
        raise ValueError(f"{path.name}: not a JSON-stat dataset")
    if (doc.get("extension") or {}).get("matrix") != MATRIX:
        raise ValueError(f"{path.name}: not the {MATRIX} table")
    ids: list[str] = doc["id"]
    sizes: list[int] = doc["size"]
    dims = {k: doc["dimension"][k] for k in ids}
    time_id = ((doc.get("role") or {}).get("time") or [None])[0]
    by_label = {d.get("label"): k for k, d in dims.items()}
    missing = [n for n in (DIM_BEDROOMS, DIM_TYPE, DIM_LOCATION) if n not in by_label]
    if time_id not in dims or missing:
        raise ValueError(f"{path.name}: dimensions not found: {missing or ['time']}")
    labels = {k: _labels(dims[k]) for k in ids}
    if [len(labels[k]) for k in ids] != sizes:
        raise ValueError(f"{path.name}: dimension sizes do not match")
    values = doc["value"]
    total = 1
    for n in sizes:
        total *= n
    if isinstance(values, list) and len(values) != total:
        raise ValueError(f"{path.name}: {len(values)} values for {total} cells")

    def at(pos: dict[str, int]) -> float | None:
        flat = 0
        for k, n in zip(ids, sizes, strict=True):
            flat = flat * n + pos.get(k, 0)
        v = values[flat] if isinstance(values, list) else values.get(str(flat))
        return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    bed_id, type_id, loc_id = by_label[DIM_BEDROOMS], by_label[DIM_TYPE], by_label[DIM_LOCATION]
    if ALL_TYPES not in labels[type_id]:
        raise ValueError(f"{path.name}: no '{ALL_TYPES}' category")
    fixed = {type_id: labels[type_id].index(ALL_TYPES)}
    beds = {labels[bed_id].index(lbl): n for lbl, n in BEDROOMS.items() if lbl in labels[bed_id]}
    if len(beds) != len(BEDROOMS):
        raise ValueError(f"{path.name}: bedroom categories changed: {labels[bed_id]}")
    others = [k for k in ids if k not in (time_id, bed_id, type_id, loc_id)]
    if any(len(labels[k]) != 1 for k in others):
        raise ValueError(f"{path.name}: unexpected extra dimension")

    for t in range(len(labels[time_id]) - 1, -1, -1):
        cells: list[Cell] = []
        absent = dict.fromkeys(BEDROOMS.values(), 0)
        for b, n in beds.items():
            for li, loc in enumerate(labels[loc_id]):
                v = at({**fixed, time_id: t, bed_id: b, loc_id: li})
                if v is None or v <= 0:  # null or a "nil return" (insufficient data)
                    absent[n] += 1
                else:
                    cells.append(Cell(loc.strip(), n, round(v, 2)))
        if cells:
            return Quarter(_period(labels[time_id][t]), str(doc.get("updated") or "")[:10],
                           cells, len(labels[loc_id]), absent)
    raise ValueError(f"{path.name}: no quarter has a value")


def _period(label: str) -> str:
    """'2025Q4' as printed; a bare code '20254' becomes '2025Q4'."""
    text = label.strip()
    if len(text) == 5 and text.isdigit():
        return f"{text[:4]}Q{text[4]}"
    return text


def ingest_riq02(session: Session, path: Path) -> StepResult:
    """Load the latest quarter of one downloaded RIQ02 file (a file already loaded is skipped)."""
    quarter = read_riq02(path)

    def work(ctx: RunContext) -> None:
        ensure_country(session)
        session.execute(delete(RentBenchmark).where(RentBenchmark.source == SOURCE))
        existing = {loc.code: loc for loc in session.scalars(select(Locality).where(
            Locality.country_code == COUNTRY, Locality.scheme == RENT_LOCATION_SCHEME))}
        counties: set[str] = set()
        for cell in quarter.cells:
            loc = existing.get(cell.location)
            if loc is None:
                loc = Locality(country_code=COUNTRY, scheme=RENT_LOCATION_SCHEME,
                               code=cell.location, name=cell.location)
                session.add(loc)
                session.flush()
                existing[cell.location] = loc
                ctx.counts["localities_created"] += 1
            targets = [loc]
            county = COUNTY_BY_NAME.get(cell.location.lower())
            if county is not None:
                county_loc = _locality(session, county)
                assert county_loc is not None and county_loc.scheme == RENT_COUNTY_SCHEME
                targets.append(county_loc)
                counties.add(county)
            for target in targets:
                session.add(RentBenchmark(locality_id=target.id, source=SOURCE,
                                          period=quarter.period, bedrooms=cell.bedrooms,
                                          amount=cell.amount, currency=CURRENCY,
                                          source_file_id=ctx.source_file.id))
                ctx.counts["rows"] += 1
            ctx.counts[f"bedrooms_{cell.bedrooms}"] += 1
        ctx.counts["locations"] = quarter.locations
        ctx.counts["counties"] = len(counties)
        for n, absent in quarter.missing.items():
            ctx.counts[f"bedrooms_{n}_no_value"] = absent
        session.flush()

    version = f"{MATRIX} {quarter.period}" + (f" (updated {quarter.updated})"
                                              if quarter.updated else "")
    return run_step(session, source=SOURCE, files=[path], file_version=version,
                    source_url=PAGE_URL, scope=SCOPE, work=work)
