"""Bounded, hash-pinned public inputs. Never write text samples into results."""
from __future__ import annotations
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import tarfile
import tempfile
import urllib.request

SOURCES = json.loads(Path(__file__).with_name("sources.json").read_text())
CAP = 30_000_000_000
WIDTH = 128
SUITES = {
    "natural": ("en", "de", "fr"),
    "programs": ("cpp", "java", "python"),
    "english": ("austen", "darwin", "federalist"),
}
SCOPE = {
    "cpp": ("protobuf-25.3/src/google/protobuf/", ".cc"),
    "java": ("protobuf-25.3/java/core/src/main/java/com/google/protobuf/", ".java"),
    "python": ("protobuf-25.3/python/google/protobuf/", ".py"),
}


def data_dir() -> Path:
    if not os.environ.get("DATA_DIR"):
        raise SystemExit("Set DATA_DIR to a dedicated local data directory first.")
    return Path(os.environ["DATA_DIR"]).expanduser()


def verified(path: Path, item: dict) -> bool:
    if not path.is_file() or path.stat().st_size != item["size"]:
        return False
    with path.open("rb") as fh:
        digest = sha256()
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest() == item["sha256"]


def fetch(manifest: dict = SOURCES) -> None:
    """Download only the manifest; never extract an archive or run remote code."""
    root = data_dir()
    root.mkdir(exist_ok=True, parents=True)
    if sum(v["size"] for v in manifest.values()) > CAP:
        raise ValueError("Manifest would exceed data cap")
    for name, item in manifest.items():
        dst = root / name
        if verified(dst, item):
            print("verified", name)
            continue
        if dst.exists() or dst.is_symlink():
            raise ValueError(f"Unverified existing file: {dst}; move it aside, then retry")
        used = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
        if used + item["size"] > CAP:
            raise ValueError("DATA_DIR would exceed the 30 GB cap")
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as out:
            tmp = Path(out.name)
            try:
                with urllib.request.urlopen(item["url"], timeout=120) as response:
                    while chunk := response.read(1 << 20):
                        if out.tell() + len(chunk) > item["size"]:
                            raise ValueError(f"Unexpected size for {name}: upstream changed")
                        out.write(chunk)
                out.flush()
                if not verified(tmp, item):
                    raise ValueError(f"Checksum mismatch for {name}: upstream changed")
                tmp.replace(dst)
                print("downloaded", name)
            finally:
                tmp.unlink(missing_ok=True)


def input_file(name: str) -> Path:
    p = data_dir() / name
    if not verified(p, SOURCES[name]):
        raise ValueError(f"Missing or changed {p}; use the fetch command")
    return p


def windows(texts: Iterable[str]) -> list[bytes]:
    """Nonoverlapping, normalized byte windows. Reject broken UTF-8 and duplicates."""
    out = set()
    for text in texts:
        raw = " ".join(text.split()).encode("utf-8")
        for i in range(0, len(raw) - WIDTH + 1, WIDTH):
            block = raw[i:i + WIDTH]
            try:
                block.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if len(block.split()) >= 3:
                out.add(block)
    return sorted(out)


def books(name: str) -> list[bytes]:
    text = input_file(name).read_text(encoding="utf-8-sig")
    text = re.split(r"(?m)^\*\*\* START OF .*?$", text, maxsplit=1)[1]
    text, _ = re.split(r"(?m)^\*\*\* END OF .*?$", text, maxsplit=1)
    return windows(re.split(r"\n\s*\n", text))


def sources() -> dict[str, list[bytes]]:
    datasets = {}
    for language in SUITES["natural"]:
        with input_file(language).open(encoding="utf8") as stream:
            datasets[language] = windows(row[9:] for row in stream if row.startswith("# text = "))
    for name in SUITES["english"]:
        datasets[name] = books(name)
    with tarfile.open(input_file("protobuf.tar.gz"), mode="r:gz") as archive:
        members = archive.getmembers()
        for language, (prefix, suffix) in SCOPE.items():
            def code():
                for member in members:
                    if (member.isfile() and member.name.startswith(prefix)
                            and member.name.endswith(suffix) and member.size <= 2_000_000):
                        text = archive.extractfile(member).read().decode("utf-8", "replace")
                        # Discard file header comments, not the body of methods.
                        yield re.sub(r"\A(?:(?:\s*//|\s*#).*(?:\n|$))+", "", text)
            datasets[language] = windows(code())
    # Remove exact shared windows instead of allowing the same bytes across sources.
    result = {}
    for suite in SUITES.values():
        for key in suite:
            others = set().union(*(datasets[x] for x in suite if x != key))
            result[key] = [r for r in datasets[key] if r not in others]
    return result
