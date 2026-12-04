"""UN01: read pinned Decades source; never copy assets into a game or publish them."""
from hashlib import sha256
from struct import unpack_from
from urllib.error import HTTPError, URLError
from urllib.request import urlopen
from zlib import crc32
import json
import re
import time

from source_inventory import CANDIDATE, ROOT, SEVEN, git_blob, inspect_snapshot, require, source_json

REVISION = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
RAW = "https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/" + REVISION + "/"
BASE_PBS = "PBS/trainer_types.txt"
CT_PBS = "PBS/trainer_types_CTPBS.txt"
CREDITS = "Credits.txt"
PINS = {
    BASE_PBS: ("0e75d392fffef2ed73fba5e256f42d0dd1c13d03", 7826),
    CT_PBS: ("efe1085d4e5d8195bac3f3b8be1eb90ad41563ba", 84462),
    CREDITS: ("0c62eb9c112364b9589e9e64793b60397ff2faef", 76002),
    "Graphics/Characters/NPC_B1W1_Bianca.png": ("23bb82c1665696f95b78cb0f6ffa97263795affc", 4173),
    "Graphics/Characters/NPC_B1W1_Cheren.png": ("2eb324b808d0057e50fca08ab234e20a54b11a68", 4460),
    "Graphics/Trainers/UNOVAIAN_B1W1_BIANCA.png": ("3867665d8306cf8f3bb817af037edfd4c94c280e", 2378),
    "Graphics/Trainers/UNOVAIAN_B1W1_CHEREN.png": ("7ee882458e9cec4b6727796289e7933e6bf2ca09", 2371),
}
RIVALS = (
    ("Bianca", "Female", "UNOVAIAN_B1W1_BIANCA"),
    ("Cheren", "Male", "UNOVAIAN_B1W1_CHEREN"),
)


def pinned(path, raw):
    blob, length = PINS[path]
    require(len(raw) == length and git_blob(raw) == blob, "source mismatch: " + path)
    return raw


def fetch(path):
    _, size = PINS[path]
    for attempt in range(3):
        try:
            with urlopen(RAW + path, timeout=20) as response:
                require(response.geturl() == RAW + path, "unexpected source URL")
                return response.read(size + 1)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(attempt + 1)


def png_dimensions(raw, expected):
    require(raw.startswith(b"\x89PNG\r\n\x1a\n"), "missing PNG signature")
    pos, width, height, seen_payload = 8, 0, 0, False
    while pos + 12 <= len(raw):
        size = unpack_from(">I", raw, pos)[0]
        end = pos + 8 + size
        require(end + 4 <= len(raw), "truncated PNG chunk")
        kind, payload = raw[pos+4:pos+8], raw[pos+8:end]
        require(crc32(kind + payload) == unpack_from(">I", raw, end)[0], "invalid PNG CRC")
        if pos == 8:
            require(kind == b"IHDR" and size == 13, "invalid PNG header")
            width, height = unpack_from(">II", payload)
            require((width, height) == expected, "unexpected sprite dimensions")
        else:
            require(kind != b"IHDR", "duplicate PNG header")
        if kind == b"IDAT":
            seen_payload |= bool(payload)
        if kind == b"IEND":
            require(not payload and end + 4 == len(raw) and seen_payload, "invalid PNG ending")
            return width, height
        pos = end + 4
    raise ValueError("missing PNG end")


def trainer_sections(raw):
    blocks = {}
    name = None
    for line in raw.decode("utf-8-sig").splitlines():
        line = line.strip()
        match = re.fullmatch(r"\[([A-Za-z0-9_]+)\]", line)
        if match:
            name = match[1]
            require(name not in blocks, "duplicate trainer type: " + name)
            blocks[name] = {}
        elif name and "=" in line and not line.startswith("#"):
            key, val = map(str.strip, line.split("=", 1))
            if key in ("Name", "Gender"):
                require(key not in blocks[name], "duplicate trainer type field: " + name)
                blocks[name][key] = val
    return blocks


def inspect_donor(read=fetch):
    raw = {key: pinned(key, read(key)) for key in PINS}
    base, types = trainer_sections(raw[BASE_PBS]), trainer_sections(raw[CT_PBS])
    credits = raw[CREDITS]
    require(b"Gen 5 Characters in Gen 4 OW style by DiegoWT" in credits
            and b"BW VS rips came from Barubary" in credits, "expected upstream credits disappeared")
    result = {}
    for name, gender, ident in RIVALS:
        require(ident not in base and types.get(ident) == {
            "Name": "Unovaian Pokemon Trainer", "Gender": gender
        }, "BW1 trainer type was not resolved from CTPBS: " + ident)
        overworld = "Graphics/Characters/NPC_B1W1_" + name + ".png"
        portrait = "Graphics/Trainers/" + ident + ".png"
        dimensions = png_dimensions(raw[overworld], (256, 256))
        battle = png_dimensions(raw[portrait], (160, 160))
        result[name] = {"trainer_type": ident, "trainer_pbs": CT_PBS,
                        "walk_sheet": dimensions, "walk_frame_grid": [4, 4], "walk_frame": [64, 64], "portrait": battle}
    return {"donor_revision": REVISION, "rivals": result,
            "files": {key: {"git_blob": PINS[key][0], "sha256": sha256(raw[key]).hexdigest()} for key in PINS},
            "license_status": "PER_FILE_REUSE_NOT_CLEARED_NO_REDISTRIBUTION",
            "juniper_bw1_verified": False, "can_install": False, "native_tests_added": 0, "campaign_phases_unlocked": 0}


def verify_lab_anchor():
    baseline = inspect_snapshot()
    maps = {row["symbol"]: row["id"] for row in source_json((ROOT / CANDIDATE).read_bytes())["maps"]}
    require([maps[symbol] for symbol in SEVEN] == list(range(4000, 4007)),
            "existing opening or Nuvema 4002 moved")
    require(baseline["castle_reference_id"] == 4040 and baseline["can_install"] is False,
            "reference-only castle gate changed")
    return baseline


if __name__ == "__main__":
    report = inspect_donor()
    report["lab_baseline"] = verify_lab_anchor()
    print("UNOVA_UN01_BW1_RIVAL_SOURCE_ONLY", json.dumps(report, sort_keys=True))
