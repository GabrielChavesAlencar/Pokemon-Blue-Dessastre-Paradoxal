"""Prepare an inert four-map R12 scenario, never install or run a game."""
from argparse import ArgumentParser
from collections import deque
import json
from inspect import signature
from pathlib import Path

from kalos_opening_bundle import grass_layout, reachable
import kalos_coumarine_coast as coast
import kalos_route12_surf as surf
import standalone as stock
from server.ruby_marshal import loads

TOWN, WEST, EAST, MARINA = ("SHALOUR", "R12_OESTE", "R12_LESTE", "COUMARINE_MARINA")
# Read-only identities from the Kalos MapID Lab ledger, not fresh reservations.
IDS = {TOWN: 5140, WEST: 5120, EAST: 5119, MARINA: 5042}
CANDIDATE_SOURCE = "20205a1ef79766b783b72add9989741ad46c3888"
EDGES = {(a, b) for a, b in zip(IDS, tuple(IDS)[1:])} | {
    (b, a) for a, b in zip(IDS, tuple(IDS)[1:])
}
ROLE = "5"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def plan_crossing(start, destination, dry, water):
    """Plan dry -> one contiguous water leg -> dry, not a motion simulation."""
    require(start in dry and destination in dry and dry.isdisjoint(water), "Invalid shore topology")
    require(destination not in reachable(start, dry), "Unexpected walk-only bypass")
    todo = deque([(start, 0)])
    seen = {(start, 0): ()}
    while todo:
        point, state = todo.popleft()
        if point == destination and state == 2:
            return seen[(point, state)]
        for facing, (dx, dy) in stock.DIR.items():
            nxt = (point[0] + dx, point[1] + dy)
            if nxt in water and state < 2:
                new_state = 1
            elif nxt in dry:
                new_state = 2 if state else 0
            else:
                continue
            tag = "start_surf" if state == 0 and new_state == 1 else (
                "leave_surf" if state == 1 and new_state == 2 else ("surf" if new_state == 1 else "walk"))
            candidate = (nxt, new_state)
            if candidate not in seen:
                seen[candidate] = (*seen[(point, state)], {"kind": tag, "from": point, "to": nxt, "dir": facing})
                todo.append(candidate)
    raise ValueError("No single contiguous Surf leg links the authored shores")


def compose(base, tilesets, sheet, read_inside=stock.read, *, lab_terrain=False):
    """Use supplied Palette evidence. Output bytes are detached overlay material."""
    # The integrated parent was built in all-modes terrain-only composition.
    # Do not repaint grass or change the palette when staging over that parent.
    modes = dict.fromkeys(signature(stock.opening_layouts).parameters, True) if lab_terrain else {
        "coumarine_coast_mode": True,
    }
    layouts = stock.opening_layouts(**modes)
    grass_info = {"status": "parent_terrain_preserved"} if lab_terrain else None
    layouts = {key: layouts[key] for key in IDS}
    for key, layout in layouts.items():
        require(layout["kanto_map_role"] == ROLE, f"{key} no longer uses the native outdoor role")
        layout["links"] = {dst: port for dst, port in layout["links"].items() if dst in IDS}
    require({(src, dst) for src in IDS for dst in layouts[src]["links"]} == EDGES,
            "Authored corridor lost or gained a door")
    maps, built_ports, ground, witnesses = {}, {}, {}, {}
    water = surf.water_cells()
    for area, spec in layouts.items():
        room_sheet = sheet
        if area == WEST:
            spec, room_sheet, water_info = surf.water_layout(spec, sheet, tilesets, base, read_inside)
        if area == EAST and not lab_terrain:
            spec, room_sheet, grass_info = grass_layout(area, spec, room_sheet)
        obj, dry = stock.native_map(spec, room_sheet)
        ports = stock.ports_for(area, layouts, dry, surf_tiles=water if area == WEST else None)
        for port in ports:
            dst = port["target"]
            page = stock.event_page(warp=(IDS[dst], *port["arrival"]), touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4] = port["arrival_direction"]
            if (area, dst) == surf.GATE:
                surf.gate(page, mega_required=True)
            x, y = port["trigger"]
            obj.attrs["@events"][port["event"]] = stock.ruby(
                "RPG::Event", id=port["event"], x=x, y=y,
                name=f"Kalos Portal {dst}".encode("ascii"), pages=[page])
            built_ports[area, dst] = port
        choices = (surf.bind(obj, area, dry, ports, stock.SPRITE, mega_required=True)
                   + coast.bind(obj, area, dry, ports, stock.SPRITE))
        ground[area] = dry - {tuple(row["trigger"]) for row in ports} - {tuple(row["tile"]) for row in choices}
        witnesses[area] = choices
        maps[f"Map{IDS[area]}.rxdata"] = stock.serialize(obj, stock.EVENT_CLASSES)
    w, e = (built_ports[WEST, target]["standing"] for target in (TOWN, EAST))
    plans = {f"{WEST}⇒{EAST}": plan_crossing(w, e, ground[WEST], water),
             f"{WEST}⇒{TOWN}": plan_crossing(e, w, ground[WEST], water)}
    return maps, {"schema": 1, "status": "DETACHED_GEOMETRY_ONLY",
                  "candidate_source": CANDIDATE_SOURCE, "maps": IDS, "terrain": water_info,
                  "original_grass": grass_info,
                  "requirements": ["audited integrated profile", "native Rumble receipt",
                                   "native Tower Mega victory", "real Surf HM and field policy",
                                   "Lapras or an eligible trained Pokémon"],
                  "excluded": ["map index updates", "installer markers", "save writes", "monorail", "game execution"],
                  "ports": [{"from": a, **p} for (a, _), p in built_ports.items()],
                  "events": witnesses, "shore_plans": plans}


def export_reference(stock_data, extracted_donor, output):
    """Write a detached overlay only from previously authenticated art files."""
    require(not output.exists() and not output.is_symlink(), "Choose a new disposable output directory")
    raw = stock.read(stock_data, "Data/Tilesets.rxdata")
    require(stock.sha(raw) == stock.HEX["Data/Tilesets.rxdata"], "Stock reference tables changed")
    sprite = f"Graphics/Characters/{stock.SPRITE}.png"
    require(stock.git_blob(stock.read(stock_data, sprite)) == stock.GIT_BLOBS[sprite], "Stock QA marker changed")
    original = loads(raw)
    sheets, graphics, packed = stock.palettes(extracted_donor, original)
    verified = loads(packed)
    # Our corridor uses only outdoor. Do not export the unused indoor assets.
    chosen = sheets[ROLE]
    added = verified[chosen[0]]
    names = {f"Graphics/Tilesets/{stock.text(added.attrs['@tileset_name'])}.png"}
    names |= {f"Graphics/Autotiles/{stock.text(a)}.png"
              for a in added.attrs["@autotile_names"] if stock.text(a)}
    assets = {key: graphics[key] for key in names}
    def read_inside(base, name):
        return assets[name] if name in assets else stock.read(base, name)
    maps, report = compose(stock_data, original + [added], chosen, read_inside)
    fragments = surf.fragments(stock_data, IDS) | coast.fragments(stock_data, IDS)
    output.mkdir()
    for name, contents in {
        **{f"Data/{filename}": body for filename, body in maps.items()}, **assets,
        "Data/Tilesets.rxdata": stock.serialize(original + [added]),
        **{(name if name.startswith("PBS/") else f"Data/{name}"): body for name, body in fragments.items()},
    }.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as f:
            f.write(contents)
    (output / "r12-detached-plan.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stock_data", type=Path)
    parser.add_argument("extracted_donor", type=Path)
    parser.add_argument("output", type=Path)
    export_reference(**vars(parser.parse_args()))
