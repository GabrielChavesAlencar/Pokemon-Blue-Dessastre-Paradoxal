"""Original northern Route 12 inlet and Azure Bay islands."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import OUTDOOR, Terrain
from kalos_route12_surf import WATER
from pbs import catalogue

RUNTIME = "KalosAzureBay.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_azure.txt", "PBS/trainers_kalos_azure.txt",
             "PBS/encounters_kalos_azure.txt")
LABELS = {"AZURE_ESTREITO": "Baia Azure - Estreito", "AZURE_BAIA": "Baia Azure - Ilhas"}
META_LABELS = {"AZURE_ESTREITO": ("Baía Azure · Estreito", True), "AZURE_BAIA": ("Baía Azure · Ilhas", True)}
EDGES = (("R12_LESTE", "AZURE_ESTREITO"), ("AZURE_ESTREITO", "AZURE_BAIA"))
SURF_REQUIRED = "AZURE_ESTREITO"
# Water masks never contain an event portal, arrival, or reward position.
WATER_RECTS = {
    "AZURE_ESTREITO": ((1, 7, 25, 13),),
    "AZURE_BAIA": ((1, 11, 31, 14), (1, 4, 14, 10), (21, 4, 31, 10), (1, 15, 8, 18),
                   (23, 15, 31, 18), (1, 2, 31, 3), (12, 10, 14, 10)),
}
GRASS_RECTS = {"AZURE_BAIA": ((16, 6, 19, 8),)}
GRASS = ((40, "SLOWPOKE", 25, 27), (10, "EXEGGCUTE", 26, 26),
         (35, "CHATOT", 25, 27), (15, "INKAY", 25, 27))
RODS = (("OldRod", ((100, "LUVDISC", 15, 15),)),
        ("GoodRod", ((65, "REMORAID", 25, 25), (35, "CHINCHOU", 25, 25))),
        ("SuperRod", ((60, "ALOMOMOLA", 35, 35), (35, "OCTILLERY", 35, 35), (5, "LANTURN", 35, 35))))
FISHERMAN = (("CLAUNCHER", 27), ("CARVANHA", 29))
ACTIONS = {
    "AZURE_ESTREITO": ((2301, (10, 17), "KALOS_AZURE_SURF_SIGN", "strait"),),
    "AZURE_BAIA": (
        (2301, (15, 17), "KALOS_AZURE_AMPHAROSITE", "reward(:ampharosite)"),
        (2302, (20, 16), "KALOS_AZURE_EWAN", "ewan"),
        (2303, (18, 7), "KALOS_AZURE_XSCISSOR", "reward(:xscissor)"),
        (2304, (16, 9), "KALOS_AZURE_SCALE", "reward(:scale)"),
        (2305, (20, 8), "KALOS_AZURE_TOOTH", "reward(:tooth)"),
        (2306, (20, 7), "KALOS_AZURE_DEN_SIGN", "den_sign"),
    ),
}


def sea_cells(area):
    return {(x, y) for left, top, right, bottom in WATER_RECTS.get(area, ())
            for y in range(top, bottom + 1) for x in range(left, right + 1)}


def layouts(previous):
    east = previous["R12_LESTE"]
    # Keep its previous lexical IDs 1=Coumarine, 2=west, 3=ranch.
    for key, number in (("COUMARINE_MARINA", 1), ("R12_OESTE", 2), ("RANCHO_BAA", 3)):
        east["links"][key]["event"] = number
    east["links"]["AZURE_ESTREITO"] = {"trigger": [25, 0], "standing": [25, 1], "event": 4}
    for y in range(0, 10):
        east["local_tile_slots"][y][25] = OUTDOOR["path"]
    east["landmarks"]["estreito_azure"] = (25, 0)

    strait = Terrain(27, 22)
    strait.fill(1, 1, 25, 20, "wall")
    for rect in ((9, 14, 16, 20), (6, 14, 11, 17), (13, 1, 17, 6), (16, 3, 21, 6)):
        strait.path(*rect)
    strait.port("R12_LESTE", 12, 21, 12, 20)
    strait.port("AZURE_BAIA", 15, 0, 15, 1)
    strait.landmarks.update(embarque_sul=(12, 14), desembarque_norte=(15, 6))

    bay = Terrain(33, 22)
    bay.fill(1, 1, 31, 20, "wall")
    for rect in ((10, 15, 23, 19), (12, 19, 19, 21), (8, 15, 12, 17),
                 (15, 5, 20, 10), (14, 8, 16, 10), (16, 4, 20, 5)):
        bay.path(*rect)
    bay.port("AZURE_ESTREITO", 16, 21, 16, 20)
    bay.landmarks.update(ilha_entrada=(16, 16), ilha_do_norte=(18, 8), gruta_marinha_selada=(18, 4))
    return {"AZURE_ESTREITO": strait.layout(), "AZURE_BAIA": bay.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    positions = {point for _, point, _, _ in rows}
    if taken & positions or not positions <= walkable or len(rows) != len(positions):
        raise ValueError(f"Interação em água ou sobre um portal da Baía Azure: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        adjacent = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not adjacent & (walkable - taken - positions):
            raise ValueError(f"Interação inacessível na Baía Azure: {name}")
        events[number] = ruby("RPG::Event", id=number, name=name.encode("ascii"), x=x, y=y,
                              pages=[event_page(script=f"BlueKalosAzureBay.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base, ids):
    kind = "BLUE_KALOS_AZURE_FISHERMAN"
    if kind in catalogue(base, "trainer_types"):
        raise ValueError("Tipo de pescador Azure já instalado.")
    tables = (("Water", WATER), ("Land", GRASS)) + RODS
    species = {mon for _, table in tables for _, mon, _, _ in table} | {mon for mon, _ in FISHERMAN}
    if missing := species - catalogue(base, "pokemon"):
        raise ValueError(f"Catálogo Azure incompleto: {sorted(missing)}")
    types = f"[{kind}]\nName = Pescador\nGender = Male\nBaseMoney = 56\n"
    trainer = [f"[{kind},Ewan,0]", "LoseText = Uma boa pescaria!"]
    for mon, level in FISHERMAN:
        trainer.extend((f"Pokemon = {mon},{level}", "    Gender = male"))
    out = []
    for area in LABELS:
        out.append(f"[{ids[area]:03d}]")
        for method, table in tables:
            if area != "AZURE_BAIA" and method == "Land":
                continue
            out.append(f"{method},{25 if method == 'Land' else 10 if method == 'Water' else 100}")
            out.extend("    " + ",".join(map(str, row)) for row in table)
        out.append("")
    return {PBS_NAMES[0]: types.encode(), PBS_NAMES[1]: ("\n".join(trainer) + "\n").encode(),
            PBS_NAMES[2]: ("\n".join(out) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
