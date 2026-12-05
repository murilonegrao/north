"""The drawn form and server scoring (record 0011/S2-S4, FR-28, FR-29, BR-19).

Per skill and band A2-C1: grammar 6 items, vocabulary 6, reading 1 approved passage with up to
4 of its approved items. Nothing about the person is stored: the form is described by a signed
token, and scoring only adds to the anonymous counters of each item version.
"""

from __future__ import annotations

import hashlib
import math
import random
import secrets
import time
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from functools import cache
from typing import Any

from sqlalchemy import Integer as SaInteger
from sqlalchemy import Text as SaText
from sqlalchemy import column, func, select, tuple_, update, values
from sqlalchemy.orm import Session

from north.domain.placement import draw, token
from north.domain.placement.scoring import (
    BANDS,
    SKILLS,
    Answerable,
    overall_level,
    skill_band,
    tally,
)
from north.repository.models import PlacementItem, PlacementItemStat, PlacementPassage
from north.settings import get_settings

# The draw plan: ("items", n) per band, or ("passage", items per passage) per band.
PLAN: tuple[tuple[str, str, int], ...] = (
    ("grammar", "items", 6),
    ("vocabulary", "items", 6),
    ("reading", "passage", 4),
)
MINUTES_PER_ITEM = {"grammar": 0.4, "vocabulary": 0.4, "reading": 0.9, "listening": 0.9}
# Stored with each result in the browser: the bank format, not its content (that is form_id).
BANK_VERSION = "1.0"
MAX_AVOID = 300


class FormError(Exception):
    def __init__(self, message: str, status: int) -> None:
        super().__init__(message)
        self.status = status


@cache
def _fallback_secret() -> bytes:
    # Without NORTH_PLACEMENT_SECRET a per-process secret is used: forms then fail to score
    # after a restart or on another replica. Production sets the variable.
    return secrets.token_bytes(32)


def secret() -> bytes:
    configured = get_settings().placement_secret
    return configured.encode() if configured else _fallback_secret()


@dataclass
class Candidate:
    item: PlacementItem
    served: int


def _candidates(db: Session) -> list[Candidate]:
    rows = db.execute(
        select(PlacementItem, func.coalesce(PlacementItemStat.served, 0))
        .outerjoin(PlacementItemStat,
                   (PlacementItemStat.item_id == PlacementItem.id)
                   & (PlacementItemStat.version == PlacementItem.version))
        .outerjoin(PlacementPassage, PlacementPassage.id == PlacementItem.passage_id)
        .where(PlacementItem.status == "approved",
               (PlacementItem.passage_id.is_(None)) | (PlacementPassage.status == "approved"))
        .order_by(PlacementItem.id)).all()
    return [Candidate(i, int(s)) for i, s in rows]


def form_id(pairs: Sequence[tuple[str, int]]) -> str:
    text = ",".join(f"{i}@{v}" for i, v in pairs)
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def draw_form(db: Session, avoid: Collection[str], rng: random.Random | None = None,
              now: int | None = None) -> dict[str, Any]:
    rng = rng or random.SystemRandom()
    avoid = set(list(avoid)[:MAX_AVOID])
    by_group: dict[tuple[str, str], list[Candidate]] = {}
    for c in _candidates(db):
        by_group.setdefault((c.item.skill, c.item.band), []).append(c)
    sections: list[dict[str, Any]] = []
    passage_ids: list[str] = []
    drawn: list[PlacementItem] = []
    for skill, mode, n in PLAN:
        picked: list[PlacementItem] = []
        for band in BANDS:
            pool = by_group.get((skill, band), [])
            if mode == "items":
                chosen = draw.draw(pool, n, lambda c: c.served,
                                   lambda c: c.item.id in avoid, rng)
                picked += sorted((c.item for c in chosen), key=lambda i: i.id)
                continue
            per_passage: dict[str, list[Candidate]] = {}
            for c in pool:
                per_passage.setdefault(c.item.passage_id or "", []).append(c)
            groups = list(per_passage.values())
            chosen_group = draw.draw(
                groups, 1, lambda g: sum(c.served for c in g) / len(g),
                lambda g: draw.is_seen([c.item.id for c in g], avoid), rng)
            for g in chosen_group:
                items = draw.weighted_sample(g, n, lambda c: c.served, rng)
                picked += sorted((c.item for c in items), key=lambda i: i.id)
                passage_ids.append(g[0].item.passage_id or "")
        if picked:
            sections.append({"skill": skill, "items": [
                {"id": i.id, "passage_id": i.passage_id, "prompt": i.prompt,
                 "options": i.options} for i in picked]})
            drawn += picked
    if not drawn:
        raise FormError("the placement bank has no approved items yet", 503)
    pairs = [(i.id, i.version) for i in drawn]
    _lock_stats(db, pairs)
    db.execute(update(PlacementItemStat)
               .where(tuple_(PlacementItemStat.item_id, PlacementItemStat.version).in_(pairs))
               .values(served=PlacementItemStat.served + 1))
    db.commit()
    passages = db.scalars(select(PlacementPassage)
                          .where(PlacementPassage.id.in_(passage_ids))).all()
    issued = int(time.time()) if now is None else now
    return {
        "token": token.sign(pairs, issued, secret()),
        "expires_in": token.MAX_AGE_SECONDS,
        "bank_version": BANK_VERSION,
        "form_id": form_id(pairs),
        "count": len(drawn),
        "minutes": math.ceil(sum(MINUTES_PER_ITEM[i.skill] for i in drawn)),
        "sections": sections,
        "passages": {p.id: {"id": p.id, "title": p.title, "text": p.text} for p in passages},
    }


def _lock_stats(db: Session, pairs: Sequence[tuple[str, int]]) -> None:
    """Lock the counter rows in one fixed order: concurrent forms share items, and updates that
    took the rows in different orders would deadlock."""
    s = PlacementItemStat
    db.execute(select(s.item_id).where(tuple_(s.item_id, s.version).in_(pairs))
               .order_by(s.item_id, s.version).with_for_update()).all()


def _stat_update(rows: list[dict[str, Any]], level: str) -> Any:
    cols = ("answered", "correct", "skipped", "pick_0", "pick_1", "pick_2", "pick_3")
    v = values(column("item_id", SaText), column("version", SaInteger),
               *(column(c, SaInteger) for c in cols), name="v").data(
        [tuple([r["item_id"], r["version"], *(r[c] for c in cols)]) for r in rows])
    s = PlacementItemStat
    lvl = level.lower()
    changes = {c: getattr(s, c) + getattr(v.c, c) for c in cols}
    changes[f"answered_{lvl}"] = getattr(s, f"answered_{lvl}") + v.c.answered
    changes[f"correct_{lvl}"] = getattr(s, f"correct_{lvl}") + v.c.correct
    return (update(s).where(s.item_id == v.c.item_id, s.version == v.c.version)
            .values(**changes))


def score(db: Session, form_token: str, answers: Sequence[int | None],
          now: int | None = None) -> dict[str, Any]:
    try:
        pairs, _issued = token.verify(form_token, int(time.time()) if now is None else now,
                                      secret())
    except token.InvalidToken as exc:
        raise FormError("this form has expired or is not valid; start a new one", 410) from exc
    if len(answers) != len(pairs):
        raise FormError("one answer (or null) per question of the form", 422)
    items = {(i.id, i.version): i for i in db.scalars(
        select(PlacementItem).where(tuple_(PlacementItem.id, PlacementItem.version).in_(pairs)))}
    if len(items) != len(set(pairs)):
        raise FormError("this form refers to items that no longer exist", 410)
    ordered = [items[p] for p in pairs]
    by_id = {i.id: a for i, a in zip(ordered, answers, strict=True)}
    bands: dict[str, str] = {}
    for skill in SKILLS:
        of_skill = [Answerable(i.id, i.band, i.answer) for i in ordered if i.skill == skill]
        if of_skill:
            bands[skill] = skill_band(tally(of_skill, by_id))
    overall = overall_level(bands.values())
    rows = []
    missed = []
    for item, answer in zip(ordered, answers, strict=True):
        picked = [0, 0, 0, 0]
        if answer is not None:
            picked[answer] = 1
        right = answer == item.answer
        rows.append({"item_id": item.id, "version": item.version,
                     "answered": int(answer is not None), "correct": int(right),
                     "skipped": int(answer is None),
                     **{f"pick_{k}": picked[k] for k in range(4)}})
        if not right:
            missed.append({"id": item.id, "skill": item.skill, "passage_id": item.passage_id,
                           "prompt": item.prompt, "right_option": item.options[item.answer],
                           "explanation": item.explanation, "skipped": answer is None})
    _lock_stats(db, pairs)
    db.execute(_stat_update(rows, overall))
    db.commit()
    return {"bands": bands, "overall": overall, "bank_version": BANK_VERSION,
            "form_id": form_id(pairs), "item_ids": [i for i, _ in pairs], "missed": missed}
