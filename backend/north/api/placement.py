"""Public placement endpoints (record 0011/S2-S3, FR-28, FR-29, BR-19).

``GET /api/placement/form`` draws a new form; ``POST /api/placement/score`` scores it. No
account, no session, nothing stored about the person; the request body is never logged (the
app runs without access logs and nothing here logs the answers). Both are rate-limited per IP.
"""

from __future__ import annotations

import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from north.api.admin.deps import client_ip
from north.api.ratelimit import RateLimit
from north.placement import form
from north.repository.db import session_scope

router = APIRouter(prefix="/api/placement", tags=["placement"])
DB = Annotated[Session, Depends(session_scope)]
ITEM_ID = re.compile(r"^[a-z]{2}-(a2|b1|b2|c1)-[0-9]{2,4}$")

# A test takes about half an hour; these leave room for families sharing one address.
FORM_LIMIT = RateLimit(30, 3600)
SCORE_LIMIT = RateLimit(60, 3600)


class ScoreRequest(BaseModel):
    token: str = Field(max_length=8000)
    answers: list[Annotated[int, Field(ge=0, le=3)] | None] = Field(max_length=200)


@router.get("/form")
def get_form(request: Request, response: Response, db: DB,
             avoid: Annotated[str, Query(max_length=4000,
                                         description="comma-separated item ids seen lately")]
             = "") -> object:
    """A new form: items without answers, the passages they need, and a signed token."""
    FORM_LIMIT.hit(client_ip(request))
    seen = {a for a in avoid.split(",") if ITEM_ID.match(a)}
    try:
        out = form.draw_form(db, seen)
    except form.FormError as e:
        raise HTTPException(e.status, str(e)) from e
    response.headers["Cache-Control"] = "no-store"
    return out


@router.post("/score")
def post_score(request: Request, response: Response, body: ScoreRequest, db: DB) -> object:
    """Bands per skill and overall, and the missed items with the right option and why."""
    SCORE_LIMIT.hit(client_ip(request))
    try:
        out = form.score(db, body.token, body.answers)
    except form.FormError as e:
        raise HTTPException(e.status, str(e)) from e
    response.headers["Cache-Control"] = "no-store"
    return out
