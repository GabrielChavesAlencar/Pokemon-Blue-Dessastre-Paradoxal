"""Existing-slot-only Coastal Dex source and Route 8 arrival actions."""
import json
from pathlib import Path

from build_johto_events import event_page, ruby
from pbs import catalogue

ROOT = Path(__file__).resolve().parents[2]
CANON = ROOT / "data/regions/kalos/coastal-dex.json"
RUNTIME = "KalosCoastalDex.rb"
PROFILE = "kalos-coastal-dex-source.json"
PLAN = "kalos-coastal-dex-mount-plan.json"
UNMOUNTED = (RUNTIME, PROFILE, PLAN)
NPCS = (
    (1101, (21, 8), "KALOS_COASTAL_SINA", False),
    (1102, (21, 11), "KALOS_COASTAL_DEXIO", False),
    (1103, (22, 9), "KALOS_COASTAL_ARRIVAL", True),
)


def source_fragments(base):
    raw = CANON.read_bytes()
    data = json.loads(raw)
    entries = data["entries"]
    idents = {row["species"] for row in entries}
    if (data.get("key") != "KALOS_COASTAL" or len(entries) != 153 or
            len(idents) != 153 or [row["coastal"] for row in entries] != list(range(1, 154))):
        raise ValueError("Pokédex Costeira incompleta.")
    missing = idents - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"O catálogo base não contém a Dex Costeira oficial: {sorted(missing)}")
    plan = {
        "schema": 1, "region": "KALOS", "status": "UNMOUNTED",
        "label": data["list_name"], "profile_mount": "Data/blue-kalos-coastal-dex.json",
        "native_regional_slot": None,
        "may_rename_or_replace_dex": False, "may_migrate_saves": False,
        "requires": [
            "existing exact ordered regional list in Essentials 21.1 native data",
            "matching Pokédex menu label, manual list-selection mode, native save width including National",
            "base player has the Pokédex through existing game progression",
        ],
    }
    return {
        RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes(),
        PROFILE: raw,
        PLAN: (json.dumps(plan, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
    }


def bind_events(obj, area, walkable, ports, marker):
    if area != "R08_ALTA":
        return []
    events = obj.attrs["@events"]
    blocked = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    blocked |= {tuple(port[key]) for port in ports for key in ("trigger", "standing")}
    spots = {point for _, point, _, _ in NPCS}
    if spots & blocked or not spots <= walkable:
        raise ValueError("A chegada da Pokédex Costeira conflita com o terreno ou portais.")
    result = []
    for event_id, point, name, touch in NPCS:
        if event_id in events:
            raise ValueError("ID local existente no evento da Dex Costeira.")
        x, y = point
        call = "BlueKalosCoastalDex.supply(true)" if touch else "BlueKalosCoastalDex.supply"
        page = event_page(script=call, sprite="" if touch else marker, touch=touch)
        events[event_id] = ruby("RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
                                pages=[page])
        result.append({"event": event_id, "name": name, "tile": point})
    return result
