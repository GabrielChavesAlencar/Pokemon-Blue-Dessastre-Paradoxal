"""KA23.4 offline identity bridge, not an engine resolver or PBS writer.

Optional authorized local PBS snapshots provide exact section/label evidence.
PokéAPI observations that do not identify a form are never stamped with one.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from kalos_xy_encounter_catalog import SOURCE_COMMIT, catalog

CROSSWALK = Path(__file__).resolve().parents[2] / "data/regions/kalos/xy-form-identities.json"
HEADER = re.compile(r"\[([A-Za-z][A-Za-z0-9_]*)(?:\s*,\s*(0|[1-9][0-9]*))?\]")
LABEL = re.compile(r"^(Name|FormName)\s*=\s*(.*?)\s*$")


def read_native(pokemon_pbs, forms_pbs):
    indexed = defaultdict(list)
    for path, kind in ((pokemon_pbs, "base"), (forms_pbs, "forms")):
        key = None
        for raw in Path(path).read_text(encoding="utf-8-sig").splitlines():
            line = raw.split("#", 1)[0].strip()
            if line.startswith("["):
                match = HEADER.fullmatch(line)
                key = None
                if match:
                    symbol, number = match.groups()
                    if (kind == "forms") == (number is not None):
                        key = (symbol, int(number or 0))
                        indexed[key].append(defaultdict(list))
            elif key is not None and (match := LABEL.fullmatch(line)):
                field, value = match.groups()
                indexed[key][-1][field].append(value)
    return indexed


def identity_index(document):
    if (document.get("schema") != 1 or document.get("region") != "KALOS"
            or document.get("purpose") != "FORM_IDENTITY_REFERENCE_ONLY"
            or document.get("activation") is not False
            or document["source"]["encounter_catalog_commit"] != SOURCE_COMMIT):
        raise ValueError("KA23_FORM_REFERENCE_SCOPE")
    entries, targets = {}, set()
    for entry in document["identities"]:
        identity = entry["source_identity"]
        target = entry["symbol"], entry["form_number"]
        if (identity in entries or target in targets
                or identity in document["blocked_observations"]
                or not entry["source_form_row"]
                or entry["observation_role"] not in {
                    "EXPLICIT_POKEMON_VARIANT", "EXPLICIT_FORM_LABEL_ONLY", "BASE_SYMBOL_ALIAS"
                }
                or entry["identity_field"] not in {"Name", "FormName"}
                or not isinstance(target[1], int) or target[1] < 0):
            raise ValueError(f"KA23_FORM_REFERENCE_DUPLICATE_OR_MALFORMED:{identity}")
        entries[identity] = entry
        targets.add(target)
    return entries


def local_identity(entry, native):
    if native is None:
        return "NO_AUTHORIZED_LOCAL_PBS_EVIDENCE"
    symbol, number = entry["symbol"], entry["form_number"]
    base = native.get((symbol, 0), ())
    if len(base) != 1:
        return "BASE_SYMBOL_MISSING_OR_AMBIGUOUS"
    section = native.get((symbol, number), ())
    if len(section) != 1:
        return "EXACT_FORM_SECTION_MISSING_OR_AMBIGUOUS"
    field, expected = entry["identity_field"], entry["expected_label"]
    if section[0].get(field) != [expected]:
        return "FIELD_OR_LABEL_MISSING_DIFFERENT_OR_REPEATED"
    # Refuse both a duplicate explicit label on another index and duplicate
    # definitions containing that label. No other native index is a fallback.
    hits = [
        slot for (species, slot), sections in native.items() if species == symbol
        for fields in sections if expected in fields.get(field, ())
    ]
    if hits != [number]:
        return "LABEL_AMBIGUOUS_ACROSS_NATIVE_SECTIONS"
    return "EXACT_AUTHORIZED_PBS_IDENTITY_ONLY"


def report(reference, document, native=None):
    if (reference.get("region") != "KALOS" or reference.get("purpose") != "XY_REFERENCE_ONLY"
            or reference["source"]["commit"] != SOURCE_COMMIT):
        raise ValueError("KA23_FORM_ENCOUNTER_REFERENCE_MISMATCH")
    entries = identity_index(document)
    blocked = document["blocked_observations"]
    audit = {key: local_identity(entry, native) for key, entry in entries.items()}
    holds, candidates = [], []
    for row in reference["tables"]:
        for sighting in row["edition_rows"]:
            observed = sighting["pokemon"]
            if observed not in entries and observed not in blocked:
                continue  # Species outside this narrowly scoped form audit.
            match = entries.get(observed)
            observation = {
                "source_location": row["location"], "source_area_id": row["source_area_id"],
                "source_area": row["area"], "source_method": row["source_method"],
                "version": sighting["version"], "pokemon": observed,
                "source_record": sighting["source_record"],
            }
            if observed in blocked:
                holds.append(observation | {"reason": blocked[observed]})
            elif (not match["source_pokemon_row"] or match["observation_role"]
                    not in {"EXPLICIT_POKEMON_VARIANT", "BASE_SYMBOL_ALIAS"}):
                holds.append(observation | {"reason": "FORM_LABEL_NOT_ENCOUNTER_EVIDENCE"})
            else:
                candidates.append(observation | {"local_identity_status": audit[observed]})
    return {
        "schema": 1, "region": "KALOS", "activation": False,
        "purpose": "FORM_EVIDENCE_REPORT_NOT_ENCOUNTER_ASSIGNMENT",
        "reference_identities": len(entries),
        "identity_status": audit,
        "forms_explicit_in_observations": candidates,
        "form_observations_held": holds,
        "encounter_policy_enabled": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_dir", type=Path)
    parser.add_argument("--pokemon-pbs", type=Path)
    parser.add_argument("--forms-pbs", type=Path)
    args = parser.parse_args()
    if bool(args.pokemon_pbs) != bool(args.forms_pbs):
        parser.error("Provide both authorized local PBS snapshots or neither.")
    native = read_native(args.pokemon_pbs, args.forms_pbs) if args.pokemon_pbs else None
    document = json.loads(CROSSWALK.read_text(encoding="utf-8"))
    print(json.dumps(report(catalog(args.csv_dir), document, native),
                     ensure_ascii=True, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
