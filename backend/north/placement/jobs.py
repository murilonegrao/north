"""Placement job kinds for the worker (registered in north.jobs.registry; not a country)."""

from __future__ import annotations

from typing import Any

from north.jobs.registry import JobKind


def run_seed(ctx: Any, params: dict[str, Any]) -> dict[str, Any]:
    from north.placement.seed import import_seed, read_seed, seed_dir

    directory = seed_dir()
    ctx.log(f"reading {directory}")
    docs = read_seed(directory)
    with ctx.sessions() as s:
        result = import_seed(s, docs)
    ctx.log(f"passages added {result['passages_added']}, items added {result['items_added']}, "
            f"already present {result['items_present']}")
    for problem in result["problems"]:
        ctx.log(f"skipped {problem}")
    if result["problems"]:
        raise RuntimeError(f"{len(result['problems'])} seed entries failed the checks")
    return result


KINDS = [
    JobKind("placement.seed", "Import the placement seed bank",
            "Adds the items and passages of data/placement/seed that are not in the database "
            "yet, as approved, after the approval checks. Items already present are left "
            "alone.", run_seed, min_role="admin"),
]

SCHEDULES: list[Any] = []
