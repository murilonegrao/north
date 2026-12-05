"""Review flags for placement items (record 0011/S4, FR-40). Computed on read, never stored.

An item version is judged only once it has MIN_ANSWERS answers. Starting thresholds, to be
tuned with real data:

- **Band fit.** The share of right answers among everyone who answered should sit in the
  item's band range: an A2 item most people get right, a C1 item few do, but not fewer than
  chance (25% with four options).
- **Rise with level.** People whose overall band is higher should do better: the correct rate
  of the highest overall band must beat the lowest by more than RISE_POINTS. Only bands with at
  least MIN_BAND_ANSWERS answers take part (normally C1 against A2 or below A2).
- **Distractor.** A wrong option picked more often than the right one.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from north.domain.placement.scoring import LEVELS

MIN_ANSWERS = 30
MIN_BAND_ANSWERS = 5
RISE_POINTS = 0.10
# Expected correct rate per item band: (lowest, highest); None means no bound.
BAND_FIT: dict[str, tuple[float | None, float | None]] = {
    "A2": (0.60, None),
    "B1": (0.45, 0.97),
    "B2": (0.35, 0.95),
    "C1": (0.25, 0.90),
}


def flags(band: str, answer: int, answered: int, correct: int, picks: Sequence[int],
          by_level: Mapping[str, tuple[int, int]]) -> list[str]:
    """Codes: too_hard_for_band, too_easy_for_band, no_rise_with_level,
    distractor_beats_answer. `by_level` maps an overall band to (answered, correct)."""
    if answered < MIN_ANSWERS:
        return []
    out: list[str] = []
    rate = correct / answered
    low, high = BAND_FIT.get(band, (None, None))
    if low is not None and rate < low:
        out.append("too_hard_for_band")
    if high is not None and rate > high:
        out.append("too_easy_for_band")
    usable = [(lvl, by_level[lvl]) for lvl in LEVELS
              if lvl in by_level and by_level[lvl][0] >= MIN_BAND_ANSWERS]
    if len(usable) >= 2:
        (_, (n_lo, c_lo)), (_, (n_hi, c_hi)) = usable[0], usable[-1]
        if c_hi / n_hi <= c_lo / n_lo + RISE_POINTS:
            out.append("no_rise_with_level")
    if 0 <= answer < len(picks) and any(
            n > picks[answer] for i, n in enumerate(picks) if i != answer):
        out.append("distractor_beats_answer")
    return out
