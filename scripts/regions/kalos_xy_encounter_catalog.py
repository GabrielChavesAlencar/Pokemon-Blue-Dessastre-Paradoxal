"""KA23.1: symbolic X/Y source catalogue, never an Essentials/PBS installer.

Call with the caller's local PokéAPI v2 CSV directory from the pinned commit.
Output is comparison/reference data. No downloads, ID assignments, game
modifications or assumptions about the project engine's encounter methods.
"""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path

SOURCE_COMMIT = "de6760be38b60a3024f1d9054330ff265f0dc619"
SOURCE_URL = "https://github.com/PokeAPI/pokeapi"
SOURCE_LICENSE = f"{SOURCE_URL}/blob/{SOURCE_COMMIT}/LICENSE.md"
INPUT_BLOBS = {
    "versions": "93a41c5298bfa6cfd5756b6a81360c6d69269d52",
    "encounters": "a418e7dfa9202a307ed763a05fa54856ba48c365",
    "encounter_slots": "81f5a64a3bfac3ce58933cc486659fa19e92c943",
    "encounter_methods": "15c7c1be7562b7b2d0479df3ad2c44cd65df48f6",
    "location_areas": "840c34debbb74c2f5aa39c9b54622ed48521dadf",
    "locations": "943955cd333fc29c2993f59bcbaf3ac671516f4a",
    "pokemon": "a425fe0fda9d4682cc016225a642518d789d1ab3",
    "encounter_condition_value_map": "246567c251761433856fd71fac8254277494b386",
    "encounter_condition_values": "16687e0dc7aa91f563deff02e14d26f37681034f",
}
XY = ("x", "y")
# Reference categories, not claims that the Blue tiles/engine already implement them.
METHOD_FAMILIES = {
    "walk": "WALK_TERRAIN_TBD",
    "rough-terrain": "ROUGH_TERRAIN",
    "yellow-flowers": "FLOWERS_YELLOW",
    "red-flowers": "FLOWERS_RED",
    "purple-flowers": "FLOWERS_PURPLE",
    "surf": "SURF",
    "old-rod": "FISH_OLD",
    "good-rod": "FISH_GOOD",
    "super-rod": "FISH_SUPER",
    "rock-smash": "ROCK_SMASH",
}
REVIEW_ONLY = {
    "horde": "NEEDS_HORDE_GROUP_AND_TRIGGER_PROOF",
    "gift": "NOT_A_RANDOM_ENCOUNTER",
    "static": "NOT_A_RANDOM_ENCOUNTER",
    "berry-trees": "NEEDS_BERRY_TREE_CONDITION_AND_TRIGGER",
    "rustling-bush-ambush": "NEEDS_LOCAL_AMBUSH_TRIGGER",
    "ceiling-ambush": "NEEDS_LOCAL_AMBUSH_TRIGGER",
    "ground-ambush": "NEEDS_LOCAL_AMBUSH_TRIGGER",
    "sky-ambush": "NEEDS_LOCAL_AMBUSH_TRIGGER",
    "trash-can-ambush": "NEEDS_TRASH_CAN_SUBTYPE_AND_CALENDAR",
}
LOCATIONS_REVIEW_ONLY = {
    "friend-safari": "NEEDS_SAFARI_TYPE_SLOT_AND_UNLOCK",
    "roaming-kalos": "NEEDS_ROAMING_LEDGER_AND_EVENT_RULE",
}
CAVE_LOCATIONS = frozenset({
    "connecting-cave", "glittering-cave", "reflection-cave", "frost-cavern",
    "kalos-victory-road", "terminus-cave",
})


def source_rows(root, name):
    filename = name + ".csv"
    raw = (root / filename).read_bytes()
    head = f"blob {len(raw)}\0".encode("ascii")
    if hashlib.sha1(head + raw).hexdigest() != INPUT_BLOBS[name]:
        raise ValueError(f"KA23_SOURCE_BLOB_MISMATCH:{filename}")
    return csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))


def index_by_id(rows):
    return {row["id"]: row for row in rows}


def method_family(location, area, method):
    # A source method "walk" in a cave does not imply its entire Blue map is Cave.
    if method == "walk" and location in CAVE_LOCATIONS:
        if location == "kalos-victory-road" and area == "outside":
            return "WALK_OUTDOOR_TERRAIN_TBD"
        return "WALK_CAVE_TERRAIN_TBD"
    return METHOD_FAMILIES.get(method, "SPECIAL_REVIEW_ONLY")


def xy_union(entries):
    """Keep each exact Pokémon variant and level span; return integral weight/200.

    Independent version choice is 50:50 for Blue *comparison*, not presented as
    either cartridge's odds. Preserve each edition's raw probability subtotals.
    Do not infer distributions from incomplete, conditional or nonstandard tables.
    """
    by_v = {v: [e for e in entries if e["version"] == v] for v in XY}
    if any(not by_v[v] for v in XY):
        return None, "VERSION_MISSING"
    if any(e["conditions"] for e in entries):
        return None, "CONDITIONAL_ENCOUNTER"
    if any(not (0 < e["source_weight"] <= 100) for e in entries):
        return None, "NONPOSITIVE_OR_OUT_OF_RANGE_WEIGHT"
    if any(sum(e["source_weight"] for e in by_v[v]) != 100 for v in XY):
        return None, "SOURCE_WEIGHTS_NOT_100_PER_EDITION"
    if any(len({e["source_slot"] for e in by_v[v]}) != len(by_v[v]) for v in XY):
        return None, "SOURCE_SLOT_REPEATED"
    sums = defaultdict(Counter)
    for e in entries:
        k = (e["pokemon"], e["min_level"], e["max_level"])
        sums[k][e["version"]] += e["source_weight"]
    return [{
        "pokemon": p, "min_level": lo, "max_level": hi,
        "source_pct": {v: w[v] for v in XY},
        "combined_weight": sum(w.values()),
        "combined_weight_denominator": 200,
    } for (p, lo, hi), w in sorted(sums.items())], "TWO_EDITION_REFERENCE_UNION"


def catalog(csv_dir):
    root = Path(csv_dir)
    versions = {r["id"]: r for r in source_rows(root, "versions") if r["identifier"] in XY}
    if {r["identifier"] for r in versions.values()} != set(XY) or len(versions) != len(XY):
        raise ValueError("KA23_AMBIGUOUS_VERSIONS")
    areas = index_by_id(source_rows(root, "location_areas"))
    locations = index_by_id(source_rows(root, "locations"))
    methods = index_by_id(source_rows(root, "encounter_methods"))
    slots = index_by_id(source_rows(root, "encounter_slots"))
    pokemon = index_by_id(source_rows(root, "pokemon"))
    condition_values = index_by_id(source_rows(root, "encounter_condition_values"))
    encounters = [r for r in source_rows(root, "encounters") if r["version_id"] in versions]
    xy_ids = {r["id"] for r in encounters}
    conditions = defaultdict(set)
    for r in source_rows(root, "encounter_condition_value_map"):
        if r["encounter_id"] in xy_ids:
            conditions[r["encounter_id"]].add(
                condition_values[r["encounter_condition_value_id"]]["identifier"])

    tables = defaultdict(list)
    versions_total = Counter()
    for r in encounters:
        a = areas[r["location_area_id"]]
        l = locations[a["location_id"]]
        if l["region_id"] != "6":  # PokéAPI Kalos region; not a project MapID.
            continue
        s = slots[r["encounter_slot_id"]]
        v = versions[r["version_id"]]
        if s["version_group_id"] != v["version_group_id"]:
            raise ValueError("KA23_SOURCE_VERSION_SLOT_MISMATCH:" + r["id"])
        p = pokemon[r["pokemon_id"]]
        lo, hi = int(r["min_level"]), int(r["max_level"])
        if not 1 <= lo <= hi <= 100:
            raise ValueError("KA23_SOURCE_LEVEL_RANGE:" + r["id"])
        # Include source area identity: blank labels or opaque names are not
        # permission to attach different floors to one another in Blue.
        k = (l["identifier"], a["identifier"], a["id"],
             methods[s["encounter_method_id"]]["identifier"])
        tables[k].append({
            "version": v["identifier"], "pokemon": p["identifier"],
            "is_default_pokemon": p["is_default"] == "1",
            "min_level": lo, "max_level": hi, "source_weight": int(s["rarity"]),
            "source_slot": s["id"], "source_slot_order": s["slot"] or None,
            "source_record": r["id"], "conditions": sorted(conditions[r["id"]]),
        })
        versions_total[v["identifier"]] += 1

    records = []
    for (l, a, area_id, m), entries in sorted(tables.items()):
        reason = LOCATIONS_REVIEW_ONLY.get(l) or REVIEW_ONLY.get(m)
        merged = None
        if not reason:
            if m not in METHOD_FAMILIES:
                reason = "UNMAPPED_SOURCE_METHOD"
            else:
                merged, reason = xy_union(entries)
        records.append({
            "location": l, "area": a or None, "source_area_id": area_id,
            "source_method": m, "habitat_family": method_family(l, a, m),
            "symbolic_map": None,
            "binding_state": ("OPAQUE_SOURCE_AREA" if a.startswith("unknown-area-")
                              else "BLUE_MAP_AND_TERRAIN_NOT_BOUND"),
            "status": reason,
            "edition_rows": sorted(entries, key=lambda e: (
                e["version"], int(e["source_slot"]), int(e["source_record"]))),
            "comparison_union": merged,
        })
    covered = {r["location"] for r in records}
    return {
        "schema": 1, "region": "KALOS", "purpose": "XY_REFERENCE_ONLY",
        "source": {"repository": SOURCE_URL, "commit": SOURCE_COMMIT,
                   "csv_directory": "data/v2/csv", "license": SOURCE_LICENSE,
                   "blobs": INPUT_BLOBS},
        "compiled": False, "registered_for_site": False,
        "upstream_rows": {v: versions_total[v] for v in XY},
        "source_locations_with_rows": len(covered),
        "source_areas_with_rows": len({r["source_area_id"] for r in records}),
        "source_table_count": len(records),
        "merged_comparison_tables": sum(r["comparison_union"] is not None for r in records),
        "source_index_without_rows": sorted(
            r["identifier"] for r in locations.values()
            if r["region_id"] == "6" and r["identifier"] not in covered),
        "tables": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_dir", type=Path, help="local pinned PokéAPI data/v2/csv")
    args = parser.parse_args()
    print(json.dumps(catalog(args.csv_dir), ensure_ascii=True, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
