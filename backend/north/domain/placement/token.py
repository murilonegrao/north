"""The form token (record 0011/S3): a stateless, HMAC-signed list of (item id, version) and the
time it was issued. The server keeps nothing about a form; scoring trusts only what the token
says was drawn. A token may be scored more than once.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json

MAX_AGE_SECONDS = 3 * 3600


class InvalidToken(ValueError):
    pass


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign(items: list[tuple[str, int]], issued_at: int, secret: bytes) -> str:
    body = _b64(json.dumps({"i": [list(p) for p in items], "t": issued_at},
                           separators=(",", ":")).encode())
    mac = hmac.new(secret, body.encode(), hashlib.sha256).digest()
    return f"{body}.{_b64(mac)}"


def verify(token: str, now: int, secret: bytes,
           max_age: int = MAX_AGE_SECONDS) -> tuple[list[tuple[str, int]], int]:
    """The items and issue time, or InvalidToken (bad signature, expired, malformed)."""
    try:
        body, mac = token.split(".")
        expected = hmac.new(secret, body.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _unb64(mac)):
            raise InvalidToken("bad signature")
        data = json.loads(_unb64(body))
        issued = int(data["t"])
        items = [(str(i), int(v)) for i, v in data["i"]]
    except InvalidToken:
        raise
    except (ValueError, KeyError, TypeError) as exc:
        raise InvalidToken("malformed") from exc
    if issued > now + 60 or now - issued > max_age:
        raise InvalidToken("expired")
    return items, issued
