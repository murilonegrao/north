"""Tests for technical SEO, robots.txt, sitemap.xml, JSON-LD, Google tags, Consent Mode v2 & CSP."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from north.api.app import app, inline_script_hashes, mount_web
from north.api.seo import ROUTE_META, SEO_LOCALES, STATIC_PUBLIC_SUFFIXES, render_spa_html
from north.repository.db import session_scope
from north.repository.models import Program
from north.settings import Settings, get_settings
from north.telemetry import FASTAPI_TELEMETRY_OFF
from tests.conftest import REPO

SAMPLE_INDEX = """<!doctype html>
<html lang="en" dir="ltr">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>North</title>
    <meta name="description" content="Default description." />
    <script>document.documentElement.setAttribute('data-theme', 'dark')</script>
  </head>
  <body>
    <div id="app"></div>
    <script type="module" src="/assets/index.js"></script>
  </body>
</html>"""


@pytest.fixture(autouse=True)
def _clear_settings_cache() -> Iterator[None]:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def _mount_test_app(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text(SAMPLE_INDEX, encoding="utf-8")
    (tmp_path / "og-north.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    web = FastAPI(telemetry=FASTAPI_TELEMETRY_OFF)
    web.state.csp = ""
    mount_web(web, tmp_path)
    return TestClient(web)


def _directives(csp: str) -> dict[str, str]:
    return {
        d.split(" ", 1)[0]: d.split(" ", 1)[1]
        for d in (p.strip() for p in csp.split(";"))
        if " " in d
    }


def _extract_json_ld(html_text: str) -> dict:
    match = re.search(
        r'<script type="application/ld\+json" data-seo-jsonld>(.*?)</script>',
        html_text,
        re.S,
    )
    assert match is not None, "JSON-LD script block missing"
    return json.loads(match.group(1))


# ----------------------------------------------------------------------- settings


def test_google_settings_empty_by_default() -> None:
    s = Settings()
    assert s.gtm_id is None
    assert s.ga4_measurement_id is None
    assert s.google_ads_id is None
    assert s.google_ads_conversion_label is None
    assert s.google_site_verification is None
    assert s.google_tracking_mode() == "none"
    assert not s.google_tracking_enabled()


def test_google_settings_accepts_prefixed_and_unprefixed_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("NORTH_GTM_ID", " GTM-ABC123 ")
    monkeypatch.setenv("GA4_MEASUREMENT_ID", "G-XYZ987")
    monkeypatch.setenv("NORTH_GOOGLE_ADS_ID", "AW-123456789")
    monkeypatch.setenv("GOOGLE_ADS_CONVERSION_LABEL", "conv_Label-1")
    monkeypatch.setenv("NORTH_GOOGLE_SITE_VERIFICATION", "verify-token.123")
    s = Settings()
    assert s.gtm_id == "GTM-ABC123"
    assert s.ga4_measurement_id == "G-XYZ987"
    assert s.google_ads_id == "AW-123456789"
    assert s.google_ads_conversion_label == "conv_Label-1"
    assert s.google_site_verification == "verify-token.123"
    # GTM wins over gtag.js so GA4 is never duplicated.
    assert s.google_tracking_mode() == "gtm"


@pytest.mark.parametrize(
    ("env_name", "bad_value"),
    [
        ("NORTH_GTM_ID", 'GTM-1"><script>alert(1)</script>'),
        ("NORTH_GA4_MEASUREMENT_ID", "UA-12345-1"),
        ("NORTH_GOOGLE_ADS_ID", "javascript:alert(1)"),
        ("NORTH_GOOGLE_ADS_CONVERSION_LABEL", "bad label with spaces"),
        ("NORTH_GOOGLE_SITE_VERIFICATION", 'bad"quote'),
    ],
)
def test_google_settings_rejects_unsafe_values(
    monkeypatch: pytest.MonkeyPatch, env_name: str, bad_value: str
) -> None:
    monkeypatch.setenv(env_name, bad_value)
    with pytest.raises(ValidationError):
        Settings()


# ----------------------------------------------------------------------- robots.txt & sitemap.xml


def test_robots_txt_uses_public_url_and_blocks_internal_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info/")
    r = TestClient(app).get("/robots.txt")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain")
    assert "Disallow: /api/" in r.text
    assert "Disallow: /admin/" in r.text
    assert "Sitemap: https://north.harpia.info/sitemap.xml" in r.text
    assert TestClient(app).head("/robots.txt").status_code == 200


def test_sitemap_xml_static_urls_and_hreflang_without_db(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    monkeypatch.delenv("NORTH_DATABASE_URL", raising=False)
    r = TestClient(app).get("/sitemap.xml")
    assert r.status_code == 200
    assert "application/xml" in r.headers["content-type"]

    root = ET.fromstring(r.text)
    ns = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "xhtml": "http://www.w3.org/1999/xhtml",
    }
    urls = root.findall("sm:url", ns)
    assert len(urls) == len(STATIC_PUBLIC_SUFFIXES) * len(SEO_LOCALES)

    locs = {u.findtext("sm:loc", namespaces=ns) for u in urls}
    assert "https://north.harpia.info/en/" in locs
    assert "https://north.harpia.info/pt-br/programs" in locs
    assert "https://north.harpia.info/es/english-courses" in locs
    assert "https://north.harpia.info/zh-hans/placement" in locs
    assert not any("/admin" in (loc or "") or "/api" in (loc or "") for loc in locs)

    # Every URL entry has all 4 locale alternates plus x-default.
    first_links = {
        link.attrib["hreflang"]: link.attrib["href"]
        for link in urls[0].findall("xhtml:link", ns)
    }
    assert set(first_links) == {"en", "es", "pt-BR", "zh-Hans", "x-default"}
    assert first_links["x-default"] == first_links["en"]


# ----------------------------------------------------------------------- SEO head & JSON-LD


def test_public_page_renders_localized_seo_og_twitter_and_json_ld(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    client = _mount_test_app(tmp_path)

    r = client.get("/pt-br/programs")
    assert r.status_code == 200
    body = r.text
    assert '<html lang="pt-BR" dir="ltr">' in body
    assert "<title>Programas · North</title>" in body
    assert (
        '<link rel="canonical" href="https://north.harpia.info/pt-br/programs" '
        "data-seo-canonical />"
    ) in body
    assert 'hreflang="en" href="https://north.harpia.info/en/programs"' in body
    assert 'hreflang="pt-BR" href="https://north.harpia.info/pt-br/programs"' in body
    assert 'hreflang="es" href="https://north.harpia.info/es/programs"' in body
    assert 'hreflang="zh-Hans" href="https://north.harpia.info/zh-hans/programs"' in body
    assert 'hreflang="x-default" href="https://north.harpia.info/en/programs"' in body
    assert (
        '<meta property="og:image" content="https://north.harpia.info/og-north.png" data-seo-og />'
        in body
    )
    assert '<meta property="og:locale" content="pt_BR" data-seo-og />' in body
    assert '<meta name="twitter:card" content="summary_large_image" data-seo-twitter />' in body
    assert 'name="robots"' not in body
    assert "x-robots-tag" not in r.headers

    ld = _extract_json_ld(body)
    assert ld["@context"] == "https://schema.org"
    types = {node["@type"] for node in ld["@graph"]}
    assert {"Organization", "WebSite", "WebApplication"} <= types


def test_parameterized_listing_canonicalizes_and_sets_noindex_follow(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    client = _mount_test_app(tmp_path)

    r = client.get("/en/programs?cip=11&q=austin&sort=tuition")
    assert r.status_code == 200
    assert r.headers["x-robots-tag"] == "noindex, follow"
    assert '<meta name="robots" content="noindex, follow" data-seo-robots />' in r.text
    assert (
        '<link rel="canonical" href="https://north.harpia.info/en/programs" data-seo-canonical />'
        in r.text
    )


def test_admin_and_api_never_get_google_tags_or_public_seo(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    monkeypatch.setenv("NORTH_GTM_ID", "GTM-ADMINNO")
    monkeypatch.setenv("NORTH_GOOGLE_SITE_VERIFICATION", "verify-admin-no")
    client = _mount_test_app(tmp_path)

    admin_res = client.get("/admin/login")
    assert admin_res.status_code == 200
    assert '<meta name="robots" content="noindex, nofollow" data-admin />' in admin_res.text
    assert "googletagmanager.com" not in admin_res.text
    assert "google-site-verification" not in admin_res.text
    assert "application/ld+json" not in admin_res.text
    assert "content-security-policy" not in admin_res.headers  # base app.state.csp applies

    api_res = TestClient(app).get("/api/health")
    assert api_res.headers["x-robots-tag"] == "noindex, nofollow"
    assert "googletagmanager.com" not in api_res.headers["content-security-policy"]


# ----------------------------------------------------------------------- Google tags & CSP


def test_no_google_scripts_or_csp_relaxation_when_unset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    client = _mount_test_app(tmp_path)

    r = client.get("/en/")
    assert r.status_code == 200
    assert "googletagmanager.com" not in r.text
    assert "google-site-verification" not in r.text
    assert "north-google-config" not in r.text
    assert "dataLayer" not in r.text
    # No per-response Google CSP override when tracking is off.
    assert "content-security-policy" not in r.headers


def test_search_console_verification_only_does_not_inject_tracking_or_relax_csp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    monkeypatch.setenv("NORTH_GOOGLE_SITE_VERIFICATION", "abc123_XYZ")
    client = _mount_test_app(tmp_path)

    r = client.get("/en/")
    assert r.status_code == 200
    assert '<meta name="google-site-verification" content="abc123_XYZ" />' in r.text
    assert "googletagmanager.com" not in r.text
    assert "north-google-config" not in r.text
    assert "content-security-policy" not in r.headers


def test_gtm_mode_loads_only_gtm_with_consent_default_before_tag_and_hashed_csp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    monkeypatch.setenv("NORTH_GTM_ID", "GTM-NORTH1")
    # Even when GA4 is also set, GTM mode must not load standalone gtag.js (no duplicate firing).
    monkeypatch.setenv("NORTH_GA4_MEASUREMENT_ID", "G-DUP12345")
    client = _mount_test_app(tmp_path)

    r = client.get("/en/")
    assert r.status_code == 200
    html_text = r.text

    consent_pos = html_text.find("gtag('consent','default'")
    gtm_pos = html_text.find("https://www.googletagmanager.com/gtm.js?id=GTM-NORTH1")
    assert consent_pos != -1
    assert gtm_pos != -1
    assert consent_pos < gtm_pos
    assert "ad_storage:'denied'" in html_text
    assert "ad_user_data:'denied'" in html_text
    assert "ad_personalization:'denied'" in html_text
    assert "analytics_storage:'denied'" in html_text
    assert "wait_for_update:500" in html_text
    assert "gtag/js" not in html_text
    assert "https://www.googletagmanager.com/ns.html?id=GTM-NORTH1" in html_text
    assert 'style="display:none' not in html_text  # keeps style-src 'self' strict

    csp = _directives(r.headers["content-security-policy"])
    assert "unsafe-inline" not in csp["script-src"]
    assert "unsafe-inline" not in csp["style-src"]
    assert "https://www.googletagmanager.com" in csp["script-src"]
    assert "https://www.google-analytics.com" in csp["connect-src"]
    assert "https://www.googletagmanager.com" in csp["frame-src"]
    assert csp["frame-ancestors"] == "'none'"
    # Both executable inline scripts (theme + consent/bootstrap) are hashed; JSON blocks are not.
    hashes = inline_script_hashes(html_text)
    assert len(hashes) == 2
    for digest in hashes:
        assert digest in csp["script-src"]


def test_gtag_fallback_when_gtm_unset_configures_ga4_and_ads(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")
    monkeypatch.setenv("NORTH_GA4_MEASUREMENT_ID", "G-NORTH123")
    monkeypatch.setenv("NORTH_GOOGLE_ADS_ID", "AW-987654321")
    monkeypatch.setenv("NORTH_GOOGLE_ADS_CONVERSION_LABEL", "conv_xyz")
    client = _mount_test_app(tmp_path)

    r = client.get("/en/")
    assert r.status_code == 200
    html_text = r.text

    consent_pos = html_text.find("gtag('consent','default'")
    gtag_pos = html_text.find("https://www.googletagmanager.com/gtag/js?id=G-NORTH123")
    assert consent_pos != -1 and gtag_pos != -1 and consent_pos < gtag_pos
    assert 'gtag(\'config\',"G-NORTH123")' in html_text
    assert 'gtag(\'config\',"AW-987654321")' in html_text
    assert "gtm.js" not in html_text

    csp = _directives(r.headers["content-security-policy"])
    assert "unsafe-inline" not in csp["script-src"]
    assert "https://www.googletagmanager.com" in csp["script-src"]
    assert "https://td.doubleclick.net" in csp["frame-src"]


def test_seo_locales_stay_in_sync_with_web_locales() -> None:
    for loc in SEO_LOCALES:
        web_json = json.loads(
            (REPO / "web" / "src" / "locales" / f"{loc.code}.json").read_text(encoding="utf-8")
        )
        seo_meta = ROUTE_META[loc.code]
        assert seo_meta["home"]["title"] == web_json["meta"]["title"]
        assert seo_meta["home"]["description"] == web_json["meta"]["description"]
        assert seo_meta["programs"]["title"] == web_json["programs"]["pageTitle"]
        assert seo_meta["programs"]["description"] == web_json["programs"]["pageDescription"]
        assert seo_meta["english-courses"]["title"] == web_json["courses"]["pageTitle"]
        assert seo_meta["english-courses"]["description"] == web_json["courses"]["pageDescription"]
        assert seo_meta["placement"]["title"] == web_json["placement"]["pageTitle"]
        assert seo_meta["placement"]["description"] == web_json["placement"]["pageDescription"]
        assert seo_meta["privacy"]["title"] == web_json["legal"]["privacy"]["pageTitle"]
        assert seo_meta["terms"]["title"] == web_json["legal"]["terms"]["pageTitle"]
        assert seo_meta["cookies"]["title"] == web_json["legal"]["cookies"]["pageTitle"]
        assert seo_meta["cookies"]["description"] == web_json["legal"]["cookies"]["pageDescription"]


# ----------------------------------------------------------------------- database-backed SEO


def test_sitemap_and_program_detail_seo_from_database(
    session: Session, loaded: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("NORTH_PUBLIC_URL", "https://north.harpia.info")

    def override() -> Iterator[Session]:
        yield session

    app.dependency_overrides[session_scope] = override
    try:
        sitemap = TestClient(app).get("/sitemap.xml")
    finally:
        app.dependency_overrides.clear()

    assert sitemap.status_code == 200
    assert "https://north.harpia.info/en/programs/900001-110701" in sitemap.text
    assert "https://north.harpia.info/pt-br/programs/900001-110701" in sitemap.text
    assert "<lastmod>" in sitemap.text

    # Program detail HTML renders EducationalOccupationalProgram JSON-LD without fabricating data.
    settings = Settings(public_url="https://north.harpia.info")
    html_known, _ = render_spa_html(
        SAMPLE_INDEX, "/en/programs/900001-110701", {}, settings, session
    )
    ld_known = _extract_json_ld(html_known)
    prog_node = next(
        n for n in ld_known["@graph"] if n["@type"] == "EducationalOccupationalProgram"
    )
    assert prog_node["url"] == "https://north.harpia.info/en/programs/900001-110701"
    assert prog_node["identifier"] == {
        "@type": "PropertyValue",
        "propertyID": "CIP",
        "value": "11.0701",
    }

    # Unknown tuition must omit offers completely (BR-02: never emit 0).
    prog = session.get(Program, "900001-110701")
    assert prog is not None
    prog.cost = {"graduate_tuition_nonresident": {"value": None, "status": "unknown"}}
    session.commit()
    html_unknown, _ = render_spa_html(
        SAMPLE_INDEX, "/en/programs/900001-110701", {}, settings, session
    )
    ld_unknown = _extract_json_ld(html_unknown)
    prog_unknown = next(
        n for n in ld_unknown["@graph"] if n["@type"] == "EducationalOccupationalProgram"
    )
    assert "offers" not in prog_unknown
