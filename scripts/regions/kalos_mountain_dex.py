"""Native-slot-only Mountain Pokédex handoff at Coumarine's R13 gate."""
import json
from pathlib import Path
import re

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from kalos_route13_fly import GATE as OLD_EDGE
from pbs import catalogue

ROOT = Path(__file__).resolve().parents[2]
CANON = ROOT / "data/regions/kalos/mountain-dex.json"
RUNTIME = "KalosMountainDex.rb"
ORDER = "KalosMountainDexOrder.rb"
UNMOUNTED = (ORDER, RUNTIME)
LABELS = {"PORTAO_MONTANHA": "Portao de Coumarine - Rota 13"}
META_LABELS = {"PORTAO_MONTANHA": ("Portão de Coumarine · Rota 13", False)}
CITY_GATE = ("COUMARINE_ALTA", "PORTAO_MONTANHA")
EDGES = (CITY_GATE, ("PORTAO_MONTANHA", "R13_NORTE"))
NPCS = ((2501, (5, 5), "KALOS_MOUNTAIN_SINA", False),
        (2502, (9, 5), "KALOS_MOUNTAIN_DEXIO", False),
        (2503, (7, 7), "KALOS_MOUNTAIN_ARRIVAL", True))


def layouts(previous):
    # Preserve physical door tiles, return direction and both old local IDs.
    hill = previous[OLD_EDGE[0]]
    route = previous[OLD_EDGE[1]]
    hill["links"]["PORTAO_MONTANHA"] = hill["links"].pop(OLD_EDGE[1])
    route["links"]["PORTAO_MONTANHA"] = route["links"].pop(OLD_EDGE[0])
    route["links"]["PORTAO_MONTANHA"]["event"] = 1

    hall = Terrain(15, 12, indoor=True)
    for left, right in ((2, 4), (10, 12)):
        hall.fill(left, 3, right, 4, INDOOR["wall"])
    # No alternate walk-around: the touch scene sits in the only open lane.
    hall.fill(1, 7, 6, 7, INDOOR["wall"])
    hall.fill(8, 7, 13, 7, INDOOR["wall"])
    hall.port("COUMARINE_ALTA", 7, 0, 7, 1)
    hall.port("R13_NORTE", 7, 11, 7, 10)
    hall.landmarks["encontro_dex"] = (7, 7)
    return {"PORTAO_MONTANHA": hall.layout()}


def bind(obj, area, walkable, ports, marker):
    if area != "PORTAO_MONTANHA":
        return []
    events = obj.attrs["@events"]
    forbidden = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    forbidden |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    positions = {coordinate for _, coordinate, _, _ in NPCS}
    if forbidden & positions or not positions <= walkable:
        raise ValueError("Interações da Pokédex de Montanha ocupam portal ou parede.")
    out = []
    for number, (x, y), name, touch in NPCS:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - forbidden - positions):
            raise ValueError(f"Interação inacessível no Portão de Coumarine: {name}")
        script = "BlueKalosMountainDex.supply(true)" if touch else "BlueKalosMountainDex.supply"
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=script, sprite="" if touch else marker, touch=touch)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def source_fragments(base):
    data = json.loads(CANON.read_bytes())
    rows = data["entries"]
    symbols = [row["species"] for row in rows]
    if (data.get("schema") != 1 or data.get("key") != "KALOS_MOUNTAIN"
            or data.get("numbered_species") != 151 or len(symbols) != 151 or len(set(symbols)) != 151
            or [row["mountain"] for row in rows] != list(range(1, 152))
            or not all(re.fullmatch(r"[A-Z][A-Z0-9_]*", symbol) for symbol in symbols)
            or symbols[0] != "DIGLETT" or symbols[-4:] != ["XERNEAS", "YVELTAL", "ZYGARDE", "MEWTWO"]):
        raise ValueError("Lista de Montanha não corresponde à ordem oficial de X/Y.")
    if missing := set(symbols) - catalogue(base, "pokemon"):
        raise ValueError(f"Espécies da Pokédex de Montanha ausentes: {sorted(missing)}")
    lines = ["    " + ", ".join(":" + key for key in symbols[i:i + 8]) + "," for i in range(0, 151, 8)]
    script = ("# Generated from the factual native order in mountain-dex.json.\n"
              "module BlueKalosMountainDexOrder\n  SPECIES = [\n" +
              "\n".join(lines) + "\n  ].freeze\nend\n")
    return {ORDER: script.encode("ascii"), RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
