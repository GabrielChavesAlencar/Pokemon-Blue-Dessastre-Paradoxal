"""Verify existing Kanto overworld cues for a private Android MapID workshop.

No acquisition, copy, conversion, redistribution, or native audio assertion.
Older exact owned receipts need not claim this additional audio scope.
"""
from hashlib import sha1
import re

MANIFEST = "Data/blue-kanto-music.txt"
LIMIT = 65_536
K06_NO_RULE = frozenset(("125", "126", "127", "128"))
PROBES = {
    "5": ("PALLET_TOWN", "1-06. Pallet Town.mp3"),
    "9": ("ROUTE_1", "1-13. Road to Viridian City - Leaving Pallet Town.mp3"),
    "10": ("VIRIDIAN_CITY", "1-15. Pewter City.mp3"),
    "18": ("ROUTE_2", "1-13. Road to Viridian City - Leaving Pallet Town.mp3"),
    "25": ("PEWTER_CITY", "1-15. Pewter City.mp3"),
    "56": ("ROUTE_5", "1-32. Road to Cerulean City - Leaving Mt. Moon.mp3"),
    "60": ("UNDERGROUND_TUNNEL", "1-13. Road to Viridian City - Leaving Pallet Town.mp3"),
    "61": ("ROUTE_6", "1-32. Road to Cerulean City - Leaving Mt. Moon.mp3"),
}


def need(ok, why):
    if not ok:
        raise ValueError("Kanto overworld music: " + why)


def active_relative_paths(raw, owned_mapping):
    """Return exact required existing BGM paths from the pinned 178-map scope."""
    need(type(raw) is bytes and 0 < len(raw) <= LIMIT, "invalid manifest size")
    need(type(owned_mapping) is dict and len(owned_mapping) == 182 and
         K06_NO_RULE <= owned_mapping.keys(), "wrong mounted 182-map registry")
    expected = {mid for sid, mid in owned_mapping.items() if sid not in K06_NO_RULE}
    lines = raw.decode("utf-8").splitlines()
    need(bool(lines) and re.fullmatch(r"BLUE_KANTO_MUSIC_V1\tKANTO\t[0-9a-f]{64}", lines[0]),
         "invalid manifest header")
    scope, cues = {}, {}
    for row in lines[1:]:
        cols = row.split("\t")
        if cols[0] == "SCOPE":
            need(len(cols) == 4 and re.fullmatch(r"[1-9][0-9]{0,2}", cols[1]) and
                 re.fullmatch(r"[A-Z0-9_]+", cols[2]) and cols[3] in ("0", "1"),
                 "invalid scope binding")
            mid = int(cols[1])
            need(mid in expected and mid not in scope, "foreign or repeated scope map")
            scope[mid] = (cols[2], cols[3])
        elif cols[0] == "MAP":
            need(len(cols) == 5 and re.fullmatch(r"[1-9][0-9]{0,2}", cols[1]) and
                 re.fullmatch(r"Kanto/[^/\\:\x00-\x1f]+\.mp3", cols[2]) and
                 re.fullmatch(r"[0-9]{1,3}", cols[3]) and 0 < int(cols[3]) <= 100 and
                 re.fullmatch(r"[0-9]{1,3}", cols[4]) and 50 <= int(cols[4]) <= 150,
                 "invalid map cue")
            mid = int(cols[1])
            need(mid not in cues, "duplicate map cue")
            cues[mid] = cols[2]
    need(len(expected) == 178 and scope.keys() == expected and
         len({row[0] for row in scope.values()}) == len(scope),
         "music scope does not match all 178 reviewed map identities")
    need(all(mid in scope and scope[mid][1] == "0" for mid in cues),
         "map cue targets unowned or preview terrain")
    for sid, (symbol, filename) in PROBES.items():
        mid = owned_mapping[sid]
        need(scope.get(mid) == (symbol, "0") and cues.get(mid) == "Kanto/" + filename,
             "expected named cue differs: " + symbol)
    return {"Audio/BGM/" + name for name in cues.values()}


def verify_existing_tracks(paths, catalog, read_existing):
    """Assert identity; do not put any missing or non-catalogued bytes in a build."""
    need(catalog.get("region") == "KANTO" and catalog.get("schema") == 1,
         "wrong existing audio catalog")
    proof = {}
    for row in catalog["files"]:
        path = row["game_path"]
        if path not in paths:
            continue
        size, blob = row["bytes"], row["git_blob_sha"]
        need(path not in proof and row["kind"] == "BGM" and
             path == "Audio/BGM/Kanto/" + row["filename"] and
             type(size) is int and 0 < size <= 32_000_000 and
             re.fullmatch(r"[0-9a-f]{40}", blob), "unreviewed or repeated audio path")
        proof[path] = size, blob
    need(proof.keys() == paths, "map cue points outside the existing catalog")
    records = {}
    from hashlib import sha256
    for path, (size, blob) in sorted(proof.items()):
        raw = read_existing(path, exact_size=size)
        need(type(raw) is bytes and len(raw) == size, "missing or wrong-size audio: " + path)
        git = sha1(f"blob {size}\0".encode("ascii"))
        git.update(raw)
        need(git.hexdigest() == blob, "incorrect recorded audio: " + path)
        records[path] = {"size": size, "sha256": sha256(raw).hexdigest()}
    return records
