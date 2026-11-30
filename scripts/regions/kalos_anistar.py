"""Isolated Anistar source cluster, deliberately not connected to Route 17."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosAnistar.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_anistar.txt", "PBS/trainers_kalos_anistar.txt")
LABELS = {"ANISTAR": "Anistar - Praca do Horizonte", "ANISTAR_RELOGIO": "Anistar - Relogio Solar",
          "CENTRO_POKEMON_ANISTAR": "Centro Pokemon de Anistar", "ANISTAR_GINASIO": "Ginasio de Anistar - Observatorio",
          "ANISTAR_OLYMPIA": "Ginasio de Anistar - Camara Astral"}
META_LABELS = {"ANISTAR": ("Anistar · Praça do Horizonte", True),
               "ANISTAR_RELOGIO": ("Anistar · Relógio Solar", True),
               "CENTRO_POKEMON_ANISTAR": ("Centro Pokémon de Anistar", False),
               "ANISTAR_GINASIO": ("Ginásio de Anistar · Observatório", False),
               "ANISTAR_OLYMPIA": ("Ginásio de Anistar · Câmara Astral", False)}
EDGES = (("ANISTAR", "ANISTAR_RELOGIO"), ("ANISTAR", "CENTRO_POKEMON_ANISTAR"),
         ("ANISTAR", "ANISTAR_GINASIO"), ("ANISTAR_GINASIO", "ANISTAR_OLYMPIA"))
GATE = EDGES[-1]
TYPES = {"BLUE_KALOS_ANISTAR_PSYCHIC": ("Médium", "Female", 56),
         "BLUE_KALOS_OLYMPIA_LEADER": ("Líder", "Female", 160)}
TRAINERS = (("PSYCHIC", "Mira", (("EXEGGUTOR", 43), ("REUNICLUS", 44))),
            ("PSYCHIC", "Noa", (("JYNX", 44), ("GARDEVOIR", 45))))
OLYMPIA = (("SIGILYPH", 44, 0, "MAGICGUARD", "PSYCHIC,AIRSLASH,REFLECT,LIGHTSCREEN"),
           ("SLOWKING", 45, 0, "OWNTEMPO", "PSYCHIC,CALMMIND,POWERGEM,YAWN"),
           ("MEOWSTIC", 48, 1, "INFILTRATOR", "PSYCHIC,FAKEOUT,CALMMIND,SHADOWBALL"))
ACTIONS = {
    "ANISTAR": ((4001, (9, 12), "ANISTAR_TOWN_GUIDE", "guide"),),
    "ANISTAR_RELOGIO": ((4001, (15, 8), "ANISTAR_SUNDIAL", "sundial"),
                       (4002, (21, 10), "ANISTAR_SUN_STONE", "sun_stone")),
    "CENTRO_POKEMON_ANISTAR": ((4001, (9, 4), "ANISTAR_NURSE", "heal"),
                              (4002, (5, 5), "ANISTAR_PC", "pc"),
                              (4003, (14, 5), "ANISTAR_MART", "mart")),
    "ANISTAR_GINASIO": ((4001, (13, 13), "ANISTAR_CLUE", "clue"),
                       (4002, (6, 10), "ANISTAR_MIRA", "battle(:mira)"),
                       (4003, (20, 10), "ANISTAR_NOA", "battle(:noa)"),
                       (4004, (7, 5), "ANISTAR_ASTRAL_MOON", "align(:moon)"),
                       (4005, (19, 5), "ANISTAR_ASTRAL_STAR", "align(:star)"),
                       (4006, (13, 7), "ANISTAR_ASTRAL_SUN", "align(:sun)")),
    "ANISTAR_OLYMPIA": ((4001, (10, 4), "ANISTAR_OLYMPIA", "olympia"),),
}


def layouts():
    city = Terrain(35, 25)
    for rc in ((1, 12, 13, 15), (8, 10, 13, 14), (10, 11, 28, 16),
               (19, 8, 26, 12), (16, 13, 19, 24), (24, 14, 29, 17)):
        city.path(*rc)
    for rc in ((2, 3, 6, 10), (14, 3, 17, 7), (22, 1, 26, 3),
               (2, 18, 10, 22), (21, 18, 27, 22), (29, 7, 32, 12)):
        city.fill(*rc, "wall")
    city.facade(10, 6, door=True)
    city.facade(22, 5, door=True)
    city.port("CENTRO_POKEMON_ANISTAR", 11, 9, 11, 10, facade=True)
    city.port("ANISTAR_GINASIO", 23, 8, 23, 9, facade=True)
    city.port("ANISTAR_RELOGIO", 17, 24, 17, 23)
    city.links["CENTRO_POKEMON_ANISTAR"]["event"] = 1
    city.links["ANISTAR_GINASIO"]["event"] = 2
    city.links["ANISTAR_RELOGIO"]["event"] = 3
    city.landmarks.update(retorno_r17_planejado=(1, 13), fronteira_r17_selada=(0, 13))

    dial = Terrain(31, 22)
    for rc in ((13, 1, 17, 17), (8, 6, 22, 14), (5, 9, 9, 16),
               (21, 9, 25, 16), (8, 15, 22, 17)):
        dial.path(*rc)
    for rc in ((3, 3, 6, 7), (24, 3, 27, 7), (3, 18, 10, 20), (20, 18, 27, 20),
               (13, 9, 17, 10), (14, 11, 16, 12)):
        dial.fill(*rc, "wall")
    dial.port("ANISTAR", 15, 0, 15, 1)
    dial.landmarks.update(gnomon_original=(15, 9), arco_sombra=(15, 13))

    clinic = Terrain(19, 12, indoor=True)
    clinic.fill(3, 3, 15, 3, INDOOR["wall"])
    clinic.port("ANISTAR", 9, 11, 9, 10)

    gym = Terrain(27, 19, indoor=True)
    gym.fill(1, 1, 25, 17, "wall")
    for rc in ((11, 12, 15, 17), (5, 10, 21, 14), (5, 4, 9, 11),
               (17, 4, 21, 11), (8, 6, 18, 8), (11, 2, 15, 7), (12, 7, 14, 12)):
        gym.fill(*rc, INDOOR["floor"])
    gym.port("ANISTAR", 13, 18, 13, 17)
    gym.port("ANISTAR_OLYMPIA", 13, 2, 13, 3)
    arena = Terrain(21, 15, indoor=True)
    arena.fill(1, 1, 19, 13, "wall")
    for rc in ((8, 10, 12, 13), (6, 6, 14, 11), (4, 3, 16, 8)):
        arena.fill(*rc, INDOOR["floor"])
    arena.port("ANISTAR_GINASIO", 10, 14, 10, 13)
    return {"ANISTAR": city.layout(), "ANISTAR_RELOGIO": dial.layout(),
            "CENTRO_POKEMON_ANISTAR": clinic.layout(), "ANISTAR_GINASIO": gym.layout(),
            "ANISTAR_OLYMPIA": arena.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosAnistar.arena_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosAnistar.arena_open?"), transfer, yes,
                          command(411), blocked, no, command(412), old[1]]


def attach_flare_holo_to_exit(events, ports):
    # Do not recover by guessing a different event or writing a new portal.
    exits = [port for port in ports if port["target"] == "ANISTAR"]
    if len(exits) != 1 or tuple(exits[0]["trigger"]) != (13, 18):
        raise ValueError("Saída do ginásio de Anistar não encontrada para o Holo Clip.")
    portal = events.get(exits[0]["event"])
    if (portal is None or portal.attrs["@name"] != b"Kalos Portal ANISTAR"
            or (portal.attrs["@x"], portal.attrs["@y"]) != (13, 18)):
        raise ValueError("O Holo Clip exige a saída original do ginásio de Anistar.")
    pages = portal.attrs["@pages"]
    ops = pages[0].attrs["@list"] if len(pages) == 1 else ()
    if [op.attrs["@code"] for op in ops] != [201, 0]:
        raise ValueError("A saída original precisa de transferência incondicional.")
    # Command 355 is standalone, not an event condition. Keep 201 and 0 unmodified.
    calls = b"BlueKalosAnistar.flare_holo_at_gym_exit(get_self) if defined?(BlueKalosAnistar)"
    pages[0].attrs["@list"] = [command(355, calls), *ops]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "ANISTAR_GINASIO":
        attach_flare_holo_to_exit(events, ports)
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação de Anistar em parede ou portal: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível em Anistar: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosAnistar.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos de Anistar já instalados.")
    species = {mon for _, _, team in TRAINERS for mon, _ in team} | {mon for mon, *_ in OLYMPIA}
    moves = {move for *_, combo in OLYMPIA for move in combo.split(",")}
    abilities = {ability for _, _, _, ability, _ in OLYMPIA}
    missing = {"pokemon": species - catalogue(base, "pokemon"), "moves": moves - catalogue(base, "moves"),
               "abilities": abilities - catalogue(base, "abilities")}
    if any(missing.values()):
        raise ValueError(f"Catálogos incompletos para Olympia: {missing}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[BLUE_KALOS_ANISTAR_{kind},{name},0]", "LoseText = As estrelas abriram passagem."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    trainers.extend(("[BLUE_KALOS_OLYMPIA_LEADER,Olympia,0]", "LoseText = A trajetória se abriu diante de você."))
    for mon, level, form, ability, combo in OLYMPIA:
        trainers.extend((f"Pokemon = {mon},{level}", "    Gender = female", f"    Form = {form}",
                         f"    Ability = {ability}", f"    Moves = {combo}"))
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
