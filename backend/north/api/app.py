"""FastAPI application: JSON API under /api and the Vue build with SPA fallback."""

from __future__ import annotations

import base64
import hashlib
import logging
import re
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable, Iterator
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from north import __version__, telemetry
from north.api.admin import router as admin_router
from north.api.feedback import router as feedback_router
from north.api.programs import router as programs_router
from north.api.seo import (
    GOOGLE_CONNECT_HOSTS,
    GOOGLE_FRAME_HOSTS,
    GOOGLE_IMG_HOSTS,
    GOOGLE_SCRIPT_HOSTS,
    META_CONNECT_HOSTS,
    META_IMG_HOSTS,
    META_SCRIPT_HOSTS,
    SitemapPart,
    build_sitemap_parts,
    find_sitemap_part,
    parse_public_route,
    render_robots_txt,
    render_sitemap_index,
    render_sitemap_part,
    render_spa_html,
)
from north.repository.db import DatabaseNotConfigured, get_sessionmaker, session_scope
from north.settings import get_settings
from north.telemetry.http_server import TelemetryMiddleware

logger = logging.getLogger(__name__)

# Logging as JSON lines always; traces and metrics only when OTEL_EXPORTER_OTLP_ENDPOINT is set.
telemetry.setup("web")


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    telemetry.shutdown()  # the last batch of spans and metrics leaves before the pod stops


app = FastAPI(
    title="North API",
    version=__version__,
    summary="Real paths to study, work and move abroad, verified against official sources.",
    docs_url=None,  # served below, with its own Content-Security-Policy
    redoc_url=None,
    openapi_url="/api/openapi.json",
    lifespan=_lifespan,
    telemetry=telemetry.FASTAPI_TELEMETRY_OFF,  # own middleware instead (record 0010/O3)
)

# ----------------------------------------------------------------------- security headers
# Defense in depth: Traefik sets some of these too. No HSTS here, TLS terminates at Traefik.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
_INLINE_SCRIPT = re.compile(
    r"<script\b(?![^>]*\bsrc\s*=)(?![^>]*\btype\s*=\s*['\"]?application/(?:ld\+)?json\b)[^>]*>(.*?)</script>",
    re.S | re.I,
)


def inline_script_hashes(html: str) -> list[str]:
    """CSP source expressions (``'sha256-…'``) for every executable inline ``<script>``."""
    return ["'sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() + "'"
            for body in _INLINE_SCRIPT.findall(html)]


def content_security_policy(
    script_hashes: Iterable[str] = (),
    *,
    script_hosts: str = "",
    style_extra: str = "",
    img_extra: str = "",
    connect_extra: str = "",
    frame_src: str = "",
) -> str:
    """The SPA policy; Swagger and optional Google tags add hosts via keyword arguments."""
    script = " ".join(["'self'", *script_hashes, *filter(None, [script_hosts])])
    style = " ".join(filter(None, ["'self'", style_extra]))
    img = " ".join(filter(None, ["'self' data:", img_extra]))
    connect = " ".join(filter(None, ["'self'", connect_extra]))
    directives = [
        "default-src 'self'",
        f"script-src {script}",
        f"style-src {style}",
        f"img-src {img}",
        "font-src 'self'",
        f"connect-src {connect}",
    ]
    if frame_src:
        directives.append(f"frame-src {frame_src}")
    directives.extend([
        "frame-ancestors 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "object-src 'none'",
    ])
    return "; ".join(directives)


# Without a web build only the API answers; JSON needs no script at all.
app.state.csp = content_security_policy()


UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def cross_site(request: Request) -> bool:
    """A state-changing admin or feedback request from another site (CSRF defence in depth,
    next to the SameSite=Strict cookie and the CSRF token)."""
    origin = request.headers.get("origin")
    if origin:
        host = request.headers.get("host", "")
        return origin.split("://", 1)[-1].rstrip("/") != host
    return request.headers.get("sec-fetch-site") == "cross-site"


@app.middleware("http")
async def _security_headers(request: Request,
                            call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    path = request.url.path
    is_admin = path.startswith(("/api/admin", "/admin"))
    is_api = path == "/api" or path.startswith("/api/")
    has_state = is_admin or path.startswith("/api/feedback")
    if has_state and request.method in UNSAFE_METHODS and cross_site(request):
        response: Response = JSONResponse({"detail": "cross-site request refused"},
                                          status_code=403)
    else:
        response = await call_next(request)
    if is_admin or is_api:
        # Never indexed; admin API is never cached (a shared cache must not keep admin data).
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        if path.startswith("/api/admin"):
            response.headers["Cache-Control"] = "no-store"
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    # A route may set its own policy (Swagger, or public SPA with Google tracking or Meta Pixel).
    response.headers.setdefault("Content-Security-Policy", request.app.state.csp)
    return response


# Added last, so it is the outermost middleware: its span covers the whole request.
app.add_middleware(TelemetryMiddleware)


SWAGGER_CDN = "https://cdn.jsdelivr.net"


@app.api_route("/api/docs", methods=["GET", "HEAD"], include_in_schema=False)
def api_docs() -> HTMLResponse:
    """Swagger UI. Only this page may load the Swagger CDN and run its inline bootstrap."""
    page = get_swagger_ui_html(openapi_url=app.openapi_url or "/api/openapi.json",
                               title=f"{app.title} - Swagger UI")
    html = bytes(page.body).decode()
    csp = content_security_policy(inline_script_hashes(html), script_hosts=SWAGGER_CDN,
                                  style_extra=f"{SWAGGER_CDN} 'unsafe-inline'", img_extra="https://fastapi.tiangolo.com")
    page.headers["Content-Security-Policy"] = csp
    return page


app.include_router(programs_router)
app.include_router(admin_router)
app.include_router(feedback_router)


@app.exception_handler(DatabaseNotConfigured)
def _no_database(_: Request, __: DatabaseNotConfigured) -> JSONResponse:
    # Generic on purpose: configuration details (variable names) stay out of responses.
    return JSONResponse(status_code=503, content={"detail": "database not configured"})


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, str]:
    """Liveness check used by Docker, Kubernetes and the web status line."""
    return {"status": "ok", "version": __version__}


@contextmanager
def _optional_session(application: FastAPI) -> Iterator[Session | None]:
    """Yield a DB session when configured and reachable, otherwise None."""
    override = application.dependency_overrides.get(session_scope)
    if override is not None:
        result = override()
        if hasattr(result, "__next__"):
            try:
                yield next(result)
            finally:
                result.close()
        else:
            yield result
        return

    if not get_settings().database_url:
        yield None
        return

    try:
        with get_sessionmaker()() as session:
            yield session
    except (DatabaseNotConfigured, SQLAlchemyError):
        logger.warning("SEO route fell back without database access", exc_info=True)
        yield None


@app.api_route("/robots.txt", methods=["GET", "HEAD"], include_in_schema=False)
def robots_txt() -> PlainTextResponse:
    return PlainTextResponse(
        render_robots_txt(get_settings()),
        headers={"Cache-Control": "public, max-age=3600"},
    )


def _sitemap_parts() -> list[SitemapPart]:
    with _optional_session(app) as db:
        try:
            return build_sitemap_parts(get_settings(), db)
        except SQLAlchemyError:
            logger.warning("sitemap query failed; serving static URLs only", exc_info=True)
            return build_sitemap_parts(get_settings(), None)


def _xml_response(body: str) -> Response:
    return Response(
        content=body,
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=3600"},
    )


# /sitemap.xml stays the index: it is the address already submitted to Search Console.
@app.api_route("/sitemap.xml", methods=["GET", "HEAD"], include_in_schema=False)
@app.api_route("/sitemap-index.xml", methods=["GET", "HEAD"], include_in_schema=False)
def sitemap_index() -> Response:
    return _xml_response(render_sitemap_index(get_settings(), _sitemap_parts()))


@app.api_route("/sitemap-{name}.xml", methods=["GET", "HEAD"], include_in_schema=False)
def sitemap_part(name: str) -> Response:
    part = find_sitemap_part(_sitemap_parts(), f"sitemap-{name}.xml")
    if part is None:
        raise HTTPException(status_code=404)
    return _xml_response(render_sitemap_part(part))


def mount_web(application: FastAPI, dist: Path) -> None:
    """Serve the Vue build: hashed assets, loose root files, and index.html for any other path.

    The base CSP allows exactly the inline scripts of this build's index.html (the theme script),
    hashed here at startup so the policy never drifts from the file. Public HTML responses also
    receive route-specific SEO metadata, JSON-LD, optional Google tags and the Meta Pixel id from
    runtime settings.
    """
    index = (dist / "index.html").read_text(encoding="utf-8")
    application.state.csp = content_security_policy(inline_script_hashes(index))
    assets = dist / "assets"
    if assets.is_dir():
        application.mount("/assets", StaticFiles(directory=assets), name="assets")
    root_files = {f.name for f in dist.iterdir() if f.is_file() and f.name != "index.html"}

    @application.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa(path: str, request: Request) -> Response:
        if path == "api" or path.startswith("api/"):
            raise HTTPException(status_code=404)
        # Loose files at the build root (favicon, og-north.png and similar); simple names only.
        if path in root_files:
            return FileResponse(dist / path)
        settings = get_settings()
        route_path = "/" + path
        route = parse_public_route(route_path, request.query_params)
        if route.entity_id is not None and not route.is_admin:
            with _optional_session(application) as db:
                try:
                    rendered, extra_headers = render_spa_html(
                        index, route_path, request.query_params, settings, db
                    )
                except SQLAlchemyError:
                    logger.warning("SPA SEO lookup failed; using route fallback", exc_info=True)
                    rendered, extra_headers = render_spa_html(
                        index, route_path, request.query_params, settings, None
                    )
        else:
            rendered, extra_headers = render_spa_html(
                index, route_path, request.query_params, settings, None
            )

        headers = {"Cache-Control": "no-cache", **extra_headers}
        google = settings.google_tracking_enabled()
        meta = settings.meta_pixel_id is not None
        if not route.is_admin and (google or meta) and "</head>" in index.lower():
            script, img, connect, frame = [], [], [], []
            if google:
                script.append(GOOGLE_SCRIPT_HOSTS)
                img.append(GOOGLE_IMG_HOSTS)
                connect.append(GOOGLE_CONNECT_HOSTS)
                frame.append(GOOGLE_FRAME_HOSTS)
            if meta:
                script.append(META_SCRIPT_HOSTS)
                img.append(META_IMG_HOSTS)
                connect.append(META_CONNECT_HOSTS)
            headers["Content-Security-Policy"] = content_security_policy(
                inline_script_hashes(rendered),
                script_hosts=" ".join(script),
                img_extra=" ".join(img),
                connect_extra=" ".join(connect),
                frame_src=" ".join(frame),
            )
        # The shell is never cached: files under /assets carry a hash in their name, it does not.
        return HTMLResponse(rendered, headers=headers)


_dist = get_settings().web_dist_dir()
if _dist is not None:
    mount_web(app, _dist)
