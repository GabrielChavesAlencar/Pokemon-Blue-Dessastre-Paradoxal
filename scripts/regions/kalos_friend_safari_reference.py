"""KA25.5 read-only Friend Safari species identity review, never a spawn list."""
import argparse
import json
from pathlib import Path
import re

from kalos_xy_encounter_catalog import SOURCE_COMMIT, catalog

TYPES = frozenset(("normal", "fire", "fighting", "water", "flying", "grass", "poison",
                   "electric", "ground", "psychic", "rock", "ice", "bug", "dragon",
                   "ghost", "dark", "steel", "fairy"))
SLOTS = {f"friend-safari-slot-{n}": n for n in (1, 2, 3)}
KEY = re.compile(r"[a-z][a-z0-9-]{1,32}")
MAX_INPUT_BYTES = 65_536


def audit(reference, profile):
    if (reference.get("region") != "KALOS" or reference.get("purpose") != "XY_REFERENCE_ONLY"
            or reference["source"]["commit"] != SOURCE_COMMIT):
        raise ValueError("FSAFARI_REFERENCE_SCOPE")
    if (not isinstance(profile, dict) or set(profile) != {
            "schema", "purpose", "region", "catalog_commit", "pens"}
            or type(profile["schema"]) is not int or profile["schema"] != 1
            or profile["purpose"] != "SYNTHETIC_OFFLINE_SAFARI_REVIEW"
            or profile["region"] != "KALOS" or profile["catalog_commit"] != SOURCE_COMMIT
            or not isinstance(profile["pens"], list) or not 1 <= len(profile["pens"]) <= 18):
        raise ValueError("FSAFARI_LOCAL_PROFILE_SCOPE")
    # Upstream facts only. Different forms, versions, types and slot
    # memberships stay distinct. No rarity, intensity, hidden ability or rates.
    membership = set()
    for entry in reference["tables"]:
        if (entry["location"] != "friend-safari" or entry["source_method"] != "walk"
                or entry["area"] not in TYPES):
            continue
        for row in entry["edition_rows"]:
            conditions = row["conditions"]
            if (len(conditions) == 1 and conditions[0] in SLOTS
                    and row["min_level"] == row["max_level"] == 30):
                membership.add((entry["area"], row["version"], SLOTS[conditions[0]], row["pokemon"]))
    seen = set()
    count = 0
    for pen in profile["pens"]:
        if not isinstance(pen, dict) or set(pen) != {"type", "edition", "slots"}:
            raise ValueError("FSAFARI_PROFILE_SHAPE")
        typ, edition, slots = pen["type"], pen["edition"], pen["slots"]
        if (not isinstance(typ, str) or typ not in TYPES or typ in seen
                or not isinstance(edition, str) or edition not in {"x", "y"}
                or not isinstance(slots, list) or len(slots) not in (2, 3)):
            raise ValueError("FSAFARI_PEN_SHAPE")
        seen.add(typ)
        used = set()
        for n, identity in enumerate(slots, 1):
            if (not isinstance(identity, str) or not KEY.fullmatch(identity)
                    or identity in used or (typ, edition, n, identity) not in membership):
                raise ValueError(f"FSAFARI_SOURCE_MEMBERSHIP_NOT_EXACT:{typ}/{n}")
            used.add(identity)
            count += 1
    return {
        "schema": 1, "region": "KALOS", "purpose": "OFFLINE_FRIEND_SAFARI_REVIEW_ONLY",
        "catalog_commit": SOURCE_COMMIT, "pens_checked_for_source_membership": len(seen),
        "slots_checked": count, "writes_game_data": False, "activates_encounters": False,
        "slot_3_is_not_unlocked": True, "native_symbol_form_and_authorization_unverified": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_dir", type=Path)
    parser.add_argument("synthetic_profile", type=Path)
    args = parser.parse_args()
    p = args.synthetic_profile
    if p.is_symlink() or not p.is_file() or p.stat().st_size > MAX_INPUT_BYTES:
        parser.error("Use a small, detached nonsymlink synthetic profile.")
    with p.open("rb") as f:
        raw = f.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        parser.error("The detached synthetic profile exceeds the byte limit.")
    print(json.dumps(audit(catalog(args.csv_dir), json.loads(raw)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
