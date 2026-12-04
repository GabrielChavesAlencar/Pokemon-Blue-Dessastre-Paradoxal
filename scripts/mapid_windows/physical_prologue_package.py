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
