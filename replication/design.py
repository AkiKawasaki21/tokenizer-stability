"""Deterministic paired sampling. Prepared records never enter published output."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from itertools import permutations
import json
from random import Random

from .prepare import RESULTS, PANELS, ROLES, data_dir

DIRECTIONS = tuple(permutations(range(3), 2))
POLICIES = dict(relaxed=(True, 0), tight=(False, 0), guard5=(True, 5))


@lru_cache(maxsize=1)
def pools(panel):
    data = {}
    for b in json.loads((RESULTS / "inventory.json").read_text())["banks"]:
        if b["panel"] != panel:
            continue
        raw = (data_dir() / "prepared" / b["file"]).read_bytes()
        if len(raw) != b["windows"] * 132 or sha256(raw).hexdigest() != b["sha256"]:
            raise ValueError("Altered input bank " + b["file"])
        data.setdefault((b["label"], b["role"]), []).append(
            [raw[i:i+132] for i in range(0, len(raw), 132)])
    return data


@dataclass
class Draw:
    panel: str
    index: int
    seed: int
    donor: int
    receiver: int
    selected: dict

    def key(self):
        labels = PANELS[self.panel].split()
        return dict(panel=self.panel, draw=self.index, seed=self.seed,
                    donor=labels[self.donor], receiver=labels[self.receiver])

    def describe(self):
        rows = []
        for (label, role), values in self.selected.items():
            n = 360 if role == "test" else 900
            rows.append(dict(**self.key(), label=label, role=role,
                             groups=len({r[:5] for r in values[:n]}),
                             windows=n, digest=sha256(b"".join(values)).hexdigest()))
        return rows

    def samples(self, role, small=False):
        n = 90 if small else 900
        k = n // 2
        order = [self.donor] + [i for i in range(3) if i != self.donor]
        blocks = [[r[5:] for r in self.selected[label, role]] for label in PANELS[self.panel].split()]
        # A nested small donor keeps 45 rows outside the full 450-row removal.
        # Starting the retained block on an odd index balances two interleaved banks.
        donor = blocks[self.donor]
        front = donor[:45] + donor[451:496] if small else donor[:n]
        a = front + [x for i in order[1:] for x in blocks[i][:n]]
        p = blocks[self.donor][900:900+k] + a[k:]
        s = blocks[self.receiver][900:900+k] + a[k:]
        return a, p, s

    def test(self):
        return [r[5:] for label in PANELS[self.panel].split() for r in self.selected[label, "test"]]


def draw(panel, index):
    seed = 410000 + list(PANELS).index(panel) * 1000 + index
    rng = Random(seed)
    data = pools(panel)
    selected = {}
    for label in PANELS[panel].split():
        for role in ROLES:
            banks = data[label, role]
            size = 360 if role == "test" else 1350
            samples = [rng.sample(bank, size // len(banks)) for bank in banks]
            values = [bytes([j]) + row for group in zip(*samples) for j, row in enumerate(group)]
            if len(values) != size:
                raise ValueError("Uneven source allocation")
            selected[label, role] = values
    if len({r[5:] for rows in selected.values() for r in rows}) != 3 * (2 * 1350 + 360):
        raise ValueError("Cross-bank overlap")
    return Draw(panel, index, seed, *DIRECTIONS[index % 6], selected)
