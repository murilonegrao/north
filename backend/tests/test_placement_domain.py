"""Placement rules without a database: scoring (mirrors web/tests/placement-score.test.ts),
approval checks, the weighted draw, the form token and the review flags (record 0011)."""

from __future__ import annotations

import random
from collections import Counter

import pytest

from north.domain.placement import checks, draw, flags, token
from north.domain.placement.scoring import Answerable, Tally, overall_level, skill_band, tally


def t(c: int, n: int) -> Tally:
    return Tally(c, n)


class TestSkillBand:
    def test_climbs_while_every_band_has_70_percent(self) -> None:
        assert skill_band({"A2": t(5, 5), "B1": t(4, 5), "B2": t(2, 4)}) == "B1"

    def test_a_lower_band_under_70_caps_the_level(self) -> None:
        assert skill_band({"A2": t(5, 5), "B1": t(3, 5), "B2": t(4, 5)}) == "A2"

    def test_below_a2(self) -> None:
        assert skill_band({"A2": t(2, 5), "B1": t(5, 5)}) == "below_A2"

    def test_70_exactly_passes_69_does_not(self) -> None:
        assert skill_band({"A2": t(7, 10)}) == "A2"
        assert skill_band({"A2": t(69, 100)}) == "below_A2"

    def test_reaches_c1(self) -> None:
        assert skill_band({b: t(4, 4) for b in ("A2", "B1", "B2", "C1")}) == "C1"

    def test_an_empty_band_does_not_stop_the_climb(self) -> None:
        assert skill_band({"A2": t(4, 4), "B1": t(0, 0), "B2": t(4, 4)}) == "B2"


def test_overall_level() -> None:
    assert overall_level(["B1", "B2", "B2", "B1"]) == "B1"
    assert overall_level(["C1", "A2", "B2"]) == "B2"
    with pytest.raises(ValueError):
        overall_level([])


def test_tally_counts_unanswered_as_wrong() -> None:
    items = [Answerable("a", "A2", 1), Answerable("b", "A2", 0), Answerable("c", "B1", 2)]
    got = tally(items, {"a": 1, "c": 0, "b": None})
    assert got == {"A2": Tally(1, 2), "B1": Tally(0, 1)}


GOOD = {"id": "gr-b1-07", "skill": "grammar", "band": "B1", "prompt": "If I ___ you",
        "options": ["am", "were", "be", "is"], "answer": 1, "explanation": "Second conditional."}


class TestChecks:
    def test_a_good_item_passes(self) -> None:
        assert checks.item_problems(GOOD, None) == []

    @pytest.mark.parametrize("change, problem", [
        ({"options": ["a", "b", "c"]}, "exactly 4 options"),
        ({"options": ["a", "b", "A ", "c"]}, "two options are the same"),
        ({"answer": 4}, "answer must be"),
        ({"id": "vo-b1-07"}, "must start with gr-b1-"),
        ({"id": "gr-b2-07"}, "must start with gr-b1-"),
        ({"explanation": " "}, "explanation is empty"),
        ({"passage_id": "re-p01"}, "has no passage"),
    ])
    def test_rules(self, change: dict[str, object], problem: str) -> None:
        assert any(problem in p for p in checks.item_problems({**GOOD, **change}, None))

    def test_reading_needs_an_approved_reading_passage(self) -> None:
        item = {**GOOD, "id": "re-b1-01", "skill": "reading", "passage_id": "re-p02"}
        assert any("needs a passage" in p
                   for p in checks.item_problems({**item, "passage_id": None}, None))
        assert any("does not exist" in p for p in checks.item_problems(item, None))
        assert any("not approved" in p for p in checks.item_problems(
            item, {"skill": "reading", "status": "draft"}))
        assert checks.item_problems(item, {"skill": "reading", "status": "approved"}) == []

    def test_passage_rules(self) -> None:
        good = {"id": "re-p05", "skill": "reading", "band": "B2", "title": "T", "text": "x"}
        assert checks.passage_problems(good) == []
        assert checks.passage_problems({**good, "id": "li-p05"})
        assert checks.passage_problems({**good, "skill": "listening", "id": "li-p05"}) == [
            "a listening passage needs its audio file"]


class TestDraw:
    def test_less_served_items_come_up_more_often(self) -> None:
        rng = random.Random(7)
        served = {"new": 0, "old": 99}
        wins: Counter[str] = Counter()
        for _ in range(2000):
            wins.update(draw.weighted_sample(["new", "old"], 1, served.__getitem__, rng))
        assert wins["new"] > 0.9 * 2000
        assert wins["old"] > 0  # weighted, not "least served first"

    def test_without_replacement_and_seen_items_only_as_a_fallback(self) -> None:
        rng = random.Random(1)
        pool = [f"i{n}" for n in range(8)]
        seen = {"i0", "i1", "i2", "i3", "i4"}
        got = draw.draw(pool, 6, lambda _: 0, lambda c: c in seen, rng)
        assert len(set(got)) == 6
        assert {"i5", "i6", "i7"} <= set(got)
        assert draw.draw(pool[:3], 6, lambda _: 0, lambda _: False, rng).__len__() == 3


class TestToken:
    def test_round_trip(self) -> None:
        pairs = [("gr-a2-01", 1), ("re-b1-02", 3)]
        tok = token.sign(pairs, 1000, b"k")
        assert token.verify(tok, 1500, b"k") == (pairs, 1000)

    def test_tampered_wrong_key_expired(self) -> None:
        tok = token.sign([("gr-a2-01", 1)], 1000, b"k")
        _, mac = tok.split(".")
        forged = token.sign([("gr-a2-02", 1)], 1000, b"other").split(".")[0]
        for bad in (f"{forged}.{mac}", tok + "x", "nonsense", ""):
            with pytest.raises(token.InvalidToken):
                token.verify(bad, 1000, b"k")
        with pytest.raises(token.InvalidToken):
            token.verify(tok, 1000, b"other")
        with pytest.raises(token.InvalidToken):
            token.verify(tok, 1000 + token.MAX_AGE_SECONDS + 1, b"k")


class TestFlags:
    def test_needs_30_answers(self) -> None:
        assert flags.flags("A2", 0, 29, 1, [1, 28, 0, 0], {}) == []

    def test_band_fit(self) -> None:
        assert "too_hard_for_band" in flags.flags("A2", 0, 40, 20, [20, 10, 5, 5], {})
        assert "too_easy_for_band" in flags.flags("C1", 0, 40, 38, [38, 1, 1, 0], {})
        assert flags.flags("B1", 0, 40, 30, [30, 5, 3, 2], {}) == []

    def test_no_rise_with_level(self) -> None:
        by = {"A2": (10, 6), "B1": (10, 7), "C1": (10, 6)}
        assert "no_rise_with_level" in flags.flags("B1", 0, 40, 28, [28, 6, 4, 2], by)
        by_ok = {"A2": (10, 3), "C1": (10, 9)}
        assert "no_rise_with_level" not in flags.flags("B1", 0, 40, 28, [28, 6, 4, 2], by_ok)

    def test_distractor(self) -> None:
        assert "distractor_beats_answer" in flags.flags("C1", 2, 40, 12, [5, 15, 12, 8], {})
