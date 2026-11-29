"""Kalos authored story event positions; collision checks read native terrain.

Event numbers 101+ do not depend on ordering of the map's travel ports.
Changing a number after shipping is a save-compatibility decision.
"""
from build_johto_events import command, event_page, ruby

STORY = {
    "TERREO": ((101, "KALOS_MOTHER", (5, 3), "mother"),),
    "AQUACORDE": (
        (101, "KALOS_PLAZA_STARTER", (10, 9), "aquacorde_plaza"),
        (102, "KALOS_AQUACORDE_REST", (4, 9), "aquacorde_heal"),
        (103, "KALOS_AQUACORDE_BALLS", (4, 16), "supply_shop(:POKEBALL)"),
        (104, "KALOS_AQUACORDE_POTIONS", (22, 16), "supply_shop(:POTION)"),
    ),
    "R02": ((101, "KALOS_R02_SUPPLIES", (15, 12), "route2_supplies"),),
    "CENTRO": ((101, "KALOS_SANTALUNE_NURSE", (7, 4), "santalune_heal"),),
}
# Fallback approach uses the pixel-neutral object on the ground. The
# approved existing Essentials graphic is selected from installed assets;
# no asset is bundled. Reuse the same generic event-board marker as a
# backup; if absent, the compiler rejects the story build rather than
# staging invisible action triggers.
MARKERS = ("Object sign", "sign")


def route2_gate(page):
    """Only the forward Aquacorde -> R02 transfer gets the letter gate."""
    ops = page.attrs["@list"]
    transfer = ops[0]
    transfer.attrs["@indent"] = 1
    review = command(111, 12, b"BlueKalosOpening.route2_open?")
    other = command(411)
    denied = command(355, b"BlueKalosOpening.route2_blocked")
    denied.attrs["@indent"] = 1
    # RMXP branch blocks terminate each branch with a nested empty event.
    end_if_true, end_if_false = command(0), command(0)
    end_if_true.attrs["@indent"] = end_if_false.attrs["@indent"] = 1
    page.attrs["@list"] = [review, transfer, end_if_true, other, denied,
                           end_if_false, command(412), ops[1]]


def bind_story(obj, area, walkable, ports, sprite):
    events = obj.attrs["@events"]
    portal_anchors = {tuple(p["standing"]) for p in ports}
    portal_triggers = {tuple(p["trigger"]) for p in ports}
    reserved = portal_anchors | portal_triggers
    definitions = STORY.get(area, ())
    points = {pos for _, _, pos, _ in definitions}
    if points & reserved or not points <= walkable or len(points) != len(definitions):
        raise ValueError(f"Eventos de Kalos ocupam tiles incompatíveis: {area}")
    # Keep action targets on reachable tiles and keep each portal approach
    # clear. Blocking positions are chosen away from tight corridor mouths.
    for event_id, name, pos, callback in definitions:
        x, y = pos
        if event_id in events or not any((x + dx, y + dy) in walkable - points - portal_triggers
                 for dx, dy in ((1, 0), (-1, 0), (0, -1), (0, 1))):
            raise ValueError(f"Evento de Kalos não tem acesso seguro: {name}")
        events[event_id] = ruby(
            "RPG::Event", id=event_id, name=name.encode("ascii"), x=x, y=y,
            pages=[event_page(script=f"BlueKalosOpening.{callback}", sprite=sprite)],
        )
    return [
        {"event": event_id, "name": name, "tile": pos}
        for event_id, name, pos, _ in definitions
    ]
