"""Original Terminus Cave in the isolated R18 island, no campaign link."""
from pathlib import Path

from build_johto_events import command, event_page, ruby
from kalos_opening_terrain import INDOOR, OUTDOOR, Terrain
from pbs import catalogue

RUNTIME = "KalosTerminus.rb"
LABELS = {"TERMINUS_ENTRADA": "Caverna Terminus - Boca da Mina",
          "TERMINUS_GALERIA": "Caverna Terminus - Galeria de Pedra",
          "TERMINUS_ZYGARDE": "Caverna Terminus - Camara Profunda"}
META_LABELS = {key: (label, False) for key, label in LABELS.items()}
EDGES = (("R18", "TERMINUS_ENTRADA"), ("TERMINUS_ENTRADA", "TERMINUS_GALERIA"),
         ("TERMINUS_GALERIA", "TERMINUS_ZYGARDE"))
GATE = EDGES[-1]
ACTIONS = {
    "TERMINUS_ENTRADA": ((6001, (10, 7), "KALOS_TERMINUS_ENTRY_SIGN", "entry_sign"),),
    "TERMINUS_GALERIA": ((6001, (21, 8), "KALOS_TERMINUS_DEEP_SIGN", "deep_sign"),),
    "TERMINUS_ZYGARDE": ((6001, (13, 6), "KALOS_TERMINUS_ZYGARDE", "interact"),
                         (6002, (9, 14), "KALOS_TERMINUS_RETURN_SIGN", "return_sign")),
}


def room(w, h, floors):
    r = Terrain(w, h, indoor=True)
    r.fill(1, 1, w - 2, h - 2, "wall")
    for rc in floors:
        r.fill(*rc, INDOOR["floor"])
    return r


def cave(r):
    return dict(r.layout(), kanto_map_role="36", automatic_cave_palette=True)


def layouts(previous):
    r18 = previous["R18"]
    # Reuse the authored sealed mine mouth without touching Anistar's frontier.
    r18["local_tile_slots"][4][23] = OUTDOOR["path"]
    r18["links"]["COURIWAY"]["event"] = 1
    r18["links"]["TERMINUS_ENTRADA"] = {"trigger": [23, 4], "standing": [23, 5], "event": 2}
    r18["landmarks"].pop("boca_mina_selada", None)
    r18["landmarks"]["boca_mina_terminus"] = (23, 4)

    entry = room(23, 18, ((9, 13, 13, 16), (6, 10, 14, 14), (5, 6, 8, 11),
                          (7, 5, 12, 8), (10, 3, 15, 7), (14, 1, 17, 4)))
    entry.port("R18", 11, 17, 11, 16)
    entry.port("TERMINUS_GALERIA", 16, 0, 16, 1)
    entry.links["R18"]["event"] = 1
    entry.links["TERMINUS_GALERIA"]["event"] = 2

    gallery = room(29, 23, ((7, 18, 11, 21), (9, 15, 16, 19), (13, 11, 18, 17),
                            (16, 7, 22, 12), (19, 4, 25, 9), (22, 1, 25, 5),
                            (7, 7, 13, 12), (11, 9, 16, 12), (4, 6, 8, 9)))
    gallery.port("TERMINUS_ENTRADA", 9, 22, 9, 21)
    gallery.port("TERMINUS_ZYGARDE", 23, 0, 23, 1)
    gallery.links["TERMINUS_ENTRADA"]["event"] = 1
    gallery.links["TERMINUS_ZYGARDE"]["event"] = 2

    chamber = room(27, 19, ((11, 14, 15, 17), (8, 11, 18, 15), (6, 8, 20, 12),
                             (8, 6, 18, 10), (11, 4, 15, 8)))
    chamber.port("TERMINUS_GALERIA", 13, 18, 13, 17)
    chamber.landmarks["nicho_zygarde"] = (13, 6)
    return {"TERMINUS_ENTRADA": cave(entry), "TERMINUS_GALERIA": cave(gallery),
            "TERMINUS_ZYGARDE": cave(chamber)}


def gate(page):
    old = page.attrs["@list"]
    transfer = old[0]
    transfer.attrs["@indent"] = 1
    blocked = command(355, b"BlueKalosTerminus.deep_blocked")
    blocked.attrs["@indent"] = 1
    yes, no = command(0), command(0)
    yes.attrs["@indent"] = no.attrs["@indent"] = 1
    page.attrs["@list"] = [command(111, 12, b"BlueKalosTerminus.deep_open?"),
                          transfer, yes, command(411), blocked, no, command(412), old[1]]


def bind(obj, area, walkable, ports, marker):
    events = obj.attrs["@events"]
    used = {(e.attrs["@x"], e.attrs["@y"]) for e in events.values()}
    used |= {tuple(port[k]) for port in ports for k in ("trigger", "standing")}
    rows = ACTIONS.get(area, ())
    points = {point for _, point, _, _ in rows}
    if used & points or not points <= walkable or len(points) != len(rows):
        raise ValueError(f"Interação em parede ou portal na Terminus: {area}")
    out = []
    for number, (x, y), name, callback in rows:
        if number in events or not ({(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)}
                                    & (walkable - points - used)):
            raise ValueError(f"Interação inacessível na Terminus: {name}")
        events[number] = ruby("RPG::Event", id=number, x=x, y=y, name=name.encode("ascii"),
                              pages=[event_page(script=f"BlueKalosTerminus.{callback}", sprite=marker)])
        out.append({"event": number, "tile": (x, y), "name": name})
    return out


def fragments(base):
    if "ZYGARDE" not in catalogue(base, "pokemon"):
        raise ValueError("A base não contém a espécie Zygarde.")
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
