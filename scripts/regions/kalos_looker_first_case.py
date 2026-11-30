"""Isolated Lumiose annex and Looker first-case source; no external links."""
from pathlib import Path

from build_johto_events import event_page, ruby
from kalos_kiloude_train import STATION, TERMINUS
from kalos_opening_terrain import INDOOR, Terrain

RUNTIME = "KalosLookerFirstCase.rb"
ALLEY = "LUMIOSE_ROUGE_ISOLADA"
OFFICE = "LUMIOSE_LOOKER_ESCRITORIO"
VENUES = {
    "LOOKER_CENTRO": ("Centro · Ala de espera", "centro"),
    "LOOKER_TORRE": ("Torre · Balcão térreo", "torre"),
    "LOOKER_HERBORISTA": ("Herborista · Sala de ervas", "ervas"),
    "LOOKER_HOTEL": ("Hotel · Recepção", "hotel"),
    "LOOKER_MUSEU": ("Museu · Galeria", "museu"),
}
LABELS = {ALLEY: "Lumiose isolada - Viela Rouge", OFFICE: "Escritorio de Looker",
          "LOOKER_CENTRO": "Centro - Ala de espera", "LOOKER_TORRE": "Torre - Balcao terreo",
          "LOOKER_HERBORISTA": "Herborista - Sala de ervas", "LOOKER_HOTEL": "Hotel - Recepcao",
          "LOOKER_MUSEU": "Museu - Galeria"}
META_LABELS = {ALLEY: ("Lumiose isolada · Viela Rouge", True),
               OFFICE: ("Escritório de Looker", False),
               **{k: (v[0], False) for k, v in VENUES.items()}}
EDGES = ((STATION, ALLEY), (ALLEY, OFFICE), *((ALLEY, v) for v in VENUES))
STREET_DOORS = ((OFFICE, 14, 3, 14, 4), ("LOOKER_CENTRO", 5, 8, 6, 8),
                ("LOOKER_TORRE", 23, 8, 22, 8), ("LOOKER_HERBORISTA", 7, 12, 8, 12),
                ("LOOKER_HOTEL", 21, 12, 20, 12), ("LOOKER_MUSEU", 18, 4, 17, 4))
ROOMS = {
    "LOOKER_CENTRO": ((3, 7, 7, 8), (12, 3, 14, 5), (5, 2, 9, 3), (5, 5)),
    "LOOKER_TORRE": ((4, 4, 6, 4), (11, 3, 12, 7), (3, 2, 8, 3), (13, 5)),
    "LOOKER_HERBORISTA": ((4, 3, 7, 3), (11, 4, 14, 5), (3, 8, 6, 8), (4, 6)),
    "LOOKER_HOTEL": ((4, 4, 8, 4), (10, 3, 13, 3), (11, 7, 13, 8), (12, 5)),
    "LOOKER_MUSEU": ((3, 3, 5, 4), (8, 3, 11, 3), (12, 6, 14, 7), (6, 5)),
}


def layouts(previous):
    station = previous[STATION]
    # Link only two explicitly isolated source areas. The original avenue
    # boundary remains a wall; the main Lumiose map never gains this portal.
    station["links"][TERMINUS]["event"] = 1
    station["links"][ALLEY] = {"trigger": [13, 17], "standing": [13, 16], "event": 2}
    station["local_tile_slots"][17][13] = INDOOR["floor"]
    station["landmarks"].pop("acesso_lumiose_externo_selado", None)
    station["landmarks"]["saida_apenas_viela_isolada"] = (13, 17)

    street = Terrain(29, 20)
    street.fill(1, 1, 27, 18, "wall")
    for rc in ((12, 13, 16, 18), (8, 9, 20, 14), (6, 7, 22, 10),
               (12, 4, 17, 8), (8, 11, 20, 12)):
        street.path(*rc)
    street.port(STATION, 14, 19, 14, 18)
    street.links[STATION]["event"] = 1
    for number, (sym, x, y, sx, sy) in enumerate(STREET_DOORS, 2):
        street.port(sym, x, y, sx, sy)
        street.links[sym]["event"] = number

    office = Terrain(19, 14, indoor=True)
    for rectangle in ((3, 3, 7, 4), (12, 4, 16, 4), (4, 7, 6, 8)):
        office.fill(*rectangle, INDOOR["wall"])
    office.port(ALLEY, 9, 13, 9, 12)
    office.landmarks["mesa_looker"] = (10, 6)
    result = {ALLEY: street.layout(), OFFICE: office.layout()}
    for symbol, profile in ROOMS.items():
        venue = Terrain(17, 12, indoor=True)
        for rectangle in profile[:3]:
            x1, y1, x2, y2 = rectangle
            venue.fill(x1, y1, x2, y2, INDOOR["wall"])
        venue.port(ALLEY, 8, 11, 8, 10)
        venue.landmarks["marca_de_treino"] = profile[3]
        result[symbol] = venue.layout()
    return result


def bind(obj, area, walkable, ports, marker):
    if area not in LABELS and area != STATION:
        return []
    events = obj.attrs["@events"]
    if area == STATION:
        sign = events.get(6302)
        if not sign or sign.attrs["@name"] != b"KALOS_TMV_CLOSED_CITY_SIDE":
            raise ValueError("Placa da estação isolada não encontrada.")
        sign.attrs["@pages"] = [event_page(script="BlueKalosLookerFirstCase.station_notice", sprite=marker)]
        return []
    if area == ALLEY:
        return []
    if area == OFFICE:
        point, callback = (10, 6), "briefing"
    else:
        point, callback = ROOMS[area][3], f"inspect(:{VENUES[area][1]})"
    x, y = point
    used = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    used |= {tuple(p[k]) for p in ports for k in ("trigger", "standing")}
    if (6701 in events or point in used or point not in walkable
            or not {(x-1, y), (x+1, y), (x, y-1), (x, y+1)} & (walkable - used)):
        raise ValueError(f"Interação inválida na fonte Looker: {area}")
    name = b"KALOS_LOOKER_FIRST_CASE"
    events[6701] = ruby("RPG::Event", id=6701, x=x, y=y, name=name,
                       pages=[event_page(script=f"BlueKalosLookerFirstCase.{callback}", sprite=marker)])
    return [{"event": 6701, "tile": point, "name": name.decode("ascii")}]


def fragments():
    return {RUNTIME: Path(__file__).with_name(RUNTIME).read_bytes()}
