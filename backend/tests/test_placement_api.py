"""Placement bank against PostgreSQL (needs NORTH_TEST_DATABASE_URL): seed import, the drawn
form, server scoring with anonymous counters, and the admin review (record 0011)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from north.api import placement as placement_api
from north.placement import seed
from north.repository.models import AuditEntry, PlacementItem, PlacementItemStat
from tests.test_admin_api import client as client
from tests.test_admin_api import env as env
from tests.test_admin_api import onboard


@pytest.fixture(autouse=True)
def _limits() -> Iterator[None]:
    placement_api.FORM_LIMIT.reset()
    placement_api.SCORE_LIMIT.reset()
    yield


@pytest.fixture
def seeded(session: Session) -> dict[str, Any]:
    return seed.import_seed(session, seed.read_seed(seed.seed_dir()))


def answers_for(session: Session, form: dict[str, Any], pick: Any) -> list[int | None]:
    out = []
    for section in form["sections"]:
        for item in section["items"]:
            right = session.scalar(select(PlacementItem.answer).where(
                PlacementItem.id == item["id"], PlacementItem.status == "approved"))
            out.append(pick(right))
    return out


def test_seed_is_idempotent(session: Session, seeded: dict[str, Any]) -> None:
    assert seeded["problems"] == []
    assert seeded["items_added"] == 52
    assert seeded["passages_added"] == 4
    again = seed.import_seed(session, seed.read_seed(seed.seed_dir()))
    assert again["items_added"] == 0 and again["items_present"] == 52
    assert session.scalar(select(func.count()).select_from(PlacementItemStat)) == 52


def test_form_carries_no_answers_and_counts_served(client: TestClient, session: Session,
                                                   seeded: dict[str, Any]) -> None:
    r = client.get("/api/placement/form")
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    form = r.json()
    assert [s["skill"] for s in form["sections"]] == ["grammar", "vocabulary", "reading"]
    # The seed has 5 grammar and 4 vocabulary items per band: all are drawn (6 asked).
    sizes = {s["skill"]: len(s["items"]) for s in form["sections"]}
    assert sizes == {"grammar": 20, "vocabulary": 16, "reading": 16}
    assert form["count"] == 52 and form["minutes"] > 0
    assert len(form["passages"]) == 4
    flat = [i for s in form["sections"] for i in s["items"]]
    assert all(set(i) == {"id", "passage_id", "prompt", "options"} for i in flat)
    assert '"answer"' not in r.text and '"explanation"' not in r.text
    served = session.scalars(select(PlacementItemStat.served)).all()
    assert sorted(set(served)) == [1]


def test_a_band_with_more_items_draws_six_and_avoids_seen_ones(
        client: TestClient, session: Session, seeded: dict[str, Any]) -> None:
    for n in range(10, 14):
        session.add(PlacementItem(id=f"gr-b1-{n}", version=1, skill="grammar", band="B1",
                                  prompt=f"Q{n} ___", options=["a", "b", "c", "d"], answer=0,
                                  explanation="x", author="north", status="approved"))
    session.commit()
    seen = ["gr-b1-01", "gr-b1-02", "gr-b1-03"]
    form = client.get("/api/placement/form", params={"avoid": ",".join(seen)}).json()
    b1 = [i["id"] for i in form["sections"][0]["items"] if i["id"].startswith("gr-b1-")]
    assert len(b1) == 6
    # 9 items, 3 seen: the 6 unseen are drawn.
    assert not set(b1) & set(seen)


def test_score_perfect_and_all_wrong(client: TestClient, session: Session,
                                     seeded: dict[str, Any]) -> None:
    form = client.get("/api/placement/form").json()
    good = client.post("/api/placement/score", json={
        "token": form["token"], "answers": answers_for(session, form, lambda a: a)})
    assert good.status_code == 200, good.text
    body = good.json()
    assert body["overall"] == "C1"
    assert body["bands"] == {"grammar": "C1", "vocabulary": "C1", "reading": "C1"}
    assert body["missed"] == []
    assert len(body["item_ids"]) == 52 and body["form_id"] == form["form_id"]

    bad = client.post("/api/placement/score", json={
        "token": form["token"], "answers": answers_for(session, form, lambda a: (a + 1) % 4)})
    out = bad.json()
    assert out["overall"] == "below_A2"
    assert len(out["missed"]) == 52
    assert {"prompt", "right_option", "explanation", "skipped"} <= set(out["missed"][0])

    stats = session.scalars(select(PlacementItemStat)).all()
    assert all(s.answered == 2 and s.correct == 1 and s.skipped == 0 for s in stats)
    assert all(s.answered_c1 == 1 and s.correct_c1 == 1 for s in stats)
    assert all(s.answered_below_a2 == 1 and s.correct_below_a2 == 0 for s in stats)
    assert all(sum([s.pick_0, s.pick_1, s.pick_2, s.pick_3]) == 2 for s in stats)


def test_skipped_counts_apart_and_bad_input_is_refused(
        client: TestClient, session: Session, seeded: dict[str, Any]) -> None:
    form = client.get("/api/placement/form").json()
    n = form["count"]
    r = client.post("/api/placement/score", json={"token": form["token"], "answers": [None] * n})
    assert r.status_code == 200
    assert r.json()["missed"][0]["skipped"] is True
    stats = session.scalars(select(PlacementItemStat)).all()
    assert all(s.skipped == 1 and s.answered == 0 for s in stats)
    assert client.post("/api/placement/score",
                       json={"token": form["token"], "answers": [0]}).status_code == 422
    assert client.post("/api/placement/score",
                       json={"token": form["token"], "answers": [7] * n}).status_code == 422
    assert client.post("/api/placement/score",
                       json={"token": form["token"] + "x", "answers": [0] * n}).status_code == 410


def test_rate_limited(client: TestClient, seeded: dict[str, Any],
                      monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(placement_api.FORM_LIMIT, "limit", 2)
    assert client.get("/api/placement/form").status_code == 200
    assert client.get("/api/placement/form").status_code == 200
    assert client.get("/api/placement/form").status_code == 429


def test_empty_bank(client: TestClient, session: Session) -> None:
    assert client.get("/api/placement/form").status_code == 503


def test_admin_review_flow(client: TestClient, session: Session,
                           seeded: dict[str, Any]) -> None:
    curator = onboard(client, session, "cura", "curator")
    r = curator.post("/api/admin/placement/items", json={
        "skill": "grammar", "band": "B2", "prompt": "Had I known, I ___ earlier.",
        "options": ["would come", "would have come", "came", "come"], "answer": 1,
        "explanation": "Third conditional with inversion."})
    assert r.status_code == 201, r.text
    new = r.json()
    assert new["id"] == "gr-b2-06" and new["status"] == "draft"
    assert curator.post(f"/api/admin/placement/items/{new['id']}/approve").status_code == 403
    r = curator.patch(f"/api/admin/placement/items/{new['id']}",
                      json={"answer": 1, "options": ["a", "a", "b", "c"]})
    assert r.status_code == 200 and r.json()["version"] == 1
    client.cookies.clear()

    admin = onboard(client, session, "ana", "admin")
    r = admin.post(f"/api/admin/placement/items/{new['id']}/approve")
    assert r.status_code == 422 and "two options are the same" in r.json()["problems"]
    admin.patch(f"/api/admin/placement/items/{new['id']}",
                json={"options": ["would come", "would have come", "came", "come"]})
    assert admin.post(f"/api/admin/placement/items/{new['id']}/approve").status_code == 200

    # Editing an approved item: a draft v2; v1 stays in the draw until v2 is approved.
    r = admin.patch("/api/admin/placement/items/gr-a2-01", json={"explanation": "Better."})
    assert r.json()["version"] == 2 and r.json()["status"] == "draft"
    versions = admin.get("/api/admin/placement/items/gr-a2-01").json()["versions"]
    assert [(v["version"], v["status"]) for v in versions] == [(2, "draft"), (1, "approved")]
    admin.post("/api/admin/placement/items/gr-a2-01/approve")
    versions = admin.get("/api/admin/placement/items/gr-a2-01").json()["versions"]
    assert [(v["version"], v["status"]) for v in versions] == [(2, "approved"), (1, "retired")]
    r = admin.post("/api/admin/placement/items/gr-a2-02/retire", json={"version": 1})
    assert r.json()["status"] == "retired"

    listing = admin.get("/api/admin/placement/items", params={"status": "approved"}).json()
    assert all(i["status"] == "approved" for i in listing["items"])
    assert {"served", "answered", "correct", "skipped", "picks", "by_level", "flags"} <= set(
        listing["items"][0]["stats"])
    assert listing["summary"]["grammar"]["A2"]["retired"] == 2
    actions = [a for (a,) in session.execute(select(AuditEntry.action))]
    assert actions.count("placement_item_approved") == 2
    assert "placement_item_retired" in actions

    # The retired items no longer come up in a form.
    form = client.get("/api/placement/form").json()
    ids = [i["id"] for s in form["sections"] for i in s["items"]]
    assert "gr-a2-02" not in ids and "gr-b2-06" in ids


def test_passage_flow(client: TestClient, session: Session, seeded: dict[str, Any]) -> None:
    admin = onboard(client, session, "ana", "admin")
    r = admin.post("/api/admin/placement/passages", json={
        "skill": "reading", "band": "B2", "title": "A notice", "text": "Para one.\nPara two."})
    assert r.status_code == 201, r.text
    pid = r.json()["id"]
    assert pid == "re-p05"
    item = admin.post("/api/admin/placement/items", json={
        "skill": "reading", "band": "B2", "passage_id": pid, "prompt": "What is it?",
        "options": ["a", "b", "c", "d"], "answer": 0, "explanation": "x"}).json()
    r = admin.post(f"/api/admin/placement/items/{item['id']}/approve")
    assert r.status_code == 422 and any("not approved" in p for p in r.json()["problems"])
    assert admin.post(f"/api/admin/placement/passages/{pid}/approve").status_code == 200
    assert admin.post(f"/api/admin/placement/items/{item['id']}/approve").status_code == 200
    r = admin.patch(f"/api/admin/placement/passages/{pid}", json={"title": "A short notice"})
    assert r.json()["version"] == 2
    passages = admin.get("/api/admin/placement/passages").json()
    assert next(p for p in passages if p["id"] == pid)["approved_items"] == 1
    admin.post(f"/api/admin/placement/passages/{pid}/retire")
    assert session.get(PlacementItem, (item["id"], 1)).status == "retired"


def test_seed_job_is_registered() -> None:
    from north.jobs import registry

    assert "placement.seed" in registry.kinds()
    assert "placement" not in registry.upload_kind()
