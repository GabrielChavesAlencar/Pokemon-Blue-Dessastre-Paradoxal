"""J15.1 source-only occupation pages on already authored Goldenrod spaces."""
from __future__ import annotations

import re
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME
from johto_ecruteak_approach import _named_commands
from johto_jasmine_residence import _map_event
from johto_national_park import _attrs, _floor
from johto_opening import add_event
from johto_radio_lobby import CARD, NATIVE_CARD, SYMBOL as LOBBY
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whitney_gym import CITY_KEY, CITY_LEGACY_ID, CITY_SOURCE
from server.ruby_marshal import text

PREFIX = "JH_J15_RADIO_OCCUPATION_"
EXISTING = {"QUIZ": "quiz", "TERMINAL": "broadcast", "RULES": "rules"}
NEW_CITY = frozenset(("LOOKOUT", "PATROL"))
NEW_LOBBY = "UPPER_GUARD"


def _transfer(room, event_name, expected_dest):
    actor = _map_event(room, event_name)
    pages = actor.attrs["@pages"]
    if len(pages) != 1 or pages[0].attrs.get("@trigger") != 1:
        raise ValueError("Uma porta anterior deve permanecer como transferência nativa")
    condition = pages[0].attrs["@condition"].attrs
    if any(condition.get(key) for key in (
            "@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid")):
        raise ValueError("A porta normal/saída não pode depender da ocupação")
    commands = _named_commands(room, event_name, 201)
    if (len(commands) != 1 or len(commands[0]) < 5 or commands[0][:2] != [0, expected_dest]
            or any(type(n) is not int for n in commands[0][2:5]) or commands[0][4] not in (2, 4, 6, 8)):
        raise ValueError("A ligação nativa existente da Rádio deve permanecer")
    return (actor.attrs["@x"], actor.attrs["@y"]), tuple(commands[0][2:5])


def _conditional(method, mid, token, sprite):
    answer = event_page(script=f"BlueJohtoRadioOccupation.{method}({mid},:{token})",
                        sprite=sprite)
    answer.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
    return answer


def _hidden():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    return page


def _secure_scopes(room, tilesets, dry_tags, required, standing, optional_touches=()):
    roles = _attrs(room)
    used = set()
    for evt in roles["@events"].values():
        data = evt.attrs
        if text(data["@name"]).startswith(PREFIX):
            raise ValueError("Ocupação já montada; não substituir a cidade ou a Rádio")
        used.add((data["@x"], data["@y"]))
    for point in (*required, *standing, *optional_touches):
        _floor(room, tilesets, point)
    if (len(set(required)) != len(required) or len(set(standing)) != len(standing)
            or set(required) & (used | set(standing) | set(optional_touches))
            or set(standing) & (used | set(optional_touches))):
        raise ValueError("As posições novas não podem deslocar placas, saídas ou eventos antigos")
    surf = _surface(room, tilesets, frozenset(), dry_tags)
    explicit = {*required, *standing, *optional_touches}
    if any(surf.get(point, ("unknown",))[0] != "dry" for point in explicit):
        raise ValueError("Use posição seca comprovada para os atores e rotas da Rádio")
    connected = _graph(surf, required[0], {"dry"}, used | set(standing))
    if not explicit - set(standing) <= connected:
        # Native doors are event tiles. They must be approachable from an
        # adjacent registered walkway instead of actually counted as land.
        if not set(required) <= connected:
            raise ValueError("A ocupação não pode fechar as rotas, o retorno ou a rua")
        for point in optional_touches:
            if not any((point[0] - dx, point[1] - dy) in connected and
                       not surf[(point[0] - dx, point[1] - dy)][1] & out and not surf[point][1] & back
                       for dx, dy, out, back in DIRECTIONS):
                raise ValueError("A porta anterior deixou de ser acessível a pé")
    for x, y in standing:
        if not any((x + dx, y + dy) in connected for dx, dy, _, _ in DIRECTIONS):
            raise ValueError("Um novo ator está fora do trecho acessível de sua sala")


def build(*, city, city_row: dict, radio: dict, native_tilesets: list, reviewed_dry_tags: frozenset[int],
          city_walk_anchors: tuple[tuple[int, int], ...], city_actor_points: dict,
          lobby_guard_at: tuple[int, int], city_sprites: dict[str, str], guard_sprite: str,
          approved_character_names: frozenset[str]) -> dict:
    """Re-use existing entrance; apply reversible pages without rewriting Ilex."""
    if (city_row.get("symbol"), city_row.get("source_id"), city_row.get("destination_id")) != (
            CITY_KEY, CITY_SOURCE, CITY_LEGACY_ID):
        raise ValueError("Ocupação exclusiva da Goldenrod nativa")
    if CITY_KEY != "JOHTO_GOLDENROD_CITY" or radio.get("city_entrance_event_name") != "JH_GOLDENROD_RADIO_ENTER":
        raise ValueError("Use o saguão normal da Rádio de Goldenrod")
    mid = radio["logical_ids"][LOBBY]
    if type(mid) is not int or mid == CITY_LEGACY_ID or radio.get("required_item") not in {CARD, NATIVE_CARD}:
        raise ValueError("Não invente outra Rádio ou outro cartão")
    old_lobby = radio["maps"][mid]
    outside_name = radio["city_entrance_event_name"]
    door, arrival = _transfer(city, outside_name, mid)
    exit_tile, city_return = _transfer(old_lobby, "JH_GOLDENROD_RADIO_EXIT", CITY_LEGACY_ID)
    if door == city_return[:2] or exit_tile == arrival[:2]:
        raise ValueError("Não monte uma entrada que dispara retorno imediato")
    if not reviewed_dry_tags or any(type(tag) is not int or tag < 0 for tag in reviewed_dry_tags):
        raise ValueError("Use as etiquetas de piso seco aprovadas")
    if len(city_walk_anchors) < 2 or city_return[:2] in city_walk_anchors:
        raise ValueError("Declare pelo menos dois corredores da cidade, além do retorno da Rádio")
    if set(city_actor_points) != NEW_CITY or set(city_sprites) != NEW_CITY:
        raise ValueError("Ocupação de rua exige apenas vigia e patrulha em pontos verificados")
    for asset in (*city_sprites.values(), guard_sprite):
        if not isinstance(asset, str) or ART_NAME.fullmatch(asset) is None or asset not in approved_character_names:
            raise ValueError("Use apenas arte autorizada dos Rocket")
    _secure_scopes(city, native_tilesets, reviewed_dry_tags,
                   (city_return[:2], *city_walk_anchors), tuple(city_actor_points.values()), (door,))
    _secure_scopes(old_lobby, native_tilesets, reviewed_dry_tags, (arrival[:2],), (lobby_guard_at,), (exit_tile,))

    exterior, room = deepcopy(city), deepcopy(old_lobby)
    city_registry = {}
    lobby_registry = {}
    for name in sorted(NEW_CITY):
        event = add_event(exterior, PREFIX + name, city_actor_points[name], _hidden())
        event.attrs["@pages"].append(_conditional("talk", CITY_LEGACY_ID, name, city_sprites[name]))
        city_registry[name] = event.attrs["@id"]
    for key, method in EXISTING.items():
        name = "JH_GOLDENROD_RADIO_" + key
        actor = _map_event(room, name)
        pages = actor.attrs["@pages"]
        card = "" if key == "RULES" else r",:(?:RADIOCARD|BLUEJOHTORADIOCARD)"
        raw = _named_commands(room, name, 355)
        if len(pages) != 1 or len(raw) != 1 or len(raw[0]) != 1 or not re.fullmatch(
                rf"BlueJohtoRadioLobby\.{method}\({mid}{card}\)", text(raw[0][0])):
            raise ValueError("A função do quiz/terminal não pode ser substituída")
        attrs = pages[0].attrs["@condition"].attrs
        if any(attrs.get(slot) for slot in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid")):
            raise ValueError("Uma página anterior da Rádio já possui outra autoridade")
        if key != "RULES" and not text(raw[0][0]).endswith(f":{radio['required_item']})"):
            raise ValueError("Preserve o mesmo cartão da recepção e terminal")
        # Preserve actual room actors and retain the full prior page. A
        # temporary additional page only blocks services during the arc.
        sprite = text(pages[0].attrs["@graphic"].attrs["@character_name"])
        actor.attrs["@pages"].append(_conditional("talk", mid, key, sprite))
        lobby_registry[key] = actor.attrs["@id"]
    event = add_event(room, PREFIX + NEW_LOBBY, lobby_guard_at, _hidden())
    event.attrs["@pages"].append(_conditional("talk", mid, NEW_LOBBY, guard_sprite))
    lobby_registry[NEW_LOBBY] = event.attrs["@id"]
    return {"maps": {CITY_LEGACY_ID: exterior, mid: room}, "files": {}, "ready": False,
            "logical_ids": {CITY_KEY: CITY_LEGACY_ID, LOBBY: mid},
            "runtime": ("JohtoRadioLobby.rb", "JohtoElmRelay.rb", "JohtoRadioOccupation.rb"),
            "pending_registration": {"method": "BlueJohtoRadioOccupation.register",
                                     "lobby": mid, "city_door": list(door), "lobby_landing": list(arrival),
                                     "city_events": city_registry, "lobby_events": lobby_registry},
            "preserves_normal_quiz_and_exit": True, "upper_floor_sealed": True}
