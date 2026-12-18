"""Public "report a problem or suggestion" form (record 0012). The rules are in north.feedback;
this module only speaks HTTP: the token cookie, the CSRF header and the status codes."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from north import feedback
from north.api.admin.deps import Auth, Db, client_ip, optional_auth
from north.mail import outbox

router = APIRouter(prefix="/api/feedback", tags=["feedback"])

CSRF_HEADER = "X-CSRF-Token"
# Base64 of a 5 MiB image plus the text fields; larger bodies are refused before parsing.
MAX_BODY = 8 * 1024 * 1024


class Screenshot(BaseModel):
    data: str = Field(min_length=1, max_length=(feedback.MAX_IMAGE_BYTES * 4) // 3 + 8)


class FeedbackBody(BaseModel):
    kind: Literal["problem", "suggestion"]
    message: str = Field(min_length=1, max_length=feedback.MAX_MESSAGE)
    email: str | None = Field(default=None, max_length=254)
    page: str | None = Field(default=None, max_length=500)
    locale: str | None = Field(default=None, max_length=16)
    # Honeypot: hidden from people, so only a bot fills it.
    website: str = Field(default="", max_length=500)
    screenshot: Screenshot | None = None


def _refuse(e: feedback.Rejected) -> JSONResponse:
    headers = {"Retry-After": str(e.retry_after)} if e.retry_after else None
    return JSONResponse({"detail": e.code}, status_code=e.status, headers=headers)


@router.get("/token")
def token(response: Response) -> dict[str, object]:
    """A signed form token, sent back in the X-CSRF-Token header. It also starts the clock of
    the minimum fill time."""
    response.headers["Cache-Control"] = "no-store"
    return {"token": feedback.issue(), "max_image_bytes": feedback.MAX_IMAGE_BYTES}


@router.post("", status_code=202)
def send(request: Request, body: FeedbackBody,
         db: Db,
         auth: Annotated[Auth | None, Depends(optional_auth)]) -> object:
    if int(request.headers.get("content-length") or 0) > MAX_BODY:
        return _refuse(feedback.Rejected(413, "too_large"))
    ip = client_ip(request)
    user = auth.user if auth is not None and auth.stage == "ok" else None
    try:
        age = feedback.check_token(request.headers.get(CSRF_HEADER, ""))
        feedback.check_limits(db, ip, user)
    except feedback.Rejected as e:
        return _refuse(e)
    feedback.record(db, ip, user)
    if body.website.strip() or age < feedback.MIN_SECONDS:
        db.commit()
        return {"ok": True}  # looks sent; nothing is
    if not body.message.strip():
        raise HTTPException(422, {"field": "message", "message": "required"})
    reply_to = None
    if body.email and body.email.strip():
        try:
            reply_to = outbox.normalize_email(body.email)
        except ValueError:
            raise HTTPException(422, {"field": "email", "message": "invalid"}) from None
    try:
        image = feedback.decode_image(body.screenshot.data) if body.screenshot else None
    except feedback.Rejected as e:
        db.rollback()
        return _refuse(e)
    feedback.queue_report(db, kind=body.kind, message=body.message, reply_to=reply_to,
                          page=body.page, locale=body.locale,
                          browser=request.headers.get("user-agent"), user=user, image=image)
    db.commit()
    return {"ok": True}
