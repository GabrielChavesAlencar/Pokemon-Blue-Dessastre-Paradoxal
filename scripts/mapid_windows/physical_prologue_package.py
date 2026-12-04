"""Pure validation for the merged MapID physical-prologue QA draft.

No game installation, no approved start provider, no disk writes or runtime hooks.
Input maps and index IDs must come from the isolated, verified assembly rather
than from the player, a save or a fixture on the install path.
"""
from collections.abc import Mapping
from hashlib import sha256
import re

SHAPES = {
    "JOHTO": (frozenset({1002, 1074}), 1002),
    "HOENN": (frozenset({2000, 2001, 2004}), 2004),
    "SINNOH": (frozenset({3000, 3001, 3002, 3003, 3005, 3009}), 3000),
}
DRAFT_NEW_IDS = frozenset({1074})
SPAWNS = {"JOHTO": (1002, 13, 34, 2), "HOENN": (2004, 25, 6, 2), "SINNOH": (3000, 9, 8, 2)}
INDEX = "Data/MapInfos.rxdata"
PALETTES = "Data/Tilesets.rxdata"
CONNECTIONS = "PBS/map_connections.txt"
JOHTO_EXTRA = frozenset({
    "Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png",
    "Graphics/Characters/NPC_HGSS_Professor_Elm.png",
    "Graphics/Characters/Object_Ball.png",
    "Data/blue-mapid-johto-elm-prologue.rb",
    "PBS/map_metadata_johto_elm_prologue.txt",
})

MAP_PATH = re.compile(r"Data/Map([1-9][0-9]{3})\.rxdata\Z")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def checked_ids(ids, count, label):
    seq = list(ids)
    require(all(type(i) is int and 1 <= i <= 10000 for i in seq)
            and len(seq) == len(set(seq)) == count, f"{label}: unexpected index inventory")
    return frozenset(seq)


def draft_package(*, baseline_ids, composed_ids, regions):
    """Check final index delta and emit per-region map overlay SHA-256.

    Private QA only. The union does not certify passage, callbacks or a
    working save, so consumers must not use it to enable the title menu.
    """
    before = checked_ids(baseline_ids, 990, "baseline")
    after = checked_ids(composed_ids, 991, "candidate")
    require(DRAFT_NEW_IDS.isdisjoint(before) and after == before | DRAFT_NEW_IDS,
            "only the single provisional Elm lab may extend the installed map set")
    require(isinstance(regions, Mapping) and regions.keys() == SHAPES.keys(),
            "all three owned physical prologues are required for this draft")
    seen = set()
    report = {}
    for region, (expected, start_map) in SHAPES.items():
        payload = regions[region]
        require(isinstance(payload, Mapping) and set(payload) == {"spawn", "maps"},
                f"{region}: unknown region payload fields")
        spawn, maps = payload["spawn"], payload["maps"]
        require(isinstance(spawn, (tuple, list)) and len(spawn) == 4
                and all(type(v) is int for v in spawn) and spawn[0] == start_map
                and 0 <= spawn[1] < 256 and 0 <= spawn[2] < 256 and spawn[3] == 2,
                f"{region}: foreign or invalid fresh start")
        require(isinstance(maps, Mapping) and all(type(path) is str and MAP_PATH.fullmatch(path)
                and type(blob) is bytes and 2 < len(blob) <= 4 * 1024 * 1024
                and blob.startswith(bytes((4, 8))) for path, blob in maps.items()),
                f"{region}: only canonical relative owned RXDATA paths inside Data are accepted")
        actual = {int(MAP_PATH.fullmatch(path)[1]) for path in maps}
        require(actual == expected and actual <= after and actual.isdisjoint(seen),
                f"{region}: overlay touched unexpected or overlapping map IDs")
        seen.update(actual)
        report[region] = {"spawn": list(spawn), "maps": {k: sha256(v).hexdigest() for k, v in sorted(maps.items())}}
    return {"kind": "mapid_physical_prologue_qa_draft_only",
            "baseline_count": len(before), "candidate_count": len(after), "added": sorted(DRAFT_NEW_IDS),
            "regions": report, "native_verified": False, "installable": False, "title_enabled": False}

def draft_overlay(*, baseline_ids, composed_ids, regions, old_maps, leases):
    """Assemble approved map bytes only in memory with old-file SHA leases.

    The exact map ID list must already be independently parsed from
    MapInfos snapshots. This does not replace that index, append a
    tileset, touch connections/scripts, or create an installable package.
    """
    report = draft_package(baseline_ids=baseline_ids, composed_ids=composed_ids, regions=regions)
    require(isinstance(old_maps, Mapping) and isinstance(leases, Mapping), "baseline bytes and leases required")
    patches = {}
    for payload in regions.values():
        patches.update(payload["maps"])
    require(set(leases) == set(patches), "every proposed map must have exactly one old-file lease")
    additions = {f"Data/Map{i}.rxdata" for i in DRAFT_NEW_IDS}
    for path, data in patches.items():
        if path in additions:
            require(path not in old_maps and leases[path] is None, "provisional map already exists")
        else:
            before = old_maps.get(path)
            require(type(before) is bytes and before.startswith(bytes((4, 8))) and
                    leases[path] == sha256(before).hexdigest(), f"baseline drift: {path}")
            require(data != before, f"no changed event overlay: {path}")
    return patches, report

def checked_shared_tables(before_index, after_index, before_palettes, after_palettes, new_lab):
    """Read real Marshal controls; accept only the append-only Elm delta."""
    from server.ruby_marshal import RubyObject, loads, text

    before, after, prior_tiles, final_tiles, lab = (
        loads(data) for data in (before_index, after_index, before_palettes, after_palettes, new_lab)
    )
    require(type(before) is dict and type(after) is dict and
            checked_ids(after, 991, "candidate") ==
            checked_ids(before, 990, "baseline") | DRAFT_NEW_IDS and
            DRAFT_NEW_IDS.isdisjoint(before) and
            all(after[mapid] == info for mapid, info in before.items()),
            "MapInfos changed an existing map record or did not add exactly Elm")
    elm = after[1074]
    require(isinstance(elm, RubyObject) and elm.name == "RPG::MapInfo" and
            text(elm.attrs.get("@name")) == "BlueLab_johto_Elm Laboratory" and
            elm.attrs.get("@parent_id") == 1002,
            "new map is not the registered Elm-lab candidate under New Bark")
    require(type(prior_tiles) is list and prior_tiles and type(final_tiles) is list and
            len(final_tiles) == len(prior_tiles) + 1 and prior_tiles == final_tiles[:-1],
            "Tilesets changed a shared slot instead of appending Elm's palette")
    tid = len(prior_tiles)
    tile = final_tiles[tid]
    require(isinstance(tile, RubyObject) and tile.name == "RPG::Tileset" and
            text(tile.attrs.get("@tileset_name")) == "BLUE_JOHTO_ELM_INSIDE" and
            tile.attrs.get("@id") == tid and isinstance(lab, RubyObject) and lab.name == "RPG::Map" and
            lab.attrs.get("@tileset_id") == tid,
            "Elm map does not own its newly appended palette")
    return tuple(sorted(before)), tuple(sorted(after)), tid

def join_detached_recipes(*, before, before_hashes, johto, hoenn, sinnoh_graft, sinnoh_connections):
    """Join regional exports using leases from a separately verified IB02 stage.

    `sinnoh_graft` must already have passed the integrated-palette bridge.
    World and source reports are read-only inputs. Return proposed bytes and
    receipts in memory only; there is deliberately no menu provider or writer.
    """
    from qa.mapid_lab.hoenn_physical_birch_connections import export_with_verified_seam
    from qa.mapid_lab.sinnoh_physical_prologue_export import add_connections

    def digest_ok(path):
        raw = before.get(path)
        require(type(raw) is bytes and before_hashes.get(path) == sha256(raw).hexdigest(),
                "base stage bytes do not match receipt: " + path)

    require(isinstance(before, Mapping) and isinstance(before_hashes, Mapping) and
            type(johto) is dict and johto.keys() == {"files", "proof"}, "missing detached recipe")
    jfiles, jproof = johto["files"], johto["proof"]
    jmaps = {f"Data/Map{i}.rxdata" for i in SHAPES["JOHTO"][0]}
    require(type(jfiles) is dict and jmaps | {INDEX, PALETTES,
            "Data/blue-mapid-johto-elm-prologue.rb", "PBS/map_metadata_johto_elm_prologue.txt"}
            <= jfiles.keys() <= jmaps | {INDEX, PALETTES} | JOHTO_EXTRA and
            all(type(b) is bytes and b for b in jfiles.values()) and
            jproof.get("scope") == "ELM_QA_BINARY_PAYLOAD_UNINSTALLED" and
            jproof.get("runtime_enabled") is False and jproof.get("before_index") == 990 and
            jproof.get("after_index") == 991 and
            jproof.get("file_sha256") == {k: sha256(v).hexdigest() for k,v in jfiles.items()},
            "Elm export is not the verified detached 990→991 delta")
    for path, key in ((INDEX, "MapInfos"), (PALETTES, "Tilesets"), ("Data/Map1002.rxdata", "Map1002")):
        digest_ok(path)
        require(jproof["input_hashes"].get(key) == before_hashes[path], "Elm source is from another projection")
    for asset in jfiles.keys() & JOHTO_EXTRA:
        require(asset not in before, "refusing to overwrite a shared asset or Ruby source: " + asset)

    hm, hfiles = hoenn.manifest(), hoenn.map_bytes
    require(hm["installed"] is False and hm["native_verified"] is False and
            hm["actual_receipt_allowed"] is False and
            tuple(hm["spawn"][k] for k in ("map_id","x","y")) == SPAWNS["HOENN"][:3] and
            hfiles.keys() == hm["map_entries"].keys(), "Hoenn is not the detached house/Birch export")
    for path, blob in hfiles.items():
        digest_ok(path)
        row = hm["map_entries"][path]
        require(row["source_projected_sha256"] == before_hashes[path] and
                row["candidate_sha256"] == sha256(blob).hexdigest(), "Hoenn source/candidate hash drift")

    digest_ok(CONNECTIONS)
    expected_graph = add_connections(export_with_verified_seam(before[CONNECTIONS]))
    require(sinnoh_connections == expected_graph,
            "connection payload must preserve existing data and add exactly the owned Hoenn/Sinnoh seams")
    before_ids, after_ids, tid = checked_shared_tables(before[INDEX], jfiles[INDEX],
                                                       before[PALETTES], jfiles[PALETTES],
                                                       jfiles["Data/Map1074.rxdata"])
    groups = {"JOHTO": {"spawn": SPAWNS["JOHTO"], "maps": {p:jfiles[p] for p in jmaps}},
              "HOENN": {"spawn": SPAWNS["HOENN"], "maps": hfiles},
              "SINNOH": {"spawn": SPAWNS["SINNOH"], "maps": sinnoh_graft}}
    leases = {}
    for payload in groups.values():
        for path in payload["maps"]:
            if path == "Data/Map1074.rxdata":
                leases[path] = None
            else:
                digest_ok(path)
                leases[path] = before_hashes[path]
    proposed, report = draft_overlay(baseline_ids=before_ids, composed_ids=after_ids, regions=groups,
                                     old_maps=before, leases=leases)
    proposed.update({path: blob for path,blob in jfiles.items() if path not in jmaps})
    proposed[CONNECTIONS] = sinnoh_connections
    report.update(added_tileset_id=tid, proposal_sha256={p:sha256(b).hexdigest() for p,b in sorted(proposed.items())})
    return proposed, report


PHYSICAL_SEAMS = (
    (2000, "N", 0, 2001, "S", 0),
    (3002, "N", 2, 3004, "S", 0),
    (3009, "E", 0, 3004, "W", 4),
)

def verify_compiled_prologue_controls(*, before_ids, game_index, physical_ids, metadata_bytes, connection_bytes):
    """Strict data-only verifier after future native build, not a gameplay receipt."""
    from server.ruby_marshal import RubyObject, loads, text
    baseline = checked_ids(before_ids, 990, "pinned baseline")
    index = loads(game_index)
    require(type(index) is dict and DRAFT_NEW_IDS.isdisjoint(baseline) and
            checked_ids(index, 991, "compiled index") ==
            checked_ids(physical_ids, 991, "physical archives") == baseline | DRAFT_NEW_IDS,
            "compiled game did not preserve the exact pre-prologue map IDs and Elm")
    info = index[1074]
    require(isinstance(info,RubyObject) and info.name=="RPG::MapInfo" and
            info.attrs.get("@parent_id")==1002 and
            text(info.attrs.get("@name"))=="BlueLab_johto_Elm Laboratory","compiled Elm owner drift")
    metadata = loads(metadata_bytes)
    require(type(metadata) is dict and len(metadata)==372 and 4002 in metadata and 1074 in metadata,
            "compiled metadata did not preserve its baseline plus the Elm entry")
    record = metadata[1074]
    require(isinstance(record,RubyObject) and record.attrs.get("@id")==1074 and
            text(record.attrs.get("@real_name"))=="Elm Laboratory" and
            record.attrs.get("@outdoor_map") is not True, "compiled Elm metadata differs")
    graph = loads(connection_bytes)
    require(type(graph) is list and len(graph)==110, "expected 107 prior links and three new prologue links")
    rows=[]
    for rec in graph:
        require(type(rec) is list and len(rec)==6 and rec[0] in index and rec[3] in index,
                "invalid connection in compiled data")
        rows.append((rec[0],text(rec[1]),rec[2],rec[3],text(rec[4]),rec[5]))
    for edge in PHYSICAL_SEAMS:
        a,sa,_,b,sb,_=edge
        touches=[r for r in rows if (r[0],r[1]) in ((a,sa),(b,sb)) or (r[3],r[4]) in ((a,sa),(b,sb))]
        require(touches==[edge] or touches==[edge[3:]+edge[:3]], "missing, duplicated or conflicting prologue seam")
    return {"map_count":991,"compiled_connections":110,"elm_metadata":True,
            "verifies_native_play":False,"title_enabled":False}
