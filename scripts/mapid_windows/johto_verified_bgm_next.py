"""Detached follow-on coverage for exact Johto field music (no installed caller)."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re

from scripts.mapid_windows.deployment import all_parents, need
from scripts.mapid_windows.johto_verified_bgm import (
    MAPS as FIRST, SOURCE_CREDIT, SOURCE_COMPOSITION, acquire,
)
from server.ruby_marshal import loads, text

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = "data/regions/johto-mapid-field-bgm-next.json"
MANIFEST_SHA256 = "d2b4dec4c9954a45418058df5a2ab191e2946360ffd162885aa05ab7166fc7b1"
CREDITS = "Data/blue-mapid-johto-field-audio-next-credits.txt"
SILENCE_IDS = frozenset({1025})


def read_plan(raw):
    need(sha256(raw).hexdigest() == MANIFEST_SHA256, "unreviewed Johto cue manifest")
    plan = json.loads(raw)
    need(plan["schema"] == "blue-mapid-johto-bgm-next-v1", "bad Johto cue schema")
    rows = {int(mid): row for mid, row in plan["maps"].items()}
    status = lambda s: {mid for mid, row in rows.items() if row["status"] == s}
    active = status("verified_next")
    need(tuple(sorted(rows)) == tuple(range(1000, 1075)) and
         status("first_lot") == FIRST.keys() and status("intentional_silence") == SILENCE_IDS and
         rows[1025]["sequence"] == "SEQ_SILENCE_FIELD" and len(active) == 41 and
         len(status("pending_recording_variant")) == 11 and len(status("pending_identity")) == 16 and
         len(plan["tracks"]) == 15 and {rows[mid]["track"] for mid in active} == plan["tracks"].keys(),
         "Johto cue disposition count changed")
    for name, row in plan["tracks"].items():
        need(re.fullmatch(r"HGSS [0-9]{3} [\w .()'&-]+", name) and
             type(row["size"]) is int and 0 < row["size"] <= 8_000_000 and
             re.fullmatch(r"[0-9a-f]{64}", row["sha256"]), "invalid Johto audio source pin")
    need(all(rows[mid].get("track") is None for mid in rows.keys() - active),
         "an unproved or silent Johto map has a scheduled track")
    return rows, active, plan["tracks"]


def validated_cues(catalog, index, world_for, rows, active):
    by_id = {row["id"]: row for row in catalog["maps"]}
    need(len(by_id) == len(catalog["maps"]) == 74 and set(by_id) == set(range(1000, 1074)) and
         len({row["source_id"] for row in by_id.values()}) == 74 and
         all((r["source_id"], r["title"]) == (rows[mid]["source_id"], rows[mid]["title"])
             for mid, r in by_id.items()), "wrong Johto map projection")
    planned = {}
    for mid in sorted(active):
        need(mid not in FIRST and mid not in SILENCE_IDS, "unexpected override of an earlier or silent map")
        row, item = rows[mid], index.get(mid)
        need(item and item.name == "RPG::MapInfo" and text(item.attrs.get("@name")) ==
             "BlueLab_johto_" + row["title"], "wrong staged Johto music map ID")
        world = world_for(mid)
        need(world.name == "RPG::Map", "not a Johto terrain")
        cue = world.attrs.get("@bgm")
        if (world.attrs.get("@autoplay_bgm") is False and cue and
                cue.name == "RPG::AudioFile" and not text(cue.attrs.get("@name"))):
            planned[mid] = row["track"]
    return planned


def stage(game, scratch):
    """Return an isolated map_id -> (verified basename, volume) mapping only."""
    game, scratch = (all_parents(Path(p)).resolve(strict=True) for p in (game, scratch))
    need(game == ROOT / ".blue-work/kanto-mapid-reindexed-182" and
         scratch == ROOT.parent / "scratch" and ROOT.parent.name.startswith("recipe-"),
         "Johto audio continuation must stay in the isolated Windows recipe")
    rows, active, pins = read_plan((ROOT / MANIFEST_PATH).read_bytes())
    catalog = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_text(encoding="utf-8"))
    index = loads(all_parents(game / "Data/MapInfos.rxdata").read_bytes())
    world_for = lambda mid: loads(all_parents(game / f"Data/Map{mid:03d}.rxdata").read_bytes())
    planned = validated_cues(catalog, index, world_for, rows, active)
    files = sorted(set(planned.values()))
    def available(name):
        row = pins[name]
        return acquire(game, name, (row["size"], row["sha256"], True))
    with ThreadPoolExecutor(max_workers=4) as pool:
        available_files = {name for name, valid in zip(files, pool.map(available, files)) if valid}
    included = {mid: (name, 85) for mid, name in planned.items() if name in available_files}
    if included:
        report = [SOURCE_COMPOSITION, SOURCE_CREDIT] + [
            f"{mid}: {name}" for mid, (name, _) in included.items()
        ]
        with all_parents(game / CREDITS).open("xb") as stream:
            stream.write(("\n".join(report) + "\n").encode("utf-8"))
    print("MAPID_JOHTO_VERIFIED_FIELD_BGM_NEXT_STAGED",
          f"maps={len(included)}/41 tracks={len(available_files)}/{len(files)} silent_held=1025",
          flush=True)
    return included
