"""Approval checks for placement items and passages (NFR-18, record 0011/S5).

The same rules as schema/validate_placement.py for one item: four distinct options, an answer
in range, an id whose prefix matches the skill and band, and, for reading and listening, an
approved passage of the same skill. They run when an item is approved and when the seed is
imported, so nothing enters the draw without them.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from north.domain.placement.scoring import BANDS, SKILLS

PREFIX = {"grammar": "gr", "vocabulary": "vo", "reading": "re", "listening": "li"}
WITH_PASSAGE = ("reading", "listening")
ITEM_ID = re.compile(r"^(gr|vo|re|li)-(a2|b1|b2|c1)-[0-9]{2,4}$")
PASSAGE_ID = re.compile(r"^(re|li)-p[0-9]{2,4}$")
AUDIO_FILE = re.compile(r"^[a-z0-9-]+\.(mp3|ogg)$")
N_OPTIONS = 4


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def item_problems(item: Mapping[str, Any], passage: Mapping[str, Any] | None) -> list[str]:
    """Why the item cannot be approved; empty when it can. `passage` is the item's passage
    (skill, status) or None when it has none or it does not exist."""
    out: list[str] = []
    skill, band, item_id = item.get("skill"), item.get("band"), str(item.get("id", ""))
    if skill not in SKILLS:
        out.append(f"unknown skill {skill!r}")
    if band not in BANDS:
        out.append(f"unknown band {band!r}")
    if not ITEM_ID.match(item_id):
        out.append(f"id {item_id!r} must look like gr-b1-03")
    elif skill in PREFIX and band in BANDS:
        expected = f"{PREFIX[skill]}-{str(band).lower()}-"
        if not item_id.startswith(expected):
            out.append(f"id {item_id} must start with {expected}")
    if not _text(item.get("prompt")):
        out.append("the prompt is empty")
    if not _text(item.get("explanation")):
        out.append("the explanation is empty")
    options = item.get("options")
    if not isinstance(options, Sequence) or isinstance(options, str) or len(options) != N_OPTIONS:
        out.append(f"needs exactly {N_OPTIONS} options")
    else:
        texts = [_text(o) for o in options]
        if any(not t for t in texts):
            out.append("an option is empty")
        if len({t.casefold() for t in texts}) != len(texts):
            out.append("two options are the same")
    answer = item.get("answer")
    if not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < N_OPTIONS:
        out.append(f"the answer must be an option index 0-{N_OPTIONS - 1}")
    passage_id = item.get("passage_id")
    if skill in WITH_PASSAGE:
        if not passage_id:
            out.append(f"a {skill} item needs a passage")
        elif passage is None:
            out.append(f"passage {passage_id} does not exist")
        else:
            if passage.get("skill") != skill:
                out.append(f"passage {passage_id} is not a {skill} passage")
            if passage.get("status") != "approved":
                out.append(f"passage {passage_id} is not approved")
    elif passage_id:
        out.append(f"a {skill} item has no passage")
    return out


def passage_problems(passage: Mapping[str, Any]) -> list[str]:
    out: list[str] = []
    skill, pid = passage.get("skill"), str(passage.get("id", ""))
    if skill not in WITH_PASSAGE:
        out.append("a passage belongs to reading or listening")
    if not PASSAGE_ID.match(pid):
        out.append(f"id {pid!r} must look like re-p05")
    elif skill in PREFIX and not pid.startswith(PREFIX[skill] + "-"):
        out.append(f"id {pid} must start with {PREFIX[skill]}-")
    if passage.get("band") not in BANDS:
        out.append(f"unknown band {passage.get('band')!r}")
    if not _text(passage.get("title")):
        out.append("the title is empty")
    if not _text(passage.get("text")):
        out.append("the text is empty")
    audio = passage.get("audio_file")
    if audio and not AUDIO_FILE.match(str(audio)):
        out.append("audio_file must be a plain .mp3 or .ogg name")
    if skill == "listening" and not audio:
        out.append("a listening passage needs its audio file")
    speed = passage.get("speed")
    if speed is not None and not 0.5 <= float(speed) <= 1.5:
        out.append("speed must be between 0.5 and 1.5")
    return out
