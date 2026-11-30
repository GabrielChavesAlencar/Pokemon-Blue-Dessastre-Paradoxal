"""Original isolated League entry, Malva and Siebold chambers."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLeagueEntry.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_league_entry.txt", "PBS/trainers_kalos_league_entry.txt")
LABELS = {"LIGA_KALOS_VESTIBULO": "Liga Kalos - Recepcao",
          "LIGA_KALOS_MALVA": "Liga Kalos - Camara das Brasas",
          "LIGA_KALOS_SIEBOLD": "Liga Kalos - Camara das Mareas"}
META_LABELS = {"LIGA_KALOS_VESTIBULO": ("Liga Kalos · Recepção", False),
               "LIGA_KALOS_MALVA": ("Liga Kalos · Câmara das Brasas", False),
               "LIGA_KALOS_SIEBOLD": ("Liga Kalos · Câmara das Marés", False)}
EDGES = (("VITORIA_MIRANTE", "LIGA_KALOS_VESTIBULO"),
         ("LIGA_KALOS_VESTIBULO", "LIGA_KALOS_MALVA"), ("LIGA_KALOS_VESTIBULO", "LIGA_KALOS_SIEBOLD"))
GATES = {EDGES[0]: ("lobby", "eight authentic Kalos badges, Robbie and the native Victory Road rival win"),
         EDGES[1]: ("room", "valid active League attempt after authentic admission"),
         EDGES[2]: ("room", "valid active League attempt after authentic admission")}
TYPES = {"BLUE_KALOS_E4_MALVA": ("Elite dos Quatro", "Female", 160),
         "BLUE_KALOS_E4_SIEBOLD": ("Elite dos Quatro", "Male", 160)}
TEAMS = (
    ("BLUE_KALOS_E4_MALVA", "Malva", (("PYROAR", 63, "FLAMETHROWER,HYPERVOICE,NOBLEROAR,WILDCHARGE"),
                                     ("TORKOAL", 63, "FLAMEWHEEL,STONEEDGE,EARTHQUAKE,CURSE"),
                                     ("CHANDELURE", 63, "FLAMETHROWER,SHADOWBALL,CONFUSERAY,CONFIDE"),
                                     ("TALONFLAME", 65, "BRAVEBIRD,FLAREBLITZ,QUICKATTACK,FLAIL"))),
    ("BLUE_KALOS_E4_SIEBOLD", "Siebold", (("CLAWITZER", 63, "WATERPULSE,DRAGONPULSE,AURASPHERE,DARKPULSE"),
                                         ("GYARADOS", 63, "WATERFALL,ICEFANG,EARTHQUAKE,DRAGONDANCE"),
                                         ("STARMIE", 63, "SURF,PSYCHIC,LIGHTSCREEN,DAZZLINGGLEAM"),
                                         ("BARBARACLE", 65, "RAZORSHELL,STONEEDGE,CROSSCHOP,SHELLSMASH"))),
)
ACTIONS = {
    "LIGA_KALOS_VESTIBULO": ((5101, (13, 12), "LEAGUE_ATTEMPT_DESK", "registrar"),
                            (5102, (8, 14), "LEAGUE_LOBBY_NURSE", "nurse"),
                            (5103, (14, 7), "LEAGUE_STAGED_STATUS", "notice")),
    "LIGA_KALOS_MALVA": ((5101, (10, 5), "LEAGUE_MALVA", "battle(:malva)"),),
    "LIGA_KALOS_SIEBOLD": ((5101, (10, 5), "LEAGUE_SIEBOLD", "battle(:siebold)"),),
}


def room(w, h, paths):
    result = Terrain(w, h, indoor=True)
    result.fill(1, 1, w - 2, h - 2, "wall")
    for rect in paths:
        result.fill(*rect, INDOOR["floor"])
    return result


def layouts(previous):
    summit = previous["VITORIA_MIRANTE"]
    summit["links"]["VITORIA_GALERIA_ALTA"]["event"] = 1
    summit["local_tile_slots"][3][13] = OUTDOOR["path"]
    summit["links"]["LIGA_KALOS_VESTIBULO"] = {"trigger": [13, 3], "standing": [13, 4], "event": 2}
    summit["landmarks"].pop("caminho_liga_futuro", None)
    summit["landmarks"]["entrada_liga_isolada"] = (13, 3)

    lobby = room(29, 20, ((11, 15, 17, 18), (6, 11, 22, 16), (11, 6, 17, 12),
                         (4, 7, 12, 11), (16, 7, 24, 11), (4, 6, 6, 9), (22, 6, 24, 9)))
    lobby.port("VITORIA_MIRANTE", 14, 19, 14, 18)
    lobby.port("LIGA_KALOS_MALVA", 4, 7, 5, 7)
    lobby.port("LIGA_KALOS_SIEBOLD", 24, 7, 23, 7)
    for number, name in enumerate(("VITORIA_MIRANTE", "LIGA_KALOS_MALVA",
                                   "LIGA_KALOS_SIEBOLD"), start=1):
        lobby.links[name]["event"] = number
    lobby.landmarks.update(balcao=(13, 12), alas_nao_abertas=(14, 5))

    malva = room(21, 17, ((8, 11, 12, 15), (6, 8, 14, 12), (5, 5, 15, 8), (8, 3, 12, 6)))
    malva.port("LIGA_KALOS_VESTIBULO", 10, 16, 10, 15)
    siebold = room(21, 17, ((8, 12, 12, 15), (3, 9, 12, 12), (3, 6, 8, 10), (7, 4, 15, 8),
                          (11, 8, 16, 11), (13, 7, 16, 9)))
    siebold.port("LIGA_KALOS_VESTIBULO", 10, 16, 10, 15)
    return {"LIGA_KALOS_VESTIBULO": lobby.layout(), "LIGA_KALOS_MALVA": malva.layout(),
            "LIGA_KALOS_SIEBOLD": siebold.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosLeagueEntry.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosLeagueEntry.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    if area == "VITORIA_MIRANTE":
        post = events.get(5001)
        if post is None or post.attrs["@name"] != b"VICTORY_CLOSED_LEAGUE_POST":
            raise ValueError("Aviso do mirante não encontrado para a Liga.")
        post.attrs["@pages"] = [event_page(script="BlueKalosLeagueEntry.summit_post", sprite=marker)]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal na Liga: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível na Liga: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLeagueEntry.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos desta Liga Kalos já instalados.")
    species = {mon for _, _, team in TEAMS for mon, *_ in team}
    moves = {move for _, _, team in TEAMS for _, _, combo in team for move in combo.split(",")}
    missing = {"pokemon": species - catalogue(base, "pokemon"), "moves": moves - catalogue(base, "moves")}
    if any(missing.values()):
        raise ValueError(f"Catálogos incompletos da Liga Kalos: {missing}")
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
