"""Read-only original USUM route/party checkpoint; no game or save access."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
PIN = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
DECADES = f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{PIN}/"
ESS = "https://raw.githubusercontent.com/Maruno17/pokemon-essentials/v21.1/"
PINS = {
    "pokemon": (DECADES, "PBS/pokemon.txt", "039f1ec8e19aa0cd3328793ffeaf83a68ca9baef"),
    "abilities": (DECADES, "PBS/abilities.txt", "7aa4fac8a5c89addef4679a2575e1181cd6e01f8"),
    "moves": (DECADES, "PBS/moves.txt", "5f5f330bbbe8e886ea00e95c5c9c52fc7e9ed9d3"),
    "items": (DECADES, "PBS/items.txt", "60a775df6b53c673a63b01bf662e86c27c91504e"),
    "zitems": (DECADES, "PBS/items_zpower.txt", "246538802c2cffd8be2630d14cb0539bce421084"),
    "ref_moves": (ESS, "PBS/moves.txt", "0ee30413bb020096662ba68feeb1a06f1b942b2a"),
}
CHAIN = (
    ("verdant_trial", 6032), ("nebby_recon_battle", 6037),
    ("nebby_lillie_meadow_return", 6036), ("hau_post_verdant", 6012),
    ("kukui_route3_invitation", 6012), ("route1_return", 6010),
    ("iki_return_and_hala_contact", 6000),
)
MAPKEYS = {
    6000: "iki_town", 6010: "route_01", 6012: "route_03",
    6032: "verdant_cavern", 6036: "melemele_meadow", 6037: "seaward_cave",
    6001: "hauoli_city", 6035: "big_wave_beach",
}
VARIANTS = {"Ultra Sun": ("Dulse", "Zossie", "male"),
            "Ultra Moon": ("Soliera", "Phyco", "female")}
MOVES = ("GROWL", "SANDATTACK", "BABYDOLLEYES", "HEADBUTT")


def require(test, message):
    if not test:
        raise ValueError(message)


def validate_source_identity(catalog, registry, verdant, grand_trial):
    maps = catalog["maps"]
    for mid, name in MAPKEYS.items():
        rows = [r for r in maps if r["id"] == mid]
        require(len(rows) == 1 and rows[0]["key"] == "alola:usum:" + name
                and rows[0]["state"] == "reference_only", f"Alola {mid} changed; review any promotion explicitly")
        owners = [(k, r) for k, r in registry["maps"].items() if r["id"] == mid]
        require(len(owners) == 1 and owners[0][0] == rows[0]["key"]
                and owners[0][1]["owner"] == "alola" and owners[0][1]["state"] == "reserved",
                f"unsafe Alola ownership: {mid}")
    require(verdant["reference_id"] == 6032 and set(verdant["variants"]) == {"ULTRA_SUN", "ULTRA_MOON"}
            and verdant["candidate_only"] is True and verdant["active"] is False,
            "Verdant source no longer candidate-only")
    require(grand_trial["expected_receipts"] == ["verdant_trial", "nebby_return", "iki_return"]
            and grand_trial["venue_reference"] == 6000
            and grand_trial["awards_live"] is False and grand_trial["region_linked"] is False,
            "prior Hala gate no longer inert; manual review required")


def candidate_party_fragment(edition):
    """Actual PBS party fields, intentionally no trainer class, header or event."""
    _, _, gender = VARIANTS[edition]
    return (f"Pokemon = FURFROU,13\n"
            f"    Moves = {','.join(MOVES)}\n"
            f"    Ability = FURCOAT\n    Gender = {gender}\n").encode("ascii")


def pinned(key):
    base, path, expected = PINS[key]
    with urlopen(base + path, timeout=30) as response:
        data = response.read(3_000_001)
    actual = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    require(len(data) <= 3_000_000 and actual == expected, f"pin changed: {key}")
    return data.decode("utf-8-sig")


def section(body, id):
    heads = list(re.finditer(r"(?m)^\[([^]\r\n]+)\][ \t]*(?:#[^\r\n]*)?\r?$", body))
    hits = [i for i, m in enumerate(heads) if m[1] == id]
    require(len(hits) == 1, f"missing or duplicate PBS [{id}]")
    idx = hits[0]
    stop = heads[idx + 1].start() if idx + 1 < len(heads) else len(body)
    found = re.findall(r"(?m)^[ \t]*(\w+)[ \t]*=[ \t]*([^#\r\n]+)", body[heads[idx].end():stop])
    require(len(dict(found)) == len(found), f"duplicate PBS keys in {id}")
    return {k: v.strip() for k, v in found}


def check_stock():
    stock_moves, reference = pinned("moves"), pinned("ref_moves")
    require("FURCOAT" in section(pinned("pokemon"), "FURFROU")["Abilities"].split(",")
            and section(pinned("abilities"), "FURCOAT")["Name"] == "Fur Coat", "Furfrou capability absent")
    for move in MOVES:
        section(stock_moves, move)
        section(reference, move)
    raw = section(stock_moves, "SANDATTACK")
    restored = section(reference, "SANDATTACK")
    require(raw["Category"] == "Physical" and raw["Power"] == "60"
            and raw["FunctionCode"] == "LowerTargetAttack1", "review changed Decades Sand Attack")
    require(restored["Category"] == "Status" and restored["FunctionCode"] == "LowerTargetAccuracy1"
            and "Power" not in restored, "review changed Essentials Sand Attack")
    item = section(pinned("zitems"), "FIGHTINIUMZ")
    require(set(item["Flags"].split(",")) >= {"KeyItem", "ZCrystal"}
            and item["Move"] == "ALLOUTPUMMELING", "wrong Hala item")
    tm = section(pinned("items"), "TM54")
    require((tm["FieldUse"], tm["Move"]) == ("TR", "FALSESWIPE"), "review changed Kukui reward compatibility")
    return {"sand_attack": {"raw": "damage_and_attack_down", "restored_reference": "accuracy_down"},
            "hala_z_crystal": "FIGHTINIUMZ",
            "kukui_tm54_stock": "consumable_FALSESWIPE",
            "ride_runtime_verified": False, "active_awards": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-stock", action="store_true")
    args = parser.parse_args()
    data = lambda name: json.loads((HERE / name).read_text(encoding="utf8"))
    validate_source_identity(data("alola_lab_candidate.json"), data("extended_registry.json"),
                             data("alola_verdant_trial_source_contract.json"), data("alola_hala_grand_trial_contract.json"))
    print(json.dumps({"scope": "qa_source_only", "route": CHAIN,
        "party_fragments": {k: sha256(candidate_party_fragment(k)).hexdigest() for k in VARIANTS},
        "stock": check_stock() if args.verify_stock else None,
        "map_event_bindings": 0, "receipts_created": 0, "rewards_granted": 0, "akala_open": False}))
    print("MAPID_ALOLA_AL01AK_STORY_PREREQUISITES_SOURCE_OK")


if __name__ == "__main__":
    main()
