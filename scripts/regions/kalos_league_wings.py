"""Optional Wikstrom and Drasna additions to the same League attempt."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLeagueWings.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_league_wings.txt", "PBS/trainers_kalos_league_wings.txt")
LABELS = {"LIGA_KALOS_WIKSTROM": "Liga Kalos - Camara da Forja",
          "LIGA_KALOS_DRASNA": "Liga Kalos - Camara dos Dragoes"}
META_LABELS = {"LIGA_KALOS_WIKSTROM": ("Liga Kalos · Câmara da Forja", False),
               "LIGA_KALOS_DRASNA": ("Liga Kalos · Câmara dos Dragões", False)}
EDGES = (("LIGA_KALOS_VESTIBULO", "LIGA_KALOS_WIKSTROM"), ("LIGA_KALOS_VESTIBULO", "LIGA_KALOS_DRASNA"))
GATES = frozenset(EDGES)
TYPES = {"BLUE_KALOS_E4_WIKSTROM": ("Elite dos Quatro", "Male", 160),
         "BLUE_KALOS_E4_DRASNA": ("Elite dos Quatro", "Female", 160)}
TEAMS = (
    ("BLUE_KALOS_E4_WIKSTROM", "Wikstrom", (("KLEFKI", 63, "DAZZLINGGLEAM,FLASHCANNON,TORMENT,SPIKES"),
                                         ("PROBOPASS", 63, "EARTHPOWER,POWERGEM,FLASHCANNON,DISCHARGE"),
                                         ("SCIZOR", 63, "XSCISSOR,IRONHEAD,BULLETPUNCH,NIGHTSLASH"),
                                         ("AEGISLASH", 65, "KINGSSHIELD,SACREDSWORD,SHADOWCLAW,IRONHEAD"))),
    ("BLUE_KALOS_E4_DRASNA", "Drasna", (("DRAGALGE", 63, "SLUDGEBOMB,SURF,THUNDERBOLT,DRAGONPULSE"),
                                      ("DRUDDIGON", 63, "DRAGONTAIL,REVENGE,RETALIATE,CRUNCH"),
                                      ("ALTARIA", 63, "DRAGONPULSE,MOONBLAST,SING,COTTONGUARD"),
                                      ("NOIVERN", 65, "FLAMETHROWER,BOOMBURST,AIRSLASH,DRAGONPULSE"))),
)
ACTIONS = {
    "LIGA_KALOS_WIKSTROM": ((5201, (10, 5), "LEAGUE_WIKSTROM", "battle(:wikstrom)"),),
    "LIGA_KALOS_DRASNA": ((5201, (10, 5), "LEAGUE_DRASNA", "battle(:drasna)"),),
}


def room(w, h, paths):
    result = Terrain(w, h, indoor=True)
    result.fill(1, 1, w - 2, h - 2, "wall")
    for rc in paths:
        result.fill(*rc, INDOOR["floor"])
    return result


def layouts(previous):
    lobby = previous["LIGA_KALOS_VESTIBULO"]
    for name, x, number in (("LIGA_KALOS_WIKSTROM", 9, 4), ("LIGA_KALOS_DRASNA", 19, 5)):
        for y in (5, 6):
            lobby["local_tile_slots"][y][x] = INDOOR["floor"]
        lobby["links"][name] = {"trigger": [x, 5], "standing": [x, 6], "event": number}
    lobby["landmarks"].pop("alas_nao_abertas", None)
    lobby["landmarks"]["corredor_norte_selado"] = (14, 5)

    steel = room(21, 17, ((8, 12, 12, 15), (5, 9, 15, 12), (6, 6, 8, 10), (12, 6, 14, 10),
                          (7, 4, 13, 7)))
    steel.port("LIGA_KALOS_VESTIBULO", 10, 16, 10, 15)
    dragons = room(21, 17, ((8, 12, 12, 15), (8, 9, 13, 12), (5, 8, 11, 10),
                            (12, 7, 15, 10), (8, 5, 14, 8), (9, 3, 12, 6)))
    dragons.port("LIGA_KALOS_VESTIBULO", 10, 16, 10, 15)
    return {"LIGA_KALOS_WIKSTROM": steel.layout(), "LIGA_KALOS_DRASNA": dragons.layout()}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosLeagueWings.blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosLeagueWings.room_open?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "LIGA_KALOS_VESTIBULO":
        post = events.get(5103)
        if post is None or post.attrs["@name"] != b"LEAGUE_STAGED_STATUS":
            raise ValueError("Painel original do vestíbulo da Liga não encontrado.")
        post.attrs["@pages"] = [event_page(script="BlueKalosLeagueWings.notice", sprite=marker)]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal nas câmaras da Liga: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível nas câmaras da Liga: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLeagueEntry.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos opcionais da Liga Kalos já instalados.")
    species = {mon for _, _, team in TEAMS for mon, *_ in team}
    moves = {move for _, _, team in TEAMS for _, _, combo in team for move in combo.split(",")}
    missing = {"pokemon": species - catalogue(base, "pokemon"), "moves": moves - catalogue(base, "moves")}
    if any(missing.values()):
        raise ValueError(f"Catálogos incompletos das novas câmaras da Liga: {missing}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TEAMS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Você venceu esta câmara."))
        for mon, level, combo in team:
            trainers.extend((f"Pokemon = {mon},{level}", f"    Moves = {combo}"))
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
