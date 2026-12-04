"""UN00: auditoria somente leitura das fronteiras da abertura e do final BW."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "qa/mapid_lab"), str(ROOT / "scripts/regions")]

from verify_fixture import loads
import unova_original_opening as opening

PINS = {
    "qa/mapid_lab/unova_lab_candidate.json": "12a5a0e77600c9b385d2bb0057f5b0ee422be664",
    "data/regions/unova-u03-areas.json": "734dfb5420753c7e7bb99a244b560c9d71a4d202",
    "scripts/regions/unova_original_opening.py": "46e03c5cc48998d2c7c1e683eee064038c70ab9d",
    "data/regions/unova-u07-nuvema-events.json": "3206dd224b8d8708429254f1284a947bbb86d6fa",
    "data/regions/unova-g02-elite-finale-contracts.json": "b3da810e4c33af6374dbdc29b326f74999b2d0be",
    "data/regions/unova-g02-postgame-contracts.json": "a9049f68130d977d025efa139d2a3e3b13f8cb32",
    "data/regions/unova-g03-elite-alder-rematch-contracts.json": "bf7c617bc586b3895aaf9a0c0f5c2c76b7f94903",
    "scripts/mapid_windows/JohtoTravel.rb": "809580c621d174e4be7a8bf0ea3bb45b3b03d898"
}
CANDIDATE = "qa/mapid_lab/unova_lab_candidate.json"
CATALOG = "data/regions/unova-u03-areas.json"
REGISTRY = "qa/mapid_lab/extended_registry.json"
STARTERS = "data/regions/unova-u07-nuvema-events.json"
FINALE = "data/regions/unova-g02-elite-finale-contracts.json"
POSTGAME = "data/regions/unova-g02-postgame-contracts.json"
LEAGUE = "data/regions/unova-g03-elite-alder-rematch-contracts.json"
TRAVEL = "scripts/mapid_windows/JohtoTravel.rb"
SEVEN = (opening.BEDROOM, opening.HOUSE, opening.NUVEMA, opening.LAB, opening.ROUTE, opening.ACCUMULA, opening.CENTER)


def unique(pairs):
    result = {}
    for key, val in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = val
    return result


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git_blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def source_json(raw):
    return json.loads(raw, object_pairs_hook=unique)


def inspect_snapshot(read=None):
    read = read or (lambda name: (ROOT / name).read_bytes())
    raw = {name: read(name) for name in (*PINS, REGISTRY)}
    require(all(git_blob(raw[name]) == sha for name, sha in PINS.items()), "source pin mismatch")
    candidate, catalog, registry = [source_json(raw[name]) for name in (CANDIDATE, CATALOG, REGISTRY)]
    starter, finale, postgame, league = [source_json(raw[name]) for name in (STARTERS, FINALE, POSTGAME, LEAGUE)]
    require(
        catalog["state"] == "PLANNED_REFERENCE_ONLY"
        and catalog["reference_version"] == "WHITE_BW"
        and len({row["key"] for row in catalog["areas"]}) == len(catalog["areas"]) == 74
        and all(r["source_map_id"] is None and r["destination_map_id"] is None for r in catalog["areas"]),
        "symbolic focus changed",
    )
    require(candidate["allow_save_migration"] is False and candidate["legacy_aliases"] == [], "unsafe legacy behavior")
    items = candidate["maps"]
    require(len(items) == 78 and {r["id"] for r in items} == set(range(4000, 4078)), "reservation scope changed")
    require({r["symbol"] for r in items if r["source"] == "authored_opening"} == set(SEVEN)
            and Counter(r["source"] for r in items) == {"authored_opening": 7, "reference_only": 71},
            "promotion of reference-only map")
    index = registry["maps"]
    owner_ids = [v["id"] for v in index.values()]
    require(len(set(owner_ids)) == len(owner_ids), "colliding owner IDs")
    for row in items:
        own = index.get(row["key"], {})
        require(own.get("id") == row["id"] and own.get("owner") == "unova" and own.get("state") == "reserved",
                "candidate owner or state changed")
    require({k for k, v in index.items() if v["owner"] == "unova"} == {r["key"] for r in items},
            "Unova keys differ from baseline")
    by_symbol = {r["symbol"]: r for r in items}
    for symbol, ident in {"UNOVA_NS_CASTLE": 4040, "UNOVA_ELITE_FOUR": 4022, "UNOVA_POKEMON_LEAGUE": 4045,
                          "UNOVA_ROUTE_02": 4047, "UNOVA_STRIATON_CITY": 4066, "UNOVA_STRIATON_GYM": 4067,
                          "UNOVA_DREAMYARD": 4018}.items():
        require(by_symbol[symbol]["id"] == ident and by_symbol[symbol]["source"] == "reference_only",
                "unused story area was not preserved")
    files, report = opening.generate()
    require(set(report["maps"]) == set(SEVEN), "unexpected opening inventory")
    links = set()
    for name, row in report["maps"].items():
        world = loads(files[row["file"]])
        require(world.name == "RPG::Map" and not world.attrs["@events"], "source terrain must contain no runtime events")
        for d in row["candidate_doors"]:
            require(len(d["threshold"]) == len(d["arrival"]) == 2, "malformed authored door")
            links.add((name, d["destination"]))
    require(len(links) == 12 and all((b, a) in links for a, b in links), "non-reciprocal opening door")
    require(starter["starter_choices"] == ["SNIVY", "TEPIG", "OSHAWOTT"]
            and len(starter["rival_starter_by_player"]) == 3 and starter["can_install"] is False,
            "starter plans are not an install receipt")
    require(finale["legendary_captured"] is False and finale["can_install"] is False
            and len(finale["required_badges"]) == 8 and finale["elite_order"] == "ANY_ORDER_ONCE_EACH"
            and [e["stage"] for e in finale["castle_events"]] == list(range(5))
            and finale["castle_events"][1]["id"] == "UNOVA_G023_ZEKROM_STORY_GATE"
            and all(e["native_event_id"] is None and e["native_map_id"] is None for e in finale["castle_events"]),
            "old White finale must stay symbolic")
    require(league["campaign_order"] == "ANY_ORDER_FOUR_ELITE_NO_ALDER"
            and league["rematch_order"] == "ANY_ORDER_FOUR_ELITE_THEN_ALDER"
            and postgame["league_rematch"]["champion_key"] == "ALDER"
            and postgame["can_install"] is False, "cannot infer completed league from the first Elite Four")
    require(b"def self.unova_points" in raw[TRAVEL] and b"Map4002.rxdata" in raw[TRAVEL]
            and b"Agente Regional Unova" in raw[TRAVEL], "historic travel anchor differs")
    return {"owned_reservations": 78, "authored_terrain": 7, "reference_only": 71, "opening_doors": 12,
            "castle_reference_id": 4040, "native_campaign_acceptance_added": 0, "can_install": False}


if __name__ == "__main__":
    print("UNOVA_UN00_SOURCE_AND_MAPID_BASELINE_ONLY", json.dumps(inspect_snapshot(), sort_keys=True))
