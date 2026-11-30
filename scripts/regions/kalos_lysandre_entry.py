"""Original physical Lysandre Café and lab reception, without the lower complex."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLysandreEntry.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_lysandre_entry.txt", "PBS/trainers_kalos_lysandre_entry.txt")
LABELS = {"CAFE_LYSANDRE": "Lumiose - Cafe Lysandre", "LYSANDRE_RECEPCAO": "Laboratorios Lysandre - Recepcao"}
META_LABELS = {"CAFE_LYSANDRE": ("Lumiose · Café Lysandre", False),
               "LYSANDRE_RECEPCAO": ("Laboratórios Lysandre · Recepção", False)}
EDGES = (("LUMIOSE_SUL", "CAFE_LYSANDRE"), ("CAFE_LYSANDRE", "LYSANDRE_RECEPCAO"))
GATES = {EDGES[0]: ("cafe", "authentic Olympia victory and Kalos Psychic badge"),
         EDGES[1]: ("lab", "Olympia and Psychic, two cafe staff victories and shelf latch")}
TYPES = {"BLUE_KALOS_LYSANDRE_STAFF_M": ("Atendente Flare", "Male", 40),
         "BLUE_KALOS_LYSANDRE_STAFF_F": ("Atendente Flare", "Female", 40),
         "BLUE_KALOS_LYSANDRE_BOSS": ("Chefe da Flare", "Male", 200)}
TRAINERS = (("STAFF_M", "Balcao", (("SCRAGGY", 46),)),
            ("STAFF_F", "Salao", (("LIEPARD", 46),)),
            ("BOSS", "Lysandre", (("MIENFOO", 45), ("MURKROW", 45), ("PYROAR", 47), ("GYARADOS", 49))))
ACTIONS = {
    "CAFE_LYSANDRE": ((4101, (6, 9), "LYSANDRE_SERVER", "battle(:server)"),
                      (4102, (14, 8), "LYSANDRE_BARISTA", "battle(:barista)"),
                      (4103, (12, 4), "LYSANDRE_SHELF", "shelf")),
    "LYSANDRE_RECEPCAO": ((4101, (8, 12), "LYSANDRE_RECEPTION", "reception"),
                          (4102, (12, 7), "LYSANDRE_FIRST_BATTLE", "battle(:lysandre)"),
                          (4103, (15, 4), "LYSANDRE_LOWER_POST", "lower_post")),
}


def layouts(previous):
    city = previous["LUMIOSE_SUL"]
    # A pre-existing southeast facade, not the Sycamore lab or the north/south gate.
    city["local_tile_slots"][26][33] = (385, 1993)
    for y in range(20, 28):
        city["local_tile_slots"][y][37] = OUTDOOR["path"]
    for x in range(33, 38):
        city["local_tile_slots"][27][x] = OUTDOOR["path"]
    city["links"]["CAFE_LYSANDRE"] = {"trigger": [33, 26], "standing": [33, 27], "event": 5}
    city["landmarks"]["cafe_lysandre"] = (33, 26)

    cafe = Terrain(21, 17, indoor=True)
    cafe.fill(1, 1, 19, 15, "wall")
    for rc in ((8, 12, 12, 15), (5, 8, 15, 13), (4, 6, 8, 9),
               (12, 6, 16, 10), (9, 6, 11, 8), (9, 3, 13, 6)):
        cafe.fill(*rc, INDOOR["floor"])
    cafe.port("LUMIOSE_SUL", 10, 16, 10, 15)
    cafe.port("LYSANDRE_RECEPCAO", 10, 3, 10, 4)
    cafe.links["LUMIOSE_SUL"]["event"] = 2
    cafe.links["LYSANDRE_RECEPCAO"]["event"] = 1
    cafe.landmarks.update(estante=(12, 4), passagem_oculta=(10, 3))

    lab = Terrain(25, 19, indoor=True)
    lab.fill(1, 1, 23, 17, "wall")
    for rc in ((9, 14, 15, 17), (6, 10, 18, 15), (10, 6, 14, 12),
               (7, 4, 17, 8), (13, 2, 17, 5)):
        lab.fill(*rc, INDOOR["floor"])
    lab.port("CAFE_LYSANDRE", 12, 18, 12, 17)
    lab.links["CAFE_LYSANDRE"]["event"] = 1
    lab.landmarks.update(poste_subsolo=(15, 4), corredor_inferior_selado=(15, 1))
    return {"CAFE_LYSANDRE": cafe.layout(), "LYSANDRE_RECEPCAO": lab.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosLysandreEntry.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosLysandreEntry.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "ANISTAR":
        guide = events.get(4001)
        if guide is None or guide.attrs["@name"] != b"ANISTAR_TOWN_GUIDE":
            raise ValueError("Guia de Anistar não encontrado para a notícia da Flare.")
        guide.attrs["@pages"] = [event_page(script="BlueKalosLysandreEntry.anistar_report", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal no Café Lysandre: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível no Café Lysandre: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLysandreEntry.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de treinador de Lysandre já instalados.")
    species = {mon for _, _, team in TRAINERS for mon, _ in team}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies da primeira batalha de Lysandre ausentes: {sorted(missing)}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_LYSANDRE_{kind},{name},0]", "LoseText = Você conseguiu passar."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
