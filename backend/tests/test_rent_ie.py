"""Irish money rules (record 0008/C2) and rent from CSO RIQ02 (FR-33, T7).

The RIQ02 file here is synthetic: shaped like the CSO JSON-stat 2.0 cube (same dimension ids
and labels), with invented amounts. Database tests need NORTH_TEST_DATABASE_URL.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any, ClassVar

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from north.api.app import app
from north.domain.countries import rules_for
from north.domain.countries.ie import places, rules
from north.ingest.ie.load import ingest_list
from north.ingest.ie.rent import ingest_riq02, read_riq02
from north.repository.db import session_scope
from north.repository.models import Locality, RentBenchmark
from tests.ie_lists import ilep_v1, trusted_v1, write_list

# ------------------------------------------------------------------------- money (pure)


def test_money_rules_are_sourced_and_dated() -> None:
    money = rules.english_course_money()
    assert [r["code"] for r in money["rules"]] == ["ie.funds_living", "ie.fees_upfront",
                                                   "ie.medical_insurance"]
    for r in money["rules"]:
        assert r["source_url"].startswith("https://www.irishimmigration.ie/")
        assert r["checked_on"] == rules.CHECKED_ON
    funds = money["rules"][0]["params"]
    assert (funds["per_year"], funds["per_month"], funds["short_stay_max"]) == (10000, 833, 6665)
    assert money["rules"][1]["params"]["threshold"] == 6000
    assert money["rules"][2]["params"]["travel_accident_min"] == 25000
    assert money["funds"] is None  # unknown length: the rule, never a guessed amount (BR-02)


@pytest.mark.parametrize(("weeks", "months", "amount"), [
    (25, 6, 4998), (26, 6, 4998), (27, 7, 5831), (34, 8, 6665)])
def test_funds_from_course_weeks(weeks: int, months: int, amount: int) -> None:
    funds = rules.course_funds(weeks)
    assert funds == {"amount": amount, "currency": "EUR", "months": months, "weeks": weeks,
                     "full_stay_months": 8, "full_stay_amount": 6665}


@pytest.mark.parametrize("weeks", [None, 0, -3, True, 35, 52])
def test_no_funds_without_a_length(weeks: Any) -> None:
    assert rules.course_funds(weeks) is None


def test_registry_exposes_money_and_rent_for_ireland_only() -> None:
    ie, us = rules_for("IE"), rules_for("US")
    assert ie.course_money is not None and ie.course_money(25)["funds"]["amount"] == 4998
    assert ie.rent_bedrooms == (1, 2, 3, 4) and ie.rent_places is not None
    assert us.course_money is None and us.rent_places is None


def test_rent_places() -> None:
    assert places.rent_places("Maynooth", "ie_county", "IE-KE") == [
        ("ie_cso_riq02", "Maynooth, Kildare"), ("ie_county", "IE-KE")]
    assert places.rent_places("Cork", "ie_county", "IE-CO") == [
        ("ie_cso_riq02", "Cork City"), ("ie_cso_riq02", "Cork Town"), ("ie_county", "IE-CO")]
    assert places.rent_places("Tallaght", "ie_county", "IE-D")[0] == (
        "ie_cso_riq02", "Tallaght, Dublin 24")
    assert places.rent_places(None, "ie_county", "IE-G") == [("ie_county", "IE-G")]
    assert places.rent_places(None, None, None) == []


# ------------------------------------------------------------------------- RIQ02 file

QUARTERS = [("20253", "2025Q3"), ("20254", "2025Q4"), ("20261", "2026Q1")]
BEDS = [("-", "All bedrooms"), ("01", "One bed"), ("02", "Two bed"), ("03", "Three bed"),
        ("06", "1 to 2 bed"), ("07", "1 to 3 bed"), ("08", "Four plus bed")]
TYPES = [("-", "All property types"), ("01", "Detached house"), ("04", "Apartment")]
LOCATIONS = ["Dublin", "Cork", "Cork City", "Galway", "Galway City", "Maynooth, Kildare"]


def riq02(cells: dict[tuple[str, str, str, str], float | None]) -> dict[str, Any]:
    """A RIQ02 cube; ``cells`` maps (quarter, bedrooms, type, location) labels to a value."""
    dims = [("STATISTIC", "Statistic", [("RIQ02", "RTB Average Monthly Rent Report")]),
            ("TLIST(Q1)", "Quarter", QUARTERS), ("C02970V03592", "Number of Bedrooms", BEDS),
            ("C02969V03591", "Property Type", TYPES),
            ("C03004V03625", "Location", [(str(110000 + n), x) for n, x in enumerate(LOCATIONS)])]
    values: list[float | None] = []
    for _, q in QUARTERS:
        for _, b in BEDS:
            for _, t in TYPES:
                for loc in LOCATIONS:
                    values.append(cells.get((q, b, t, loc)))
    return {
        "class": "dataset", "version": "2.0", "label": "RTB Average Monthly Rent Report",
        "updated": "2026-05-14T11:00:00.000Z", "id": [d[0] for d in dims],
        "size": [len(d[2]) for d in dims], "role": {"time": ["TLIST(Q1)"],
                                                    "metric": ["STATISTIC"]},
        "dimension": {k: {"label": label, "category": {
            "index": [c for c, _ in cats], "label": dict(cats)}} for k, label, cats in dims},
        "extension": {"matrix": "RIQ02", "official": True}, "value": values,
    }


ALL = "All property types"
V1 = {
    ("2025Q3", "Two bed", ALL, "Dublin"): 2100.0,  # older quarter: not loaded
    ("2025Q4", "One bed", ALL, "Dublin"): 1740.68,
    ("2025Q4", "Two bed", ALL, "Dublin"): 2253.28,
    ("2025Q4", "One bed", ALL, "Cork"): 1100.5,
    ("2025Q4", "Two bed", ALL, "Cork"): 1400.0,
    ("2025Q4", "Two bed", ALL, "Cork City"): 1623.69,  # no 1 bed: county fallback
    ("2025Q4", "One bed", ALL, "Galway"): 0.0,  # "nil return": insufficient data
    ("2025Q4", "Two bed", ALL, "Galway"): 1500.0,
    ("2025Q4", "Two bed", "Apartment", "Galway City"): 1800.0,  # not all types: ignored
    ("2025Q4", "Four plus bed", ALL, "Maynooth, Kildare"): 2669.81,
    ("2025Q4", "1 to 2 bed", ALL, "Dublin"): 2000.0,  # grouping: ignored
}


def write(path: Path, cells: dict) -> Path:
    path.write_text(json.dumps(riq02(cells)), encoding="utf-8")
    return path


def test_read_riq02_takes_the_latest_quarter_with_values(tmp_path: Path) -> None:
    q = read_riq02(write(tmp_path / "RIQ02.json", V1))
    assert q.period == "2025Q4" and q.updated == "2026-05-14"
    got = {(c.location, c.bedrooms): c.amount for c in q.cells}
    assert got == {("Dublin", 1): 1740.68, ("Dublin", 2): 2253.28, ("Cork", 1): 1100.5,
                   ("Cork", 2): 1400.0, ("Cork City", 2): 1623.69, ("Galway", 2): 1500.0,
                   ("Maynooth, Kildare", 4): 2669.81}
    assert q.missing[1] == len(LOCATIONS) - 2  # Galway's 0.00 counts as no value


def test_read_riq02_refuses_another_table(tmp_path: Path) -> None:
    doc = riq02(V1)
    doc["extension"]["matrix"] = "RIQ07"
    path = tmp_path / "x.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="RIQ02"):
        read_riq02(path)


# ------------------------------------------------------------------------- database


def _rents(session: Session) -> dict[tuple[str, str, int], float]:
    rows = session.execute(select(Locality.scheme, Locality.code, RentBenchmark.bedrooms,
                                  RentBenchmark.amount, RentBenchmark.period)
                           .join(Locality, Locality.id == RentBenchmark.locality_id)).all()
    assert {r[4] for r in rows} <= {"2025Q4", "2026Q1"}
    return {(r[0], r[1], r[2]): float(r[3]) for r in rows}


def test_ingest_riq02(session: Session, tmp_path: Path) -> None:
    r = ingest_riq02(session, write(tmp_path / "RIQ02.json", V1))
    assert r.status == "succeeded", r.errors
    assert r.file_version == "RIQ02 2025Q4 (updated 2026-05-14)"
    rents = _rents(session)
    assert rents[("ie_cso_riq02", "Cork City", 2)] == 1623.69
    # County labels are also stored on the ie_county locality the campuses use.
    assert rents[("ie_county", "IE-CO", 1)] == 1100.5
    assert rents[("ie_county", "IE-D", 2)] == 2253.28
    assert ("ie_cso_riq02", "Galway", 1) not in rents  # never a zero
    assert ("ie_cso_riq02", "Galway City", 2) not in rents
    assert len(rents) == 7 + 5  # 7 location cells, 5 of them on counties
    assert r.counts["counties"] == 3 and r.counts["rows"] == 12
    # Same file again: skipped (NFR-03).
    again = ingest_riq02(session, tmp_path / "RIQ02.json")
    assert again.status == "skipped"
    assert session.scalar(select(func.count()).select_from(RentBenchmark)) == 12
    # A new quarter replaces the rows.
    v2 = {("2026Q1", "Two bed", ALL, "Dublin"): 2300.0}
    assert ingest_riq02(session, write(tmp_path / "RIQ02-v2.json", v2)).status == "succeeded"
    assert _rents(session) == {("ie_cso_riq02", "Dublin", 2): 2300.0,
                               ("ie_county", "IE-D", 2): 2300.0}


def test_rent_job_downloads_and_loads(session: Session, tmp_path: Path,
                                      monkeypatch: pytest.MonkeyPatch) -> None:
    from north.ingest.ie import jobs
    from north.ingest.us import fetch
    from north.jobs import registry
    from tests.test_ingest_ie import _Ctx

    assert "ie.rent" in registry.kinds()
    assert [s.kind for s in registry.schedules() if s.id == "ie-rent-weekly"] == ["ie.rent"]
    body = json.dumps(riq02(V1)).encode()
    calls: list[str] = []

    class _Resp:
        status = 200
        headers: ClassVar[dict[str, str]] = {}

        def __enter__(self) -> _Resp:
            return self

        def __exit__(self, *a: object) -> None:
            return None

        def read(self, n: int) -> bytes:
            return body

    def opener(req: Any, timeout: float) -> _Resp:
        calls.append(req.full_url)
        return _Resp()

    class _Fetcher(fetch.Fetcher):
        def __init__(self, raw: Path, **kw: Any) -> None:
            super().__init__(raw, opener=opener, sleep=lambda s: None, **kw)

    monkeypatch.setattr(fetch, "Fetcher", _Fetcher)
    ctx = _Ctx(session, tmp_path)
    out = jobs.run_rent(ctx, {})
    assert calls and calls[0].startswith("https://ws.cso.ie/")
    assert out["load"]["status"] == "succeeded" and out["path"] == "ie/riq02/RIQ02.json"
    assert (ctx.raw() / "ie" / "riq02" / "RIQ02.json").is_file()
    again = jobs.run_rent(ctx, {})  # same bytes: unchanged file, load skipped
    assert again["download"] == "unchanged" and again["load"]["status"] == "skipped"


# ------------------------------------------------------------------------- API


@pytest.fixture
def client(session: Session, tmp_path: Path) -> Iterator[TestClient]:
    ingest_list(session, write_list(tmp_path / "ilep-updated-22-September-2026.xlsx",
                                    ilep_v1()), "ie_ilep")
    ingest_list(session, write_list(tmp_path / "trusted.xlsx", trusted_v1(), trusted=True),
                "ie_trusted")
    ingest_riq02(session, write(tmp_path / "RIQ02.json", V1))

    def override() -> Iterator[Session]:
        yield session

    app.dependency_overrides[session_scope] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def _rent(d: dict) -> dict[int, dict]:
    return {r["bedrooms"]: r for r in d["rent"]}


def test_course_detail_money_and_rent(client: TestClient) -> None:
    d = client.get("/api/programs/ie-ilep-0902-0001").json()  # Cork
    assert d["title_source"] == "list_title"
    weeks = d["language_course"]["weeks"]["value"]
    assert d["money"]["funds"] == rules.course_funds(weeks)
    assert d["money"]["rules"][0]["code"] == "ie.funds_living"
    rent = _rent(d)
    assert sorted(rent) == [1, 2, 3, 4]
    assert rent[2]["value"] == {"amount": 1623.69, "currency": "EUR", "period": "2025Q4",
                                "place": {"scheme": "ie_cso_riq02", "code": "Cork City",
                                          "name": "Cork City"}}
    assert rent[2]["status"] == "confirmed_official"
    assert rent[2]["source_url"] == "https://data.cso.ie/table/RIQ02"
    assert rent[2]["file_version"].startswith("RIQ02 2025Q4")
    assert rent[1]["value"]["place"]["code"] == "IE-CO"  # county fallback
    assert rent[1]["value"]["amount"] == 1100.5
    assert rent[3] == {"value": None, "status": "unknown", "source_kind": None,
                       "source_url": None, "evidence": None, "verified_at": None,
                       "bedrooms": 3, "file_version": None}


def test_rent_unknown_never_zero(client: TestClient) -> None:
    galway = _rent(client.get("/api/programs/ie-trusted-0950-0001").json())
    assert galway[1]["status"] == "unknown" and galway[1]["value"] is None
    assert galway[2]["value"]["amount"] == 1500.0
    nowhere = client.get("/api/programs/ie-ilep-0903-0001").json()  # two towns: no place
    assert all(r["value"] is None for r in nowhere["rent"])


def test_course_list_says_the_title_comes_from_the_list(client: TestClient) -> None:
    items = client.get("/api/programs?country=IE").json()["items"]
    assert {i["title_source"] for i in items} == {"list_title"}
