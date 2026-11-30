"""Kalos Victory Road source, connected only to the isolated final routes."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosVictoryRoad.rb"
PBS_NAMES = ("PBS/encounters_kalos_victory_road.txt", "PBS/trainer_types_kalos_victory_road.txt",
             "PBS/trainers_kalos_victory_road.txt")
LABELS = {"VITORIA_ENTRADA": "Estrada da Vitoria - Galeria dos Ecos",
          "VITORIA_RUINAS": "Estrada da Vitoria - Terraco Antigo",
          "VITORIA_GALERIA_ALTA": "Estrada da Vitoria - Galeria Alta",
          "VITORIA_MIRANTE": "Estrada da Vitoria - Mirante Final"}
META_LABELS = {"VITORIA_ENTRADA": ("Estrada da Vitória · Galeria dos Ecos", False),
               "VITORIA_RUINAS": ("Estrada da Vitória · Terraço Antigo", True),
               "VITORIA_GALERIA_ALTA": ("Estrada da Vitória · Galeria Alta", False),
               "VITORIA_MIRANTE": ("Estrada da Vitória · Mirante Final", True)}
EDGES = (("PORTICO_R21_R22", "VITORIA_ENTRADA"), ("VITORIA_ENTRADA", "VITORIA_RUINAS"),
         ("VITORIA_RUINAS", "VITORIA_GALERIA_ALTA"), ("VITORIA_GALERIA_ALTA", "VITORIA_MIRANTE"))
GATES = {EDGES[0]: ("entry", "eight genuine Kalos badges, Wulfric/Iceberg and native Robbie victory"),
         EDGES[2]: ("upper", "authenticated entrance and native Calem/Serena victory using original Kalos starter")}
TYPES = {"BLUE_KALOS_VICTORY_GATE": ("Treinador da portaria", "Male", 100),
         "BLUE_KALOS_VICTORY_ACE_F": ("Treinadora de Elite", "Female", 100),
         "BLUE_KALOS_VICTORY_ACE_M": ("Treinador de Elite", "Male", 100),
         "BLUE_KALOS_VICTORY_RIVAL_M": ("Treinador", "Male", 120),
         "BLUE_KALOS_VICTORY_RIVAL_F": ("Treinadora", "Female", 120)}
TRAINERS = (("BLUE_KALOS_VICTORY_GATE", "Robbie", (("CARBINK", 56), ("RAICHU", 56), ("KINGDRA", 57))),
            ("BLUE_KALOS_VICTORY_ACE_F", "Alba", (("HAWLUCHA", 57), ("WEAVILE", 58))),
            ("BLUE_KALOS_VICTORY_ACE_M", "Raul", (("HELIOLISK", 58), ("TYRANTRUM", 59))))
RIVALS = (("BLUE_KALOS_VICTORY_RIVAL_M", "Calem", "male", 0),
          ("BLUE_KALOS_VICTORY_RIVAL_F", "Serena", "female", 1))
# Version corresponds to the player's authentic saved Kalos starter:
# 0 Chespin, 1 Fennekin, 2 Froakie. Not an X/Y choice.
VARIANTS = (("JOLTEON", "DELPHOX"), ("FLAREON", "GRENINJA"), ("VAPOREON", "CHESNAUGHT"))
SHARED_RIVAL = (("MEOWSTIC", 57), ("ABSOL", 59), ("ALTARIA", 58))
CAVE = {
    "VITORIA_ENTRADA": ((25, "GRAVELER", 55, 57), (20, "GURDURR", 54, 57), (20, "HAUNTER", 55, 58),
                        (20, "GOLBAT", 55, 57), (10, "DURANT", 55, 57), (5, "ZWEILOUS", 57, 59)),
    "VITORIA_GALERIA_ALTA": ((30, "GOLBAT", 56, 59), (25, "GRAVELER", 56, 58), (20, "HAUNTER", 56, 59),
                            (15, "DRUDDIGON", 58, 59), (10, "ZWEILOUS", 57, 59)),
}
ACTIONS = {
    "PORTICO_R21_R22": ((5001, (14, 8), "VICTORY_PORTICO_ROBBIE", "robbie"),),
    "VITORIA_ENTRADA": ((5001, (10, 15), "VICTORY_ENTRANCE_POST", "entrance_post"),
                        (5002, (18, 8), "VICTORY_ALBA", "ace(:alba)")),
    "VITORIA_RUINAS": ((5001, (9, 15), "VICTORY_RANGER_HEAL", "heal"),
                       (5002, (19, 8), "VICTORY_RIVAL", "rival"),
                       (5003, (13, 12), "VICTORY_RUINS_SIGN", "terrace_post")),
    "VITORIA_GALERIA_ALTA": ((5001, (12, 11), "VICTORY_RAUL", "ace(:raul)"),),
    "VITORIA_MIRANTE": ((5001, (13, 6), "VICTORY_CLOSED_LEAGUE_POST", "summit_post"),),
}


def cave(w, h, paths):
    game = Terrain(w, h, indoor=True)
    game.fill(1, 1, w - 2, h - 2, "wall")
    for rc in paths:
        game.fill(*rc, INDOOR["floor"])
    return game


def cave_spec(game):
    return dict(game.layout(), kanto_map_role="36", automatic_cave_palette=True)


def layouts(previous):
    court = previous["PORTICO_R21_R22"]
    for x in (10, 11, 12):
        court["local_tile_slots"][3][x] = OUTDOOR["path"]
    court["local_tile_slots"][2][11] = OUTDOOR["path"]
    court["links"]["VITORIA_ENTRADA"] = {"trigger": [11, 2], "standing": [11, 3], "event": 3}
    court["landmarks"].pop("entrada_liga_selada", None)
    court["landmarks"]["entrada_estrada_da_vitoria"] = (11, 2)

    entrance = cave(29, 23, ((10, 18, 15, 21), (7, 14, 17, 19), (7, 9, 12, 16),
                             (10, 8, 21, 12), (17, 5, 24, 10), (22, 2, 25, 6),
                             (5, 7, 9, 11), (18, 13, 23, 15), (16, 12, 20, 15)))
    entrance.port("PORTICO_R21_R22", 12, 22, 12, 21)
    entrance.port("VITORIA_RUINAS", 23, 2, 23, 3)
    entrance.links["PORTICO_R21_R22"]["event"] = 1
    entrance.links["VITORIA_RUINAS"]["event"] = 2

    ruin = Terrain(35, 23)
    ruin.fill(1, 1, 33, 21, "wall")
    for rc in ((4, 15, 12, 21), (6, 11, 17, 17), (12, 8, 23, 14), (17, 5, 23, 10),
               (21, 6, 30, 9), (25, 3, 30, 8), (11, 6, 15, 10), (12, 16, 20, 18)):
        ruin.path(*rc)
    ruin.port("VITORIA_ENTRADA", 7, 22, 7, 21)
    ruin.port("VITORIA_GALERIA_ALTA", 28, 2, 28, 3)
    ruin.links["VITORIA_ENTRADA"]["event"] = 1
    ruin.links["VITORIA_GALERIA_ALTA"]["event"] = 2
    ruin.landmarks.update(ruinas=(14, 9), duelo=(19, 8))

    upper = cave(31, 21, ((4, 16, 10, 19), (6, 12, 14, 17), (9, 9, 16, 14),
                          (13, 8, 21, 11), (18, 5, 26, 9), (24, 2, 27, 6),
                          (12, 4, 15, 8), (6, 7, 10, 10)))
    upper.port("VITORIA_RUINAS", 7, 20, 7, 19)
    upper.port("VITORIA_MIRANTE", 25, 2, 25, 3)
    upper.links["VITORIA_RUINAS"]["event"] = 1
    upper.links["VITORIA_MIRANTE"]["event"] = 2

    summit = Terrain(27, 17)
    summit.fill(1, 1, 25, 15, "wall")
    for rc in ((11, 11, 15, 15), (7, 8, 19, 13), (9, 5, 17, 11),
               (12, 4, 14, 5), (17, 6, 21, 9)):
        summit.path(*rc)
    summit.port("VITORIA_GALERIA_ALTA", 13, 16, 13, 15)
    summit.landmarks["caminho_liga_futuro"] = (13, 3)
    return {"VITORIA_ENTRADA": cave_spec(entrance), "VITORIA_RUINAS": ruin.layout(),
            "VITORIA_GALERIA_ALTA": cave_spec(upper), "VITORIA_MIRANTE": summit.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosVictoryRoad.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosVictoryRoad.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "PORTICO_R21_R22":
        post = events.get(4901)
        if post is None or post.attrs["@name"] != b"FINAL_PORTICO_CLOSED":
            raise ValueError("Placa anterior do pórtico das rotas finais não encontrada.")
        post.attrs["@pages"] = [event_page(script="BlueKalosVictoryRoad.portico_post", sprite=marker)]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal na Estrada da Vitória: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível na Estrada da Vitória: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosVictoryRoad.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base, ids):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos da Estrada da Vitória já instalados.")
    species = {mon for table in CAVE.values() for _, mon, _, _ in table}
    species |= {mon for _, _, team in TRAINERS for mon, _ in team}
    species |= {mon for mon, _ in SHARED_RIVAL} | {mon for pair in VARIANTS for mon in pair}
    missing = species - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies da Estrada da Vitória ausentes: {sorted(missing)}")
    types, trainers, encounters = [], [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = A trilha está livre."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    for kind, name, gender, form in RIVALS:
        for version, (eevee, starter) in enumerate(VARIANTS):
            trainers.extend((f"[{kind},{name},{version}]", "LoseText = Nós dois chegamos longe."))
            for mon, level in (*SHARED_RIVAL, (eevee, 57), (starter, 61)):
                trainers.append(f"Pokemon = {mon},{level}")
                if mon == "MEOWSTIC":
                    trainers.extend((f"    Gender = {gender}", f"    Form = {form}"))
            trainers.append("")
    for area, table in CAVE.items():
        encounters.extend((f"[{ids[area]:03d}]", "Cave,18"))
        encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in table)
        encounters.append("")
    files = {path: ("\n".join(lines) + "\n").encode()
             for path, lines in zip(PBS_NAMES, (encounters, types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
