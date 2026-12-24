"""Original compact byte-pair trainer. Only project-generated pairs are trained.

Rows are independent, byte-exact records. A one-space pretokenizer attaches a
space to the following non-space string. Stage two can relax that restriction.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from heapq import heappush, heappop, heapify
from random import Random
import re

Pair = tuple[bytes, bytes]
Row = tuple[bytes, ...]
ALPHABET = tuple(bytes((i,)) for i in range(256))


@dataclass(frozen=True)
class Policy:
    relaxed: bool = True
    minimum: int = 2
    top: int = 1
    support: int = 0
    cap: int = 4


def bridge(pair: Pair) -> bool:
    """A rule *produces* at least two space-separated runs, not just a leading space."""
    return len((pair[0] + pair[1]).split()) >= 2


def byte_rows(records: list[bytes]) -> list[Row]:
    return [tuple(ALPHABET[b] for b in record) for record in records]


def fit(rows: list[Row], budget: int, policy: Policy, seed: int) -> tuple[list[Pair], list[int]]:
    """Maintain a lazy heap over occurrence counts; break ties lexicographically.

    Adjacent-pair counts include overlaps. Actual replacements are simultaneous
    non-overlapping left-to-right matches. The index is rebuilt for each stage.
    """
    if budget < 0 or policy.minimum < 1 or policy.top < 1 or policy.cap < 1:
        raise ValueError("invalid budget or policy")
    rng = Random(seed)
    items, ids, left, right = [], [], [], []
    positions = defaultdict(set)
    for rid, row in enumerate(rows):
        base = len(items)
        items.extend(row)
        ids.extend([rid] * len(row))
        left.extend([-1] + list(range(base, base + len(row) - 1)) if row else [])
        right.extend(list(range(base + 1, base + len(row))) + [-1] if row else [])
        for i, p in enumerate(zip(row, row[1:]), base):
            positions[p].add(i)
    def allowed(p):
        if not policy.relaxed:
            return b" " not in p[1]
        return len((p[0] + p[1]).split()) <= policy.cap

    heap = [(-len(s), p) for p, s in positions.items()
            if len(s) >= policy.minimum and allowed(p)]
    heapify(heap)
    rules, counts = [], []
    for _ in range(budget):
        options = {}
        while heap and len(options) < policy.top:
            neg, p = heappop(heap)
            if p in options or -neg != len(positions[p]):
                continue
            if policy.support and bridge(p) and len({ids[i] for i in positions[p]}) < policy.support:
                continue
            options[p] = neg
        if not options:
            break
        pair = next(iter(options)) if policy.top == 1 else rng.choice(list(options))
        counts.append(-options.pop(pair))
        for p, neg in options.items():
            heappush(heap, (neg, p))
        rules.append(pair)
        merged = pair[0] + pair[1]
        changed = set()
        for i in sorted(positions[pair]):
            if i not in positions[pair]:
                continue
            j, h = right[i], left[i]
            k = right[j]
            positions[pair].remove(i)
            if h >= 0:
                old = (items[h], items[i])
                new = (items[h], merged)
                positions[old].remove(h)
                positions[new].add(h)
                changed.update((old, new))
            if k >= 0:
                old = (items[j], items[k])
                new = (merged, items[k])
                positions[old].remove(j)
                positions[new].add(i)
                changed.update((old, new))
                left[k] = i
            right[i] = k
            items[i] = merged
        for p in changed:
            size = len(positions[p])
            if size >= policy.minimum and allowed(p):
                heappush(heap, (-size, p))
    return rules, counts


def encode(row: Row, ranks: dict[Pair, int]) -> Row:
    """Replay rules by rank using a local adjacency queue; never consult counts."""
    if len(row) < 2:
        return row
    values, n = list(row), len(row)
    left, right = list(range(-1, n - 1)), list(range(1, n)) + [-1]
    queue = []
    def propose(i):
        if i < 0 or right[i] < 0:
            return
        p = (values[i], values[right[i]])
        if p in ranks:
            heappush(queue, (ranks[p], i, right[i], p))
    for i in range(n - 1):
        propose(i)
    while queue:
        _, i, j, p = heappop(queue)
        if right[i] != j or values[i] != p[0] or values[j] != p[1]:
            continue
        values[i] += values[j]
        values[j] = b""
        right[i] = right[j]
        right[j] = -1
        if right[i] >= 0:
            left[right[i]] = i
        propose(left[i])
        propose(i)
    return tuple(v for v in values if v)


def prefix_encode(records: list[bytes], rules: list[Pair]) -> list[Row]:
    """Encode the frozen subword prefix separately within each pretoken."""
    ranks = {p: rank for rank, p in enumerate(rules)}
    cache = {}
    output = []
    for text in records:
        row = []
        for word in re.findall(rb" ?[^ ]+| ", text):
            if word not in cache:
                cache[word] = encode(tuple(ALPHABET[b] for b in word), ranks)
            row.extend(cache[word])
        output.append(tuple(row))
    return output


def bpt(test_rows: list[Row], rules: list[Pair]) -> float:
    ranks = {p: rank for rank, p in enumerate(rules)}
    num = sum(len(v) for row in test_rows for v in row)
    den = sum(len(encode(row, ranks)) for row in test_rows)
    return num / den
