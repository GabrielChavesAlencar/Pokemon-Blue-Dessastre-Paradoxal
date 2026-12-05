"""Propose only authenticated Sinnoh donor map ambience, after the opening lot.

This auditable second lot is opt-in for a later installer transaction. No I/O
writes, game launch, download, save access, asset exports or battle overrides.
"""
from collections.abc import Mapping
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
import json
import re

from scripts.mapid_windows.deployment import all_parents, need
from scripts.mapid_windows.sinnoh_opening_bgm import (
    EVENT_CLASSES, INDEX, MEMBER_LIMIT, ZIP_LIMIT, ZIP_SHA256, is_audio_record,
    map_path, track_path,
)
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, loads

RECEIPT = Path(__file__).with_name("sinnoh_followup_bgm.receipt.json")
RECEIPT_SHA256 = "85c3c843f10dfcd7493622ac89b7acb9d4ad30b7d2889e880a37bd27cfedfa54"
SCOPE = "SINNOH_FOLLOWUP_BGM_AUTHENTICATED_SOURCE_ONLY"
DONOR = "Sinnoh Maps/"
PREFIX = "BlueLab_Sinnoh2_"
CUE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _().!&'-]{0,95}\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
REUSE = {
    "DPPT 008 Route 201.ogg": track_path("Route201"),
    "DPPT 008 Route 201_n.ogg": track_path("Route201", "_n"),
    "DPPT 009 Lake.ogg": track_path("Lake"),
}


def digest(raw):
    return sha256(raw).hexdigest()


def audio_dest(name):
    need(name.endswith(".ogg") and CUE.fullmatch(name[:-4]),
         "Sinnoh followup: unsafe cue name")
    return REUSE.get(name, f"Audio/BGM/{PREFIX}{name}")


def safe_file(path):
    return all_parents(Path(path)).read_bytes()


def policy():
    raw = safe_file(RECEIPT).replace(b"\r\n", b"\n")
    need(len(raw) < 300_000 and digest(raw) == RECEIPT_SHA256,
         "Sinnoh followup: staging receipt digest differs")
    doc = json.loads(raw)
    need(doc.get("scope") == SCOPE and doc["source_archive_sha256"] == ZIP_SHA256 and
         doc["installed_sinnoh_map_count"] == 144,
         "Sinnoh followup: receipt scope mismatch")
    rows = doc["eligible"]
    omitted = doc["protected_or_unresolved"]
    ids = {row["mapid"] for row in rows}
    protected = {row["mapid"] for row in omitted}
    need(len(rows) == len(ids) == doc["eligible_map_count"] and
         len(omitted) == len(protected) and not ids & protected and
         ids | protected == set(range(3010,3144)),
         "Sinnoh followup: incomplete, overlapping, or opening MapID scope")
    for row in rows:
        need(type(row["source_mapid"]) is int and row["source_mapid"] > 0 and
             HASH.fullmatch(row["source_map_sha256"]) and
             type(row["volume"]) is int and 1 <= row["volume"] <= 100 and
             type(row["pitch"]) is int and 50 <= row["pitch"] <= 150 and
             CUE.fullmatch(row["cue"]) and row["day"] == row["cue"] + ".ogg" and
             row["night"] in (None, row["cue"] + "_n.ogg"),
             "Sinnoh followup: invalid donor map audio contract")
    names = {row[k] for row in rows for k in ("day", "night") if row[k]}
    need(names == doc["tracks"].keys() and len(names) == len({n.casefold() for n in names}),
         "Sinnoh followup: cue inventory mismatch or case alias")
    for name, item in doc["tracks"].items():
        need(audio_dest(name) == item["destination_path"] and HASH.fullmatch(item["sha256"]) and
             type(item["bytes"]) is int and 24 <= item["bytes"] <= MEMBER_LIMIT and
             item["ffmpeg_full_decode"] is True,
             "Sinnoh followup: expected exact, decoded Vorbis source member")
    return doc


def zip_bytes(archive):
    path = all_parents(Path(archive))
    need(path.is_file(), "Sinnoh followup: staged original ZIP unavailable")
    with path.open("rb") as stream:
        raw = stream.read(ZIP_LIMIT + 1)
    need(len(raw) <= ZIP_LIMIT and digest(raw) == ZIP_SHA256,
         "Sinnoh followup: original archive bytes differ")
    return raw


def members(z):
    index = {}
    for item in z.infolist():
        index.setdefault(item.filename.casefold(), []).append(item)
    return index


def one_member(z, lookup, name, max_bytes):
    rows = lookup.get(name.casefold(), [])
    need(len(rows) == 1, "Sinnoh followup: missing or ambiguous archive member " + name)
    item, = rows
    kind = (item.external_attr >> 16) & 0o170000
    need(item.filename == name and not item.is_dir() and kind in (0, 0o100000) and
         not item.flag_bits & 1 and 0 < item.file_size <= max_bytes,
         "Sinnoh followup: unsafe archive member " + name)
    with z.open(item) as stream:
        raw = stream.read(max_bytes + 1)
    need(len(raw) == item.file_size, "Sinnoh followup: bad member length " + name)
    return raw


def verify_map_owner(index, mid, label):
    row = index.get(mid)
    need(isinstance(row, RubyObject) and row.name == "RPG::MapInfo" and
         row.attrs["@name"].decode("utf-8").strip() == label.strip(),
         f"Sinnoh followup: map owner/title drifted {mid}")


def source_fields(world, row):
    a = world.attrs
    cue = a["@bgm"]
    need(world.name == "RPG::Map" and a["@autoplay_bgm"] is True and
         is_audio_record(cue) and cue.attrs == {"@name": row["cue"].encode("ascii"),
         "@volume": row["volume"], "@pitch": row["pitch"]},
         f"Sinnoh followup: source class or audio settings changed for {row['mapid']}")


def make_map(world, row, stem):
    a = world.attrs
    prior = a["@bgm"]
    need(world.name == "RPG::Map" and a["@autoplay_bgm"] is False and
         is_audio_record(prior) and prior.attrs["@name"] == b"",
         f"Sinnoh followup: refuses to replace existing map music {row['mapid']}")
    new = deepcopy(world)
    new.attrs.update({"@autoplay_bgm": True, "@bgm": RubyObject("RPG::AudioFile", {
        "@name": stem.encode("ascii"), "@volume": row["volume"], "@pitch": row["pitch"],
    })})
    raw = serialize(new, EVENT_CLASSES)
    witness = loads(raw)
    witness.attrs.update({"@autoplay_bgm": False, "@bgm": prior})
    need(witness == world, f"Sinnoh followup: altered non-BGM map data {row['mapid']}")
    return raw


def proposal(game, archive, *, overlays=None):
    """Return a pure Map/BGM byte delta; first-lot matching files are read only.

    Mount the first lot before applying this proposal, or give its pending
    overlays. If any exact source, identity or destination guard fails,
    return no partial proposal and leave the caller's files unchanged.
    """
    root = all_parents(Path(game).absolute())
    bgm_folder = all_parents(root / "Audio" / "BGM")
    need(root.is_dir() and bgm_folder.is_dir(), "Sinnoh followup: runtime not present")
    doc = policy()
    overlays = {} if overlays is None else overlays
    need(isinstance(overlays, Mapping), "Sinnoh followup: invalid overlay collection")
    paths = {p.name.casefold() for p in bgm_folder.iterdir()}
    paths.update(PurePosixPath(p).name.casefold() for p in overlays if p.casefold().startswith("audio/bgm/"))
    stems = {PurePosixPath(p).stem for p in paths}

    def effective(rel):
        return overlays[rel] if rel in overlays else safe_file(root / rel)

    native_index = loads(effective(INDEX))
    need(type(native_index) is dict and set(range(3000,3144)).issubset(native_index),
         "Sinnoh followup: installed Sinnoh registry is incomplete")
    output = {}
    observed = {}
    with ZipFile(BytesIO(zip_bytes(archive))) as z:
        lookup = members(z)
        donor_index = loads(one_member(z, lookup, DONOR + INDEX, 2_000_000))
        need(type(donor_index) is dict, "Sinnoh followup: invalid donor map index")
        for row in doc["eligible"]:
            mid, sid = row["mapid"], row["source_mapid"]
            verify_map_owner(native_index, mid, row["label"])
            verify_map_owner(donor_index, sid, row["label"])
            raw = one_member(z, lookup, DONOR + f"Data/Map{sid:03}.rxdata", 2_000_000)
            need(digest(raw) == row["source_map_sha256"],
                 f"Sinnoh followup: exact donor map bytes differ {mid}")
            source_fields(loads(raw), row)
            stem = PurePosixPath(audio_dest(row["day"])).stem
            rel = map_path(mid)
            output[rel] = make_map(loads(effective(rel)), row, stem)
            observed[str(mid)] = {"stem": stem, "volume": row["volume"], "pitch": row["pitch"]}
        for name, row in doc["tracks"].items():
            raw = one_member(z, lookup, DONOR + "Audio/BGM/" + name, MEMBER_LIMIT)
            need(len(raw) == row["bytes"] and digest(raw) == row["sha256"] and
                 raw.startswith(b"OggS") and b"\x01vorbis" in raw[:4096],
                 "Sinnoh followup: exact Vorbis bytes differ " + name)
            dest = audio_dest(name)
            stem = PurePosixPath(dest).stem.casefold()
            if name in REUSE:
                need(effective(dest) == raw and
                     not ({p for p in paths if PurePosixPath(p).stem == stem} -
                          {PurePosixPath(dest).name.casefold()}),
                     "Sinnoh followup: first-lot media differs or is shadowed " + name)
            else:
                need(stem not in stems and dest not in output,
                     "Sinnoh followup: refuses to replace/shadow runtime music " + name)
                output[dest] = raw

    return output, {"scope": SCOPE, "map_bgm": observed,
                    "track_sha256": {audio_dest(n): t["sha256"] for n,t in doc["tracks"].items()},
                    "existing_media_reused": sorted(REUSE.keys() & doc["tracks"].keys()),
                    "new_audio_bytes": sum(len(raw) for path, raw in output.items() if path.startswith("Audio/")),
                    "native_playback_verified": False}


def verify_compiled(game, proof):
    """Audit only the proposed map music/media after native build compilation."""
    doc = policy()
    root = all_parents(Path(game).absolute())
    wanted_maps = {str(r["mapid"]): {"stem": PurePosixPath(audio_dest(r["day"])).stem,
                   "volume": r["volume"], "pitch": r["pitch"]} for r in doc["eligible"]}
    tracks = {audio_dest(n): t["sha256"] for n,t in doc["tracks"].items()}
    need(proof["scope"] == SCOPE and proof["map_bgm"] == wanted_maps and proof["track_sha256"] == tracks,
         "Sinnoh followup: compiled proof scope differs")
    for mid, record in wanted_maps.items():
        a = loads(safe_file(root / map_path(int(mid)))).attrs
        bgm = a["@bgm"]
        need(a["@autoplay_bgm"] is True and is_audio_record(bgm) and bgm.attrs ==
             {"@name": record["stem"].encode("ascii"), "@volume": record["volume"], "@pitch": record["pitch"]},
             f"Sinnoh followup: compiler did not preserve map music {mid}")
    for dest, expected in tracks.items():
        need(digest(safe_file(root / dest)) == expected,
             "Sinnoh followup: compiled runtime media mismatch " + dest)
    return True
