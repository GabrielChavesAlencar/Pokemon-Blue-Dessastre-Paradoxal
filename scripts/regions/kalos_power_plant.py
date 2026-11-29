"""Original south badlands and the first functional Kalos Power Plant section."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosPowerPlant.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_power_plant.txt", "PBS/trainers_kalos_power_plant.txt")
LABELS = {"R13_SUL": "Rota 13 - Terras Aridas Sul",
          "USINA_ENTRADA": "Usina Eletrica de Kalos - Portaria",
          "USINA_CORREDOR": "Usina Eletrica de Kalos - Ala de Acesso"}
META_LABELS = {"R13_SUL": ("Rota 13 · Terras Áridas Sul", True),
               "USINA_ENTRADA": ("Usina Elétrica de Kalos · Portaria", False),
               "USINA_CORREDOR": ("Usina Elétrica de Kalos · Ala de Acesso", False)}
EDGES = (("R13_NORTE", "R13_SUL"), ("R13_SUL", "USINA_ENTRADA"), ("USINA_ENTRADA", "USINA_CORREDOR"))
GATES = {EDGES[1]: ("access", "native bridge Flare win plus recovered local Power Plant Pass"),
         EDGES[2]: ("hall", "native entrance Flare win")}
TYPES = {"BLUE_KALOS_POWER_FLARE_M": ("Recruta da Equipe Flare", "Male", 40),
         "BLUE_KALOS_POWER_FLARE_F": ("Recruta da Equipe Flare", "Female", 40)}
TRAINERS = (
    ("BLUE_KALOS_POWER_FLARE_M", "Recruta", 0, (("HOUNDOOM", 31, "male"), ("GOLBAT", 33, "male"))),
    ("BLUE_KALOS_POWER_FLARE_M", "Recruta", 1, (("SCRAGGY", 32, "male"), ("CROAGUNK", 32, "male"))),
    ("BLUE_KALOS_POWER_FLARE_F", "Recruta", 2, (("CROAGUNK", 31, "female"), ("GOLBAT", 33, "female"))),
)
ACTIONS = {
    "R13_SUL": ((2601, (13, 12), "KALOS_POWER_BRIDGE_FLARE", "battle(:bridge)"),
                (2602, (18, 9), "KALOS_POWER_PASS_ROCK", "recover_pass"),
                (2603, (23, 11), "KALOS_POWER_BLACKOUT_GATE", "lumiose_sign")),
    "USINA_ENTRADA": ((2601, (9, 5), "KALOS_POWER_LOBBY_FLARE", "battle(:entrance)"),),
    "USINA_CORREDOR": ((2601, (16, 9), "KALOS_POWER_CORRIDOR_FLARE", "battle(:corridor)"),
                     (2602, (20, 5), "KALOS_POWER_STATUS_PANEL", "crisis_panel")),
}


def layouts(previous):
    north = previous["R13_NORTE"]
    for y in range(18, 23):
        north["local_tile_slots"][y][21] = OUTDOOR["path"]
    for link in north["links"].values():
        link["event"] = 1  # one old return, direct to Coumarine or via Mountain Dex
    north["links"]["R13_SUL"] = {"trigger": [21, 22], "standing": [21, 21], "event": 2}
    north["landmarks"].pop("fronteira_usina_selada", None)
    north["landmarks"]["trilha_usina"] = (21, 22)

    south = Terrain(31, 23)
    south.fill(1, 1, 29, 21, "wall")
    for rect in ((12, 0, 16, 10), (7, 7, 17, 12), (11, 9, 20, 14),
                 (17, 6, 23, 11), (20, 9, 27, 14), (20, 11, 24, 19),
                 (8, 12, 13, 18), (5, 11, 10, 14), (22, 16, 28, 18),
                 (6, 6, 13, 8)):
        south.path(*rect)
    south.facade(5, 7, door=True)
    # Entrance façade is above the dry through-route. Its doorway is a true
    # native RMXP transfer, not a shortcut into Lumiose.
    south.port("R13_NORTE", 14, 0, 14, 1)
    south.port("USINA_ENTRADA", 6, 10, 6, 11, facade=True)
    south.landmarks.update(ponte_flare=(13, 12), rocha_do_passe=(18, 9),
                           acesso_lumiose_selado=(27, 17))

    lobby = Terrain(19, 15, indoor=True)
    lobby.fill(1, 1, 17, 13, "wall")
    for rect in ((7, 8, 11, 14), (4, 6, 14, 9), (8, 1, 10, 7), (12, 5, 14, 7), (4, 5, 6, 7)):
        lobby.fill(*rect, INDOOR["floor"])
    lobby.port("R13_SUL", 9, 14, 9, 13)
    lobby.port("USINA_CORREDOR", 9, 1, 9, 2)

    wing = Terrain(25, 19, indoor=True)
    wing.fill(1, 1, 23, 17, "wall")
    for rect in ((4, 12, 8, 18), (6, 10, 16, 14), (12, 8, 18, 11),
                 (17, 4, 21, 10), (19, 3, 22, 7), (8, 8, 12, 10)):
        wing.fill(*rect, INDOOR["floor"])
    wing.port("USINA_ENTRADA", 6, 18, 6, 17)
    wing.landmarks.update(painel=(20, 5), gerador_selado=(21, 3))
    return {"R13_SUL": south.layout(), "USINA_ENTRADA": lobby.layout(), "USINA_CORREDOR": wing.layout()}


def gate(page, key):
    original = page.attrs["@list"]
    transfer = original[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosPowerPlant.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    true_end, false_end = command(0), command(0)
    true_end.attrs["@indent"] = false_end.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosPowerPlant.{key}_open?".encode("ascii")),
                          transfer, true_end, command(411), blocked, false_end, command(412), original[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "R13_NORTE":
        sign = events.get(2202)
        if not sign or sign.attrs["@name"] != b"KALOS_R13_POWER_SIGN":
            raise ValueError("Letreiro anterior de Rota 13 não encontrado.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosPowerPlant.north_sign", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Posição inválida na Usina ou Rota 13: {area}")
    out = []
    for number, (x, y), name, script in rows:
        neighbours = {(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
        if number in events or not neighbours & (walkable - taken - points):
            raise ValueError(f"Interação inacessível na Usina: {name}")
        events[number] = ruby("RPG::Event", id=number, name=name.encode("ascii"), x=x, y=y,
                              pages=[event_page(script=f"BlueKalosPowerPlant.{script}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de treinador da Usina já instalados.")
    required = {mon for _, _, _, party in TRAINERS for mon, _, _ in party}
    if missing := required - catalogue(base, "pokemon"):
        raise ValueError(f"Catálogo da Usina incompleto: {sorted(missing)}")
    types, trainers = [], []
    for symbol, (label, gender, money) in TYPES.items():
        types.extend((f"[{symbol}]", f"Name = {label}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, version, party in TRAINERS:
        trainers.extend((f"[{kind},{name},{version}]", "LoseText = Como você me venceu?!"))
        for mon, level, gender in party:
            trainers.extend((f"Pokemon = {mon},{level}", f"    Gender = {gender}"))
        trainers.append("")
    return {PBS_NAMES[0]: ("\n".join(types) + "\n").encode(),
            PBS_NAMES[1]: ("\n".join(trainers) + "\n").encode(),
            RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
