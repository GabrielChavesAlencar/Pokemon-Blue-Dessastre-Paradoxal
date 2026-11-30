"""Original lab closure and the physical Geosenge Secret HQ perimeter."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosFlareHQ.rb"
PBS_NAMES = ("PBS/trainer_types_kalos_flare_hq.txt", "PBS/trainers_kalos_flare_hq.txt")
LABELS = {"LYSANDRE_B3": "Laboratorios Lysandre - Arquivo B3",
          "HQ_FLARE_ENTRADA": "Quartel Flare - Portaria Subterranea",
          "HQ_FLARE_PERIMETRO": "Quartel Flare - Perimetro Interno"}
META_LABELS = {"LYSANDRE_B3": ("Laboratórios Lysandre · Arquivo B3", False),
               "HQ_FLARE_ENTRADA": ("Quartel Flare · Portaria Subterrânea", False),
               "HQ_FLARE_PERIMETRO": ("Quartel Flare · Perímetro Interno", False)}
EDGES = (("LYSANDRE_B2", "LYSANDRE_B3"), ("GEOSENGE", "HQ_FLARE_ENTRADA"),
         ("HQ_FLARE_ENTRADA", "HQ_FLARE_PERIMETRO"))
GATES = {EDGES[0]: ("archive", "first Lysandre, wing battles and keys rechecked"),
         EDGES[1]: ("hq", "native Xerosic win, physical dossier pickup and Geosenge sentry win"),
         EDGES[2]: ("inner", "native second Lysandre win at the HQ perimeter")}
TYPES = {
    "BLUE_KALOS_FLARE_XEROSIC": ("Cientista Flare", "Male", 140),
    "BLUE_KALOS_HQ_SENTRY": ("Vigia Flare", "Male", 40),
    "BLUE_KALOS_HQ_BOSS": ("Chefe da Flare", "Male", 200),
    "BLUE_KALOS_HQ_ADMIN": ("Oficial Flare", "Female", 80),
}
TRAINERS = (
    ("BLUE_KALOS_FLARE_XEROSIC", "Xerosic", (("CROBAT", 46), ("MALAMAR", 48))),
    ("BLUE_KALOS_HQ_SENTRY", "Entrada", (("MANECTRIC", 45), ("SCRAFTY", 45), ("GOLBAT", 45))),
    ("BLUE_KALOS_HQ_BOSS", "Lysandre", (("MIENSHAO", 49), ("HONCHKROW", 49), ("PYROAR", 51), ("GYARADOS", 53))),
    ("BLUE_KALOS_HQ_ADMIN", "Vigia Leste", (("TOXICROAK", 50),)),
    ("BLUE_KALOS_HQ_ADMIN", "Vigia Oeste", (("LIEPARD", 50), ("MANECTRIC", 50))),
)
ACTIONS = {
    "LYSANDRE_B3": ((4301, (12, 9), "HQ_XEROSIC", "battle(:xerosic)"),
                    (4302, (12, 4), "HQ_LOCATION_DOSSIER", "dossier")),
    "GEOSENGE": ((4301, (5, 5), "HQ_GEOSENGE_SENTRY", "battle(:sentry)"),),
    "HQ_FLARE_ENTRADA": ((4301, (8, 12), "HQ_RETURN_POST", "hq_directory"),
                         (4302, (13, 7), "HQ_LYSANDRE_RECEPTION", "battle(:lysandre)")),
    "HQ_FLARE_PERIMETRO": ((4301, (7, 10), "HQ_WATCH_WEST", "battle(:west)"),
                          (4302, (18, 10), "HQ_WATCH_EAST", "battle(:east)"),
                          (4303, (12, 4), "HQ_DEEP_SEAL", "deep_seal")),
}


def room(w, h, rects):
    obj = Terrain(w, h, indoor=True)
    obj.fill(1, 1, w-2, h-2, "wall")
    for rect in rects:
        obj.fill(*rect, INDOOR["floor"])
    return obj


def layouts(previous):
    landing = previous["LYSANDRE_B2"]
    landing["local_tile_slots"][3][17] = INDOOR["floor"]
    landing["links"]["LYSANDRE_B3"] = {"trigger": [17, 3], "standing": [17, 4], "event": 2}
    landing["landmarks"].pop("bloqueio_inferior", None)
    landing["landmarks"]["corredor_arquivo"] = (17, 3)

    geo = previous["GEOSENGE"]
    for name, number in (("CENTRO_GEOSENGE", 1), ("R10", 2), ("R11", 3)):
        geo["links"][name]["event"] = number
    for x in range(3, 9):
        geo["local_tile_slots"][4][x] = OUTDOOR["path"]
    geo["local_tile_slots"][3][3] = OUTDOOR["path"]
    geo["links"]["HQ_FLARE_ENTRADA"] = {"trigger": [3, 3], "standing": [3, 4], "event": 4}
    geo["landmarks"].pop("rochas_noroeste_seladas", None)
    geo["landmarks"]["escada_flare_noroeste"] = (3, 3)

    archive = room(25, 18, ((9, 13, 15, 16), (6, 10, 18, 14), (9, 7, 16, 11),
                            (5, 6, 10, 8), (13, 5, 19, 8), (9, 3, 15, 6)))
    archive.port("LYSANDRE_B2", 12, 17, 12, 16)

    lobby = room(27, 20, ((10, 14, 16, 18), (6, 11, 21, 15), (11, 7, 15, 12),
                          (7, 5, 19, 8), (11, 3, 15, 6)))
    lobby.port("GEOSENGE", 13, 19, 13, 18)
    lobby.port("HQ_FLARE_PERIMETRO", 13, 3, 13, 4)
    lobby.links["GEOSENGE"]["event"] = 1
    lobby.links["HQ_FLARE_PERIMETRO"]["event"] = 2

    perimeter = room(25, 18, ((10, 13, 14, 16), (5, 11, 19, 14), (5, 8, 9, 12),
                              (15, 8, 19, 12), (8, 7, 16, 9), (10, 4, 14, 8)))
    perimeter.port("HQ_FLARE_ENTRADA", 12, 17, 12, 16)
    perimeter.links["HQ_FLARE_ENTRADA"]["event"] = 1
    perimeter.landmarks["fronteira_interna_selada"] = (12, 3)
    return {"LYSANDRE_B3": archive.layout(), "HQ_FLARE_ENTRADA": lobby.layout(),
            "HQ_FLARE_PERIMETRO": perimeter.layout()}


def gate(page, key):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, f"BlueKalosFlareHQ.{key}_blocked".encode("ascii"))
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, f"BlueKalosFlareHQ.{key}_open?".encode("ascii")),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    existing = {"LYSANDRE_B2": (4202, b"LYSANDRE_B2_SEALED_POST", "archive_post"),
                "GEOSENGE": (1301, b"KALOS_GEOSENGE_SCOUT", "town_scout")}.get(area)
    if existing:
        number, expected, handler = existing
        event = events.get(number)
        if event is None or event.attrs["@name"] != expected:
            raise ValueError(f"Aviso original da Flare não encontrado em {area}.")
        event.attrs["@pages"] = [event_page(script=f"BlueKalosFlareHQ.{handler}", sprite=marker)]
    taken = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    taken |= {tuple(port[k]) for k in ("trigger", "standing") for port in ports}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if taken & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal no quartel Flare: {area}")
    result = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x-1, y), (x+1, y), (x, y-1), (x, y+1)}
                                    & (walkable - points - taken)):
            raise ValueError(f"Interação inacessível no quartel Flare: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosFlareHQ.{callback}", sprite=marker)])
        result.append({"event": number, "tile": (x, y), "name": name})
    return result


def fragments(base):
    if set(TYPES) & catalogue(base, "trainer_types"):
        raise ValueError("Tipos do quartel Flare já instalados.")
    missing = {mon for _, _, team in TRAINERS for mon, _ in team} - catalogue(base, "pokemon")
    if missing:
        raise ValueError(f"Espécies para o quartel Flare ausentes: {sorted(missing)}")
    types, trainers = [], []
    for kind, (name, gender, money) in TYPES.items():
        types.extend((f"[{kind}]", f"Name = {name}", f"Gender = {gender}", f"BaseMoney = {money}", ""))
    for kind, name, team in TRAINERS:
        trainers.extend((f"[{kind},{name},0]", "LoseText = Esta posição está perdida."))
        trainers.extend(f"Pokemon = {mon},{level}" for mon, level in team)
        trainers.append("")
    files = {path: ("\n".join(lines) + "\n").encode() for path, lines in zip(PBS_NAMES, (types, trainers))}
    files[RUNTIME] = Path(__file__).with_name(RUNTIME).read_bytes()
    return files
