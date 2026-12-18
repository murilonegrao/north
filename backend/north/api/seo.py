"""Technical SEO (robots.txt, sitemap index and per-locale sitemaps, meta/OG/JSON-LD),
Google tags and the Meta Pixel id.

All URLs use ``NORTH_PUBLIC_URL`` (never the request ``Host`` header). Tracking scripts and
verification meta tags are injected strictly from runtime settings and omitted completely on
``/admin`` routes or when unset.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from north.repository.models import (
    Campus,
    Classification,
    Institution,
    Program,
    ProgramClassification,
)
from north.settings import Settings


# Keep in sync with web/src/locales.ts.
@dataclass(frozen=True, slots=True)
class SeoLocale:
    code: str
    prefix: str
    og_locale: str
    direction: str = "ltr"


SEO_LOCALES: tuple[SeoLocale, ...] = (
    SeoLocale("en", "en", "en_US"),
    SeoLocale("es", "es", "es_ES"),
    SeoLocale("pt-BR", "pt-br", "pt_BR"),
    SeoLocale("zh-Hans", "zh-hans", "zh_CN"),
)
DEFAULT_LOCALE = SEO_LOCALES[0]
LOCALE_BY_PREFIX: dict[str, SeoLocale] = {loc.prefix: loc for loc in SEO_LOCALES}

# Static canonical public paths under each locale prefix (never includes /admin or /api).
STATIC_PUBLIC_SUFFIXES: tuple[str, ...] = (
    "/",
    "/programs",
    "/english-courses",
    "/placement",
    "/privacy",
    "/terms",
    "/cookies",
)

# Sitemap protocol limits per file (sitemaps.org): 50,000 URLs and 50 MB (52,428,800 bytes)
# uncompressed. A locale past either one is split into numbered parts.
SITEMAP_MAX_URLS = 50_000
SITEMAP_MAX_BYTES = 50 * 1024 * 1024
_URLSET_HEADER = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
    '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
)
_URLSET_FOOTER = "</urlset>\n"

PROGRAM_ID_RE = re.compile(r"^[a-z0-9]{1,12}(?:-[a-z0-9]{1,12}){1,5}$")
_HTML_OPEN_RE = re.compile(r"<html\b[^>]*>", re.I)
_TITLE_RE = re.compile(r"<title>.*?</title>", re.I | re.S)
_DESC_META_RE = re.compile(r'<meta\s+name="description"[^>]*>', re.I)
_BODY_OPEN_RE = re.compile(r"<body\b[^>]*>", re.I)

# Official Google domains allowed in CSP only on public pages when Google tracking is active.
GOOGLE_SCRIPT_HOSTS = (
    "https://www.googletagmanager.com "
    "https://www.google-analytics.com "
    "https://www.googleadservices.com "
    "https://googleads.g.doubleclick.net "
    "https://www.google.com"
)
GOOGLE_CONNECT_HOSTS = (
    "https://www.googletagmanager.com "
    "https://www.google-analytics.com "
    "https://*.google-analytics.com "
    "https://*.analytics.google.com "
    "https://www.google.com "
    "https://googleads.g.doubleclick.net "
    "https://stats.g.doubleclick.net "
    "https://www.googleadservices.com"
)
GOOGLE_IMG_HOSTS = (
    "https://www.googletagmanager.com "
    "https://www.google-analytics.com "
    "https://*.google-analytics.com "
    "https://*.analytics.google.com "
    "https://www.google.com "
    "https://googleads.g.doubleclick.net "
    "https://www.googleadservices.com"
)
GOOGLE_FRAME_HOSTS = (
    "https://www.googletagmanager.com "
    "https://td.doubleclick.net"
)

# Meta Pixel: only fbevents.js and its settings load from connect.facebook.net. The rest of that
# host stays blocked, above all /signals/pdl/query, which reads personal data (form email).
META_SCRIPT_HOSTS = (
    "https://connect.facebook.net/en_US/fbevents.js "
    "https://connect.facebook.net/signals/config/"
)
META_CONNECT_HOSTS = "https://www.facebook.com"
META_IMG_HOSTS = "https://www.facebook.com"

# Keep in sync with web/src/locales/*.json (checked by backend/tests/test_seo_google.py).
ROUTE_META: dict[str, dict[str, dict[str, str]]] = json.loads(
    (Path(__file__).with_name("seo_locales.json")).read_text(encoding="utf-8")
)


@dataclass(frozen=True, slots=True)
class RouteInfo:
    is_admin: bool
    locale: SeoLocale
    kind: str  # home, programs, program, english-courses, english-course, placement, privacy...
    canonical_suffix: str  # e.g. "/", "/programs", "/programs/228778-110701"
    entity_id: str | None = None
    noindex_follow: bool = False


@dataclass(frozen=True, slots=True)
class ProgramSeo:
    id: str
    kind: str
    title: str
    degree: str
    institution_name: str
    institution_website: str | None
    city: str | None
    cip_code: str | None
    tuition_amount: float | int | None
    tuition_currency: str | None


def _safe_http_url(raw: str | None) -> str | None:
    if not raw:
        return None
    trimmed = raw.strip()
    parsed = urlparse(trimmed)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return trimmed
    return None


def _json_for_script(data: Any) -> str:
    """Serialize JSON safely for embedding inside an HTML ``<script>`` block."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def parse_public_route(path: str, query_params: Mapping[str, str] | None = None) -> RouteInfo:
    """Classify a request path into its locale, canonical suffix, and indexing rules."""
    normalized = path if path.startswith("/") else f"/{path}"
    # The web router ignores case, so /Admin is the admin area too.
    lowered = normalized.lower()
    if lowered == "/admin" or lowered.startswith("/admin/"):
        return RouteInfo(is_admin=True, locale=DEFAULT_LOCALE, kind="admin", canonical_suffix="")

    parts = [p for p in normalized.split("/") if p]
    if not parts:
        return RouteInfo(is_admin=False, locale=DEFAULT_LOCALE, kind="home", canonical_suffix="/")

    locale = LOCALE_BY_PREFIX.get(parts[0].lower())
    if locale is None:
        return RouteInfo(is_admin=False, locale=DEFAULT_LOCALE, kind="home", canonical_suffix="/")

    rest = parts[1:]
    has_query = bool(query_params)
    if not rest:
        return RouteInfo(is_admin=False, locale=locale, kind="home", canonical_suffix="/")

    first = rest[0]
    if len(rest) == 1:
        if first in ("programs", "english-courses"):
            # Parameterized filter/search/sort/pagination URLs canonicalize to the clean list
            # and carry noindex, follow to prevent search-index bloat.
            return RouteInfo(
                is_admin=False,
                locale=locale,
                kind=first,
                canonical_suffix=f"/{first}",
                noindex_follow=has_query,
            )
        if first == "feedback":
            # The report form (record 0012): reachable from every page, never indexed.
            return RouteInfo(is_admin=False, locale=locale, kind="feedback",
                             canonical_suffix="/feedback", noindex_follow=True)
        if first in ("placement", "privacy", "terms", "cookies"):
            return RouteInfo(
                is_admin=False,
                locale=locale,
                kind=first,
                canonical_suffix=f"/{first}",
            )
    elif len(rest) == 2 and PROGRAM_ID_RE.fullmatch(rest[1]):
        if first == "programs":
            return RouteInfo(
                is_admin=False,
                locale=locale,
                kind="program",
                canonical_suffix=f"/programs/{rest[1]}",
                entity_id=rest[1],
            )
        if first == "english-courses":
            return RouteInfo(
                is_admin=False,
                locale=locale,
                kind="english-course",
                canonical_suffix=f"/english-courses/{rest[1]}",
                entity_id=rest[1],
            )

    return RouteInfo(is_admin=False, locale=locale, kind="home", canonical_suffix="/")


def lookup_program_seo(
    db: Session | None, program_id: str, expected_kind: str
) -> ProgramSeo | None:
    """Read only public, verified program fields for HTML head metadata and JSON-LD."""
    if db is None or not PROGRAM_ID_RE.fullmatch(program_id):
        return None
    row = db.execute(
        select(Program, Campus, Institution, Classification)
        .join(Campus, Campus.id == Program.campus_id)
        .join(Institution, Institution.id == Campus.institution_id)
        .outerjoin(
            ProgramClassification,
            and_(
                ProgramClassification.program_id == Program.id,
                ProgramClassification.is_primary.is_(True),
            ),
        )
        .outerjoin(Classification, Classification.id == ProgramClassification.classification_id)
        .where(Program.id == program_id, Program.kind == expected_kind)
    ).first()
    if row is None:
        return None
    program, campus, institution, classification = row

    tuition_amount: float | int | None = None
    tuition_currency: str | None = None
    if program.kind == "degree":
        tuition = (program.cost or {}).get("graduate_tuition_nonresident") or {}
        tuition_value = tuition.get("value")
        if tuition.get("status") not in (None, "unknown") and isinstance(tuition_value, dict):
            amount = tuition_value.get("amount")
            currency = tuition_value.get("currency")
            if isinstance(amount, (int, float)) and amount > 0 and isinstance(currency, str):
                tuition_amount = int(amount) if float(amount).is_integer() else amount
                tuition_currency = currency

    return ProgramSeo(
        id=program.id,
        kind=program.kind,
        title=program.name,
        degree=program.degree,
        institution_name=institution.name,
        institution_website=_safe_http_url(institution.website),
        city=campus.city,
        cip_code=classification.code if classification else None,
        tuition_amount=tuition_amount,
        tuition_currency=tuition_currency,
    )


def render_robots_txt(settings: Settings) -> str:
    """Generate robots.txt pointing at the sitemap index and Disallow rules for internal routes."""
    base = settings.canonical_public_url()
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /api/",
        "Disallow: /api",
        "Disallow: /admin/",
        "Disallow: /admin",
        "",
        f"Sitemap: {base}/sitemap.xml",
        "",
    ]
    return "\n".join(lines)


def _sitemap_url_block(base: str, prefix: str, suffix: str, lastmod: str | None = None) -> str:
    loc = xml_escape(f"{base}/{prefix}{suffix}")
    parts = ["  <url>", f"    <loc>{loc}</loc>"]
    if lastmod:
        parts.append(f"    <lastmod>{xml_escape(lastmod)}</lastmod>")
    for alt in SEO_LOCALES:
        href = xml_escape(f"{base}/{alt.prefix}{suffix}")
        parts.append(f'    <xhtml:link rel="alternate" hreflang="{alt.code}" href="{href}" />')
    default_href = xml_escape(f"{base}/{DEFAULT_LOCALE.prefix}{suffix}")
    parts.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{default_href}" />')
    parts.append("  </url>")
    return "\n".join(parts)


@dataclass(frozen=True, slots=True)
class SitemapPart:
    """One sitemap file: the URLs of one locale, or one numbered slice of them."""

    locale: SeoLocale
    number: int | None  # None when the whole locale fits in one file
    blocks: tuple[str, ...]
    lastmod: str | None  # newest <lastmod> of its URLs; None when none has one

    @property
    def filename(self) -> str:
        if self.number is None:
            return f"sitemap-{self.locale.prefix}.xml"
        return f"sitemap-{self.locale.prefix}-{self.number}.xml"


def _sitemap_entries(db: Session | None) -> list[tuple[str, str | None]]:
    """Canonical suffixes with their lastmod date, static pages first, then every program."""
    entries: list[tuple[str, str | None]] = [(suffix, None) for suffix in STATIC_PUBLIC_SUFFIXES]
    if db is None:
        return entries
    rows = db.execute(
        select(Program.id, Program.kind, Program.updated_at)
        .where(Program.kind.in_(("degree", "language_course")))
        .order_by(Program.kind, Program.id)
    ).all()
    for program_id, kind, updated_at in rows:
        suffix = (
            f"/english-courses/{program_id}"
            if kind == "language_course"
            else f"/programs/{program_id}"
        )
        # The UTC date, whatever the time zone of the database connection.
        lastmod = updated_at.astimezone(dt.UTC).date().isoformat() if updated_at else None
        entries.append((suffix, lastmod))
    return entries


def _split_blocks(
    blocks: list[tuple[str, str | None]], max_urls: int, max_bytes: int
) -> list[list[tuple[str, str | None]]]:
    """Slice URL blocks so no file passes ``max_urls`` URLs or ``max_bytes`` bytes."""
    overhead = len(_URLSET_HEADER.encode()) + len(_URLSET_FOOTER.encode())
    chunks: list[list[tuple[str, str | None]]] = [[]]
    size = overhead
    for block, lastmod in blocks:
        block_size = len(block.encode()) + 1  # trailing newline
        current = chunks[-1]
        if current and (len(current) >= max_urls or size + block_size > max_bytes):
            chunks.append([])
            size = overhead
        chunks[-1].append((block, lastmod))
        size += block_size
    return chunks


def build_sitemap_parts(
    settings: Settings,
    db: Session | None = None,
    *,
    max_urls: int | None = None,
    max_bytes: int | None = None,
) -> list[SitemapPart]:
    """Every sitemap file: one per locale, split into numbered parts past either limit."""
    max_urls = SITEMAP_MAX_URLS if max_urls is None else max_urls
    max_bytes = SITEMAP_MAX_BYTES if max_bytes is None else max_bytes
    base = settings.canonical_public_url()
    entries = _sitemap_entries(db)
    parts: list[SitemapPart] = []
    for loc in SEO_LOCALES:
        blocks = [
            (_sitemap_url_block(base, loc.prefix, suffix, lastmod), lastmod)
            for suffix, lastmod in entries
        ]
        chunks = _split_blocks(blocks, max_urls, max_bytes)
        for i, chunk in enumerate(chunks, start=1):
            dates = [lastmod for _, lastmod in chunk if lastmod]
            parts.append(
                SitemapPart(
                    locale=loc,
                    number=i if len(chunks) > 1 else None,
                    blocks=tuple(block for block, _ in chunk),
                    lastmod=max(dates) if dates else None,
                )
            )
    return parts


def find_sitemap_part(parts: list[SitemapPart], filename: str) -> SitemapPart | None:
    return next((part for part in parts if part.filename == filename), None)


def render_sitemap_part(part: SitemapPart) -> str:
    """One locale's urlset; each URL keeps its hreflang alternates for all locales."""
    return _URLSET_HEADER + "\n".join(part.blocks) + "\n" + _URLSET_FOOTER


def render_sitemap_index(settings: Settings, parts: list[SitemapPart]) -> str:
    """The sitemap index served at /sitemap.xml and /sitemap-index.xml."""
    base = settings.canonical_public_url()
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for part in parts:
        lines.append("  <sitemap>")
        lines.append(f"    <loc>{xml_escape(f'{base}/{part.filename}')}</loc>")
        if part.lastmod:
            lines.append(f"    <lastmod>{xml_escape(part.lastmod)}</lastmod>")
        lines.append("  </sitemap>")
    lines.append("</sitemapindex>")
    return "\n".join(lines) + "\n"


def _resolve_title_and_description(
    route: RouteInfo,
    program: ProgramSeo | None,
) -> tuple[str, str]:
    locale_meta = ROUTE_META.get(route.locale.code, ROUTE_META["en"])
    if route.kind == "program" and program is not None:
        tpl = locale_meta["program"]
        title = tpl["title"].format(title=program.title, institution=program.institution_name)
        if program.city:
            description = tpl["description"].format(
                title=program.title,
                institution=program.institution_name,
                city=program.city,
            )
        else:
            description = tpl["description_no_city"].format(
                title=program.title,
                institution=program.institution_name,
            )
        return title, description

    if route.kind == "english-course" and program is not None:
        tpl = locale_meta["english-course"]
        title = tpl["title"].format(title=program.title, provider=program.institution_name)
        return title, tpl["description"]

    fallback_kind = "programs" if route.kind == "program" else (
        "english-courses" if route.kind == "english-course" else route.kind
    )
    entry = locale_meta.get(fallback_kind, locale_meta["home"])
    return entry["title"], entry["description"]


def build_json_ld(
    settings: Settings,
    route: RouteInfo,
    description: str,
    program: ProgramSeo | None = None,
) -> dict[str, Any]:
    """Build valid Schema.org JSON-LD graph strictly from known facts (no fabricated values)."""
    base = settings.canonical_public_url()
    canonical_url = f"{base}/{route.locale.prefix}{route.canonical_suffix}"
    org_id = f"{base}/#organization"
    website_id = f"{base}/#website"

    graph: list[dict[str, Any]] = [
        {
            "@type": "Organization",
            "@id": org_id,
            "name": "North",
            "url": f"{base}/",
            "logo": f"{base}/sigil-north.svg",
            "parentOrganization": {
                "@type": "Organization",
                "name": "Harpia",
            },
        },
        {
            "@type": "WebSite",
            "@id": website_id,
            "name": "North",
            "url": f"{base}/",
            "inLanguage": [loc.code for loc in SEO_LOCALES],
            "publisher": {"@id": org_id},
            "potentialAction": {
                "@type": "SearchAction",
                "target": f"{base}/{route.locale.prefix}/programs?q={{search_term_string}}",
                "query-input": "required name=search_term_string",
            },
        },
    ]

    if route.kind in ("home", "programs", "english-courses", "placement"):
        graph.append({
            "@type": "WebApplication",
            "@id": f"{base}/#app",
            "name": "North",
            "url": f"{base}/{route.locale.prefix}/",
            "description": description,
            "applicationCategory": "EducationalApplication",
            "operatingSystem": "Any",
            "isAccessibleForFree": True,
            "inLanguage": route.locale.code,
            "provider": {"@id": org_id},
        })

    if route.kind == "program" and program is not None:
        provider: dict[str, Any] = {
            "@type": "CollegeOrUniversity",
            "name": program.institution_name,
        }
        if program.institution_website:
            provider["url"] = program.institution_website
        node: dict[str, Any] = {
            "@type": "EducationalOccupationalProgram",
            "name": program.title,
            "url": canonical_url,
            "provider": provider,
            "inLanguage": "en",
        }
        if program.degree:
            node["educationalCredentialAwarded"] = program.degree
        if program.cip_code:
            node["identifier"] = {
                "@type": "PropertyValue",
                "propertyID": "CIP",
                "value": program.cip_code,
            }
        # Unknown is never negative (BR-02): omit offers completely unless tuition is known.
        if program.tuition_amount is not None and program.tuition_currency:
            node["offers"] = {
                "@type": "Offer",
                "price": program.tuition_amount,
                "priceCurrency": program.tuition_currency,
            }
        graph.append(node)

    if route.kind == "english-course" and program is not None:
        graph.append({
            "@type": "Course",
            "name": program.title,
            "url": canonical_url,
            "provider": {
                "@type": "EducationalOrganization",
                "name": program.institution_name,
            },
            "inLanguage": "en",
        })

    return {"@context": "https://schema.org", "@graph": graph}


def build_google_tags(settings: Settings) -> tuple[str, str]:
    """Return ``(head_html, body_noscript_html)`` for Google Consent Mode v2 + GTM/gtag.

    Returns empty strings when no tracking ID is configured.
    Never loads both GTM and standalone gtag.js (prevents duplicate GA4 firing).
    """
    mode = settings.google_tracking_mode()
    if mode == "none":
        return "", ""

    config_payload = {
        "mode": mode,
        "gtmId": settings.gtm_id,
        "ga4Id": settings.ga4_measurement_id if mode == "gtag" else None,
        "adsId": settings.google_ads_id,
        "adsConversionLabel": settings.google_ads_conversion_label,
    }
    config_script = (
        '<script id="north-google-config" type="application/json">'
        f"{_json_for_script(config_payload)}"
        "</script>"
    )

    consent_prelude = (
        "(function(){"
        "window.__northGoogleLoaded=true;"
        "window.dataLayer=window.dataLayer||[];"
        "function gtag(){window.dataLayer.push(arguments);}"
        "window.gtag=window.gtag||gtag;"
        "gtag('consent','default',{"
        "ad_storage:'denied',"
        "ad_user_data:'denied',"
        "ad_personalization:'denied',"
        "analytics_storage:'denied',"
        "wait_for_update:500"
        "});"
        "try{"
        "var raw=localStorage.getItem('north.consent');"
        "if(raw){"
        "var c=JSON.parse(raw);"
        "if(c&&typeof c.analytics==='boolean'&&typeof c.ads==='boolean'"
        # Keep in sync with loadStoredConsent in web/src/analytics.ts.
        "&&(c.version===2||(c.version===1&&!c.ads))){"
        "gtag('consent','update',{"
        "analytics_storage:c.analytics?'granted':'denied',"
        "ad_storage:c.ads?'granted':'denied',"
        "ad_user_data:c.ads?'granted':'denied',"
        "ad_personalization:c.ads?'granted':'denied'"
        "});"
        "}"
        "}"
        "}catch(e){}"
    )

    if mode == "gtm":
        assert settings.gtm_id is not None
        gtm_id = settings.gtm_id
        bootstrap = (
            consent_prelude
            + "window.dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
            + "})();"
        )
        head_html = (
            f"{config_script}\n"
            f"    <script>{bootstrap}</script>\n"
            f'    <script async src="https://www.googletagmanager.com/gtm.js?id={gtm_id}"></script>'
        )
        # Use HTML ``hidden`` attribute instead of inline ``style`` to preserve strict style-src.
        noscript_html = (
            '<noscript><iframe src="https://www.googletagmanager.com/ns.html?id='
            f'{gtm_id}" height="0" width="0" hidden title="Google Tag Manager"></iframe></noscript>'
        )
        return head_html, noscript_html

    # Direct gtag.js fallback when GTM_ID is unset and GA4 and/or Google Ads is configured.
    primary_id = settings.ga4_measurement_id or settings.google_ads_id
    assert primary_id is not None
    config_calls = ["gtag('js',new Date());"]
    if settings.ga4_measurement_id:
        config_calls.append(f"gtag('config',{json.dumps(settings.ga4_measurement_id)});")
    if settings.google_ads_id:
        config_calls.append(f"gtag('config',{json.dumps(settings.google_ads_id)});")
    bootstrap = consent_prelude + "".join(config_calls) + "})();"
    head_html = (
        f"{config_script}\n"
        f"    <script>{bootstrap}</script>\n"
        f'    <script async src="https://www.googletagmanager.com/gtag/js?id={primary_id}"></script>'
    )
    return head_html, ""


def build_meta_config(settings: Settings) -> str:
    """The pixel id for web/src/metaPixel.ts, which loads the pixel only after consent."""
    if not settings.meta_pixel_id:
        return ""
    payload = _json_for_script({"pixelId": settings.meta_pixel_id})
    return f'<script id="north-meta-config" type="application/json">{payload}</script>'


def render_spa_html(
    template: str,
    path: str,
    query_params: Mapping[str, str] | None,
    settings: Settings,
    db: Session | None = None,
) -> tuple[str, dict[str, str]]:
    """Inject route-specific SEO metadata, JSON-LD, optional Google tags and the
    Meta Pixel id into ``index.html``.

    Returns ``(html_text, extra_headers)``. Leaves minimal HTML fixtures without ``</head>``
    untouched.
    """
    if "</head>" not in template.lower():
        return template, {}

    route = parse_public_route(path, query_params)
    extra_headers: dict[str, str] = {}

    if route.is_admin:
        # Admin area: never indexed, never loads Google tracking, the Meta Pixel or public SEO.
        admin_tag = '    <meta name="robots" content="noindex, nofollow" data-admin />\n  </head>'
        rendered = re.sub(r"</head>", admin_tag, template, count=1, flags=re.I)
        return rendered, extra_headers

    program: ProgramSeo | None = None
    if route.entity_id is not None:
        expected_kind = "language_course" if route.kind == "english-course" else "degree"
        program = lookup_program_seo(db, route.entity_id, expected_kind)

    title, description = _resolve_title_and_description(route, program)
    base = settings.canonical_public_url()
    canonical_url = f"{base}/{route.locale.prefix}{route.canonical_suffix}"
    og_image_url = f"{base}/og-north.png"

    rendered = _HTML_OPEN_RE.sub(
        f'<html lang="{route.locale.code}" dir="{route.locale.direction}">',
        template,
        count=1,
    )
    rendered = _TITLE_RE.sub(lambda _: f"<title>{html.escape(title)}</title>", rendered, count=1)
    rendered = _DESC_META_RE.sub(
        lambda _: f'<meta name="description" content="{html.escape(description, quote=True)}" />',
        rendered,
        count=1,
    )

    head_tags: list[str] = []

    if route.noindex_follow:
        head_tags.append('<meta name="robots" content="noindex, follow" data-seo-robots />')
        extra_headers["X-Robots-Tag"] = "noindex, follow"

    if settings.google_site_verification:
        token = html.escape(settings.google_site_verification, quote=True)
        head_tags.append(f'<meta name="google-site-verification" content="{token}" />')

    escaped_canonical = html.escape(canonical_url, quote=True)
    head_tags.append(
        f'<link rel="canonical" href="{escaped_canonical}" data-seo-canonical />'
    )

    for alt in SEO_LOCALES:
        href = html.escape(f"{base}/{alt.prefix}{route.canonical_suffix}", quote=True)
        head_tags.append(
            f'<link rel="alternate" hreflang="{alt.code}" href="{href}" data-hreflang />'
        )
    default_href = html.escape(
        f"{base}/{DEFAULT_LOCALE.prefix}{route.canonical_suffix}", quote=True
    )
    head_tags.append(
        f'<link rel="alternate" hreflang="x-default" href="{default_href}" data-hreflang />'
    )

    escaped_title = html.escape(title, quote=True)
    escaped_desc = html.escape(description, quote=True)
    escaped_url = html.escape(canonical_url, quote=True)
    escaped_img = html.escape(og_image_url, quote=True)

    head_tags.extend([
        '<meta property="og:type" content="website" data-seo-og />',
        '<meta property="og:site_name" content="North" data-seo-og />',
        f'<meta property="og:title" content="{escaped_title}" data-seo-og />',
        f'<meta property="og:description" content="{escaped_desc}" data-seo-og />',
        f'<meta property="og:url" content="{escaped_url}" data-seo-og />',
        f'<meta property="og:locale" content="{route.locale.og_locale}" data-seo-og />',
        *[
            f'<meta property="og:locale:alternate" content="{alt.og_locale}" data-seo-og />'
            for alt in SEO_LOCALES
            if alt.code != route.locale.code
        ],
        f'<meta property="og:image" content="{escaped_img}" data-seo-og />',
        '<meta property="og:image:width" content="1200" data-seo-og />',
        '<meta property="og:image:height" content="630" data-seo-og />',
        f'<meta property="og:image:alt" content="{escaped_title}" data-seo-og />',
        '<meta name="twitter:card" content="summary_large_image" data-seo-twitter />',
        f'<meta name="twitter:title" content="{escaped_title}" data-seo-twitter />',
        f'<meta name="twitter:description" content="{escaped_desc}" data-seo-twitter />',
        f'<meta name="twitter:image" content="{escaped_img}" data-seo-twitter />',
    ])

    json_ld = build_json_ld(settings, route, description, program)
    head_tags.append(
        f'<script type="application/ld+json" data-seo-jsonld>{_json_for_script(json_ld)}</script>'
    )

    google_head, google_noscript = build_google_tags(settings)
    if google_head:
        head_tags.append(google_head)
    meta_config = build_meta_config(settings)
    if meta_config:
        head_tags.append(meta_config)

    head_block = "\n    ".join(head_tags)
    rendered = re.sub(
        r"</head>",
        lambda _: f"    {head_block}\n  </head>",
        rendered,
        count=1,
        flags=re.I,
    )

    if google_noscript and _BODY_OPEN_RE.search(rendered):
        rendered = _BODY_OPEN_RE.sub(
            lambda m: f"{m.group(0)}\n    {google_noscript}",
            rendered,
            count=1,
        )

    return rendered, extra_headers
