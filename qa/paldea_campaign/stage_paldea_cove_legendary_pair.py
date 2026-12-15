"""Activate the signed lower-cove actor only in a disposable merged stage."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from paldea_cabo_poco import serialize

NAME = b"Paldea: companion in the lower cove [QA]"
OLD = b"PaldeaOpeningCovePath.contact(@event_id, get_character(0))"
NEW = (b"if PaldeaCoveLegendaryPair.available($PokemonGlobal); "
       b"PaldeaCoveLegendaryPair.on_interact(@event_id, get_character(0)); "
       b"else; PaldeaOpeningCovePath.contact(@event_id, get_character(0)); end")


def mount(raw):
    m, dims, before = read_cells(raw)
    rows = m.attrs["@events"]
    owned = [(k, v) for k, v in rows.items() if v.attrs["@name"] == NAME]
    if len(owned) != 1:
        raise ValueError("Expected one signed cove actor")
    eid, evt = owned[0]
    if dims != (52, 67) or (evt.attrs["@x"], evt.attrs["@y"]) != (12, 58) or before[58*52+11] != 385:
        raise ValueError("Wrong cove or stance geometry")
    pages = evt.attrs["@pages"]
    if len(pages) != 3:
        raise ValueError("Expected an invisible page and the two edition pages")
    for p, tag, species in zip(pages[1:], (b"A", b"B"), (b"KORAIDON", b"MIRAIDON")):
        a = p.attrs
        flag = a["@condition"].attrs
        actual_sprite = a["@graphic"].attrs["@character_name"]
        if a["@trigger"] != 0 or not flag["@self_switch_valid"] or flag["@self_switch_ch"] != tag or actual_sprite != b"PaldeaQACove_"+species:
            raise ValueError("Wrong edition page or sprite")
        callbacks = [n for n in a["@list"] if n.attrs["@code"] == 355]
        if len(callbacks) != 1 or callbacks[0].attrs["@parameters"] != [OLD]:
            raise ValueError("Refusing to replace an unrelated event callback")
        callbacks[0].attrs["@parameters"] = [NEW]
    data = serialize(m, EVENT_CLASSES)
    other, new_dims, new_cells = read_cells(data)
    if other != m or new_dims != dims or new_cells != before:
        raise ValueError("Event edit changed map geometry")
    orig, _, _ = read_cells(raw)
    for k, old in orig.attrs["@events"].items():
        if k != eid and old != other.attrs["@events"][k]:
            raise ValueError("Unrelated map event changed")
    return eid, data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--map-8028", type=Path, required=True)
    p.add_argument("--preimage-sha", required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    raw = args.map_8028.read_bytes()
    if sha256(raw).hexdigest() != args.preimage_sha or args.out.exists() or args.out.resolve() == args.map_8028.resolve():
        raise SystemExit("A pinned preimage and a new output path are required")
    eid, data = mount(raw)
    args.out.write_bytes(data)
    print(json.dumps({"mapid": 8028, "actor": eid, "sha256": sha256(data).hexdigest(),
                      "runtime_installed": False, "native_playtest": False}))


if __name__ == "__main__":
    main()
