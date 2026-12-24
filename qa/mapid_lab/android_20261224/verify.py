"""Verify the published Android source revision without loading Ruby or game data."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
MODULES = SRC / "Data" / "blue-paldea-integrated-qa"
ROW = re.compile(r"\[(\d{6}),(\d+),(\d+),:(\w+),(\d+),")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify():
    manifest = json.loads((HERE / "sha256.json").read_text(encoding="utf-8"))
    actual = {}
    for f in SRC.rglob("*"):
        require(not f.is_symlink(), f"Unexpected symlink: {f}")
        if not f.is_file():
            continue
        require(f.suffix == ".rb", f"Unexpected file: {f}")
        raw = f.read_bytes()
        raw.decode("utf-8-sig")
        actual[f.relative_to(SRC).as_posix()] = sha256(raw).hexdigest()
    diff = sorted(k for k in actual.keys() | manifest.keys() if actual.get(k) != manifest.get(k))
    require(not diff and len(actual) == 263, f"Source drift: {diff}")

    def read(name):
        return (MODULES / (name + ".rb")).read_text(encoding="utf-8-sig")

    original = ROW.findall(read("PaldeaL6TwoPilotQA"))
    extension = ROW.findall(read("PaldeaL6RowsV15"))
    require((len(original), len(extension)) == (8, 180), "Unexpected V15 table sizes")
    rows = original + extension
    pins = {r[0] for r in rows}
    maps = Counter(r[1] for r in rows)
    slots = {(r[1], r[2]) for r in rows}
    require(len(pins) == len(slots) == 188 and len(maps) == 25, "Pin, map or event count")
    require(sum(int(r[4]) for r in rows) == 243, "Item quantities")
    pilots = {(r[0], r[3], r[4]) for r in original}
    require({("220981", "DIREHIT", "1"), ("219226", "FRESHWATER", "3")} <= pilots, "Pilots")
    tms = [r[3] for r in rows if re.fullmatch(r"TM\d+", r[3])]
    require((len(tms), len(set(tms))) == (25, 23), "TM counts")
    aliases = read("PaldeaL6ConsumableAliasesV14")
    names = set(re.findall(r'^\s*(\w+): \["[a-f0-9]{64}",\d+\]', aliases, re.M)) | {"PPUP"}
    regional = [r[3][len("PALDEA_L6_"):] for r in rows if r[3].startswith("PALDEA_L6_")]
    require(len(names) == 29 and set(regional) <= names, "Unknown regional item")
    require(len(regional) == 12 and len(set(regional)) == 10, "Regional item counts")
    print(f"{len(actual)} sources verified. {len(pins)} pins, {len(maps)} maps, 243 units.")
    print("V15:", " ".join(f"{k}={v}" for k, v in sorted(maps.items())))


if __name__ == "__main__":
    verify()
