"""Source-only optional console for the already authorized Goldenrod role.

Native play and virtual Coins remain entirely in Essentials v21.1
(ea7b5d56d2436591160983c4e641a2ceee2d875a, 004_Minigame_VoltorbFlip.rb).
There is no game room, portal, prize shop or Coin Case grant in this module.
"""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_authored_well import ART_NAME
from johto_national_park import GOLDENROD, PINNED, _attrs, _floor
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text


ROOM = "JOHTO_GOLDENROD_GAME_CORNER"
DUPLICATE = re.compile(r"voltorb[ _:-]*flip", re.IGNORECASE)


@dataclass(frozen=True)
class Door:
    name: str
    event_id: int
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class ConsoleReview:
    room_id: int  # Already approved and independently verified, never proposed here.
    in_door: Door
    out_door: Door
    event_name: str
    event_id: int
    sprite: str
    at: tuple[int, int]
    read_from: tuple[int, int]
    dry_tags: frozenset[int]
    approved_other_local_scripts: frozenset[str] = frozenset()


def _door(room, data, target):
    if (not isinstance(data, Door) or not isinstance(data.name, str) or not data.name
            or type(data.event_id) is not int or data.event_id <= 0
            or not isinstance(data.arrival, tuple) or len(data.arrival) != 3
            or any(type(n) is not int for n in data.arrival) or data.arrival[-1] not in (2, 4, 6, 8)):
        raise ValueError("Use a porta nativa anterior com lado, chegada e retorno comprovados")
    _event(room, data.name, data.event_id)
    if _exact_transfer(room, data.name, (target, *data.arrival)) != data.trigger:
        raise ValueError("Preserve os dois extremos do corredor já aprovado")


def _occupied(room, candidate_eid, approved_other_local_scripts):
    seen = set()
    for eid, event in _attrs(room)["@events"].items():
        a = event.attrs
        point = (a["@x"], a["@y"])
        if type(eid) is not int or eid <= 0 or a["@id"] != eid or point in seen:
            raise ValueError("Eventos existentes da sala não têm identidades inequívocas")
        seen.add(point)
        if eid != candidate_eid and DUPLICATE.search(text(a["@name"])):
            raise ValueError("Já há outra mesa de Voltorb Flip no mapa")
        for p in a["@pages"]:
            for cmd in p.attrs["@list"]:
                c = cmd.attrs
                if c.get("@code") == 117:
                    raise ValueError("Um evento comum não resolvido pode duplicar o minigame")
                if c.get("@code") in (355, 655):
                    src = c.get("@parameters", ())
                    if len(src) != 1 or DUPLICATE.search(text(src[0])):
                        raise ValueError("Já há chamada de Voltorb Flip ou script ambíguo no mapa")
                    if text(src[0]) not in approved_other_local_scripts:
                        raise ValueError("Script local exige revisão para descartar chamada indireta")
    return seen


def build(*, stage_rows: list[dict], approved_existing_roles: dict[str, int], city, game_corner,
          native_tilesets: list, approved_console_sprites: frozenset[str], review: ConsoleReview | None) -> dict:
    sealed = {"status": "SEALED_PENDING_VOLTORB_CONSOLE_AND_ROOM", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    origin, city_id = PINNED[GOLDENROD]
    if (not isinstance(review, ConsoleReview) or type(review.room_id) is not int
            or not 1 <= review.room_id <= 999 or review.room_id == city_id or 609 <= review.room_id <= 621
            or approved_existing_roles != {GOLDENROD: city_id, ROOM: review.room_id}
            or type(review.event_id) is not int or review.event_id <= 0
            or not isinstance(review.event_name, str) or not review.event_name.strip()
            or not isinstance(review.sprite, str) or not ART_NAME.fullmatch(review.sprite)
            or review.sprite not in approved_console_sprites
            or not review.dry_tags or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(tag) is not int or tag < 0 for tag in review.dry_tags)
            or not isinstance(review.approved_other_local_scripts, frozenset)
            or any(type(script) is not str or not script or DUPLICATE.search(script)
                   for script in review.approved_other_local_scripts)):
        raise ValueError("O Game Corner e a mesa precisam já pertencer à fonte revisada de Johto")
    mid = review.room_id
    rows = [row for row in stage_rows if row.get("symbol") in (GOLDENROD, ROOM)
            or row.get("destination_id") in (city_id, mid)]
    if (len(rows) != 2 or {r.get("symbol"): r.get("destination_id") for r in rows} != approved_existing_roles
            or any(r.get("symbol") == GOLDENROD and r.get("source_id") != origin for r in rows)):
        raise ValueError("Não presuma o destino físico do Game Corner ou da cidade")
    _door(city, review.in_door, mid)
    _door(game_corner, review.out_door, city_id)
    _floor(city, native_tilesets, review.out_door.arrival[:2])
    arrival, out = review.in_door.arrival[:2], review.out_door.trigger
    for p in (arrival, review.at, review.read_from):
        _floor(game_corner, native_tilesets, p)
    x, y = review.at
    sx, sy = review.read_from
    if abs(x - sx) + abs(y - sy) != 1 or len({arrival, out, review.at, review.read_from}) != 4:
        raise ValueError("A mesa e o ponto de interação não podem ocupar porta ou chegada")
    actor = _event(game_corner, review.event_name, review.event_id).attrs
    occupied = _occupied(game_corner, review.event_id, review.approved_other_local_scripts)
    if (actor["@x"], actor["@y"]) != (x, y) or len(actor["@pages"]) != 1:
        raise ValueError("A mesa anterior precisa permanecer no ponto certificado")
    pg = actor["@pages"][0].attrs
    cond = pg["@condition"].attrs
    if (pg.get("@trigger") != 0 or pg.get("@move_type") != 0 or pg.get("@through") is not False
            or text(pg["@graphic"].attrs["@character_name"]) != review.sprite
            or any(cond.get(k) for k in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [c.attrs.get("@code") for c in pg["@list"]] != [0]):
        raise ValueError("Não sobreponha mesa ativa, caixa, prêmio ou diálogo anterior")
    surface = _surface(game_corner, native_tilesets, frozenset(), review.dry_tags)
    if {arrival, review.read_from} & occupied or any(
            surface.get(p, ("unknown",))[0] != "dry" for p in (arrival, review.read_from, out)):
        raise ValueError("A aproximação e a volta precisam continuar em piso seco")
    walk = _graph(surface, arrival, {"dry"}, occupied)
    ox, oy = out
    if review.read_from not in walk or not any(
            (ox - dx, oy - dy) in walk and not surface[(ox - dx, oy - dy)][1] & outdir
            and not surface[out][1] & backdir for dx, dy, outdir, backdir in DIRECTIONS):
        raise ValueError("A mesma sala deve preservar a volta a Goldenrod sem usar a mesa")
    shadow = deepcopy(game_corner)
    bound = _event(shadow, review.event_name, review.event_id).attrs["@pages"][0].attrs["@list"]
    payload = f"BlueJohtoVoltorbFlip.play({mid},{review.event_id},{x},{y},{sx},{sy})".encode("ascii")
    bound.insert(0, command(355, payload))
    return {"status": "SOURCE_ONLY_NATIVE_VOLTORB_FLIP_CONSOLE_NOT_INSTALLED", "ready": False,
            "maps": {mid: shadow}, "files": {}, "runtime": ("JohtoPilot.rb", "JohtoVoltorbFlip.rb"),
            "no_prize_shop_own_coin_account_or_id_allocation": True}
