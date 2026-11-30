"""Local Hall, AZ ceremonial court and memorial, without global credits."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosLeagueHall.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_league_hall.txt", "PBS/trainers_kalos_league_hall.txt")
LABELS = {"LIGA_KALOS_HALL": "Liga Kalos - Hall Regional", "LIGA_KALOS_AZ": "Liga Kalos - Patio Cerimonial",
          "LIGA_KALOS_MEMORIAL": "Liga Kalos - Memorial"}
META_LABELS = {"LIGA_KALOS_HALL": ("Liga Kalos · Hall Regional", False),
               "LIGA_KALOS_AZ": ("Liga Kalos · Pátio Cerimonial", False),
               "LIGA_KALOS_MEMORIAL": ("Liga Kalos · Memorial", False)}
EDGES = (("LIGA_KALOS_DIANTHA", "LIGA_KALOS_HALL"), ("LIGA_KALOS_HALL", "LIGA_KALOS_AZ"),
         ("LIGA_KALOS_AZ", "LIGA_KALOS_MEMORIAL"))
GATES = {EDGES[0]: ("hall", "native Diantha win and captured party from the same active attempt"),
         EDGES[1]: ("az", "local Hall register attached to the same authentic attempt"),
         EDGES[2]: ("memorial", "valid local Hall and native AZ victory")}
TYPE = "BLUE_KALOS_EPILOGUE_AZ"
TEAM = (("TORKOAL", 60, "LAVAPLUME,STONEEDGE,BODYSLAM,PROTECT"),
        ("GOLURK", 60, "MEGAPUNCH,PHANTOMFORCE,HEAVYSLAM,SHADOWPUNCH"),
        ("SIGILYPH", 60, "PSYCHIC,AIRSLASH,COSMICPOWER,ROOST"))
ACTIONS = {
    "LIGA_KALOS_HALL": ((5401, (11, 9), "KALOS_HALL_REGISTER", "register"),
                        (5402, (7, 12), "KALOS_HALL_RECOVERY", "recover")),
    "LIGA_KALOS_AZ": ((5401, (13, 7), "KALOS_EPILOGUE_AZ", "az"),
                      (5402, (8, 12), "KALOS_AZ_RETURN_POST", "return_post")),
    "LIGA_KALOS_MEMORIAL": ((5401, (9, 5), "KALOS_MEMORIAL_TEAM", "show_party"),),
}


def room(w, h, paths):
    result = Terrain(w, h, indoor=True)
    result.fill(1, 1, w - 2, h - 2, "wall")
    for rc in paths:
        result.fill(*rc, INDOOR["floor"])
    return result


def layouts(previous):
    arena = previous["LIGA_KALOS_DIANTHA"]
    arena["local_tile_slots"][3][11] = INDOOR["floor"]
    arena["links"]["LIGA_KALOS_HALL"] = {"trigger": [11, 3], "standing": [11, 4], "event": 2}
    arena["landmarks"]["hall_kalos_local"] = (11, 3)

    hall = room(23, 18, ((9, 13, 13, 16), (6, 9, 16, 14), (8, 6, 14, 10), (10, 4, 12, 7)))
    hall.port("LIGA_KALOS_DIANTHA", 11, 17, 11, 16)
    hall.port("LIGA_KALOS_AZ", 11, 4, 11, 5)
    hall.links["LIGA_KALOS_DIANTHA"]["event"] = 1
    hall.links["LIGA_KALOS_AZ"]["event"] = 2

    court = room(27, 18, ((11, 13, 15, 16), (6, 10, 20, 15), (8, 6, 18, 11), (11, 3, 15, 7),
                          (7, 7, 10, 10), (16, 6, 19, 9)))
    court.port("LIGA_KALOS_HALL", 13, 17, 13, 16)
    court.port("LIGA_KALOS_MEMORIAL", 13, 3, 13, 4)
    court.links["LIGA_KALOS_HALL"]["event"] = 1
    court.links["LIGA_KALOS_MEMORIAL"]["event"] = 2

    memorial = room(19, 13, ((7, 8, 11, 11), (5, 6, 13, 9), (6, 4, 12, 7)))
    memorial.port("LIGA_KALOS_AZ", 9, 12, 9, 11)
    return {"LIGA_KALOS_HALL": hall.layout(), "LIGA_KALOS_AZ": court.layout(),
            "LIGA_KALOS_MEMORIAL": memorial.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosLeagueHall.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosLeagueHall.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal no Hall regional: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível no Hall regional: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosLeagueHall.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if TYPE in catalogue(base, "trainer_types"):
        raise ValueError("Tipo do duelo AZ já instalado.")
    moves = {move for _, _, combo in TEAM for move in combo.split(",")}
    missing = {"pokemon": {mon for mon, *_ in TEAM} - catalogue(base, "pokemon"),
               "moves": moves - catalogue(base, "moves")}
    if any(missing.values()):
        raise ValueError(f"Catálogos incompletos para AZ: {missing}")
    types = [f"[{TYPE}]", "Name = Treinador", "Gender = Male", "BaseMoney = 100", ""]
    trainers = [f"[{TYPE},AZ,0]", "LoseText = Obrigado por esta batalha."]
    for mon, level, combo in TEAM:
        trainers.extend((f"Pokemon = {mon},{level}", f"    Moves = {combo}"))
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
