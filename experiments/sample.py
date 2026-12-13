"""Seeded round-robin samples so a short trial is not the first rows of a file."""
from __future__ import annotations

import random


def stratified_sample(items, limit, key_fn, seed: int, preferred=()) -> list:
    """Take ``limit`` items, rotating through strata.

    A limit of 0 or None, or a limit that covers the whole list, returns the
    original order. Within a stratum the order is shuffled with ``seed``.
    """
    rows = list(items)
    if not limit or limit <= 0 or limit >= len(rows):
        return rows
    buckets = {}
    for item in rows:
        buckets.setdefault(str(key_fn(item)), []).append(item)
    rng = random.Random(seed)
    for key in buckets:
        rng.shuffle(buckets[key])
    order = [key for key in preferred if key in buckets]
    order.extend(sorted(key for key in buckets if key not in order))
    picked = []
    while len(picked) < limit:
        progress = False
        for key in order:
            if buckets[key] and len(picked) < limit:
                picked.append(buckets[key].pop(0))
                progress = True
        if not progress:
            break
    return picked
