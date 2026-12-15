"""Stage the exact POCO BW1 soundtrack on the existing Windows Unova pilot.

This never replaces stock event geometry or runs the game. The callback must be
compiled by the official Windows installer after a successful stage.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .poco_decades_graphics import (
    ARCHIVE, EVENT_NAMES, MANIFEST_SHA256, digest, loads, ordinary, read, require, serialize,
)

NAMES = (
    b"UNOVA_PLAYER_BEDROOM", b"UNOVA_PLAYER_HOUSE", b"UNOVA_NUVEMA_TOWN",
    b"UNOVA_NUVEMA_LAB", b"UNOVA_ROUTE_01", b"UNOVA_ACCUMULA_TOWN", b"UNOVA_ACCUMULA_CENTER",
)
CUES = (106, 106, 106, 110, 113, 117, 119)
VISUAL_FIXTURE = "d8aba337dbe13c4be21704d6bd165b81c4c21182599e6d8f5443159ab432eb2d"  # Historical cloud input, not a deployable phone package.
TRACKS = {106, 110, 113, 114, 115, 117, 119, 126, 127}


def replace_overworld(raw, proposed, map_id, slot, native_dimensions):
    model = loads(raw)
    require(model.name == "RPG::Map" and model.attrs["@tileset_id"] == slot and
            (model.attrs["@width"], model.attrs["@height"]) == native_dimensions,
            f"Unova Windows native map ownership changed: {map_id}")
    bgm = model.attrs["@bgm"]
    require(bgm.name == "RPG::AudioFile", f"Unknown Unova soundtrack envelope: {map_id}")
    name = f"Blue_BW1_{proposed:03d}".encode()
    if model.attrs["@autoplay_bgm"]:
        require(bgm.attrs["@name"] == name, f"conflicting active Windows BGM: {map_id}")
        return raw
    require(bgm.attrs["@name"] == b"", f"conflicting inactive Windows BGM: {map_id}")
    model.attrs["@autoplay_bgm"] = True
    bgm.attrs.update({"@name": name, "@pitch": 100, "@volume": 80})
    return serialize(model, EVENT_NAMES)


def verify_map_shape(model, source, map_id, tile_rows):
    a, s = model.attrs, source.attrs
    require(model.name == source.name == "RPG::Map" and a["@data"] == s["@data"],
            f"Windows map no longer has the audited pre-art grid: {map_id}")
    require(tile_rows[a["@tileset_id"]].attrs["@tileset_name"] == b"BlueLab_UnovaOpening",
            f"Windows map doesn't use the exact Unova pilot role: {map_id}")
    for key in ("@width", "@height", "@encounter_step", "@encounter_list"):
        require(a[key] == s[key], f"Windows pilot shape changed: {map_id}:{key}")
    require(a["@events"].keys() == s["@events"].keys(), f"Windows pilot event census changed: {map_id}")
    for key, val in a["@events"].items():
        old = s["@events"][key]
        require(all(val.attrs[k] == old.attrs[k] for k in ("@id", "@x", "@y")),
                f"Windows pilot event moved: {map_id}:{key}")


def stage(windows, archive, fixture, audio, output):
    windows, archive, fixture, audio = map(ordinary, (windows, archive, fixture, audio))
    output = ordinary(output.parent) / output.name
    require(not os.path.lexists(output) and not any(output.is_relative_to(p)
            for p in (windows, archive, audio)), "New delta directory outside inputs required")
    mobile = read(archive, "manifest.json", 200_000)
    require(digest(mobile) == MANIFEST_SHA256, "wrong mobile release manifest")
    auth_tracks = json.loads(mobile)["audio_external_sha256"]
    titles = loads(read(windows, "Data/MapInfos.rxdata"))
    tiles = loads(read(windows, "Data/Tilesets.rxdata"))
    require(digest(fixture.read_bytes()) == VISUAL_FIXTURE, "wrong verified Unova staging inputs")
    writes = {}
    with ZipFile(fixture) as source:
        for i, (name, cue) in enumerate(zip(NAMES, CUES, strict=True), 4000):
            require(titles[i].attrs["@name"] == name, f"MapID opening ownership mismatch: {i}")
            path = f"Data/Map{i}.rxdata"
            before = read(windows, path, 1_000_000)
            s = loads(source.read(f"Source/{path}"))
            model = loads(before)
            verify_map_shape(model, s, i, tiles)
            updated = replace_overworld(before, cue, i, model.attrs["@tileset_id"],
                                        (s.attrs["@width"], s.attrs["@height"]))
            writes[path] = (digest(before), updated)
    for cue in TRACKS:
        name = f"Blue_BW1_{cue:03d}.ogg"
        target = f"Audio/BGM/{name}"
        raw = read(audio, name, 3_000_000)
        require(raw.startswith(b"OggS") and digest(raw) == auth_tracks[target], f"unverified original BW1 cue: {name}")
        if os.path.lexists(windows / target):
            require(read(windows, target, 3_000_000) == raw, f"Windows cue filename collision: {name}")
        else:
            writes[target] = (None, raw)
    plugin = "Plugins/ZZZZZ Blue Windows Unova Battle Audio"
    writes[plugin + "/BattleAudio.rb"] = (None, Path(__file__).with_name("PocoUnovaBattleAudio.rb").read_bytes())
    writes[plugin + "/meta.txt"] = (None, b"Name = Blue Windows Unova Battle Audio\nVersion = 1.0\nEssentials = 21.1\n")
    require(not os.path.lexists(windows / plugin), "Windows plugin directory already exists")
    manifest = {"source_revision": ARCHIVE, "activation": False, "compiled_plugin": False,
                "overworld_maps":dict(zip(range(4000,4007),CUES,strict=True)),
                "battle_cues": {"wild":114,"wild_victory":115,"trainer":126,"trainer_victory":127},
                "files": {k: {"before_sha256": prior, "after_sha256": digest(raw), "size": len(raw)}
                          for k, (prior,raw) in sorted(writes.items())}}
    with TemporaryDirectory(prefix=".unova-preflight-", dir=output.parent) as tmp:
        safe = Path(tmp) / "ready"
        for path, (_, raw) in writes.items():
            target = safe / "overlay" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        (safe / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                                             encoding="utf8")
        require(not os.path.lexists(output), "output appeared during preflight")
        os.rename(safe, output)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("windows", "archive", "fixture", "audio", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    a = parser.parse_args()
    m = stage(a.windows, a.archive, a.fixture, a.audio, a.output)
    print(f"UNOVA_WINDOWS_AUDIO_DELTA_ONLY {len(m['overworld_maps'])} map cues, {len(m['battle_cues'])} battle cues")


if __name__ == "__main__":
    main()
