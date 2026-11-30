"""Optional move deletion only in an existing reviewed Blackthorn service room."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_authored_well import ART_NAME
from johto_blackthorn_approach import CITY
from johto_national_park import _attrs, _floor
from johto_route42_surf import _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text

ROOM = "JOHTO_BLACKTHORN_MOVE_DELETER_HOUSE"


@dataclass(frozen=True)
class Door:
    name: str
    event_id: int
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class Review:
    room_id: int
    enter: Door
    leave: Door
    actor_name: str
    actor_id: int
    actor_xy: tuple[int, int]
    stand_xy: tuple[int, int]
    sprite: str
    dry_tags: frozenset[int]
    no_existing_deleter: bool


def _door(room, door, target):
    if (not isinstance(door, Door) or type(door.name) is not str or not door.name
            or type(door.event_id) is not int or door.event_id <= 0
            or type(door.arrival) is not tuple or len(door.arrival) != 3
            or any(type(n) is not int for n in door.arrival) or door.arrival[2] not in (2, 4, 6, 8)):
        raise ValueError("Forneça a prova da porta nativa e da chegada já revisada")
    _event(room, door.name, door.event_id)
    if _exact_transfer(room, door.name, (target, *door.arrival)) != door.trigger:
        raise ValueError("A porta mudou em relação ao ponto revisado")


def build(*, approach: dict, room, approved_existing_roles: dict[str, int], stage_rows: list[dict],
          native_tilesets: list, available_sprites: frozenset[str], review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_BLACKTHORN_MOVE_DELETER_HOUSE", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    if (approach.get("ready") is not False or approach.get("preserves_ice_west_and_legacy") is not True
            or approach.get("pending_registration", {}).get("method") != "BlueJohtoBlackthornApproach.register"):
        raise ValueError("Pré-requisito: chegada física revisada a Blackthorn")
    city = approach["logical_ids"][CITY]
    if (not isinstance(review, Review) or any(type(mid) is not int or not 1 <= mid <= 999 or 609 <= mid <= 621
            for mid in (city, review.room_id))
            or review.room_id == city or review.room_id in approach["maps"]
            or approved_existing_roles != {CITY: city, ROOM: review.room_id}
            or review.no_existing_deleter is not True
            or type(review.actor_id) is not int or review.actor_id <= 0
            or type(review.actor_name) is not str or not review.actor_name.strip()
            or type(review.sprite) is not str or ART_NAME.fullmatch(review.sprite) is None
            or review.sprite not in available_sprites
            or not isinstance(review.dry_tags, frozenset) or not review.dry_tags
            or any(type(n) is not int or n < 0 for n in review.dry_tags)
            or review.dry_tags & {5, 6, 7, 8, 9, 12}):
        raise ValueError("Exige sala independente existente e autorizada, sem nova alocação ou outro serviço")
    candidates = [r for r in stage_rows if r.get("symbol") in (CITY, ROOM)
                  or r.get("destination_id") in (city, review.room_id)]
    if len(candidates) != 2 or {r.get("symbol"): r.get("destination_id") for r in candidates} != approved_existing_roles:
        raise ValueError("Identidade do interior disputada ou ausente no inventário efetivo")
    outer = approach["maps"][city]
    _door(outer, review.enter, review.room_id)
    _door(room, review.leave, city)
    _floor(outer, native_tilesets, review.leave.arrival[:2])
    landing, exit_at = review.enter.arrival[:2], review.leave.trigger
    xy, stand = review.actor_xy, review.stand_xy
    for point in (landing, xy, stand, exit_at):
        _floor(room, native_tilesets, point)
    if len({landing, xy, stand, exit_at}) != 4 or sum(abs(a-b) for a, b in zip(xy, stand)) != 1:
        raise ValueError("Preserve uma interação física adjacente fora das portas")
    occupied = set()
    for evt in _attrs(room)["@events"].values():
        point = evt.attrs["@x"], evt.attrs["@y"]
        if point in occupied:
            raise ValueError("Dois eventos têm a mesma posição")
        occupied.add(point)
        for page in evt.attrs["@pages"]:
            for op in page.attrs["@list"]:
                if op.attrs["@code"] in (117, 355, 655):
                    raise ValueError("Não coexistir com outra chamada Ruby/evento comum sem revisão")
    actor = _event(room, review.actor_name, review.actor_id).attrs
    if (actor["@x"], actor["@y"]) != xy or len(actor["@pages"]) != 1:
        raise ValueError("O ator nativo revisado deve estar no local exato")
    page = actor["@pages"][0].attrs
    cond = page["@condition"].attrs
    if (page.get("@trigger") != 0 or page.get("@move_type") != 0 or page.get("@through") is not False
            or any(cond.get(k) for k in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or text(page["@graphic"].attrs["@character_name"]) != review.sprite
            or [op.attrs.get("@code") for op in page["@list"]] != [0]):
        raise ValueError("O serviço só pode ocupar a página inerte do ator próprio")
    surface = _surface(room, native_tilesets, frozenset(), review.dry_tags)
    if not occupied.isdisjoint({landing, stand}) or any(
            surface.get(pt, ("unknown",))[0] != "dry" for pt in (landing, stand, exit_at)):
        raise ValueError("Chegada, conversa e saída precisam de piso seco e livre")
    if (stand not in _graph(surface, landing, {"dry"}, occupied)
            or exit_at not in _graph(surface, stand, {"dry"}, occupied - {exit_at})):
        raise ValueError("O balcão deve ser alcançável e a volta nativa sempre livre")
    copy = deepcopy(room)
    ops = _event(copy, review.actor_name, review.actor_id).attrs["@pages"][0].attrs["@list"]
    x, y = xy
    sx, sy = stand
    src = f"BlueJohtoBlackthornMoveDeleter.interact({review.room_id},{review.actor_id},{x},{y},{sx},{sy})"
    ops.insert(0, command(355, src.encode("ascii")))
    return {"status": "SOURCE_ONLY_BLACKTHORN_MOVE_DELETER_NOT_INSTALLED", "ready": False,
            "maps": {review.room_id: copy}, "files": {},
            "runtime": ("JohtoPilot.rb", "JohtoBlackthornApproach.rb", "JohtoBlackthornMoveDeleter.rb")}
