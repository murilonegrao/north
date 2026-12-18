"""Report a problem or suggestion (record 0012): the public form's rules.

One report becomes one plain-text email to ``feedback_to`` through the outbox (record 0007): the
web process only queues it. The address never reaches the browser.

Protections, all on the server:
- CSRF: the form first asks for a signed token (``issue``) that carries the time it was
  issued, and sends it back in the X-CSRF-Token header. Another site cannot read the token nor
  send that header (no CORS), and the middleware refuses cross-site POSTs. No cookie: the
  public site sets none (cookie policy).
- Spam: a hidden field people never fill (``honeypot``) and a minimum time between issuing
  the token and sending. Both drop the report silently, so a bot learns nothing.
- Volume: at most ``MAX_PER_HOUR`` reports per client address and per signed-in account.
"""

from __future__ import annotations

import base64
import binascii
import datetime as dt
import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from functools import cache

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from north import __version__
from north.mail import messages, outbox
from north.repository.models import FeedbackSubmission, User
from north.settings import Settings, get_settings

KINDS = ("problem", "suggestion")
MIN_SECONDS = 3  # a person cannot read the form and describe a problem faster
MAX_TOKEN_AGE = 24 * 3600
MAX_PER_HOUR = 5
WINDOW = dt.timedelta(hours=1)
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_MESSAGE = 5000
# The team reads the reports in Portuguese.
LOCALE = "pt-BR"

# Magic numbers of the image formats a browser screenshot comes in.
_IMAGE_TYPES = (
    (b"\x89PNG\r\n\x1a\n", "image/png", "png"),
    (b"\xff\xd8\xff", "image/jpeg", "jpg"),
    (b"GIF87a", "image/gif", "gif"),
    (b"GIF89a", "image/gif", "gif"),
)


class Rejected(Exception):
    """The request is refused; ``status`` and ``code`` go back to the browser."""

    def __init__(self, status: int, code: str, retry_after: int | None = None) -> None:
        super().__init__(code)
        self.status, self.code, self.retry_after = status, code, retry_after


@cache
def _process_key() -> bytes:
    return secrets.token_bytes(32)


def _key(settings: Settings) -> bytes:
    """Signing key of the form tokens. Derived from the database URL (it holds the app role's
    password, so it is secret and the same in every web pod); a random key per process when
    there is none (tests, a laptop)."""
    if settings.database_url:
        return hashlib.sha256(b"north feedback form\0" + settings.database_url.encode()).digest()
    return _process_key()


def _sign(settings: Settings, payload: str) -> str:
    return hmac.new(_key(settings), payload.encode(), hashlib.sha256).hexdigest()


def issue(settings: Settings | None = None, now: float | None = None) -> str:
    settings = settings or get_settings()
    nonce = secrets.token_urlsafe(12)
    payload = f"{int(now if now is not None else time.time())}.{nonce}"
    return f"{payload}.{_sign(settings, payload)}"


def check_token(token: str, settings: Settings | None = None, now: float | None = None) -> float:
    """Seconds since the token was issued. Raises Rejected(403) when it is not ours or is too
    old."""
    settings = settings or get_settings()
    try:
        issued, nonce, sig = token.split(".")
        age = (now if now is not None else time.time()) - int(issued)
    except ValueError:
        raise Rejected(403, "invalid_token") from None
    if not hmac.compare_digest(sig, _sign(settings, f"{issued}.{nonce}")):
        raise Rejected(403, "invalid_token")
    if age > MAX_TOKEN_AGE or age < -60:
        raise Rejected(403, "expired_token")
    return age


@dataclass
class Image:
    data: bytes
    content_type: str
    filename: str


def decode_image(data_b64: str) -> Image:
    """The screenshot: base64, at most 5 MiB, and really an image (by its first bytes, not by
    what the browser claims)."""
    if len(data_b64) > (MAX_IMAGE_BYTES * 4) // 3 + 8:
        raise Rejected(413, "image_too_large")
    try:
        data = base64.b64decode(data_b64, validate=True)
    except (binascii.Error, ValueError):
        raise Rejected(422, "image_invalid") from None
    if len(data) > MAX_IMAGE_BYTES:
        raise Rejected(413, "image_too_large")
    for magic, content_type, ext in _IMAGE_TYPES:
        if data.startswith(magic):
            return Image(data, content_type, f"screenshot.{ext}")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return Image(data, "image/webp", "screenshot.webp")
    raise Rejected(422, "image_invalid")


def check_limits(db: Session, ip: str | None, user: User | None) -> None:
    since = dt.datetime.now(dt.UTC) - WINDOW

    def count(*where) -> int:
        return db.scalar(select(func.count()).select_from(FeedbackSubmission)
                         .where(FeedbackSubmission.at > since, *where)) or 0

    over_ip = ip is not None and count(FeedbackSubmission.ip == ip) >= MAX_PER_HOUR
    over_user = user is not None and count(FeedbackSubmission.user_id == user.id) >= MAX_PER_HOUR
    if over_ip or over_user:
        raise Rejected(429, "too_many", retry_after=int(WINDOW.total_seconds()))


def record(db: Session, ip: str | None, user: User | None) -> None:
    db.add(FeedbackSubmission(ip=ip, user_id=user.id if user else None))


def version(settings: Settings) -> str:
    return settings.git_sha[:12] if settings.git_sha else __version__


def _one_line(text: str | None, limit: int) -> str:
    return " ".join((text or "").split())[:limit]


def safe_page(page: str | None, settings: Settings) -> str | None:
    """The page the person came from: a path on this site only (no other host in the email)."""
    path = (page or "").strip()
    if not path.startswith("/") or path.startswith("//") or len(path) > 500:
        return None
    if any(ord(c) < 32 for c in path):
        return None
    return settings.canonical_public_url() + path


def queue_report(db: Session, *, kind: str, message: str, reply_to: str | None,
                 page: str | None, locale: str | None, browser: str | None,
                 user: User | None, image: Image | None,
                 settings: Settings | None = None) -> None:
    """Queue the email to the team in the caller's transaction."""
    settings = settings or get_settings()
    phrase = lambda key: messages.phrase(LOCALE, "feedback", key)  # noqa: E731
    account = f"#{user.id} {user.username}" if user else phrase("anonymous")
    row = outbox.queue(
        db, "feedback", settings.feedback_to, locale=LOCALE, settings=settings,
        kind_label=phrase(kind), summary=_one_line(message, 60), message=message.strip(),
        reply=reply_to or phrase("no_reply"), page=safe_page(page, settings) or phrase("no_page"),
        page_locale=_one_line(locale, 16) or "?", version=version(settings),
        browser=_one_line(browser, 300) or "?", account=account,
        screenshot=phrase("attached") if image else phrase("none"))
    row.reply_to = reply_to
    if image is not None:
        row.attachment, row.attachment_type = image.data, image.content_type
        row.attachment_name = image.filename
