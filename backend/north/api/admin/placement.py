"""Placement bank review (record 0011/S4-S5, FR-40, NFR-18).

Curators read the bank, write drafts and edit them; only admins approve and retire (both
audited). Statistics and review flags are returned with each item version.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Path
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from north.api.admin.deps import Admin, Curator
from north.auth import audit, service
from north.placement import bank

router = APIRouter(prefix="/placement")
ITEM_ID = Annotated[str, Path(pattern=r"^[a-z]{2}-(a2|b1|b2|c1)-[0-9]{2,4}$")]
PASSAGE_ID = Annotated[str, Path(pattern=r"^[a-z]{2}-p[0-9]{2,4}$")]
Skill = Literal["grammar", "vocabulary", "reading", "listening"]
Band = Literal["A2", "B1", "B2", "C1"]
Status = Literal["draft", "approved", "retired"]
Text = Annotated[str, Field(max_length=4000)]


class ItemFields(BaseModel):
    prompt: Text | None = None
    options: list[Annotated[str, Field(max_length=400)]] | None = Field(None, max_length=4)
    answer: int | None = Field(None, ge=0, le=3)
    explanation: Text | None = None
    passage_id: str | None = Field(None, max_length=16)


class NewItem(ItemFields):
    skill: Skill
    band: Band


class Retire(BaseModel):
    version: int = Field(ge=1)


class PassageFields(BaseModel):
    title: Annotated[str, Field(max_length=200)] | None = None
    text: Annotated[str, Field(max_length=12000)] | None = None
    audio_file: Annotated[str, Field(max_length=80)] | None = None
    voice: Annotated[str, Field(max_length=80)] | None = None
    speed: float | None = Field(None, ge=0.5, le=1.5)


class NewPassage(PassageFields):
    skill: Literal["reading", "listening"]
    band: Band


def _error(e: bank.BankError) -> JSONResponse:
    return JSONResponse({"detail": str(e), "problems": e.problems}, status_code=e.status)


@router.get("/items")
def list_items(auth: Curator, skill: Skill | None = None, band: Band | None = None,
               status: Status | None = None, flagged: bool = False) -> object:
    return {"items": bank.list_items(auth.db, skill=skill, band=band, status=status,
                                     flagged=flagged),
            "summary": bank.summary(auth.db)}


@router.get("/items/{item_id}")
def get_item(auth: Curator, item_id: ITEM_ID) -> object:
    versions = bank.item_versions(auth.db, item_id)
    if not versions:
        raise HTTPException(404, "no such item")
    return {"id": item_id, "versions": versions}


@router.post("/items", status_code=201)
def create_item(auth: Curator, body: NewItem) -> Any:
    fields = body.model_dump(exclude={"skill", "band"}, exclude_none=True)
    try:
        item = bank.create_item(auth.db, body.skill, body.band, fields, author="north")
    except bank.BankError as e:
        return _error(e)
    audit.record(auth.db, "placement_item_created", actor=auth.user, target=item.id,
                 ip=auth.ip, version=item.version)
    auth.db.commit()
    return bank.item_view(item)


@router.patch("/items/{item_id}")
def edit_item(auth: Curator, item_id: ITEM_ID, body: ItemFields) -> Any:
    fields = body.model_dump(exclude_unset=True)
    try:
        item = bank.edit_item(auth.db, item_id, fields)
    except bank.BankError as e:
        auth.db.rollback()
        return _error(e)
    auth.db.commit()
    return bank.item_view(item)


@router.post("/items/{item_id}/approve")
def approve_item(auth: Admin, item_id: ITEM_ID) -> Any:
    try:
        item, previous = bank.approve_item(auth.db, item_id)
    except bank.BankError as e:
        auth.db.rollback()
        return _error(e)
    audit.record(auth.db, "placement_item_approved", actor=auth.user, target=item.id,
                 ip=auth.ip, version=item.version,
                 retired=previous.version if previous else None)
    auth.db.commit()
    return bank.item_view(item)


@router.post("/items/{item_id}/retire")
def retire_item(auth: Admin, item_id: ITEM_ID, body: Retire) -> Any:
    try:
        item = bank.retire_item(auth.db, item_id, body.version)
    except bank.BankError as e:
        return _error(e)
    audit.record(auth.db, "placement_item_retired", actor=auth.user, target=item.id,
                 ip=auth.ip, version=item.version)
    auth.db.commit()
    return bank.item_view(item)


@router.get("/passages")
def list_passages(auth: Curator) -> object:
    return bank.list_passages(auth.db)


@router.post("/passages", status_code=201)
def create_passage(auth: Curator, body: NewPassage) -> Any:
    fields = body.model_dump(exclude={"skill", "band"}, exclude_none=True)
    try:
        p = bank.create_passage(auth.db, body.skill, body.band, fields)
    except bank.BankError as e:
        return _error(e)
    auth.db.commit()
    return bank.passage_view(p)


@router.patch("/passages/{passage_id}")
def edit_passage(auth: Curator, passage_id: PASSAGE_ID, body: PassageFields) -> Any:
    is_admin = service.RANK[auth.user.role] >= service.RANK["admin"]
    try:
        p = bank.edit_passage(auth.db, passage_id, body.model_dump(exclude_unset=True),
                              is_admin)
    except bank.BankError as e:
        auth.db.rollback()
        return _error(e)
    if p.status == "approved":
        audit.record(auth.db, "placement_passage_corrected", actor=auth.user, target=p.id,
                     ip=auth.ip, version=p.version)
    auth.db.commit()
    return bank.passage_view(p)


@router.post("/passages/{passage_id}/approve")
def approve_passage(auth: Admin, passage_id: PASSAGE_ID) -> Any:
    try:
        p = bank.approve_passage(auth.db, passage_id)
    except bank.BankError as e:
        auth.db.rollback()
        return _error(e)
    audit.record(auth.db, "placement_passage_approved", actor=auth.user, target=p.id,
                 ip=auth.ip, version=p.version)
    auth.db.commit()
    return bank.passage_view(p)


@router.post("/passages/{passage_id}/retire")
def retire_passage(auth: Admin, passage_id: PASSAGE_ID) -> Any:
    try:
        p = bank.retire_passage(auth.db, passage_id)
    except bank.BankError as e:
        return _error(e)
    audit.record(auth.db, "placement_passage_retired", actor=auth.user, target=p.id,
                 ip=auth.ip, version=p.version)
    auth.db.commit()
    return bank.passage_view(p)
