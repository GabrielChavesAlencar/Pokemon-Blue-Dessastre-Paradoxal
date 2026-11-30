"""Lower Lysandre Labs: original two wings, control hub, and B2 landing."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLysandreWings.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_lysandre_wings.txt", "PBS/trainers_kalos_lysandre_wings.txt")
LABELS = {"LYSANDRE_B1": "Laboratorios Lysandre - Distribuicao",
          "LYSANDRE_ALA_OESTE": "Laboratorios Lysandre - Ala Oeste",
          "LYSANDRE_ALA_LESTE": "Laboratorios Lysandre - Ala Leste",
          "LYSANDRE_B2": "Laboratorios Lysandre - Desembarque B2"}
META_LABELS = {"LYSANDRE_B1": ("Laboratórios Lysandre · Distribuição", False),
               "LYSANDRE_ALA_OESTE": ("Laboratórios Lysandre · Ala Oeste", False),
               "LYSANDRE_ALA_LESTE": ("Laboratórios Lysandre · Ala Leste", False),
               "LYSANDRE_B2": ("Laboratórios Lysandre · Desembarque B2", False)}
EDGES = (("LYSANDRE_RECEPCAO", "LYSANDRE_B1"), ("LYSANDRE_B1", "LYSANDRE_ALA_OESTE"),
         ("LYSANDRE_B1", "LYSANDRE_ALA_LESTE"), ("LYSANDRE_B1", "LYSANDRE_B2"))
GATES = {EDGES[0]: ("floor", "native first Lysandre win"),
         EDGES[-1]: ("elevator", "native first Lysandre win, four scientist wins, two wing keys and Mable key")}
TYPE = "BLUE_KALOS_LAB_SCIENTIST"
TRAINERS = (("Aliana", (("MIGHTYENA", 46), ("DRUDDIGON", 48))),
            ("Celosia", (("MANECTRIC", 46), ("DRAPION", 48))),
            ("Bryony", (("LIEPARD", 46), ("BISHARP", 48))),
            ("Mable", (("HOUNDOOM", 46), ("WEAVILE", 48))))
ACTIONS = {
    "LYSANDRE_B1": ((4201, (9, 16), "LYSANDRE_B1_GUIDE", "directory"),
                    (4202, (15, 6), "LYSANDRE_B1_READOUT", "lift_status")),
    "LYSANDRE_ALA_OESTE": ((4201, (8, 8), "LYSANDRE_ALIANA", "battle(:aliana)"),
                           (4202, (13, 5), "LYSANDRE_WEST_KEY", "take_key(:west)")),
    "LYSANDRE_ALA_LESTE": ((4201, (9, 12), "LYSANDRE_CELOSIA", "battle(:celosia)"),
                          (4202, (15, 10), "LYSANDRE_BRYONY", "battle(:bryony)"),
                          (4203, (20, 9), "LYSANDRE_EAST_KEY", "take_key(:east)"),
                          (4204, (12, 6), "LYSANDRE_MABLE", "battle(:mable)"),
                          (4205, (12, 3), "LYSANDRE_LIFT_KEY", "lift_key")),
    "LYSANDRE_B2": ((4201, (9, 12), "LYSANDRE_B2_SAFE_RETURN", "b2_sign"),
                    (4202, (17, 5), "LYSANDRE_B2_SEALED_POST", "sealed_post")),
}


def room(w, h, rects):
    obj = Terrain(w, h, indoor=True)
    obj.fill(1, 1, w-2, h-2, "wall")
    for rect in rects:
        obj.fill(*rect, INDOOR["floor"])
    return obj


def layouts(previous):
    lobby = previous["LYSANDRE_RECEPCAO"]
    for y in range(1, 4):
        lobby["local_tile_slots"][y][15] = INDOOR["floor"]
    lobby["links"]["LYSANDRE_B1"] = {"trigger": [15, 1], "standing": [15, 2], "event": 2}
    lobby["landmarks"].pop("corredor_inferior_selado", None)
    lobby["landmarks"]["escada_b1"] = (15, 1)

    hub = room(27, 21, ((11, 16, 15, 19), (8, 12, 18, 17), (4, 9, 22, 13),
                        (2, 9, 6, 11), (21, 9, 24, 11), (10, 7, 16, 12), (11, 3, 15, 8)))
    hub.port("LYSANDRE_RECEPCAO", 13, 20, 13, 19)
    hub.port("LYSANDRE_ALA_OESTE", 2, 10, 3, 10)
    hub.port("LYSANDRE_ALA_LESTE", 24, 10, 23, 10)
    hub.port("LYSANDRE_B2", 13, 3, 13, 4)
    for number, symbol in enumerate(("LYSANDRE_RECEPCAO", "LYSANDRE_ALA_OESTE",
                                     "LYSANDRE_ALA_LESTE", "LYSANDRE_B2"), start=1):
        hub.links[symbol]["event"] = number
    hub.landmarks["elevador"] = (13, 3)

    west = room(23, 17, ((18, 11, 20, 14), (9, 11, 18, 13), (6, 8, 13, 12),
                         (7, 5, 10, 9), (9, 4, 16, 7), (15, 6, 18, 9)))
    west.port("LYSANDRE_B1", 21, 12, 20, 12)
    east = room(25, 19, ((3, 14, 15, 16), (6, 11, 13, 15), (12, 9, 21, 13),
                         (17, 8, 21, 10), (10, 5, 15, 11), (10, 3, 14, 6)))
    east.port("LYSANDRE_B1", 2, 15, 3, 15)

    landing = room(25, 17, ((10, 13, 14, 15), (7, 10, 17, 14), (13, 7, 18, 12),
                            (15, 4, 20, 8), (7, 7, 11, 11)))
    landing.port("LYSANDRE_B1", 12, 16, 12, 15)
    landing.links["LYSANDRE_B1"]["event"] = 1
    landing.landmarks["bloqueio_inferior"] = (17, 3)
    return {"LYSANDRE_B1": hub.layout(), "LYSANDRE_ALA_OESTE": west.layout(),
            "LYSANDRE_ALA_LESTE": east.layout(), "LYSANDRE_B2": landing.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    # For the elevator, ask on the cabin threshold and recheck before warp.
    # A cancel simply leaves the player on the trigger until they step away.
    if key == "elevator":
        yes = command(0)
        yes.attrs["@indent"] = 1
        page.attrs["@list"] = [command(111, 12, b"BlueKalosLysandreWings.board_elevator?"),
                              transfer, yes, command(412), old[1]]
        return
    blocked = command(355, b"BlueKalosLysandreWings.floor_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosLysandreWings.floor_open?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "LYSANDRE_RECEPCAO":
        post = events.get(4103)
        if post is None or post.attrs["@name"] != b"LYSANDRE_LOWER_POST":
            raise ValueError("Aviso do corredor inferior não encontrado.")
        post.attrs["@pages"] = [event_page(script="BlueKalosLysandreWings.reception_post", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal nas alas Lysandre: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível nas alas Lysandre: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLysandreWings.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    if TYPE in catalogue(base, "trainer_types"):
        raise ValueError("Tipo de cientista das alas Lysandre já instalado.")
    missing = {mon for _, team in TRAINERS for mon, _ in team} - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies das alas Lysandre ausentes: {sorted(missing)}")
    types = [f"[{TYPE}]", "Name = Cientista Flare", "Gender = Female", "BaseMoney = 140", ""]
    trainers = []
    for name, team in TRAINERS:
        trainers.extend((f"[{TYPE},{name},0]", "LoseText = Você tomou o controle da ala."))
        for mon, level in team:
            trainers.extend((f"Pokemon = {mon},{level}", "    Gender = female"))
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
