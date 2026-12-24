"""Verify all sources and partition entire groups before windowing."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
import argparse
import json
import re
import tarfile
import zipfile

from superword_leak.data import data_dir, fetch, verified, windows

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results" / "replication"
PANELS = dict(lang1="es it pt", lang2="nl sv fi", code1="cpp java python",
              code2="cpp java python", books1="dickens twain doyle",
              books2="hardy wells eliot")
ROLES = ("anchor", "base", "test")
EXCLUDED = re.compile(
    r"(^|[/_.-])(test(s|ing|data|suite|util|utils|kit|s?upport)?|unittests?|mock(s)?|"
    r"bench(marks?)?|perf|examples?|samples?|demos?|third[_-]?party|vendor(ed)?|"
    r"extern(al)?|generat(ed|or|ors)|gen|build|fixtures?|docs?|fuzz(er|ing)?|"
    r"proto|protobuf|pb2?|grpc_pb2|migrations)([/_.-]|$)", re.I)
HEADER = re.compile(r"\A(?:\s*(?:(?://|#)[^\n]*\n|/\*.*?\*/))+", re.S)
GENERATED = re.compile(r"automatically generated|auto[- ]?generated|do not edit|"
                       r"generated (?:by|using)|machine-generated", re.I)
DAY = re.compile(r"/ep-(\d\d-\d\d-\d\d)(?:-|\.)")


def digest(value):
    return sha256(value.encode()).digest()


def read_manifest():
    return json.loads((HERE / "sources.json").read_text())


def include(path, meta):
    root = meta["prefix"]
    if root != "." and not path.startswith(root + "/"):
        return False
    lang = meta["label"]
    if lang == "java" and root == "." and "/src/main/java/" not in path:
        return False
    return (path.endswith(dict(cpp=(".cc", ".cpp"), java=".java", python=".py")[lang])
            and not EXCLUDED.search(path) and
            not re.search(r"(?:Test|Tests|Mock|Benchmark|Example|Spec)\.java$", path))


def code(path, meta):
    with tarfile.open(path, "r:gz") as archive:
        for item in archive:
            name = item.name.partition("/")[2]
            if not (item.isfile() and item.size <= 2_000_000 and include(name, meta)):
                continue
            group = meta["repo"] + "/" + name
            role = "test" if meta["role"] == "test" else ROLES[digest(group)[0] % 2]
            text = archive.extractfile(item).read().decode("utf-8-sig", "replace")
            if not GENERATED.search(text[:1500]):
                yield role, group, windows([HEADER.sub("", text)])


def book(path, meta):
    text = path.read_text(encoding="utf-8-sig")
    text = re.split(r"(?m)^\*\*\* START OF .*?$", text, maxsplit=1)[1]
    text, _ = re.split(r"(?m)^\*\*\* END OF .*?$", text, maxsplit=1)
    yield meta["role"], path.stem, windows(re.split(r"\n\s*\n", text))


def dates(paths):
    """Take six mutually exclusive sets of 24 sitting dates across all translations."""
    available = []
    for path in paths:
        with zipfile.ZipFile(path) as z:
            available.append({m[1] for name in z.namelist() if (m := DAY.search(name))})
    ordered = sorted(set.intersection(*available), key=digest)
    if len(ordered) < 144:
        raise ValueError("Insufficient common sitting dates")
    return {day: ("lang" + str(i // 72 + 1), ROLES[(i // 24) % 3])
            for i, day in enumerate(ordered[:144])}


def sittings(path, meta, split):
    with zipfile.ZipFile(path) as z:
        files = defaultdict(list)
        for name in z.namelist():
            m = DAY.search(name)
            if m and m[1] in split and split[m[1]][0] == meta["panel"] and name.endswith(".xml"):
                files[m[1]].append(name)
        for date, names in sorted(files.items()):
            rows = windows("".join(s.itertext()) for name in names
                           for s in ElementTree.fromstring(z.read(name)).iter("s"))
            yield split[date][1], date, sorted(rows, key=lambda r: sha256(r).digest())[:512]


def prepare(manifest):
    root = data_dir()
    for name, meta in manifest.items():
        if not verified(root / name, meta):
            raise ValueError("Missing or changed input " + name)
    split = dates(root / n for n in manifest if n.endswith(".zip"))
    dest = root / "prepared"
    dest.mkdir(exist_ok=True)
    banks = defaultdict(dict)
    duplicates = set()
    seen = set()
    for name, meta in sorted(manifest.items()):
        panel, label = meta["panel"], meta["label"]
        path = root / name
        if panel.startswith("lang"):
            groups = sittings(path, meta, split)
        else:
            groups = (book if panel.startswith("books") else code)(path, meta)
        for role, group, rows in groups:
            bank = banks[panel, label, role, name]
            for row in rows:
                if row in seen:
                    duplicates.add(row)
                seen.add(row)
                bank[row] = group
    del seen
    info = []
    for (panel, label, role, name), bank in sorted(banks.items()):
        holding = [row for row in sorted(bank) if row not in duplicates]
        groups = sorted({bank[row] for row in holding})
        ids = {g: i.to_bytes(4, "big") for i, g in enumerate(groups)}
        binary = b"".join(ids[bank[r]] + r for r in holding)
        key = f"{panel}-{label}-{role}-{name}.bin"
        (dest / key).write_bytes(binary)
        info.append(dict(panel=panel, label=label, role=role, source=name,
                         file=key, groups=len(groups), windows=len(holding),
                         excluded=len(bank)-len(holding), sha256=sha256(binary).hexdigest(),
                         group_digest=sha256("\n".join(groups).encode()).hexdigest()))
        print(key, len(groups), len(holding))
    counts = Counter((b["panel"], b["label"], b["role"]) for b in info)
    for panel, labels in PANELS.items():
        for label in labels.split():
            for role in ROLES:
                expected = 1 + int(role != "test" and (panel.startswith("code") or
                                   (role == "base" and panel.startswith("books"))))
                if counts[panel, label, role] != expected:
                    raise ValueError((panel, label, role))
    for b in info:
        k = counts[b["panel"], b["label"], b["role"]]
        if b["windows"] < (360 if b["role"] == "test" else 1350) // k:
            raise ValueError("Too few rows " + b["file"])
    return dict(banks=info, days=split, shared_values=len(duplicates))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--record", action="store_true", help="Write a new reference inventory")
    args = parser.parse_args()
    manifest = read_manifest()
    if args.fetch:
        fetch(manifest)
    payload = json.dumps(prepare(manifest), sort_keys=True, indent=2) + "\n"
    path = RESULTS / "inventory.json"
    if args.record:
        path.write_text(payload)
    elif payload != path.read_text():
        raise ValueError("Prepared pools differ from the frozen inventory")


if __name__ == "__main__":
    main()
