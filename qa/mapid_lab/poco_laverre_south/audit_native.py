#!/usr/bin/env python3
"""Read only the MapID Laverre southern link on a local QA Data snapshot."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from server.ruby_marshal import RubyData, RubyObject, loads, text

# Signed native source profile 20205a1ef...; not redrawn approval coordinates.
PAIRS = (
    (5074, (17, 24), (17, 23), 5076, (12, 1)),
    (5076, (12, 0), (12, 1), 5074, (17, 23)),
    (5076, (12, 17), (12, 16), 5123, (17, 1)),
    (5123, (17, 0), (17, 1), 5076, (12, 16)),
)


def obj(value, name=None):
    if not isinstance(value, RubyObject) or name and value.name != name:
        raise ValueError(f"Esperado objeto RPG {name or 'nativo'}")
    return value.attrs


def table(value):
    if not isinstance(value, RubyData) or value.name != "Table" or len(value.data) < 20:
        raise ValueError("Table RPG inválida")
    ndim, width, height, depth, count = struct.unpack_from("<5I", value.data)
    if ndim not in (1, 2, 3) or min(width, height, depth) < 1 or (
        width * height * depth != count or len(value.data) != 20 + 2 * count
    ):
        raise ValueError("Dimensão/contagem de Table inválida")
    return width, height, depth, struct.unpack_from(f"<{count}H", value.data, 20)


def digest_file(data, name):
    file = data / name
    if file.is_symlink() or not file.is_file() or file.stat().st_size > 32_000_000:
        raise ValueError(f"Ausente ou inválido: {name}")
    raw = file.read_bytes()
    return hashlib.sha256(raw).hexdigest(), loads(raw)


def tile_stack(point, table_data, passages, terrain):
    x, y = point
    width, height, depth, values = table_data
    if not (0 <= x < width and 0 <= y < height):
        return None
    out = []
    for z in range(depth):
        slot = values[x + y * width + z * width * height]
        out.append({"id": slot,
                    "passage": passages[slot] if slot < len(passages) else None,
                    "terrain": terrain[slot] if slot < len(terrain) else None})
    return out


def direct_transfer(page, expected):
    codes = [obj(c) for c in page["@list"]]
    command = next((cmd for cmd in codes if cmd["@code"] == 201), None)
    if not command or not isinstance(command["@parameters"], list):
        return False
    c = obj(page["@condition"])
    return (
        [cmd["@code"] for cmd in codes] == [201, 0]
        and all(cmd["@indent"] == 0 for cmd in codes)
        and command["@parameters"][:4] == [0, *expected]
        and page["@trigger"] == 1 and page["@through"] is True
        and all(c.get(key) is False for key in (
            "@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"
        ))
    )


def describe_event(number, event, expected):
    attrs = obj(event, "RPG::Event")
    page_data = []
    for raw in attrs["@pages"]:
        page = obj(raw, "RPG::Event::Page")
        cmds = [obj(c, "RPG::EventCommand") for c in page["@list"]]
        page_data.append({
            "trigger": page["@trigger"], "through": page["@through"],
            "codes": [c["@code"] for c in cmds],
            "direct_targets": [c["@parameters"][:4] for c in cmds if c["@code"] == 201],
            "signed_direct_behavior": direct_transfer(page, expected),
        })
    return {"event": number, "position": [attrs["@x"], attrs["@y"]], "pages": page_data}


def audit(data):
    hashes = {}
    loaded = {}
    for name in ("MapInfos.rxdata", "Tilesets.rxdata", "Map5074.rxdata",
                 "Map5076.rxdata", "Map5123.rxdata"):
        hashes[name], loaded[name] = digest_file(data, name)
    info = loaded["MapInfos.rxdata"]
    tilesets = loaded["Tilesets.rxdata"]
    results = []
    for origin, trigger, stand, destination, arrival in PAIRS:
        attrs = obj(loaded[f"Map{origin}.rxdata"], "RPG::Map")
        geometry = table(attrs["@data"])
        if list(geometry[:2]) != [attrs["@width"], attrs["@height"]]:
            raise ValueError(f"Dimensões inconsistentes no mapa {origin}")
        tileset_id = attrs["@tileset_id"]
        tileset = obj(tilesets[tileset_id], "RPG::Tileset")
        passages = table(tileset["@passages"])[3]
        terrain = table(tileset["@terrain_tags"])[3]
        expected = (destination, *arrival)
        at_contact = []
        targeting = []
        for number, raw in attrs["@events"].items():
            event = obj(raw, "RPG::Event")
            if (event["@x"], event["@y"]) == trigger:
                at_contact.append(describe_event(number, raw, expected))
            for p in event["@pages"]:
                for command in obj(p)["@list"]:
                    attrs_cmd = obj(command)
                    pms = attrs_cmd["@parameters"]
                    if attrs_cmd["@code"] == 201 and pms[:2] == [0, destination]:
                        targeting.append([number, event["@x"], event["@y"], *pms[2:4]])
        exact_event = (
            len(at_contact) == 1 and len(at_contact[0]["pages"]) == 1
            and at_contact[0]["pages"][0]["signed_direct_behavior"]
        )
        results.append({
            "origin": origin, "origin_name": text(obj(info[origin]).get("@name")),
            "size": geometry[:2], "tileset": tileset_id,
            "known_trigger": trigger, "known_standing": stand,
            "expected_destination": destination, "expected_arrival": arrival,
            "trigger_tile_layers": tile_stack(trigger, geometry, passages, terrain),
            "standing_tile_layers": tile_stack(stand, geometry, passages, terrain),
            "events_at_known_trigger": at_contact, "events_to_destination": targeting,
            "native_event_matches_signed_source": exact_event,
        })
    return {"scope": "static read only; no geometry or Android gameplay certification",
            "sha256": hashes, "connections": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="Data directory copied to QA; no save files needed")
    args = parser.parse_args()
    try:
        result = audit(args.data)
    except (ValueError, OSError, KeyError, IndexError, TypeError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, ensure_ascii=False))
        return 2
    matching = all(e["native_event_matches_signed_source"] for e in result["connections"])
    result["status"] = "STATIC_EVENTS_MATCH" if matching else "DIFFERENT_NATIVE_EVENTS"
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if matching else 1


if __name__ == "__main__":
    raise SystemExit(main())
