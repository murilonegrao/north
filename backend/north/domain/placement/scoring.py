"""Placement scoring (FR-29), ported from web/src/placement/score.ts.

The band of a skill is the highest band with at least 70% right whose lower bands all have
at least 70% too; a band with no items does not stop the climb but cannot be reached itself.
The overall band is the median of the skill bands (the lower middle with an even count).
Unanswered items count as wrong in the score; the item statistics count them apart (skipped).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

BANDS = ("A2", "B1", "B2", "C1")
LEVELS = ("below_A2", *BANDS)
SKILLS = ("grammar", "vocabulary", "reading", "listening")
PASS_SHARE = 0.7


@dataclass
class Tally:
    correct: int = 0
    total: int = 0


@dataclass(frozen=True)
class Answerable:
    id: str
    band: str
    answer: int


def skill_band(tallies: Mapping[str, Tally]) -> str:
    level = "below_A2"
    for band in BANDS:
        t = tallies.get(band)
        if t is None or t.total == 0:
            continue
        if t.correct / t.total < PASS_SHARE:
            break
        level = band
    return level


def overall_level(levels: Iterable[str]) -> str:
    ordered = sorted(levels, key=LEVELS.index)
    if not ordered:
        raise ValueError("no skill levels")
    return ordered[(len(ordered) - 1) // 2]


def tally(items: Iterable[Answerable], answers: Mapping[str, int | None]) -> dict[str, Tally]:
    out: dict[str, Tally] = {}
    for item in items:
        t = out.setdefault(item.band, Tally())
        t.total += 1
        if answers.get(item.id) == item.answer:
            t.correct += 1
    return out
