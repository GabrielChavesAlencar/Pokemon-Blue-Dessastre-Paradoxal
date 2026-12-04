"""UN02 preflight: compare the White BW opener to the existing, unchanged pilot."""
import json

from source_inventory import CANDIDATE, ROOT, opening, require, source_json
from audit_unova_u07_events import STARTERS, apply_event, empty_state, load_project
from un01_rival_source import verify_lab_anchor

# Narrative targets only. No coordinates, event IDs, transfers or patch are generated.
STOPS = (
    ("STARTER_GIFT", opening.BEDROOM),
    ("BIANCA_FIRST_BATTLE", opening.BEDROOM),
    ("CHEREN_FIRST_BATTLE", opening.BEDROOM),
    ("MOM_XTRANSCEIVER", opening.HOUSE),
    ("VISIT_BIANCA_HOME", None),
    ("JUNIPER_LAB_POKEDEX", opening.LAB),
    ("MOM_TOWN_MAP", opening.NUVEMA),
    ("ROUTE1_GROUP", opening.ROUTE),
    ("JUNIPER_CAPTURE_TUTORIAL", opening.ROUTE),
    ("ACCUMULA_CENTER_INTRO", opening.CENTER),
    ("PLASMA_SPEECH", opening.ACCUMULA),
    ("N_FIRST_BATTLE", opening.ACCUMULA),
    ("ROUTE2_PASSAGE", None),
)
PILOT_EDGES = (
    (opening.BEDROOM, opening.HOUSE), (opening.HOUSE, opening.NUVEMA),
    (opening.NUVEMA, opening.LAB), (opening.NUVEMA, opening.ROUTE),
    (opening.ROUTE, opening.ACCUMULA), (opening.ACCUMULA, opening.CENTER),
)


def reconcile_targets(events, maps, edges):
    require(tuple(e["key"] for e in events) == tuple("UNOVA_U07_" + name for name, _ in STOPS),
            "White prologue order changed")
    require(all((a, b) in edges and (b, a) in edges for a, b in PILOT_EDGES),
            "authored opening has a missing round-trip")
    require(maps["UNOVA_ROUTE_02"]["id"] == 4047 and maps["UNOVA_ROUTE_02"]["source"] == "reference_only",
            "UN02 cannot open Route 2")
    require(maps["UNOVA_NS_CASTLE"]["id"] == 4040 and maps["UNOVA_NS_CASTLE"]["source"] == "reference_only",
            "UN02 cannot open N's Castle")
    require(not any("BIANCA" in symbol for symbol in maps), "re-audit Bianca's home instead of auto-assigning it")
    result = {}
    for event, (suffix, target) in zip(events, STOPS, strict=True):
        require(all(event[field] is None for field in ("map_id", "event_id", "coordinates", "source_event_id"))
                and event["installed"] is False and event["game_exe_tested"] is False,
                "native event proof cannot be inferred: " + suffix)
        if target is None:
            result[suffix] = {"candidate": None, "status": "UNRESOLVED_HOME" if suffix == "VISIT_BIANCA_HOME"
                              else "UN03_ROUTE_02_REFERENCE_ONLY"}
        else:
            require(maps[target]["source"] == "authored_opening", "missing pilot terrain: " + target)
            result[suffix] = {"candidate": target, "status": "EXISTING_TERRAIN_NO_EVENT_BINDING"}
    return result


def simulate_paths(events):
    paths = []
    for chosen in STARTERS:
        for rival_outcome in ("WIN", "LOSS"):
            state = empty_state()
            for event in events:
                key = event["key"]
                if key == "UNOVA_U07_N_FIRST_BATTLE":
                    lost = apply_event(events, state, key, outcome="LOSS")
                    require(lost["state"] == state and not lost["effects"], "N loss must allow retry only")
                    try:
                        apply_event(events, state, "UNOVA_U07_ROUTE2_PASSAGE")
                    except ValueError:
                        pass
                    else:
                        raise ValueError("N loss cannot open the next contract")
                result = apply_event(
                    events, state, key, starter=chosen if event["kind"] == "choice" else None,
                    outcome=("WIN" if key == "UNOVA_U07_N_FIRST_BATTLE" else rival_outcome)
                    if event["kind"] == "battle" else None,
                )
                state = result["state"]
                repeat = apply_event(events, state, key)
                require(repeat["state"] == state and not repeat["effects"], "duplicate event effect: " + key)
            require(len(state["completed_events"]) == len(STOPS) and state["starter"] == chosen,
                    "incomplete simulated opening")
            require(state["rewards"] == {"KEY_ITEM:XTRANSCEIVER": 1, "KEY_ITEM:POKEDEX": 1, "KEY_ITEM:TOWN_MAP": 1,
                                        "ITEM:POKE_BALL": 5, "STORY_TOKEN:ROUTE_2_PASSAGE_READY": 1},
                    "unexpected simulated rewards")
            paths.append({"starter": chosen, "rivals": rival_outcome, "n_retry": True})
    return paths


def inspect_prologue():
    verify_lab_anchor()
    doc, events = load_project(ROOT)
    require(doc["can_install"] is False, "UN02 preflight is not an install receipt")
    maps = {row["symbol"]: row for row in source_json((ROOT / CANDIDATE).read_bytes())["maps"]}
    _, geometry = opening.generate()
    edges = {(symbol, door["destination"]) for symbol, row in geometry["maps"].items()
             for door in row["candidate_doors"]}
    return {"events": reconcile_targets(events, maps, edges), "paths_only_in_memory": simulate_paths(events),
            "native_events_added": 0, "new_playable_phases": 0, "can_install": False}


if __name__ == "__main__":
    print("UNOVA_UN02_WHITE_PROLOGUE_PREFLIGHT_ONLY", json.dumps(inspect_prologue(), sort_keys=True))
