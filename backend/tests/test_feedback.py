"""Report a problem or suggestion (record 0012): the form's token, honeypot, minimum time,
hourly limits, the queued email and its attachment. Database tests need
NORTH_TEST_DATABASE_URL."""

from __future__ import annotations

import base64
import time
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from north import feedback
from north.api.seo import parse_public_route, render_spa_html
from north.mail import sender
from north.repository.models import EmailOutbox, FeedbackSubmission
from north.settings import Settings, get_settings
from tests.test_admin_api import client, env, onboard  # noqa: F401
from tests.test_seo_google import SAMPLE_INDEX

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
UA = "Mozilla/5.0 (Linux; Android 14) Mobile Safari/537.36"


@pytest.fixture
def instant(monkeypatch: pytest.MonkeyPatch) -> None:
    """No minimum fill time: the tests send right after loading the form."""
    monkeypatch.setattr(feedback, "MIN_SECONDS", 0)


def form(c: TestClient) -> dict[str, str]:
    r = c.get("/api/feedback/token")
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    return {"X-CSRF-Token": r.json()["token"], "User-Agent": UA}


def report(**kw: Any) -> dict[str, Any]:
    return {"kind": "problem", "message": "The tuition filter shows nothing.",
            "page": "/pt-br/programs?state=TX", "locale": "pt-BR", **kw}


def outbox(session: Session) -> list[EmailOutbox]:
    session.expire_all()
    return list(session.scalars(select(EmailOutbox).where(EmailOutbox.kind == "feedback")))


# ------------------------------------------------------------------------------ units


def test_token_round_trip_and_tampering() -> None:
    s = Settings(database_url="postgresql+psycopg://u:secret@h/db")
    token = feedback.issue(s, now=1000)
    assert feedback.check_token(token, s, now=1010) == 10
    for bad in [token + "0", "1.2", "", "a.b.c", token.replace("1000.", "0999.", 1)]:
        with pytest.raises(feedback.Rejected) as e:
            feedback.check_token(bad, s, now=1010)
        assert e.value.status == 403
    with pytest.raises(feedback.Rejected, match="expired"):
        feedback.check_token(token, s, now=1000 + feedback.MAX_TOKEN_AGE + 1)
    other = Settings(database_url="postgresql+psycopg://u:other@h/db")
    with pytest.raises(feedback.Rejected):
        feedback.check_token(token, other, now=1010)


@pytest.mark.parametrize("data,ok", [
    (PNG, "image/png"), (b"\xff\xd8\xff\xe0" + b"0" * 10, "image/jpeg"),
    (b"GIF89a" + b"0" * 10, "image/gif"), (b"RIFF\x00\x00\x00\x00WEBPVP8 ", "image/webp"),
    (b"<svg xmlns='http://www.w3.org/2000/svg'/>", None), (b"%PDF-1.7", None),
])
def test_only_images_by_their_bytes(data: bytes, ok: str | None) -> None:
    b64 = base64.b64encode(data).decode()
    if ok is None:
        with pytest.raises(feedback.Rejected):
            feedback.decode_image(b64)
    else:
        assert feedback.decode_image(b64).content_type == ok


def test_image_size_limit() -> None:
    big = base64.b64encode(PNG + b"\x00" * feedback.MAX_IMAGE_BYTES).decode()
    with pytest.raises(feedback.Rejected) as e:
        feedback.decode_image(big)
    assert e.value.status == 413


@pytest.mark.parametrize("page,ok", [
    ("/pt-br/programs?x=1", "https://north.test/pt-br/programs?x=1"),
    ("//evil.test/x", None), ("https://evil.test/", None), ("/a\nb", None), (None, None),
])
def test_page_stays_on_this_site(page: str | None, ok: str | None) -> None:
    assert feedback.safe_page(page, Settings(public_url="https://north.test/")) == ok


def test_feedback_page_is_not_indexed_and_never_shows_the_address() -> None:
    route = parse_public_route("/pt-br/feedback")
    assert route.kind == "feedback" and route.noindex_follow
    settings = Settings(public_url="https://north.harpia.info")
    html, headers = render_spa_html(SAMPLE_INDEX, "/pt-br/feedback", {}, settings, None)
    assert "Reportar erro ou sugestão" in html
    assert headers["X-Robots-Tag"] == "noindex, follow"
    assert settings.feedback_to not in html
    assert "contato@" not in html


# ------------------------------------------------------------------------- API (database)


def test_report_is_queued_with_context(client: TestClient, session: Session,  # noqa: F811
                                       instant: None) -> None:
    headers = form(client)
    r = client.get("/api/feedback/token")
    assert get_settings().feedback_to not in r.text and "set-cookie" not in r.headers
    r = client.post("/api/feedback", headers=headers, json=report(
        email="Reader@Example.org",
        screenshot={"data": base64.b64encode(PNG).decode()}))
    assert r.status_code == 202, r.text
    assert get_settings().feedback_to not in r.text
    [row] = outbox(session)
    assert row.to_addr == get_settings().feedback_to
    assert row.reply_to == "reader@example.org"
    assert row.subject.startswith("North: Relato de erro")
    for part in ("The tuition filter shows nothing.", "/pt-br/programs?state=TX", "pt-BR",
                 UA, "sem login", "em anexo", "Versão: "):
        assert part in row.body, part
    assert row.attachment == PNG and row.attachment_type == "image/png"

    msg = sender.build(row, Settings(smtp_host="smtp.test", mail_from="North <n@harpia.test>"))
    assert msg["Reply-To"] == "reader@example.org"
    [att] = list(msg.iter_attachments())
    assert att.get_content_type() == "image/png" and att.get_content() == PNG
    assert sender._settle(row, None) == "sent" and row.attachment is None


def test_signed_in_account_is_named(client: TestClient, session: Session,  # noqa: F811
                                    instant: None) -> None:
    admin = onboard(client, session)
    r = client.post("/api/feedback", headers=form(client),
                    json=report(kind="suggestion", page="/admin/jobs"))
    assert r.status_code == 202, r.text
    [row] = outbox(session)
    user_id = session.scalar(select(FeedbackSubmission.user_id))
    assert user_id is not None
    assert f"Conta: #{user_id} ana" in row.body
    assert row.subject.startswith("North: Sugestão")
    assert row.reply_to is None and "não informado" in row.body
    assert admin.csrf not in row.body


def test_honeypot_looks_sent_but_sends_nothing(client: TestClient, session: Session,  # noqa: F811
                                               instant: None) -> None:
    r = client.post("/api/feedback", headers=form(client),
                    json=report(website="https://spam.example"))
    assert r.status_code == 202 and r.json() == {"ok": True}
    assert outbox(session) == []


def test_too_fast_looks_sent_but_sends_nothing(client: TestClient,  # noqa: F811
                                               session: Session) -> None:
    r = client.post("/api/feedback", headers=form(client), json=report())
    assert r.status_code == 202
    assert outbox(session) == []


def test_slow_enough_is_sent(client: TestClient, session: Session,  # noqa: F811
                             monkeypatch: pytest.MonkeyPatch) -> None:
    headers = form(client)
    real = time.time
    monkeypatch.setattr(feedback.time, "time", lambda: real() + feedback.MIN_SECONDS + 1)
    assert client.post("/api/feedback", headers=headers, json=report()).status_code == 202
    assert len(outbox(session)) == 1


def test_csrf(client: TestClient, session: Session, instant: None) -> None:  # noqa: F811
    headers = form(client)
    assert client.post("/api/feedback", json=report()).status_code == 403
    assert client.post("/api/feedback", headers={"X-CSRF-Token": "1.2.3"},
                       json=report()).status_code == 403
    cross = {**headers, "Origin": "https://evil.test"}
    assert client.post("/api/feedback", headers=cross, json=report()).status_code == 403
    sec = {**headers, "Sec-Fetch-Site": "cross-site"}
    assert client.post("/api/feedback", headers=sec, json=report()).status_code == 403
    assert outbox(session) == []


def test_hourly_limit_per_address(client: TestClient, session: Session,  # noqa: F811
                                  instant: None) -> None:
    headers = form(client)
    for _ in range(feedback.MAX_PER_HOUR):
        assert client.post("/api/feedback", headers=headers, json=report()).status_code == 202
    r = client.post("/api/feedback", headers=headers, json=report())
    assert r.status_code == 429 and r.json()["detail"] == "too_many"
    assert int(r.headers["retry-after"]) > 0
    assert len(outbox(session)) == feedback.MAX_PER_HOUR


def test_hourly_limit_per_account(client: TestClient, session: Session,  # noqa: F811
                                  instant: None) -> None:
    onboard(client, session)
    user_id = session.scalar(select(FeedbackSubmission.user_id))  # none yet
    assert user_id is None
    for i in range(feedback.MAX_PER_HOUR):  # other addresses, same account
        session.add(FeedbackSubmission(ip=f"198.51.100.{i}", user_id=1))
    session.commit()
    r = client.post("/api/feedback", headers=form(client), json=report())
    assert r.status_code == 429


@pytest.mark.parametrize("body,status", [
    (report(message="   "), 422), (report(kind="other"), 422), (report(email="not-an-email"), 422),
    (report(screenshot={"data": base64.b64encode(b"<svg/>").decode()}), 422),
])
def test_invalid_reports(client: TestClient, session: Session, instant: None,  # noqa: F811
                         body: dict[str, Any], status: int) -> None:
    assert client.post("/api/feedback", headers=form(client), json=body).status_code == status
    assert outbox(session) == []
