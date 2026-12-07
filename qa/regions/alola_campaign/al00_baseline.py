"""Read-only AL00: verify the campaign's reference inventory before composing maps."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LAB = ROOT / "qa" / "mapid_lab"
PREFIX = "alola:usum:"
ROLES = {
    "new_game_start": ("player_home", 6027, "story"),
    "regional_agent_arrival": ("route_01", 6010, "regional"),
    "route_01_starter_choice": ("route_01", 6010, "story"),
}
PILOT = {
    "iki_town": 6000,
    "route_03": 6012,
    "trainers_school": 6030,
    "verdant_cavern": 6032,
    "melemele_meadow": 6036,
    "seaward_cave": 6037,
}


def require(test, message):
    if not test:
        raise ValueError(message)


def check(catalog, registry):
    rows = catalog["maps"]
    registered = registry["maps"]
    keys = {row["key"]: row for row in rows}
    require(len(keys) == len(rows) == 94, "Alola reference count/keys changed; review first")
    require({row["id"] for row in rows} == set(range(6000, 6094)),
            "Alola reference numbers changed; review first")
    by_id = Counter(row["id"] for row in registered.values())
    owned = {key for key, row in registered.items() if row["owner"] == "alola"}
    require(set(keys) == owned, "Alola registry ownership differs from the reference ledger")
    for key, row in keys.items():
        slot = registered[key]
        require(key.startswith(PREFIX) and row["state"] == "reference_only"
                and slot["id"] == row["id"] and by_id[row["id"]] == 1
                and slot["state"] == "reserved",
                f"invalid reservation, collision or unreviewed promotion: {key}")
    require(all(row["owner"] == "alola" for row in registered.values()
                if 6000 <= row["id"] <= 6999), "foreign owner in Alola's block")
    roles = catalog["roles"]
    for name, (key, number, scope) in ROLES.items():
        full_key = PREFIX + key
        hits = [row for row in roles if row["role"] == name]
        require(hits == [{"role": name, "map": full_key, "scope": scope, "position": None}]
                and keys[full_key]["id"] == number,
                f"entry role or position changed without review: {name}")
    for key, number in PILOT.items():
        require(keys[PREFIX + key]["id"] == number, f"pilot reference changed: {key}")
    return {"references": len(rows), "registry_entries_read": len(registered),
            "source_only": True, "native": False, "installed": False,
            "entry_positions_set": 0, "map_ids_allocated": 0}


if __name__ == "__main__":
    read = lambda name: json.loads((LAB / name).read_text(encoding="utf-8"))
    print(json.dumps(check(read("alola_lab_candidate.json"), read("extended_registry.json"))))
    print("ALOLA_AL00_REFERENCE_AND_ENTRY_ROLES_OK")
