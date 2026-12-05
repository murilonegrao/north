"""The weighted draw of a placement form (record 0011/S2).

Within one skill and band, an item's chance is weighted by ``1 / (1 + served)``, so new and
rarely shown items come up more often (a weighted random draw, not "least served first").
Items the browser says it has seen recently are drawn only when the band runs short.
Sampling without replacement uses the Efraimidis-Spirakis keys ``u ** (1 / weight)``, compared
through their logarithm: the power itself underflows to zero once an item was served often.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Collection, Sequence


def weight(served: float) -> float:
    return 1.0 / (1.0 + max(served, 0.0))


def weighted_sample[T](candidates: Sequence[T], k: int, served: Callable[[T], float],
                    rng: random.Random) -> list[T]:
    """k candidates without replacement (all of them when there are fewer)."""
    # 1 - random() is in (0, 1], so the logarithm is always defined.
    keyed = [(math.log(1.0 - rng.random()) / weight(served(c)), i)
             for i, c in enumerate(candidates)]
    keyed.sort(reverse=True)
    return [candidates[i] for _, i in keyed[:k]]


def draw[T](candidates: Sequence[T], k: int, served: Callable[[T], float],
         seen: Callable[[T], bool], rng: random.Random) -> list[T]:
    """Unseen candidates first; seen ones fill the gap when a band runs short."""
    fresh = [c for c in candidates if not seen(c)]
    picked = weighted_sample(fresh, k, served, rng)
    if len(picked) < k:
        old = [c for c in candidates if seen(c)]
        picked += weighted_sample(old, k - len(picked), served, rng)
    return picked


def is_seen(ids: Collection[str], avoid: Collection[str]) -> bool:
    return any(i in avoid for i in ids)
