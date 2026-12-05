"""QA candidate: reuse one verified Johto field recording already in the pinned game.

This module is deliberately not called by any installer, workflow, or runtime.
It has no download, save, or map-write path. The integration owner may use
binding() and render() while staging the disposable Windows release recipe.
"""
from hashlib import sha256
import json
from pathlib import Path

from scripts.mapid_windows.deployment import all_parents, need
from server.ruby_marshal import loads, text

MAP_ID = 1039
MAP_NAME = "BlueLab_johto_Route 38"
SOURCE_ID = 118
DECADES_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
TRACK = "HGSS 166 Route 38"
AUDIO_SHA256 = "d01a65ea791f11d4bc21bdf274bdc678da82fa9357970fd8a92c48986528ff9d"
AUDIO_SIZE = 774_849
AUDIO_BLOB = "e95bf5490e794f60f7d1a47306d0e320643692da"
AUDIO = f"Audio/BGM/{TRACK}.ogg"
OWNER = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
ROOT = Path(__file__).resolve().parents[2]


def check_identity(catalog, index, map_world):
    rows = [row for row in catalog["maps"] if row["source_id"] == SOURCE_ID or row["id"] == MAP_ID]
    need(len(rows) == 1 and (rows[0]["source_id"], rows[0]["id"], rows[0]["title"]) ==
         (SOURCE_ID, MAP_ID, "Route 38"), "Johto Route 38 ownership changed")
    item = index.get(MAP_ID)
    need(item and item.name == "RPG::MapInfo" and text(item.attrs["@name"]) == MAP_NAME,
         "staged Route 38 map is missing or has a different owner")
    need(map_world.name == "RPG::Map", "not a Johto terrain")
    # Fallback only; even metadata for a new native cue should remain untouched.
    cue = map_world.attrs.get("@bgm")
    return (map_world.attrs.get("@autoplay_bgm") is False and
            cue and cue.name == "RPG::AudioFile" and not text(cue.attrs.get("@name")))


def verified_track(raw):
    return len(raw) == AUDIO_SIZE and raw[:4] == b"OggS" and sha256(raw).hexdigest() == AUDIO_SHA256


def binding(game):
    game = all_parents(Path(game)).resolve(strict=True)
    catalog = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_text(encoding="utf-8"))
    index = loads(all_parents(game / "Data" / "MapInfos.rxdata").read_bytes())
    world = loads(all_parents(game / "Data" / f"Map{MAP_ID}.rxdata").read_bytes())
    if not check_identity(catalog, index, world):
        return None
    path = all_parents(game / AUDIO)
    if not (path.is_file() and path.stat().st_size == AUDIO_SIZE):
        return None
    if not verified_track(path.read_bytes()):
        return None
    return MAP_ID, TRACK


def render(source, found):
    if found is None:
        return source
    need(found == (MAP_ID, TRACK), "unsupported Johto music binding")
    anchor = 'OPENING_BGM = {1002=>'
    need(source.count(anchor) == 1 and f"{MAP_ID}=>" not in source
         and '!entry("map",game_map.map_id)' in source and '!map.autoplay_bgm' in source,
         "regional opening music adapter or guards changed")
    return source.replace(anchor, f'OPENING_BGM = {{{MAP_ID}=>["{TRACK}",100].freeze,\n                 1002=>')
