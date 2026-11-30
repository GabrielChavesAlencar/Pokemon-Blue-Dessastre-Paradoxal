"""KA23.5: offline read-only bridge for Kalos native/Habitat parity review.

Consumes pinned X/Y CSV facts and an optional detached, symbolic runtime
snapshot provided by the operator. No game reader, installer, exporter to
PBS/site, engine hook, fallback weights, or changes to player progress.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from kalos_xy_encounter_catalog import SOURCE_COMMIT, catalog
from kalos_xy_field_method_plan import PLAN, route_methods
from kalos_xy_form_reference import CROSSWALK, identity_index, local_identity, read_native

# Explicit supported method identities from BlueHabitat::METHODS. These do not
# assert the terrain on any map. Do not collapse walk, flowers or rough terrain.
NATIVE_METHOD = {
    "surf": "Water", "old-rod": "OldRod", "good-rod": "GoodRod",
    "super-rod": "SuperRod", "rock-smash": "RockSmash",
}
SYMBOL = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
HASH = re.compile(r"[a-f0-9]{64}")


def doc(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def evidence_key(r):
    return r["source_location"], r["source_area_id"], r["source_method"]


def read_snapshot(snapshot, native_digests):
    if snapshot is None:
        return {}, {}
    if (snapshot.get("schema") != 1 or snapshot.get("region") != "KALOS"
            or snapshot.get("purpose") != "DETACHED_KALOS_ENCOUNTER_SNAPSHOT"
            or snapshot.get("catalog_commit") != SOURCE_COMMIT
            or not HASH.fullmatch(snapshot.get("authorized_base_sha256", ""))):
        raise ValueError("KA23_PARITY_SNAPSHOT_SCOPE")
    if not native_digests or snapshot.get("species_pbs_sha256") != native_digests:
        raise ValueError("KA23_PARITY_PBS_DIGEST_MISMATCH")
    if not isinstance(snapshot.get("species_bindings"), dict):
        raise ValueError("KA23_PARITY_SPECIES_BINDINGS_MISSING")
    tables, symbols = {}, set()
    for t in snapshot["tables"]:
        k = evidence_key(t)
        native = t["map_symbol"], t["native_method"]
        if (k in tables or native in symbols or not SYMBOL.fullmatch(native[0])
                or t.get("edition") not in {"x", "y"}):
            raise ValueError(f"KA23_PARITY_SNAPSHOT_DUPLICATE_OR_INVALID:{k}")
        tables[k] = t
        symbols.add(native)
    return tables, snapshot["species_bindings"]


def check_species(source, bindings, identities, blocked, native):
    if source in blocked:
        return None, blocked[source]
    definition = identities.get(source)
    if definition:
        if definition["observation_role"] not in {"EXPLICIT_POKEMON_VARIANT", "BASE_SYMBOL_ALIAS"}:
            return None, "FORM_LABEL_NOT_ENCOUNTER_EVIDENCE"
        status = local_identity(definition, native)
        if status != "EXACT_AUTHORIZED_PBS_IDENTITY_ONLY":
            return None, status
        return (definition["symbol"], definition["form_number"]), None
    lookup = bindings.get(source)
    if lookup is None or native is None:
        return None, "NO_EXPLICIT_LOCAL_SPECIES_IDENTITY"
    # Ordinary species still require a reviewed explicit mapping and exact Name.
    # Named form equivalence must come from the pinned form crosswalk, never the
    # ordinary binding allowlist. Reject a target with any local positive form.
    symbol = lookup.get("symbol", "")
    name = lookup.get("expected_name")
    if (not SYMBOL.fullmatch(symbol) or lookup.get("form") != 0
            or not isinstance(name, str) or name.casefold() != source
            or any(s == symbol and f != 0 for s, f in native)):
        return None, "LOCAL_SPECIES_BINDING_NOT_UNAMBIGUOUS_ORDINARY"
    base = native.get((symbol, 0), ())
    if len(base) != 1 or base[0].get("Name") != [name] or base[0].get("FormName"):
        return None, "LOCAL_SPECIES_LABEL_MISMATCH"
    return (symbol, 0), None


def snapshot_distribution(table):
    slots = Counter()
    for r in table["slots"]:
        symbol = r["symbol"]
        form, lo, hi, weight = (r["form"], r["min_level"], r["max_level"], r["native_weight"])
        if (not SYMBOL.fullmatch(symbol) or any(type(v) is not int for v in (form, lo, hi, weight))
                or form < 0 or not 1 <= lo <= hi <= 100 or weight <= 0):
            return None
        slots[symbol, form, lo, hi] += weight
    return slots or None


def assess(table, source, route, bindings, identities, blocked, native):
    if table is None:
        return "NO_DETACHED_NATIVE_EVIDENCE"
    proof = route["authored_source"]
    if not proof:
        return "NO_EXACT_SYMBOLIC_ROUTE_METHOD_BINDING"
    if table["map_symbol"] != proof["map"]:
        return "SNAPSHOT_SYMBOL_OUTSIDE_PINNED_LINK"
    method = NATIVE_METHOD.get(source["source_method"])
    if method is None or table["native_method"] != method:
        return "UNSUPPORTED_OR_MISMATCHED_NATIVE_METHOD"
    if (table.get("terrain_and_trigger_evidence") != "REVIEWED_EXACT_ON_THIS_BASE"
            or not HASH.fullmatch(table.get("terrain_attachment_sha256", ""))):
        return "MISSING_REVIEWED_TERRAIN_AND_TRIGGER_EVIDENCE"
    if source["comparison_union"] is None:
        return "SOURCE_CONDITIONAL_SPECIAL_OR_INCOMPLETE"
    native_slots = snapshot_distribution(table)
    if not native_slots:
        return "NATIVE_SLOTS_MISSING_OR_MALFORMED"
    source_slots, claimed_symbols = Counter(), {}
    for entry in source["edition_rows"]:
        if entry["version"] != table["edition"]:
            continue
        target, reason = check_species(entry["pokemon"], bindings, identities, blocked, native)
        if reason:
            return reason
        if claimed_symbols.setdefault(target, entry["pokemon"]) != entry["pokemon"]:
            return "MULTIPLE_SOURCE_IDENTITIES_COLLIDE"
        source_slots[target + (entry["min_level"], entry["max_level"])] += entry["source_weight"]
    # Compare proportions against one edition, not provisional Blue authored
    # weights or the X/Y comparison union. Never make new rates.
    total_src, total_native = sum(source_slots.values()), sum(native_slots.values())
    if (total_src != 100 or source_slots.keys() != native_slots.keys()
            or any(source_slots[k] * total_native != native_slots[k] * total_src for k in source_slots)):
        return "NATIVE_DISTRIBUTION_DIFFERS_FROM_PINNED_EDITION"
    return "DETACHED_PARITY_ONLY"


def project(reference, routing, form_document, snapshot=None, native=None, native_digests=None):
    if (reference.get("region") != "KALOS" or reference.get("purpose") != "XY_REFERENCE_ONLY"
            or reference["source"]["commit"] != SOURCE_COMMIT
            or routing.get("region") != "KALOS" or routing.get("activation") is not False
            or routing.get("purpose") != "SYMBOLIC_METHOD_ROUTING_ONLY"
            or routing["catalog_commit"] != SOURCE_COMMIT):
        raise ValueError("KA23_PARITY_UPSTREAM_SCOPE")
    by_method = {evidence_key(r): r for r in routing["rows"]}
    tables, bindings = read_snapshot(snapshot, native_digests)
    identities = identity_index(form_document)
    blocked = form_document["blocked_observations"]
    source_keys = {(r["location"], r["source_area_id"], r["source_method"]) for r in reference["tables"]}
    if (source_keys != set(by_method) or len(source_keys) != len(reference["tables"])
            or len(by_method) != len(routing["rows"]) or set(tables) - set(by_method)):
        raise ValueError("KA23_PARITY_METHOD_KEYS_NOT_EXACT")
    decisions = []
    for source in reference["tables"]:
        k = source["location"], source["source_area_id"], source["source_method"]
        t = tables.get(k)
        state = assess(t, source, by_method[k], bindings, identities, blocked, native)
        decisions.append({
            "source_location": k[0], "source_area_id": k[1], "source_method": k[2],
            "status": state,
            "edition": t["edition"] if t and state == "DETACHED_PARITY_ONLY" else None,
            # No publication: live Habitat must independently apply visited,
            # seen/caught, active encounter_version and dynamic scaling gates.
            "can_list_in_habitat": False, "can_publish_to_site": False, "can_inject_pbs": False,
        })
    return {
        "schema": 1, "region": "KALOS", "purpose": "OFFLINE_NATIVE_HABITAT_PARITY_ONLY",
        "catalog_commit": SOURCE_COMMIT, "activation": False,
        "counts": dict(Counter(r["status"] for r in decisions)),
        "rows": decisions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_dir", type=Path)
    parser.add_argument("--detached-snapshot", type=Path)
    parser.add_argument("--pokemon-pbs", type=Path)
    parser.add_argument("--forms-pbs", type=Path)
    args = parser.parse_args()
    if bool(args.pokemon_pbs) != bool(args.forms_pbs):
        parser.error("Provide both local species PBS snapshots or neither.")
    reference = catalog(args.csv_dir)
    files = {"pokemon": args.pokemon_pbs, "pokemon_forms": args.forms_pbs}
    native = None
    digests = None
    if args.pokemon_pbs:
        digests = {key: sha256(path.read_bytes()).hexdigest() for key, path in files.items()}
        native = read_native(args.pokemon_pbs, args.forms_pbs)
        if digests != {key: sha256(path.read_bytes()).hexdigest() for key, path in files.items()}:
            raise ValueError("KA23_PARITY_PBS_EVIDENCE_CHANGED")
    projection = project(reference, route_methods(reference, doc(PLAN)), doc(CROSSWALK),
                         doc(args.detached_snapshot) if args.detached_snapshot else None,
                         native, digests)
    print(json.dumps(projection, sort_keys=True, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
