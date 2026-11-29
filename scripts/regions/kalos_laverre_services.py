"""Original Laverre district with only the useful Center and Fan Club interiors."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain

RUNTIME = "KalosLaverreServices.rb"
LABELS = {"LAVERRE_CENTRO": "Laverre - Praca da Arvore",
          "CENTRO_POKEMON_LAVERRE": "Centro Pokemon de Laverre",
          "LAVERRE_CLUBE": "Laverre - Clube Pokemon"}
META_LABELS = {"LAVERRE_CENTRO": ("Laverre · Praça da Árvore", True),
               "CENTRO_POKEMON_LAVERRE": ("Centro Pokémon de Laverre", False),
               "LAVERRE_CLUBE": ("Laverre · Clube Pokémon", False)}
EDGES = (("LAVERRE_ENTRADA", "LAVERRE_CENTRO"),
         ("LAVERRE_CENTRO", "CENTRO_POKEMON_LAVERRE"), ("LAVERRE_CENTRO", "LAVERRE_CLUBE"))
ACTIONS = {
    "LAVERRE_CENTRO": ((3201, (10, 9), "KALOS_LAVERRE_GENGARITE", "gengarite"),
                      (3202, (24, 13), "KALOS_LAVERRE_DISTRICT_SIGN", "district")),
    "CENTRO_POKEMON_LAVERRE": (
        (3201, (9, 4), "KALOS_LAVERRE_NURSE", "heal"),
        (3202, (13, 5), "KALOS_LAVERRE_MART", "mart"),
        (3203, (5, 5), "KALOS_LAVERRE_PC", "pc"),
    ),
    "LAVERRE_CLUBE": ((3201, (7, 4), "KALOS_LAVERRE_EFFORT", "effort_ribbon"),),
}


def layouts(previous):
    south = previous["LAVERRE_ENTRADA"]
    south["links"]["R14"]["event"] = 1
    for y in range(0, 6):
        south["local_tile_slots"][y][12] = OUTDOOR["path"]
    south["links"]["LAVERRE_CENTRO"] = {"trigger": [12, 0], "standing": [12, 1], "event": 2}
    south["landmarks"].pop("bairro_interno_selado", None)
    south["landmarks"]["praca_da_arvore"] = (12, 0)

    district = Terrain(35, 25)
    for rect in ((15, 14, 19, 24), (8, 10, 27, 15), (7, 7, 10, 12),
                 (25, 6, 28, 12), (15, 8, 20, 14), (9, 15, 13, 17)):
        district.path(*rect)
    for rect in ((2, 2, 6, 5), (10, 2, 18, 3), (25, 2, 31, 3), (2, 17, 8, 21),
                 (24, 18, 31, 21), (16, 6, 18, 8), (31, 8, 33, 16)):
        district.fill(*rect, "wall")
    district.facade(6, 4, door=True)
    district.facade(25, 4, door=True)
    district.facade(16, 2)
    district.facade(25, 14)
    district.facade(9, 18)
    district.port("LAVERRE_ENTRADA", 17, 24, 17, 23)
    district.port("LAVERRE_CLUBE", 7, 7, 7, 8, facade=True)
    district.port("CENTRO_POKEMON_LAVERRE", 26, 7, 26, 8, facade=True)
    district.links["LAVERRE_ENTRADA"]["event"] = 1
    district.links["LAVERRE_CLUBE"]["event"] = 2
    district.links["CENTRO_POKEMON_LAVERRE"]["event"] = 3
    district.landmarks.update(arvore_central=(17, 8), ginasio_selado=(17, 5),
                              fabrica_selada=(21, 1), saida_leste_selada=(33, 13))

    clinic = Terrain(19, 12, indoor=True)
    clinic.fill(3, 3, 15, 3, INDOOR["wall"])
    clinic.port("LAVERRE_CENTRO", 9, 11, 9, 10)
    club = Terrain(15, 11, indoor=True)
    club.fill(4, 3, 10, 3, INDOOR["wall"])
    club.port("LAVERRE_CENTRO", 7, 10, 7, 9)
    return {"LAVERRE_CENTRO": district.layout(), "CENTRO_POKEMON_LAVERRE": clinic.layout(),
            "LAVERRE_CLUBE": club.layout()}


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "LAVERRE_ENTRADA":
        sign = events.get(3101)
        if not sign or sign.attrs["@name"] != b"KALOS_LAVERRE_FRONTIER_SIGN":
            raise ValueError("Letreiro da entrada sul de Laverre não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosLaverreServices.entrance", sprite=marker)]
    occupied = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    occupied |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if occupied & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Eventos sobre saída ou parede em Laverre: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        neighbours = {(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
        if number in events or not neighbours & (walkable - occupied - points):
            raise ValueError(f"Serviço inacessível em Laverre: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLaverreServices.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def runtime_source():
    return Path(__file__).with_name(RUNTIME).read_bytes()
