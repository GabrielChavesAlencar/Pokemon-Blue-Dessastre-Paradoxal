"""Join the authored Ilex corridor to existing Johto Route 34 content."""
from __future__ import annotations

import re

from build_johto_events import event_page
from johto_authored_ilex import SYMBOL as ILEX_SYMBOL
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


def _command(page, method: str) -> tuple[int, ...] | None:
    if not isinstance(page, RubyObject) or page.name != "RPG::Event::Page":
        return None
    scripts = [cmd.attrs.get("@parameters") for cmd in page.attrs.get("@list", [])
               if cmd.attrs.get("@code") == 355]
    if len(scripts) != 1 or not isinstance(scripts[0], list) or len(scripts[0]) != 1:
        return None
    line = text(scripts[0][0])
    match = re.fullmatch(r"BlueJohtoIlexAuthored\." + method +
                         r"\(([0-9]+),([0-9]+),([0-9]+),([0-9]+),([2468])\)", line)
    return tuple(int(x) for x in match.groups()) if match else None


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
