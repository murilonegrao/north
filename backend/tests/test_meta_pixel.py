"""The Meta Pixel: on by default only in production, only on public pages, with a minimal CSP."""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from north.api.app import app, mount_web
from north.settings import PRODUCTION_META_PIXEL_ID, PRODUCTION_URL, Settings, get_settings
from north.telemetry import FASTAPI_TELEMETRY_OFF

INDEX = "<!doctype html><html><head><title>North</title></head><body></body></html>"


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", PRODUCTION_URL + "/")
    monkeypatch.delenv("NORTH_META_PIXEL_ID")


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text(INDEX, encoding="utf-8")
    web = FastAPI(telemetry=FASTAPI_TELEMETRY_OFF)
    mount_web(web, tmp_path)
    return TestClient(web)


def _sources(csp: str, directive: str) -> list[str]:
    match = re.search(rf"(?:^|; ){directive} ([^;]*)", csp)
    return match.group(1).split() if match else []


def test_on_by_default_only_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NORTH_META_PIXEL_ID")
    assert Settings().meta_pixel_id is None
    monkeypatch.setenv("NORTH_PUBLIC_URL", PRODUCTION_URL)
    assert Settings().meta_pixel_id == PRODUCTION_META_PIXEL_ID
    monkeypatch.setenv("NORTH_META_PIXEL_ID", "")
    assert Settings().meta_pixel_id is None
    monkeypatch.setenv("NORTH_META_PIXEL_ID", "1234567890")
    assert Settings().meta_pixel_id == "1234567890"


def test_rejects_an_unsafe_id(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NORTH_META_PIXEL_ID", '1"</script>')
    with pytest.raises(ValidationError):
        Settings()


def test_public_page_gets_the_id_and_a_minimal_csp(production: None, client: TestClient) -> None:
    r = client.get("/en/")
    assert ('<script id="north-meta-config" type="application/json">'
            f'{{"pixelId":"{PRODUCTION_META_PIXEL_ID}"}}</script>') in r.text
    # Only the id: nothing of Meta's loads from the HTML itself.
    assert "facebook" not in r.text

    csp = r.headers["content-security-policy"]
    assert _sources(csp, "script-src") == [
        "'self'",
        "https://connect.facebook.net/en_US/fbevents.js",
        "https://connect.facebook.net/signals/config/",
    ]
    assert _sources(csp, "img-src") == ["'self'", "data:", "https://www.facebook.com"]
    assert _sources(csp, "connect-src") == ["'self'", "https://www.facebook.com"]
    # The whole host would let fbevents.js call /signals/pdl/query, which reads personal data.
    assert "https://connect.facebook.net" not in csp.replace(";", " ").split()
    assert _sources(csp, "frame-src") == []
    assert "unsafe-inline" not in csp
    assert "google" not in csp


def test_google_hosts_stay_when_both_are_on(
    production: None, client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NORTH_GTM_ID", "GTM-NORTH1")
    csp = client.get("/en/").headers["content-security-policy"]
    script = _sources(csp, "script-src")
    assert "https://www.googletagmanager.com" in script
    assert "https://connect.facebook.net/en_US/fbevents.js" in script
    assert "https://www.googletagmanager.com" in _sources(csp, "frame-src")


@pytest.mark.parametrize("path", ["/admin", "/admin/login", "/admin/reset", "/Admin/reset"])
def test_admin_never_gets_the_pixel(production: None, client: TestClient, path: str) -> None:
    r = client.get(path)
    assert "north-meta-config" not in r.text
    assert "facebook" not in r.headers.get("content-security-policy", "")


def test_api_csp_is_unchanged(production: None) -> None:
    csp = TestClient(app).get("/api/health").headers["content-security-policy"]
    assert "facebook" not in csp


def test_off_leaves_the_page_untouched(client: TestClient) -> None:
    r = client.get("/en/")
    assert "north-meta-config" not in r.text
    assert "content-security-policy" not in r.headers
