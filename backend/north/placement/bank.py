"""Admin operations on the placement bank (record 0011/S1, S4, S5; FR-40).

Items: a curator writes drafts and edits them in place; editing an approved item makes a draft
of version n+1 while version n stays in the draw; approving that draft (admin) retires version
n. Approval runs the domain checks (NFR-18). Nothing is deleted: a retired version keeps its
counters. Passages: drafts are edited in place; an approved passage may be corrected by an
admin, which bumps its version (audited).
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Mapping
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from north.domain.placement import checks, flags
from north.domain.placement.scoring import LEVELS
from north.repository.models import PlacementItem, PlacementItemStat, PlacementPassage

ITEM_FIELDS = ("prompt", "options", "answer", "explanation", "passage_id", "author")
PASSAGE_FIELDS = ("title", "text", "audio_file", "voice", "speed")
LEVEL_COLUMNS = {lvl: lvl.lower() for lvl in LEVELS}


class BankError(ValueError):
    """Shown to the admin as is; ``problems`` lists failed checks."""

    def __init__(self, message: str, problems: list[str] | None = None,
                 status: int = 409) -> None:
        super().__init__(message)
        self.problems = problems or []
        self.status = status


def _now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


# ------------------------------------------------------------------------------ views


def stats_view(stat: PlacementItemStat | None, band: str, answer: int) -> dict[str, Any]:
    if stat is None:
        return {"served": 0, "answered": 0, "correct": 0, "skipped": 0,
                "picks": [0, 0, 0, 0], "by_level": {}, "flags": []}
    picks = [stat.pick_0, stat.pick_1, stat.pick_2, stat.pick_3]
    by_level = {lvl: (getattr(stat, f"answered_{col}"), getattr(stat, f"correct_{col}"))
                for lvl, col in LEVEL_COLUMNS.items()}
    return {"served": stat.served, "answered": stat.answered, "correct": stat.correct,
            "skipped": stat.skipped, "picks": picks,
            "by_level": {lvl: {"answered": n, "correct": c}
                         for lvl, (n, c) in by_level.items() if n},
            "flags": flags.flags(band, answer, stat.answered, stat.correct, picks, by_level)}


def item_view(item: PlacementItem, stat: PlacementItemStat | None = None) -> dict[str, Any]:
    return {"id": item.id, "version": item.version, "skill": item.skill, "band": item.band,
            "passage_id": item.passage_id, "prompt": item.prompt, "options": item.options,
            "answer": item.answer, "explanation": item.explanation, "author": item.author,
            "status": item.status, "created_at": item.created_at,
            "approved_at": item.approved_at,
            "stats": stats_view(stat, item.band, item.answer)}


def passage_view(p: PlacementPassage) -> dict[str, Any]:
    return {"id": p.id, "skill": p.skill, "band": p.band, "title": p.title, "text": p.text,
            "audio_file": p.audio_file, "voice": p.voice,
            "speed": float(p.speed) if p.speed is not None else None, "status": p.status,
            "version": p.version, "created_at": p.created_at, "approved_at": p.approved_at}


def list_items(db: Session, *, skill: str | None = None, band: str | None = None,
               status: str | None = None, flagged: bool = False) -> list[dict[str, Any]]:
    stmt = (select(PlacementItem, PlacementItemStat)
            .outerjoin(PlacementItemStat,
                       (PlacementItemStat.item_id == PlacementItem.id)
                       & (PlacementItemStat.version == PlacementItem.version))
            .order_by(PlacementItem.skill, PlacementItem.band, PlacementItem.id,
                      PlacementItem.version.desc()))
    if skill:
        stmt = stmt.where(PlacementItem.skill == skill)
    if band:
        stmt = stmt.where(PlacementItem.band == band)
    if status:
        stmt = stmt.where(PlacementItem.status == status)
    rows = [item_view(i, s) for i, s in db.execute(stmt)]
    return [r for r in rows if r["stats"]["flags"]] if flagged else rows


def summary(db: Session) -> dict[str, Any]:
    """Counts per skill, band and status, for the bank overview."""
    out: dict[str, Any] = {}
    for skill, band, status, n in db.execute(
            select(PlacementItem.skill, PlacementItem.band, PlacementItem.status, func.count())
            .group_by(PlacementItem.skill, PlacementItem.band, PlacementItem.status)):
        out.setdefault(skill, {}).setdefault(band, {})[status] = n
    return out


def item_versions(db: Session, item_id: str) -> list[dict[str, Any]]:
    rows = db.execute(
        select(PlacementItem, PlacementItemStat)
        .outerjoin(PlacementItemStat,
                   (PlacementItemStat.item_id == PlacementItem.id)
                   & (PlacementItemStat.version == PlacementItem.version))
        .where(PlacementItem.id == item_id).order_by(PlacementItem.version.desc())).all()
    return [item_view(i, s) for i, s in rows]


def list_passages(db: Session) -> list[dict[str, Any]]:
    counts = dict(db.execute(select(PlacementItem.passage_id, func.count())
                             .where(PlacementItem.status == "approved",
                                    PlacementItem.passage_id.is_not(None))
                             .group_by(PlacementItem.passage_id)).all())
    return [{**passage_view(p), "approved_items": counts.get(p.id, 0)}
            for p in db.scalars(select(PlacementPassage)
                                .order_by(PlacementPassage.skill, PlacementPassage.band,
                                          PlacementPassage.id))]


# ------------------------------------------------------------------------------ items


def _clean(fields: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in ITEM_FIELDS:
        if key not in fields or (fields[key] is None and key != "passage_id"):
            continue
        value = fields[key]
        if isinstance(value, str):
            value = value.strip()
        if key == "options":
            value = [str(o).strip() for o in value]
        if key == "passage_id" and not value:
            value = None
        out[key] = value
    return out


def _shape_problems(db: Session, values: Mapping[str, Any]) -> list[str]:
    """What the database itself would refuse; checked before a draft is saved."""
    out = [f"the {key} is empty" for key in ("prompt", "explanation") if not values.get(key)]
    passage_id = values.get("passage_id")
    if passage_id and db.get(PlacementPassage, passage_id) is None:
        out.append(f"passage {passage_id} does not exist")
    options = values.get("options")
    if not isinstance(options, list) or len(options) != checks.N_OPTIONS:
        out.append(f"needs exactly {checks.N_OPTIONS} options")
    answer = values.get("answer")
    if not isinstance(answer, int) or not 0 <= answer < checks.N_OPTIONS:
        out.append(f"the answer must be an option index 0-{checks.N_OPTIONS - 1}")
    return out


def next_item_id(db: Session, skill: str, band: str) -> str:
    prefix = f"{checks.PREFIX[skill]}-{band.lower()}-"
    used = db.scalars(select(PlacementItem.id).where(PlacementItem.id.startswith(prefix)))
    numbers = [int(m.group(1)) for i in used if (m := re.match(rf"{prefix}(\d+)$", i))]
    return f"{prefix}{max(numbers, default=0) + 1:02d}"


def create_item(db: Session, skill: str, band: str, fields: Mapping[str, Any],
                author: str) -> PlacementItem:
    if skill not in checks.PREFIX or band not in ("A2", "B1", "B2", "C1"):
        raise BankError("unknown skill or band", status=422)
    values = _clean({"author": author, **fields})
    problems = _shape_problems(db, values)
    if problems:
        raise BankError("the item is incomplete", problems, status=422)
    item = PlacementItem(id=next_item_id(db, skill, band), version=1, skill=skill, band=band,
                         status="draft", **values)
    db.add(item)
    db.flush()
    return item


def _current(db: Session, item_id: str, status: str) -> PlacementItem | None:
    return db.scalar(select(PlacementItem).where(PlacementItem.id == item_id,
                                                 PlacementItem.status == status))


def edit_item(db: Session, item_id: str, fields: Mapping[str, Any]) -> PlacementItem:
    """Edit the draft in place, or start a draft of a new version from the approved one."""
    values = _clean(fields)
    draft = _current(db, item_id, "draft")
    if draft is None:
        approved = _current(db, item_id, "approved")
        if approved is None:
            raise BankError("no draft or approved version of this item", status=404)
        last = db.scalar(select(func.max(PlacementItem.version))
                         .where(PlacementItem.id == item_id)) or approved.version
        draft = PlacementItem(id=item_id, version=last + 1, skill=approved.skill,
                              band=approved.band, status="draft",
                              **{k: getattr(approved, k) for k in ITEM_FIELDS})
        db.add(draft)
    merged = {k: values.get(k, getattr(draft, k)) for k in ITEM_FIELDS}
    problems = _shape_problems(db, merged)
    if problems:
        raise BankError("the item is incomplete", problems, status=422)
    for key, value in values.items():
        setattr(draft, key, value)
    db.flush()
    return draft


def _passage_state(db: Session, passage_id: str | None) -> dict[str, Any] | None:
    if not passage_id:
        return None
    p = db.get(PlacementPassage, passage_id)
    return None if p is None else {"skill": p.skill, "status": p.status}


def approve_item(db: Session, item_id: str) -> tuple[PlacementItem, PlacementItem | None]:
    """Approve the draft; the approved version before it, if any, is retired."""
    draft = _current(db, item_id, "draft")
    if draft is None:
        raise BankError("this item has no draft to approve", status=404)
    record = {"id": draft.id, "skill": draft.skill, "band": draft.band,
              "prompt": draft.prompt, "options": draft.options, "answer": draft.answer,
              "explanation": draft.explanation, "passage_id": draft.passage_id}
    problems = checks.item_problems(record, _passage_state(db, draft.passage_id))
    if problems:
        raise BankError("the item does not pass the checks", problems, status=422)
    previous = _current(db, item_id, "approved")
    if previous is not None:
        previous.status = "retired"
        db.flush()
    draft.status, draft.approved_at = "approved", _now()
    db.flush()
    ensure_stats(db, [(draft.id, draft.version)])
    return draft, previous


def retire_item(db: Session, item_id: str, version: int) -> PlacementItem:
    item = db.get(PlacementItem, (item_id, version))
    if item is None:
        raise BankError("no such item version", status=404)
    if item.status == "retired":
        raise BankError("already retired")
    item.status = "retired"
    db.flush()
    return item


def ensure_stats(db: Session, pairs: list[tuple[str, int]]) -> None:
    if pairs:
        db.execute(insert(PlacementItemStat)
                   .values([{"item_id": i, "version": v} for i, v in pairs])
                   .on_conflict_do_nothing())


# ------------------------------------------------------------------------------ passages


def _passage_values(fields: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in PASSAGE_FIELDS:
        if key in fields:
            value = fields[key]
            out[key] = value.strip() or None if isinstance(value, str) else value
    return out


def next_passage_id(db: Session, skill: str) -> str:
    prefix = f"{checks.PREFIX[skill]}-p"
    used = db.scalars(select(PlacementPassage.id).where(PlacementPassage.id.startswith(prefix)))
    numbers = [int(m.group(1)) for i in used if (m := re.match(rf"{prefix}(\d+)$", i))]
    return f"{prefix}{max(numbers, default=0) + 1:02d}"


def create_passage(db: Session, skill: str, band: str,
                   fields: Mapping[str, Any]) -> PlacementPassage:
    if skill not in checks.WITH_PASSAGE or band not in ("A2", "B1", "B2", "C1"):
        raise BankError("unknown skill or band", status=422)
    values = _passage_values(fields)
    if not values.get("title") or not values.get("text"):
        raise BankError("a passage needs a title and a text", status=422)
    p = PlacementPassage(id=next_passage_id(db, skill), skill=skill, band=band,
                         status="draft", **values)
    db.add(p)
    db.flush()
    return p


def edit_passage(db: Session, passage_id: str, fields: Mapping[str, Any],
                 is_admin: bool) -> PlacementPassage:
    p = db.get(PlacementPassage, passage_id)
    if p is None:
        raise BankError("no such passage", status=404)
    if p.status == "retired":
        raise BankError("a retired passage cannot be edited")
    if p.status == "approved" and not is_admin:
        raise BankError("only an admin may correct an approved passage", status=403)
    values = _passage_values(fields)
    if any(key in values and not values[key] for key in ("title", "text")):
        raise BankError("a passage needs a title and a text", status=422)
    for key, value in values.items():
        setattr(p, key, value)
    if p.status == "approved":
        problems = checks.passage_problems(passage_view(p))
        if problems:
            raise BankError("the passage does not pass the checks", problems, status=422)
        p.version += 1
    db.flush()
    return p


def approve_passage(db: Session, passage_id: str) -> PlacementPassage:
    p = db.get(PlacementPassage, passage_id)
    if p is None:
        raise BankError("no such passage", status=404)
    if p.status != "draft":
        raise BankError("only a draft passage can be approved")
    problems = checks.passage_problems(passage_view(p))
    if problems:
        raise BankError("the passage does not pass the checks", problems, status=422)
    p.status, p.approved_at = "approved", _now()
    db.flush()
    return p


def retire_passage(db: Session, passage_id: str) -> PlacementPassage:
    """Retiring a passage takes it and its approved items out of the draw."""
    p = db.get(PlacementPassage, passage_id)
    if p is None:
        raise BankError("no such passage", status=404)
    if p.status == "retired":
        raise BankError("already retired")
    p.status = "retired"
    for item in db.scalars(select(PlacementItem).where(PlacementItem.passage_id == passage_id,
                                                       PlacementItem.status != "retired")):
        item.status = "retired"
    db.flush()
    return p
