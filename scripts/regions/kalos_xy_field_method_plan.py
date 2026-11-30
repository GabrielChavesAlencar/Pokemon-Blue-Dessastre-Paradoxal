"""KA23.3 offline symbolic method plan. Not an encounter installer.

Use the KA23.1 pinned local CSV directory as input. Never emit PBS files, bind
numerical game map IDs, promote preview rates, or register Habitat/site data.
"""
import argparse
import json
from pathlib import Path

from kalos_xy_encounter_catalog import SOURCE_COMMIT, catalog

PLAN = Path(__file__).resolve().parents[2] / "data/regions/kalos/xy-field-method-plan.json"


def exact_key(row, method_key):
    return row["location"], row["area"], row[method_key]


def route_methods(reference, plan):
    if (reference.get("purpose") != "XY_REFERENCE_ONLY"
            or reference.get("region") != "KALOS"
            or reference["source"]["commit"] != SOURCE_COMMIT
            or plan.get("region") != "KALOS" or plan.get("activation") is not False
            or plan.get("schema") != 1 or plan.get("catalog_commit") != SOURCE_COMMIT):
        raise ValueError("KA23_METHOD_REFERENCE_SCOPE")
    exact = {}
    for link in plan["explicit_source_links"]:
        key = exact_key(link, "method")
        if (key in exact or key[2] not in plan["requirements"]
                or link["map"] not in plan["map_candidates"].get(key[0], ())
                or link["proof"] != "AUTHORED_SOURCE_PREVIEW_ONLY"):
            raise ValueError(f"KA23_INVALID_EXPLICIT_METHOD_LINK:{key}")
        exact[key] = link
    plans, matched = [], set()
    for row in reference["tables"]:
        location, area, method = exact_key(row, "source_method")
        key = (location, area, method)
        proof = exact.get(key)
        candidates = plan["map_candidates"].get(location, [])
        requirements = list(plan["requirements"].get(method, ("METHOD_REVIEW",)))
        reason = plan["special_locations"].get(location)
        if method == "walk" and row["habitat_family"] == "WALK_CAVE_TERRAIN_TBD":
            requirements.append("CAVE_SCOPE_EXACT")
        if not reason and row["binding_state"] == "OPAQUE_SOURCE_AREA":
            requirements.append("SOURCE_INDOOR_SUBAREA_REVIEW")
            state = "HOLD_OPAQUE_SOURCE_AREA"
        elif reason:
            state = reason
        elif proof:
            state = "AUTHORED_SYMBOL_AND_METHOD_SOURCE_ONLY"
            matched.add(key)
        elif not candidates:
            state = "HOLD_UNMAPPED_LOCATION"
        elif len(candidates) > 1:
            state = "HOLD_PARTITION_NO_FANOUT"
        else:
            state = "HOLD_TILE_AND_TRIGGER_PROOF"
        plans.append({
            "source_location": location, "source_area": area, "source_method": method,
            "source_area_id": row["source_area_id"], "habitat_family": row["habitat_family"],
            "edition_record_count": len(row["edition_rows"]),
            "requires_condition_review": any(e["conditions"] for e in row["edition_rows"]),
            "candidate_map_symbols": list(candidates),
            "authored_source": proof,
            "requirements": requirements,
            "status": state,
            "can_publish_or_inject": False,
        })
    # Prevent a stale source-only link from silently falling back to the route
    # family; QA must review the exact upstream area before using the output.
    if set(exact) != matched:
        raise ValueError(f"KA23_EXPLICIT_METHOD_LINK_NOT_CONSUMED:{sorted(set(exact)-matched, key=str)}")
    return {
        "schema": 1, "purpose": "SYMBOLIC_METHOD_ROUTING_ONLY", "region": "KALOS",
        "catalog_commit": SOURCE_COMMIT, "activation": False,
        "explicit_link_count": len(matched), "area_method_count": len(plans),
        "rows": plans,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_dir", type=Path, help="local pinned PokéAPI data/v2/csv")
    args = parser.parse_args()
    reference = catalog(args.csv_dir)
    print(json.dumps(route_methods(reference, json.loads(PLAN.read_text("utf-8"))),
                     ensure_ascii=True, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
