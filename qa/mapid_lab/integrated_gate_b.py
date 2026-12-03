"""Gate B, first lot: extend the verified mounted Kanto/Johto build in scratch."""
from copy import deepcopy
from pathlib import Path
import json
import os
import re
import sys

from geometry_compose import serialize
from integrated_gate_a import CONTROL, MARKER as A_MARKER, load_doc, palette_id, read_map_data, sha
from hoenn_lab_windows_211 import IDS as HOENN, ART as H_ART
from sinnoh_lab_windows_144 import IDS as SINNOH, ART as S_ART
from kanto_remap_audit import ROOT, need
from projection import map_file
from verify_fixture import loads, text

MARKER = "MAPID_INTEGRATED_IB01_818_MAPS_HOENN_SINNOH_STRUCTURAL_OK"
NAME = re.compile(r"[A-Za-z0-9 _().-]{1,128}\Z")


def paths(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() or p.is_symlink()}


def checked(root, hashes):
    files = paths(root)
    need(files == hashes.keys() and len({n.casefold() for n in files}) == len(files),
         "staged file inventory mismatch")
    for rel, digest in hashes.items():
        if rel not in CONTROL:
            yield rel, verified(root, rel, digest)


def verified(root, rel, digest):
    raw = read_map_data(root, rel)
    need(sha(raw) == digest, "staged digest mismatch: " + rel)
    return raw


def new_ids(infos, stock, incoming, ids):
    need(not (infos.keys() & ids), "destination ownership collision")
    need(incoming.keys() == stock.keys() | ids and all(incoming[k] == v for k, v in stock.items()),
         "incoming map index differs from the exact stock-plus-owner projection")


def merge(stock_info, stock_pal, infos, palettes, occupied_files, files, region, root, hashes, ids, art,
          *, extra_files=(), audit_events=None, serialization_classes=None):
    incoming = loads(verified(root, "Data/MapInfos.rxdata", hashes["Data/MapInfos.rxdata"]))
    source_pal = loads(verified(root, "Data/Tilesets.rxdata", hashes["Data/Tilesets.rxdata"]))
    new_ids(infos, stock_info, incoming, ids)
    need(source_pal[:len(stock_pal)] == stock_pal, region + ": stock palettes changed")
    worlds = {"Data/" + map_file(i) for i in ids}
    need(worlds <= hashes.keys() and all(art.fullmatch(n) or n in extra_files for n in hashes.keys()-CONTROL-worlds),
         region + ": unexpected file outside owned maps and palette graphics")
    incoming_files = dict(checked(root, hashes))
    for rel in incoming_files:
        need(rel.casefold() not in occupied_files, "Windows filename already owned: " + rel)
        occupied_files.add(rel.casefold())
    files.update({k:v for k,v in incoming_files.items() if k not in worlds})

    order = max(row.attrs["@order"] for row in infos.values())
    remap = {}
    for n in sorted(ids):
        rel = "Data/" + map_file(n)
        obj = loads(incoming_files[rel])
        attrs = obj.attrs
        need(not attrs["@encounter_list"], region + ": unreviewed legacy encounter list at " + str(n))
        if audit_events:
            audit_events(n, attrs["@events"])
        else:
            need(not attrs["@events"], region + ": unreviewed executable events at " + str(n))
        slot = palette_id(source_pal, attrs["@tileset_id"])
        if slot < len(stock_pal):
            new = slot
        else:
            if slot not in remap:
                row = deepcopy(source_pal[slot])
                need(row.attrs["@id"] == slot, region + ": source palette ID mismatch")
                refs = [("Tilesets", text(row.attrs["@tileset_name"]))]
                refs.extend(("Autotiles", text(a)) for a in row.attrs["@autotile_names"])
                for kind, name in refs:
                    if name:
                        graphic = "Graphics/" + kind + "/" + name + ".png"
                        need(NAME.fullmatch(name) and graphic in incoming_files and
                             incoming_files[graphic].startswith(b"\x89PNG\r\n\x1a\n"),
                             region + ": missing exact palette graphic: " + graphic)
                remap[slot] = len(palettes)
                row.attrs["@id"] = remap[slot]
                palettes.append(row)
            new = remap[slot]
        attrs["@tileset_id"] = new
        packed = serialize(obj, serialization_classes) if serialization_classes else serialize(obj)
        need(loads(packed).attrs == attrs and palettes[new].attrs["@terrain_tags"] ==
             source_pal[slot].attrs["@terrain_tags"], region + ": map/palette serialization drift")
        files[rel] = packed
        index = deepcopy(incoming[n])
        order += 1
        index.attrs["@order"] = order
        need(index.attrs["@parent_id"] in ids | {0}, region + ": parent outside owner")
        infos[n] = index
    return remap


def run(tmp, provenance=None):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REF") == "refs/heads/feature/mapid-windows-integrado" and
         tmp.resolve() == Path(os.environ["RUNNER_TEMP"]).resolve(), "not the isolated Gate B runner")
    return stage_verified(tmp, provenance)


def stage_verified(tmp, provenance=None):
    stock = ROOT / "game"
    a = tmp / "blue-mapid-ia01-stage"
    kanto = ROOT / ".blue-work/kanto-mapid-reindexed-182"
    base, base_pal = [loads(read_map_data(stock, "Data/"+n)) for n in ("MapInfos.rxdata", "Tilesets.rxdata")]
    prior = load_doc(tmp / "blue-mapid-ia01.json")
    need(prior["marker"] == A_MARKER and prior["maps"] == 463, "Gate A structure unavailable")
    hashes = prior["staged_sha256"]
    infos, palettes = [loads(verified(a, n, hashes[n])) for n in sorted(CONTROL)]
    need(len(base) == 207 and len(infos) == 463 and all(infos[k] == v for k, v in base.items()) and
         palettes[:len(base_pal)] == base_pal,"Gate A changed stock index or palettes")
    start_ids, start_pal = deepcopy(infos), deepcopy(palettes)
    # Record full relative paths for the cross-region Windows collision check.
    original = {p.relative_to(kanto).as_posix().casefold() for p in (kanto/"Data").glob("Map*.rxdata")} | {
        ("Graphics/" + s).casefold() for s in paths(kanto/"Graphics")}
    johto_files = dict(checked(a, hashes))
    need(not original & {n.casefold() for n in johto_files}, "Gate A file ownership drift")
    occupied = original | {n.casefold() for n in johto_files}
    kept_a = original | {n.casefold() for n in johto_files}

    hr = tmp / "blue-mapid-hr06-stage"
    h = load_doc(tmp / "blue-mapid-hr06-stage.json")
    src = load_doc(hr / "author-report.json")
    need(h["marker"] == "MAPID_HOENN_HR05B_211_TERRAINS_WITH_SIX_BUILDERS_OK" and
         h["author_staged"] == src["author_terrains_staged"] == 205 and
         len(h["generated_staged"]) == 6 and not h["events_imported"], "Hoenn stage not verified")
    h_files = dict(src["stage_sha256"])
    h_files["Data/MapInfos.rxdata"] = h["combined_index_sha256"]
    for row in h["generated_staged"].values():
        rel = "Data/" + map_file(row["map_id"])
        need(rel not in h_files, "duplicate generated Hoenn map")
        h_files[rel] = row["sha256"]
    s = load_doc(tmp / "blue-mapid-sr05-stage.json")
    need(s["marker"] == "MAPID_SINNOH_SR04_144_TERRAINS_WITH_16_AUTHORED_STAGED_OK" and
         s["original_staged"] == 128 and len(s["authored_staged"]) == 16 and
         s["stock_preserved"] == 207 and not s["campaign_events_imported"], "Sinnoh stage not verified")

    files = {}
    h_pal = merge(base, base_pal, infos, palettes, occupied, files, "hoenn", hr/"terrain", h_files, HOENN, H_ART)
    s_pal = merge(base, base_pal, infos, palettes, occupied, files, "sinnoh", tmp/"mapid-sinnoh-sr02"/"terrain",
                  s["file_sha256"], SINNOH, S_ART)
    need(len(infos) == 818 and infos.keys() == start_ids.keys() | HOENN | SINNOH and
         all(infos[n] == row for n, row in start_ids.items()) and palettes[:len(start_pal)] == start_pal,
         "prior integrated stage changed")
    need(set(h_pal.values()).isdisjoint(s_pal.values()) and not kept_a & {n.casefold() for n in files},
         "new regional palette or physical path collision")
    for n in base:
        rel = "Data/" + map_file(n)
        need(read_map_data(stock, rel) == read_map_data(kanto, rel), "stock physical map changed: " + rel)
    if provenance is not None:
        from integrated_gate_b_regions import finish
        once_titles = deepcopy(infos)
        once_palettes = deepcopy(palettes)
        evidence = finish(tmp, provenance, stock, base, base_pal, infos, palettes, occupied, files)
        need(len(infos)==990 and all(infos[n]==v for n,v in once_titles.items()) and
             palettes[:len(once_palettes)]==once_palettes,"first lot changed during completion")
        need(not kept_a & {n.casefold() for n in files}, "Gate A physical ownership changed")
    else:
        evidence = None
    files["Data/MapInfos.rxdata"] = serialize(infos)
    files["Data/Tilesets.rxdata"] = serialize(palettes)
    need(loads(files["Data/MapInfos.rxdata"]) == infos and loads(files["Data/Tilesets.rxdata"]) == palettes,
         "joined control table roundtrip failed")
    stage = tmp / ("blue-mapid-ib02-stage" if evidence else "blue-mapid-ib01-stage")
    stage.mkdir()
    for name, raw in files.items():
        file = stage / name
        file.parent.mkdir(exist_ok=True, parents=True)
        with file.open("xb") as f:
            f.write(raw)
    result = {"marker":MARKER, "maps_indexed":818, "stock_unchanged":207, "gate_a_maps_unchanged":463,
              "hoenn":211, "sinnoh":144, "native_terrain_loads":0, "new_transfers":0,
              "unmounted":["Unova","Kalos"], "hoenn_palette_slots":h_pal, "sinnoh_palette_slots":s_pal,
              "staged_sha256":{p:sha(raw) for p, raw in files.items()}}
    if evidence:
        result.update(evidence, maps_indexed=990, unmounted=[])
    marker, name = (result["marker"],"ib02") if evidence else (MARKER,"ib01")
    with (tmp/("blue-mapid-"+name+".json")).open("x",encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(marker, f"maps={len(infos)} stock=207 prior=463 hoenn=211 sinnoh=144"
          + (" unova=7 kalos=165" if evidence else "") + " native=0")


if __name__ == "__main__":
    # When this module is executed as __main__, share the same definitions
    # with the optional completion lot.
    sys.modules["integrated_gate_b"] = sys.modules[__name__]
    run(*(Path(a).resolve(strict=True) for a in sys.argv[1:]))
