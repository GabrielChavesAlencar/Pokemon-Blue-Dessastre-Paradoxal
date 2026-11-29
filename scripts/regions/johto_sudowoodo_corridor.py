"""Reviewed Route 36/37 staging with an authored Sudowoodo blocker."""
from __future__ import annotations

import re
from copy import deepcopy

from build_johto_events import command, event_page
from johto_authored_well import ART_NAME, _warp
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from server.ruby_marshal import text

PARK = "JOHTO_NATIONAL_PARK"
ROUTE36 = "JOHTO_ROUTE_36"
ROUTE37 = "JOHTO_ROUTE_37"
PINNED = {PARK: (115, 636), ROUTE36: (116, 637), ROUTE37: (117, 638)}
EDGES = ((PARK, ROUTE36), (ROUTE36, ROUTE37))
PREFIX = "JH_S36_"
MAP_CONNECTION = re.compile(r"PBS/map_connections(?:_[^/]+)?\.txt", re.I)


def _guard_border_connections(files: dict[str, bytes]) -> None:
    """Require separate review of an existing native bypass; never remove it."""
    north = PINNED[ROUTE37][1]
    pre_north = {604, 635, PINNED[PARK][1], PINNED[ROUTE36][1]}
    for name, blob in files.items():
        if not MAP_CONNECTION.fullmatch(name):
            continue
        for line in blob.decode("utf-8-sig").splitlines():
            cells = [s.strip() for s in line.split("#", 1)[0].split(",")]
            if len(cells) != 6 or not (cells[0].isdecimal() and cells[3].isdecimal()):
                continue
            a, b = int(cells[0]), int(cells[3])
            if (a == north and b in pre_north) or (b == north and a in pre_north):
                raise ValueError(
                    f"A borda ativa {a}–{b} em {name} precisa de revisão para não contornar Sudowoodo"
                )


def _blocker_page():
    page = event_page(script="nil", touch=True)
    page.attrs["@trigger"] = 0
    condition = page.attrs["@condition"].attrs
    condition["@self_switch_valid"], condition["@self_switch_ch"] = True, b"A"
    return page


def _pick_sprite(name, installed):
    if not isinstance(name, str) or ART_NAME.fullmatch(name) is None or name not in installed:
        raise ValueError("Use somente sprites nativos aprovados para Sudowoodo e a florista")


def build(*, stage_rows: list[dict], maps: dict[int, object], tilesets: list,
          endpoints: dict[tuple[str, str], tuple[Endpoint, Endpoint]],
          blocker_at: tuple[int, int], sudowoodo_sprite: str,
          installed_character_names: frozenset[str], registered_species: frozenset[str],
          assembled_connection_pbs: dict[str, bytes]) -> dict:
    """Stage reciprocal doors without guessing native exterior coordinates.

    Endpoint values and the narrow Sudowoodo choke are reviewed inputs.
    Matching physical map and PBS copies must be assembled as one operation.
    Existing National Park events and previously authored returns are kept.
    """
    known = {}
    for row in stage_rows:
        key = row.get("symbol")
        if key in PINNED:
            if key in known:
                raise ValueError("Identidade Rota 36/37 duplicada: " + key)
            known[key] = row.get("source_id"), row.get("destination_id")
    if known != PINNED or set(endpoints) != set(EDGES):
        raise ValueError("As três identidades e duas ligações fixadas são necessárias")
    mids = {key: row[1] for key, row in PINNED.items()}
    if not set(mids.values()) <= set(maps):
        raise ValueError("Forneça as três cópias nativas revisadas")
    if "SUDOWOODO" not in registered_species:
        raise ValueError("Sudowoodo precisa estar no catálogo nativo")
    _pick_sprite(sudowoodo_sprite, installed_character_names)
    _guard_border_connections(assembled_connection_pbs)

    rooms = {name: deepcopy(maps[mid]) for name, mid in mids.items()}
    used = {}
    for key, room in rooms.items():
        touched = used[key] = set()
        for event in _attrs(room)["@events"].values():
            if text(event.attrs.get("@name")).startswith(PREFIX):
                raise ValueError("A ligação de Sudowoodo já existe no mapa")
            touched.add((event.attrs["@x"], event.attrs["@y"]))

    def reserve(key, point):
        _floor(rooms[key], tilesets, point)
        if point in used[key]:
            raise ValueError(f"Coordenada de {key} já reservada ou usada por outro evento: {point}")
        used[key].add(point)

    reserve(ROUTE36, blocker_at)
    for src, dst in EDGES:
        src_ep, dst_ep = endpoints[(src, dst)]
        for key, endpoint in ((src, src_ep), (dst, dst_ep)):
            if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
                raise ValueError("Extremo revisado precisa de direção nativa válida")
            reserve(key, endpoint.trigger)
            reserve(key, endpoint.landing)
        if src == ROUTE36 and sum(abs(a - b) for a, b in zip(blocker_at, src_ep.trigger)) != 1:
            raise ValueError("Sudowoodo precisa ficar logo antes do disparador de saída ao norte")
        sx, dx = mids[src], mids[dst]
        tx, ty = dst_ep.landing
        rule = "true" if src == ROUTE36 else "false"
        add_event(rooms[src], f"{PREFIX}{sx}_TO_{dx}", src_ep.trigger, event_page(
            script=f"BlueJohtoRoute36.forward({sx},{dx},{tx},{ty},{dst_ep.facing},{rule})", touch=True))
        add_event(rooms[dst], f"{PREFIX}{dx}_TO_{sx}", dst_ep.trigger,
                  _warp(sx, src_ep.landing, src_ep.facing))

    block = event_page(script="nil", sprite=sudowoodo_sprite)
    event = add_event(rooms[ROUTE36], "JH_S36_SUDOWOODO", blocker_at, block)
    call = f"BlueJohtoRoute36.tree({mids[ROUTE36]},{event.attrs['@id']})"
    block.attrs["@list"][0] = command(355, call.encode("ascii"))
    event.attrs["@pages"].append(_blocker_page())
    return {"maps": {mids[key]: room for key, room in rooms.items()},
            "logical_ids": mids, "runtime": ("JohtoGoldenrod.rb", "JohtoRoute36.rb"),
            "required_species": ("SUDOWOODO",), "required_items": ("SQUIRTBOTTLE",)}


def florist_page(*, approved_flower_shop_id: int, sprite: str,
                 installed_character_names: frozenset[str]):
    """Return an unplaced florist interaction for a separate approved location."""
    if type(approved_flower_shop_id) is not int or not 1 <= approved_flower_shop_id <= 999:
        raise ValueError("O evento de florista precisa de mapa já aprovado")
    _pick_sprite(sprite, installed_character_names)
    return event_page(script=f"BlueJohtoRoute36.florist({approved_flower_shop_id})", sprite=sprite)
