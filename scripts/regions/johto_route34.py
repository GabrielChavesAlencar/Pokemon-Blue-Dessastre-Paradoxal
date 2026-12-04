"""Join the authored Ilex corridor to existing Johto Route 34 content."""
from __future__ import annotations

import re

from build_johto_events import event_page
from johto_authored_ilex import KIMONO_POINT, SYMBOL as ILEX_SYMBOL
from johto_authored_well import ART_NAME
from server.ruby_marshal import RubyObject, text

ROUTE34_SYMBOL = "JOHTO_ROUTE_34"
ROUTE34_SOURCE_ID = 113
ROUTE34_LEGACY_ID = 634
GINA = "BLUE_JOHTO_ROUTE34_GINA"
ENCOUNTERS = "PBS/encounters_johto_route34.txt"
TRAINERS = "PBS/trainers_johto_route34.txt"
TYPES = "PBS/trainer_types_johto_route34.txt"
PBS_FAMILY = re.compile(r"PBS/(trainer_types|trainers|encounters)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")

# Species from the repository's HGSS habitat reference. Rates and levels
# are new Blue tuning seeds; normal runtime scaling remains untouched.
GRASS = (
    ("Land", ((55, "DROWZEE", 10, 12), (25, "ABRA", 10, 11), (20, "DITTO", 10, 12))),
    ("LandNight", ((65, "DROWZEE", 10, 12), (15, "ABRA", 10, 11), (20, "DITTO", 10, 12))),
)


def _map_attrs(value):
    if not isinstance(value, RubyObject) or value.name != "RPG::Map":
        raise ValueError("O corredor requer mapas nativos RPG::Map de Ilex e Rota 34")
    return value.attrs


def _touch_script(page) -> str | None:
    if not isinstance(page, RubyObject) or page.name != "RPG::Event::Page":
        return None
    commands = page.attrs.get("@list", [])
    if not isinstance(commands, list) or len(commands) != 2 or not all(isinstance(c, RubyObject) for c in commands):
        return None
    first, last = commands
    params = first.attrs.get("@parameters")
    if (first.attrs.get("@code") != 355 or last.attrs.get("@code") != 0
            or not isinstance(params, list) or len(params) != 1):
        return None
    line = text(params[0])
    if not isinstance(line, str) or not line.isascii() or page != event_page(script=line, touch=True):
        return None
    return line


def _command(page, method: str) -> tuple[int, ...] | None:
    line = _touch_script(page)
    if line is None:
        return None
    # The only legitimate optional argument group is the authored Kimono
    # scene observer on the outbound page, never a second transfer.
    observer = r"(?:,([0-9]+),([0-9]+),([0-9]+))?" if method == "exit_north" else ""
    match = re.fullmatch(r"BlueJohtoIlexAuthored\." + method +
                         r"\(([0-9]+),([0-9]+),([0-9]+),([0-9]+),([2468])" + observer + r"\)", line)
    return tuple(int(x) for x in match.groups() if x is not None) if match else None


def _verify_kimono(events: dict, forest_id: int, observer: tuple[int, ...]) -> None:
    guides = [(eid, event) for eid, event in events.items()
              if text(event.attrs.get("@name")) == "JH_ILEX_KIMONO_GUIDE"]
    if not observer and not guides:
        return
    if len(observer) != 3 or len(guides) != 1:
        raise ValueError("Observador Kimono ausente ou duplicado no corredor de Ilex")
    guide_id, x, y = observer
    native_id, event = guides[0]
    pages = event.attrs.get("@pages", [])
    if (type(native_id) is not int or guide_id <= 0 or native_id != guide_id
            or event.attrs.get("@id") != guide_id or (x, y) != KIMONO_POINT
            or (event.attrs.get("@x"), event.attrs.get("@y")) != (x, y)
            or not isinstance(pages, list) or len(pages) != 2):
        raise ValueError("Observador Kimono não corresponde ao evento autoral")
    action = pages[0]
    if not isinstance(action, RubyObject) or action.name != "RPG::Event::Page":
        raise ValueError("Observador Kimono sem página de interação")
    graphic = action.attrs.get("@graphic")
    sprite = text(graphic.attrs.get("@character_name")) if isinstance(graphic, RubyObject) else ""
    expected = f"BlueJohtoIlexAuthored.kimono_guide({forest_id},{guide_id},{x},{y})"
    if not sprite or action != event_page(script=expected, sprite=sprite):
        raise ValueError("Observador Kimono não corresponde à interação autoral")


def _bound_rooms(ilex: dict, route34) -> None:
    logical, rooms = ilex.get("logical_ids", {}), ilex.get("maps", {})
    forest_id = logical.get(ILEX_SYMBOL)
    if type(forest_id) is not int or forest_id not in rooms:
        raise ValueError("O mapa autoral de Ilex precisa acompanhar a Rota 34")
    forest = _map_attrs(rooms[forest_id])
    outside = _map_attrs(route34)
    exits = [e for e in forest["@events"].values()
             if text(e.attrs.get("@name")) == "JH_ILEX_TO_ROUTE34"]
    if len(exits) != 1 or len(exits[0].attrs["@pages"]) != 1:
        raise ValueError("Ilex deve conter exatamente uma saída autoral para a Rota 34")
    outbound = _command(exits[0].attrs["@pages"][0], "exit_north")
    inbound = _command(ilex.get("route34_entrance_page"), "reenter")
    for point, source, sink, attrs in (
        (outbound, forest_id, ROUTE34_LEGACY_ID, outside),
        (inbound, ROUTE34_LEGACY_ID, forest_id, forest),
    ):
        if (point is None or point[:2] != (source, sink)
                or not 0 <= point[2] < attrs["@width"]
                or not 0 <= point[3] < attrs["@height"]):
            raise ValueError("Ilex e Rota 34 devem ter portas recíprocas com destinos revisados")
    _verify_kimono(forest["@events"], forest_id, outbound[5:])


def _guard_data(*groups) -> None:
    ours = {x.casefold() for x in (ENCOUNTERS, TRAINERS, TYPES)}
    for group in groups:
        for name, data in group.items():
            family = PBS_FAMILY.fullmatch(name)
            if not family:
                continue
            if name.casefold() in ours:
                raise ValueError("Arquivo PBS da Rota 34 já existe: " + name)
            for line in data.decode("utf-8-sig").splitlines():
                header = HEADER.fullmatch(line)
                if not header:
                    continue
                key = header[1].split(",", 1)[0].strip()
                if ((family[1].lower() == "encounters" and key.isdecimal() and int(key) == ROUTE34_LEGACY_ID)
                        or key.upper() == GINA):
                    raise ValueError("Conteúdo existente da Rota 34 não será sobrescrito: " + name)


def build(*, stage_row: dict, route34, ilex: dict, native_pbs: dict[str, bytes],
          overlay_pbs: dict[str, bytes], gina_sprite: str,
          installed_character_names: frozenset[str]) -> dict:
    """Create pending assets for the same future transaction as Ilex.

    The approved native builder owns every exterior trigger coordinate and
    must place Gina on a reviewed walkable tile; no existing map is written.
    """
    if (stage_row.get("symbol"), stage_row.get("source_id"), stage_row.get("destination_id")) != (
            ROUTE34_SYMBOL, ROUTE34_SOURCE_ID, ROUTE34_LEGACY_ID):
        raise ValueError("A Rota 34 precisa corresponder à identidade histórica fixada")
    _bound_rooms(ilex, route34)
    _guard_data(native_pbs, overlay_pbs)
    if (not isinstance(gina_sprite, str) or ART_NAME.fullmatch(gina_sprite) is None
            or gina_sprite not in installed_character_names):
        raise ValueError("A treinadora Gina precisa de um sprite nativo já disponível")

    lines = ["# Habitat da Rota 34; ajustes autorais Blue.", f"[{ROUTE34_LEGACY_ID}]"]
    for kind, rows in GRASS:
        lines.append(f"{kind},21")
        lines.extend(f"    {weight},{species},{low},{high}" for weight, species, low, high in rows)
    type_text = f"[{GINA}]\nName = Campista\nGender = Female\nBaseMoney = 24\nSkillLevel = 26\n"
    team_text = (f"[{GINA},Gina]\nLoseText = Minha equipe ainda precisa de treino.\n"
                 "Pokemon = HOPPIP,12\nPokemon = BULBASAUR,13\n")
    gina = event_page(script=f"BlueJohtoRoute34Authored.gina({ROUTE34_LEGACY_ID})", sprite=gina_sprite)
    return {
        "files": {ENCOUNTERS: ("\n".join(lines) + "\n").encode(),
                  TRAINERS: team_text.encode(), TYPES: type_text.encode()},
        "gina_event_page": gina, "gina_event_name": "JH_ROUTE34_GINA",
        "required_front_sprites": (f"Graphics/Trainers/{GINA}.png",),
        "required_trainer_keys": ((GINA, "Gina", 0),),
        "runtime": ("JohtoRoute34Authored.rb",),
    }
