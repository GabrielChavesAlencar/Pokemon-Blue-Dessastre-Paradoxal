"""Diantha's original isolated arena and native Mega-configured roster."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLeagueDiantha.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_league_diantha.txt", "PBS/trainers_kalos_league_diantha.txt")
LABELS = {"LIGA_KALOS_DIANTHA": "Liga Kalos - Arena de Diantha"}
META_LABELS = {"LIGA_KALOS_DIANTHA": ("Liga Kalos · Arena de Diantha", False)}
EDGES = (("LIGA_KALOS_VESTIBULO", "LIGA_KALOS_DIANTHA"),)
GATE = EDGES[0]
TYPE = "BLUE_KALOS_CHAMPION_DIANTHA"
TEAM = (("HAWLUCHA", 64, "SWORDSDANCE,FLYINGPRESS,XSCISSOR,POISONJAB"),
        ("TYRANTRUM", 65, "HEADSMASH,DRAGONCLAW,CRUNCH,EARTHQUAKE"),
        ("AURORUS", 65, "THUNDER,BLIZZARD,REFLECT,LIGHTSCREEN"),
        ("GOURGEIST", 65, "TRICKORTREAT,PHANTOMFORCE,SEEDBOMB,SHADOWSNEAK"),
        ("GOODRA", 66, "DRAGONPULSE,MUDDYWATER,FIREBLAST,FOCUSBLAST"),
        ("GARDEVOIR", 68, "MOONBLAST,PSYCHIC,SHADOWBALL,THUNDERBOLT"))
ACTIONS = {"LIGA_KALOS_DIANTHA": ((5301, (11, 6), "LEAGUE_DIANTHA", "battle"),
                                 (5302, (7, 13), "LEAGUE_DIANTHA_RETURN", "return_post"))}


def layouts(previous):
    lobby = previous["LIGA_KALOS_VESTIBULO"]
    for x in (13, 14, 15):
        for y in (5, 6, 7):
            lobby["local_tile_slots"][y][x] = INDOOR["floor"]
    lobby["local_tile_slots"][4][14] = INDOOR["floor"]
    lobby["links"]["LIGA_KALOS_DIANTHA"] = {"trigger": [14, 4], "standing": [14, 5], "event": 6}
    lobby["landmarks"].pop("corredor_norte_selado", None)
    lobby["landmarks"]["arena_diantha"] = (14, 4)

    arena = Terrain(23, 19, indoor=True)
    arena.fill(1, 1, 21, 17, "wall")
    for rc in ((9, 13, 13, 17), (6, 11, 16, 15), (5, 7, 17, 12), (8, 4, 14, 8),
               (4, 8, 7, 9), (15, 8, 18, 9)):
        arena.fill(*rc, INDOOR["floor"])
    arena.port("LIGA_KALOS_VESTIBULO", 11, 18, 11, 17)
    arena.links["LIGA_KALOS_VESTIBULO"]["event"] = 1
    return {"LIGA_KALOS_DIANTHA": arena.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosLeagueDiantha.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosLeagueDiantha.arena_open?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "LIGA_KALOS_VESTIBULO":
        post = events.get(5103)
        if post is None or post.attrs["@name"] != b"LEAGUE_STAGED_STATUS":
            raise ValueError("Painel original da Liga não encontrado para Diantha.")
        post.attrs["@pages"] = [event_page(script="BlueKalosLeagueDiantha.notice", sprite=marker)]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação da arena de Diantha em parede ou portal: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível na arena de Diantha: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLeagueDiantha.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if TYPE in catalogue(base, "trainer_types"):
        raise ValueError("Tipo de Diantha já instalado.")
    species = {mon for mon, *_ in TEAM}
    moves = {move for _, _, combo in TEAM for move in combo.split(",")}
    items = {"GARDEVOIRITE", "MEGARING", "FULLRESTORE"}
    missing = {"pokemon": species - catalogue(base, "pokemon"), "moves": moves - catalogue(base, "moves"),
               "items": items - catalogue(base, "items")}
    if any(missing.values()):
        raise ValueError(f"Catálogos incompletos do duelo com Diantha: {missing}")
    types = [f"[{TYPE}]", "Name = Campeã", "Gender = Female", "BaseMoney = 200", ""]
    trainers = [f"[{TYPE},Diantha,0]", "Items = MEGARING,FULLRESTORE,FULLRESTORE,FULLRESTORE,FULLRESTORE",
                "LoseText = Sua equipe mereceu essa vitória."]
    for mon, level, combo in TEAM:
        trainers.extend((f"Pokemon = {mon},{level}", f"    Moves = {combo}"))
        if mon == "GARDEVOIR":
            trainers.extend(("    Item = GARDEVOIRITE", "    Gender = female"))
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
