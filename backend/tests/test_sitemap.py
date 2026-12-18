"""Sitemap index at /sitemap.xml, one sitemap per locale, hreflang alternates and the
protocol limits (50,000 URLs or 50 MB per file), validated against the sitemaps.org schemas."""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from lxml import etree
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from north.api import seo
from north.api.app import app
from north.api.seo import (
    SEO_LOCALES,
    SITEMAP_MAX_BYTES,
    SITEMAP_MAX_URLS,
    STATIC_PUBLIC_SUFFIXES,
    build_sitemap_parts,
    render_sitemap_index,
    render_sitemap_part,
)
from north.repository.db import session_scope
from north.repository.models import Program
from north.settings import Settings, get_settings
from tests.conftest import FIXTURES

BASE = "https://north.harpia.info"
NS = {
    "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "xhtml": "http://www.w3.org/1999/xhtml",
}
PREFIXES = [loc.prefix for loc in SEO_LOCALES]
HREFLANGS = {loc.code for loc in SEO_LOCALES} | {"x-default"}

_SCHEMAS = FIXTURES / "sitemap"
URLSET_SCHEMA = etree.XMLSchema(etree.parse(str(_SCHEMAS / "urlset-with-xhtml.xsd")))
INDEX_SCHEMA = etree.XMLSchema(etree.parse(str(_SCHEMAS / "siteindex.xsd")))


@pytest.fixture(autouse=True)
def _public_url(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("NORTH_PUBLIC_URL", BASE)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def no_db(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NORTH_DATABASE_URL", raising=False)
    get_settings.cache_clear()


def _valid(schema: etree.XMLSchema, text: str) -> etree._Element:
    root = etree.fromstring(text.encode("utf-8"))
    assert schema.validate(root), schema.error_log
    return root


def _index_locs(text: str) -> list[str]:
    root = _valid(INDEX_SCHEMA, text)
    return [s.findtext("sm:loc", namespaces=NS) for s in root.findall("sm:sitemap", NS)]


def _assert_alternates(url: etree._Element, prefix: str) -> None:
    loc = url.findtext("sm:loc", namespaces=NS)
    suffix = loc.removeprefix(f"{BASE}/{prefix}")
    links = {
        link.get("hreflang"): link.get("href") for link in url.findall("xhtml:link", NS)
    }
    assert set(links) == HREFLANGS
    for alt in SEO_LOCALES:
        assert links[alt.code] == f"{BASE}/{alt.prefix}{suffix}"
    assert links["x-default"] == f"{BASE}/en{suffix}"
    assert all(link.get("rel") == "alternate" for link in url.findall("xhtml:link", NS))


# ----------------------------------------------------------------------- index


@pytest.mark.usefixtures("no_db")
def test_sitemap_xml_is_the_index_of_one_sitemap_per_locale() -> None:
    client = TestClient(app)
    r = client.get("/sitemap.xml")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/xml")
    assert _index_locs(r.text) == [f"{BASE}/sitemap-{p}.xml" for p in PREFIXES]
    # Static pages have no reliable modification date, so the index carries none either.
    assert "<lastmod>" not in r.text

    alias = client.get("/sitemap-index.xml")
    assert alias.status_code == 200
    assert alias.text == r.text
    assert client.head("/sitemap.xml").status_code == 200


def test_robots_txt_points_at_the_index() -> None:
    r = TestClient(app).get("/robots.txt")
    sitemaps = [line for line in r.text.splitlines() if line.startswith("Sitemap:")]
    assert sitemaps == [f"Sitemap: {BASE}/sitemap.xml"]


# ----------------------------------------------------------------------- one file per locale


@pytest.mark.usefixtures("no_db")
@pytest.mark.parametrize("prefix", PREFIXES)
def test_each_locale_sitemap_holds_only_its_locale_with_all_alternates(prefix: str) -> None:
    r = TestClient(app).get(f"/sitemap-{prefix}.xml")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/xml")
    root = _valid(URLSET_SCHEMA, r.text)
    urls = root.findall("sm:url", NS)
    locs = [u.findtext("sm:loc", namespaces=NS) for u in urls]
    assert locs == [f"{BASE}/{prefix}{suffix}" for suffix in STATIC_PUBLIC_SUFFIXES]
    assert not any("/admin" in loc or "/api" in loc for loc in locs)
    for url in urls:
        _assert_alternates(url, prefix)


@pytest.mark.usefixtures("no_db")
@pytest.mark.parametrize(
    "path", ["/sitemap-fr.xml", "/sitemap-en-1.xml", "/sitemap-en-0.xml", "/sitemap-pt-BR.xml"]
)
def test_unknown_sitemap_files_are_404(path: str) -> None:
    assert TestClient(app).get(path).status_code == 404


# ----------------------------------------------------------------------- limits and parts


def _fake_entries(n: int) -> list[tuple[str, str | None]]:
    return [(f"/programs/{100000 + i}-110701", "2026-12-01") for i in range(n)]


def test_url_limit_splits_a_locale_into_numbered_parts(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(public_url=BASE)
    monkeypatch.setattr(seo, "_sitemap_entries", lambda db: _fake_entries(SITEMAP_MAX_URLS))
    single = build_sitemap_parts(settings)
    assert [p.filename for p in single] == [f"sitemap-{p}.xml" for p in PREFIXES]
    assert all(len(p.blocks) == SITEMAP_MAX_URLS for p in single)

    monkeypatch.setattr(seo, "_sitemap_entries", lambda db: _fake_entries(SITEMAP_MAX_URLS + 1))
    parts = build_sitemap_parts(settings)
    assert [p.filename for p in parts] == [
        f"sitemap-{p}-{n}.xml" for p in PREFIXES for n in (1, 2)
    ]
    assert [len(p.blocks) for p in parts] == [SITEMAP_MAX_URLS, 1] * len(PREFIXES)
    assert all(len(render_sitemap_part(p).encode()) <= SITEMAP_MAX_BYTES for p in parts)
    _index_locs(render_sitemap_index(settings, parts))
    _valid(URLSET_SCHEMA, render_sitemap_part(parts[1]))


def test_byte_limit_splits_before_the_url_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(public_url=BASE)
    monkeypatch.setattr(seo, "_sitemap_entries", lambda db: _fake_entries(10))
    one_block = len(build_sitemap_parts(settings)[0].blocks[0].encode()) + 1
    overhead = len(render_sitemap_part(build_sitemap_parts(settings, max_urls=1)[0]).encode())
    overhead -= one_block
    max_bytes = overhead + 3 * one_block  # room for three URLs per file
    parts = [p for p in build_sitemap_parts(settings, max_bytes=max_bytes) if p.locale.code == "en"]
    assert [len(p.blocks) for p in parts] == [3, 3, 3, 1]
    for part in parts:
        body = render_sitemap_part(part)
        assert len(body.encode()) <= max_bytes
        _valid(URLSET_SCHEMA, body)


@pytest.mark.usefixtures("no_db")
def test_numbered_parts_are_served_and_listed_in_the_index(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(seo, "SITEMAP_MAX_URLS", 3)  # 7 static pages -> 3 + 3 + 1
    client = TestClient(app)
    expected = [f"{BASE}/sitemap-{p}-{n}.xml" for p in PREFIXES for n in (1, 2, 3)]
    assert _index_locs(client.get("/sitemap.xml").text) == expected
    assert client.get("/sitemap-es.xml").status_code == 404
    assert client.get("/sitemap-es-4.xml").status_code == 404

    seen: list[str] = []
    for n in (1, 2, 3):
        r = client.get(f"/sitemap-es-{n}.xml")
        assert r.status_code == 200
        root = _valid(URLSET_SCHEMA, r.text)
        for url in root.findall("sm:url", NS):
            _assert_alternates(url, "es")
            seen.append(url.findtext("sm:loc", namespaces=NS))
    assert seen == [f"{BASE}/es{suffix}" for suffix in STATIC_PUBLIC_SUFFIXES]


# ----------------------------------------------------------------------- database


def test_program_urls_and_lastmod_from_database(session: Session, loaded: dict) -> None:
    programs = session.scalars(select(Program).order_by(Program.id)).all()
    assert len(programs) >= 2
    first, second = programs[0], programs[1]
    first.updated_at = dt.datetime(2026, 3, 4, 23, 30, tzinfo=dt.UTC)
    second.updated_at = dt.datetime(2026, 11, 20, 8, 0, tzinfo=dt.UTC)
    session.flush()
    # A connection far from UTC: 23:30 UTC on 4 March is already 5 March there.
    session.execute(text("SET LOCAL TIME ZONE 'Pacific/Kiritimati'"))

    def path(program: Program) -> str:
        section = "english-courses" if program.kind == "language_course" else "programs"
        return f"/{section}/{program.id}"

    def override() -> Iterator[Session]:
        yield session

    app.dependency_overrides[session_scope] = override
    try:
        client = TestClient(app)
        index = client.get("/sitemap.xml").text
        bodies = {p: client.get(f"/sitemap-{p}.xml").text for p in PREFIXES}
    finally:
        app.dependency_overrides.clear()

    newest = max(p.updated_at for p in programs if p.kind in ("degree", "language_course"))
    newest_day = newest.astimezone(dt.UTC).date().isoformat()
    root = _valid(INDEX_SCHEMA, index)
    for entry in root.findall("sm:sitemap", NS):
        assert entry.findtext("sm:lastmod", namespaces=NS) == newest_day

    listed = {path(p) for p in programs if p.kind in ("degree", "language_course")}
    for prefix, body in bodies.items():
        urls = _valid(URLSET_SCHEMA, body).findall("sm:url", NS)
        by_loc = {u.findtext("sm:loc", namespaces=NS): u for u in urls}
        assert len(urls) == len(STATIC_PUBLIC_SUFFIXES) + len(listed)
        assert {f"{BASE}/{prefix}{s}" for s in listed} <= set(by_loc)
        assert by_loc[f"{BASE}/{prefix}{path(first)}"].findtext(
            "sm:lastmod", namespaces=NS
        ) == "2026-03-04"
        assert by_loc[f"{BASE}/{prefix}{path(second)}"].findtext(
            "sm:lastmod", namespaces=NS
        ) == "2026-11-20"
        for url in urls:
            _assert_alternates(url, prefix)
