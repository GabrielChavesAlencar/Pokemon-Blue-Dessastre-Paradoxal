"""Build K06 author overlay solely in the disposable CI source assembly."""
from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path

from audit import KANTO, ROOT, inventory, json_file, load, text
from audit_k06_rocket import summarize
from build_k05_city import digest
from ensure_source import RELATIVE_SOURCE
from k04_gameplay import sprite
from k06_game_corner_event_overlay import CITY, CORNER, ENTRY, GUARD, ROUTES, compose
from pbs import catalogue, read_blocks
from pilot import EVENT_CLASSES, write_map

def append_terrain(source, target, donors, original_infos, mapping, infos, tiles):
    source_tiles = load(source / "Data/Tilesets.rxdata")
    previous_tiles = copy.deepcopy(tiles)
    for sid in (CORNER, ENTRY):
        donor = copy.deepcopy(donors[sid])
        m = donor.attrs
        tile = copy.deepcopy(source_tiles[m["@tileset_id"]])
        if tile is None:
            raise ValueError(f"Missing interior tileset: {sid}")
        t = tile.attrs

        def graphic(folder, value):
            name = text(value)
            if not name:
                return b""
            if not re.fullmatch(r"[\w .()\-]+", name) or name in (".", ".."):
                raise ValueError("Invalid interior terrain graphic name")
            src = source / "Graphics" / folder / (name + ".png")
            dest = target / "Graphics" / folder / ("FRLG_Preview_" + name + ".png")
            if not src.resolve().is_relative_to(source.resolve()):
                raise ValueError("Interior source asset left its pinned tree")
            src_data = src.read_bytes()
            if (not src_data.startswith(b"\x89PNG\r\n\x1a\n") or dest.is_symlink()
                    or (dest.exists() and dest.read_bytes() != src_data)):
                raise ValueError("Interior terrain graphic collision or invalid source asset")
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(src_data)
            return dest.stem.encode("utf8")

        t["@name"] = b"FRLG Preview " + t["@name"]
        t["@tileset_name"] = graphic("Tilesets", t["@tileset_name"])
        t["@autotile_names"] = [graphic("Autotiles", a) for a in t["@autotile_names"]]
        for key in ("@panorama_name", "@fog_name", "@battleback_name"):
            t[key] = b""
        row = next((i for i, existing in enumerate(tiles) if existing is not None and
                    {**t, "@id": i} == existing.attrs), None)
        if row is None:
            row = len(tiles)
            t["@id"] = row
            tiles.append(tile)
        m.update({"@tileset_id": row, "@events": {}, "@autoplay_bgm": False, "@autoplay_bgs": False})
        m["@bgm"].attrs["@name"] = m["@bgs"].attrs["@name"] = b""
        dest = mapping[sid]
        info = copy.deepcopy(original_infos[sid])
        info.attrs["@parent_id"] = mapping[114]
        info.attrs["@order"] = max(x.attrs["@order"] for x in infos.values()) + 1
        infos[dest] = info
        write_map(target / f"Data/Map{dest:03}.rxdata", donor)
    if tiles[:len(previous_tiles)] != previous_tiles:
        raise ValueError("Registered foreign tileset changed")


def stage():
    temp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    holder = (temp / "BlueFontes-Compilar-Fontes").resolve(strict=True)
    target = holder / "game"
    if (holder.parent != temp or target.resolve(strict=True) != target or
            (temp / "BlueFontes").exists()):
        raise ValueError("Fixture must be in the disposable uninstalled assembly")
    pin = json_file(holder / "receita.json")
    if pin.get("revision") != os.environ["PRODUCT"] or pin.get("baseline") is not None:
        raise ValueError("Unexpected source assembly provenance")
    if (target / "Data/blue-update.json").exists():
        raise ValueError("Refuse to stage over a registered installation")

    source = (ROOT / RELATIVE_SOURCE).resolve(strict=True)
    report = summarize(source, json_file(KANTO))
    original_infos, donor_files = inventory(source)
    donor_hashes = {r["source"]: r["sha256"] for r in report["maps"]}
    donors = {}
    for source_id in (CITY, CORNER, ENTRY):
        blob = donor_files[source_id]
        if digest(blob) != donor_hashes[source_id]:
            raise ValueError("Pinned donor map drift")
        donors[source_id] = load(blob)

    marker = target / "Data/blue-kanto-install.json"
    install = json_file(marker)
    former = {int(k): v for k, v in install["maps"].items()}
    infos, files = inventory(target)
    probe = {CORNER: 280, ENTRY: 281}  # disposable fixture only, never a reservation
    if (len(former) != 182 or len(set(former.values())) != 182 or set(probe) & former.keys()
            or set(probe.values()) & (infos.keys() | files.keys())
            or not set(former.values()) <= (infos.keys() & files.keys())):
        raise ValueError("Candidate collision or unexpected published Kanto baseline")
    city_id = former[CITY]
    old_infos = copy.deepcopy(infos)
    base_hashes = {mid: digest(path) for mid, path in files.items()}
    hoenn = target / "Data/blue-hoenn-install.json"
    hoenn_before = digest(hoenn)
    city = load(files[city_id])
    warps = [w for w in report["warps"] if (w["source"], w["event"]) in ROUTES]
    expected_team = {"TEAMROCKET_M,Grunt,7": {"matching_rows": 1, "teams": [[("RATICATE", "20"), ("ZUBAT", "20")]]}}
    actors = [r for r in report["actors"] if r["source"] == CORNER and r["event"] == GUARD and r["page"] == 1]
    if len(actors) != 1 or actors[0]["profiles"] != expected_team:
        raise ValueError("Game Corner guard team source drift")
    pbs = target / "PBS/trainers_kanto.txt"
    header = "BLUE_KANTO_ROCKET,Game Corner Guard"
    if header in read_blocks(pbs) or not {"RATICATE", "ZUBAT"} <= catalogue(target, "pokemon"):
        raise ValueError("Game Corner guard PBS already present or species missing")
    graphic = sprite(source, target, donors[CORNER].attrs["@events"][GUARD])
    new_events = compose(city, donors, warps, {CITY: city_id, **probe}, graphic)
    mapping = {**former, **probe}
    tiles_path = target / "Data/Tilesets.rxdata"
    tiles = load(tiles_path)
    append_terrain(source, target, donors, original_infos, mapping, infos, tiles)
    if any(infos[mid] != data for mid, data in old_infos.items()):
        raise ValueError("Existing map index changed")
    write_map(target / "Data/MapInfos.rxdata", infos)
    write_map(tiles_path, tiles)
    for source_id, events in new_events.items():
        dest = target / f"Data/Map{mapping[source_id]:03}.rxdata"
        obj = load(dest)
        obj.attrs["@events"] = events
        write_map(dest, obj, EVENT_CLASSES)
        if load(dest).attrs["@events"] != events:
            raise ValueError("Authored native event page did not roundtrip")
    with pbs.open("a", encoding="utf-8") as output:
        output.write(f"\n[{header}]\nPokemon = RATICATE,20\nPokemon = ZUBAT,20\n")
    plugin = target / "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"
    author_code = Path(__file__).with_name("KantoK06GameCorner.rb").read_bytes()
    with plugin.open("ab") as output:
        output.write(b"\n"+author_code)
    install.update(maps=mapping, content_stage="K06_GAME_CORNER_FIXTURE_ONLY")
    marker.write_text(json.dumps(install, indent=2)+"\n", encoding="utf-8")
    (target / "Data/blue-kanto-ready.txt").write_text(f"BLUE_KANTO_READY_V1,184,{mapping[7]}\n", encoding="ascii")
    after_infos, after_paths = inventory(target)
    if (set(after_infos) - set(old_infos) != set(probe.values()) or set(after_paths) - set(files) != set(probe.values())
            or any(digest(after_paths[mid]) != val for mid, val in base_hashes.items() if mid != city_id)
            or digest(hoenn) != hoenn_before):
        raise ValueError("Unrelated map bytes or Hoenn metadata changed")
    print("KANTO_K06_CORNER_ASSEMBLED_TERRAIN_AND_EVENTS_NO_ALLOCATION")
    print("KANTO_K06_CORNER_NATIVE_PLAYTHROUGH_AND_ANDROID_PENDING")


if __name__ == "__main__":
    stage()
