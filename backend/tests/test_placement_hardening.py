"""Placement regressions found in the end-to-end check of record 0011."""

from __future__ import annotations

import random
import threading
from collections import Counter
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from north.domain.placement import draw
from north.placement import bank, form
from north.repository.models import PlacementItem
from tests.test_admin_api import client as client
from tests.test_admin_api import env as env
from tests.test_admin_api import onboard

H = "/api/admin/placement"
BODY: dict[str, Any] = {"skill": "grammar", "band": "B1", "prompt": "x", "options": list("abcd"),
                        "answer": 0, "explanation": "e"}


def test_the_draw_stays_random_when_items_were_served_many_times() -> None:
    # u ** (1 + served) underflows to 0.0: the same candidates would always win.
    rng = random.Random(1)
    wins: Counter[str] = Counter()
    for _ in range(800):
        wins.update(draw.weighted_sample(list("abcdefgh"), 2, lambda _: 50_000, rng))
    assert set(wins) == set("abcdefgh")
    assert max(wins.values()) < 300 and min(wins.values()) > 120  # 200 expected


@pytest.mark.parametrize("change", [{"prompt": None}, {"prompt": " "}, {"explanation": None},
                                    {"passage_id": "re-p99"}])
def test_an_incomplete_draft_is_refused_not_a_server_error(
        client: TestClient, session: Session, change: dict[str, Any]) -> None:
    a = onboard(client, session)
    assert a.post(f"{H}/items", json={**BODY, **change}).status_code == 422


def test_bad_edits_are_refused(client: TestClient, session: Session) -> None:
    a = onboard(client, session)
    item = a.post(f"{H}/items", json=BODY).json()["id"]
    assert a.patch(f"{H}/items/{item}", json={"passage_id": "re-p99"}).status_code == 422
    assert a.patch(f"{H}/items/{item}", json={"prompt": " "}).status_code == 422
    p = a.post(f"{H}/passages", json={"skill": "reading", "band": "B1", "title": "t",
                                      "text": "x"}).json()["id"]
    assert a.patch(f"{H}/passages/{p}", json={"title": " "}).status_code == 422
    assert a.patch(f"{H}/passages/{p}", json={"text": None}).status_code == 422


def test_concurrent_forms_and_scores_do_not_deadlock(engine: Engine, session: Session) -> None:
    pairs = []
    for skill, prefix in (("grammar", "gr"), ("vocabulary", "vo")):
        for band in ("A2", "B1", "B2", "C1"):
            for n in range(1, 25):
                i = f"{prefix}-{band.lower()}-{n:02d}"
                session.add(PlacementItem(id=i, version=1, skill=skill, band=band, prompt="p",
                                          options=list("abcd"), answer=0, explanation="e",
                                          author="north", status="approved"))
                pairs.append((i, 1))
    session.flush()
    bank.ensure_stats(session, pairs)
    session.commit()
    maker = sessionmaker(bind=engine)
    errors: list[str] = []

    def work() -> None:
        try:
            for _ in range(25):
                with maker() as s:
                    f = form.draw_form(s, set())
                    form.score(s, f["token"], [0] * f["count"])
        except Exception as exc:
            errors.append(f"{type(exc).__name__}: {exc}"[:200])

    threads = [threading.Thread(target=work) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
