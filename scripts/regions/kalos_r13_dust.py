"""Map-local Route 13 exposed badlands: no new map, portal or tileset."""
from pathlib import Path
from pbs import catalogue

RUNTIME = "KalosR13Dust.rb"
BINDINGS = "KalosR13DustBindings.rb"
UNMOUNTED = (BINDINGS, RUNTIME)
ZONES = {
    "R13_NORTE": ((8, 10, 12, 12), (18, 8, 20, 10), (18, 15, 22, 17)),
    "R13_SUL": ((12, 4, 15, 6), (18, 10, 21, 11), (22, 16, 26, 18)),
}
DIRT = ((40, "DUGTRIO", 26, 28), (40, "TRAPINCH", 26, 28), (20, "GIBLE", 26, 28))


def cells(area):
    return {(x, y) for left, top, right, bottom in ZONES.get(area, ())
            for x in range(left, right + 1) for y in range(top, bottom + 1)}


def field_record(obj, area, walkable, ports):
    """Source preflight invariant, independent of gameplay validation."""
    exposed = cells(area)
    if not exposed:
        return None
    existing_events = {(event.attrs["@x"], event.attrs["@y"]) for event in obj.attrs["@events"].values()}
    transfer_tiles = {tuple(port[key]) for port in ports for key in ("trigger", "standing")}
    if exposed & (existing_events | transfer_tiles) or not exposed <= walkable:
        raise ValueError(f"Campos de poeira sobre porta, NPC ou parede em {area}")
    return {"effect": "local_clock_gusts_and_step_mounds", "zones": ZONES[area],
            "native_encounter_methods": ["DustContact"]}


def fragments(base, ids):
    species = {name for _, name, _, _ in DIRT}
    if missing := species - catalogue(base, "pokemon"):
        raise ValueError(f"Catálogo da poeira Rota 13 incompleto: {sorted(missing)}")
    zones = ",\n".join(f"    {ids[area]} => [" +
                       ", ".join("[" + ", ".join(map(str, rect)) + "].freeze" for rect in rects) +
                       "].freeze" for area, rects in ZONES.items())
    table = ", ".join(f"[{weight}, :{species}, {lowest}, {highest}].freeze"
                      for weight, species, lowest, highest in DIRT)
    script = ("# Generated only from the exact approved central registry.\n"
              "module BlueKalosR13DustBindings\n  ZONES = {\n" + zones + "\n  }.freeze\n"
              "  DIRTS = [" + table + "].freeze\nend\n")
    return {BINDINGS: script.encode("ascii"), RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
