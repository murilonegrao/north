"""Import the seed bank from data/placement/seed/*.yaml (record 0011/S1).

Idempotent: passages and items whose id is already in the database are left alone (the
database is the source once seeded), the others go in as approved after the same checks an
approval runs. Run by the ``placement.seed`` job, or locally:

    uv run python -m north.placement.seed
"""

from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from north.domain.placement import checks
from north.placement.bank import ensure_stats
from north.repository.models import PlacementItem, PlacementPassage

HERE = Path(__file__).resolve()


def seed_dir() -> Path:
    """NORTH_PLACEMENT_SEED_DIR, the source tree, or the image (/app/data)."""
    env = os.environ.get("NORTH_PLACEMENT_SEED_DIR")
    if env:
        return Path(env)
    for candidate in (HERE.parents[3] / "data" / "placement" / "seed",   # <repo>/backend/north
                      HERE.parents[2] / "data" / "placement" / "seed"):  # /app/north
        if candidate.is_dir():
            return candidate
    return HERE.parents[3] / "data" / "placement" / "seed"


def read_seed(directory: Path) -> list[dict[str, Any]]:
    files = sorted(directory.glob("*.yaml"))
    if not files:
        raise FileNotFoundError(f"no seed files in {directory}")
    return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in files]


def import_seed(db: Session, docs: list[dict[str, Any]]) -> dict[str, Any]:
    now = dt.datetime.now(dt.UTC)
    have_items = set(db.scalars(select(PlacementItem.id)))
    have_passages = {p.id: p for p in db.scalars(select(PlacementPassage))}
    out: dict[str, Any] = {"passages_added": 0, "items_added": 0, "items_present": 0,
                           "problems": []}
    for doc in docs:
        skill = doc["skill"]
        for p in doc.get("passages", []):
            if p["id"] in have_passages:
                continue
            record = {**p, "skill": skill}
            problems = checks.passage_problems(record)
            if problems:
                out["problems"] += [f"{p['id']}: {x}" for x in problems]
                continue
            row = PlacementPassage(id=p["id"], skill=skill, band=p["band"], title=p["title"],
                                   text=p["text"], audio_file=p.get("audio_file"),
                                   voice=p.get("voice"), speed=p.get("speed"),
                                   status="approved", approved_at=now)
            db.add(row)
            have_passages[p["id"]] = row
            out["passages_added"] += 1
        db.flush()
        added: list[tuple[str, int]] = []
        for item in doc["items"]:
            if item["id"] in have_items:
                out["items_present"] += 1
                continue
            record = {**item, "skill": skill, "passage_id": item.get("passage")}
            passage = have_passages.get(record["passage_id"] or "")
            state = None if passage is None else {"skill": passage.skill,
                                                  "status": passage.status}
            problems = checks.item_problems(record, state)
            if problems:
                out["problems"] += [f"{item['id']}: {x}" for x in problems]
                continue
            db.add(PlacementItem(id=item["id"], version=int(item.get("version", 1)), skill=skill,
                                 band=item["band"], passage_id=record["passage_id"],
                                 prompt=item["prompt"], options=list(item["options"]),
                                 answer=item["answer"], explanation=item["explanation"],
                                 author=item.get("author", "north"), status="approved",
                                 approved_at=now))
            have_items.add(item["id"])
            added.append((item["id"], int(item.get("version", 1))))
        db.flush()
        ensure_stats(db, added)
        out["items_added"] += len(added)
    db.commit()
    return out


def main() -> int:
    from north.repository.db import get_sessionmaker

    with get_sessionmaker()() as db:
        result = import_seed(db, read_seed(seed_dir()))
    print(result)
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
