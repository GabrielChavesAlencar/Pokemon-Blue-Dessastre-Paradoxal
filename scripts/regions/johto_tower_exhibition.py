"""One optional native three-on-three exhibition on already reviewed Tower geography.

No rooms, exits, trainer PBS, battles, challenge data or sprites are authored
by this source. Existing role identities and that room's one idle desk
are required before composing the event in memory.
"""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_authored_well import ART_NAME
from johto_national_park import _attrs, _floor
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text


TOWER = "JOHTO_BATTLE_TOWER"
APPROACH = "JOHTO_BATTLE_FRONTIER"
SOURCE_ID = 121
TYPE = re.compile(r"[A-Z][A-Z0-9_]{0,49}")
NAME = re.compile(r"[A-Za-z0-9_. -]{1,30}")
CONFLICT = re.compile(r"pbOrganizedBattleEx|pbBattleChallenge|BlueJohtoTowerExhibition", re.I)


@dataclass(frozen=True)
class Door:
    name: str
    eid: int
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class Review:
    tower_id: int
    approach_id: int
    enter: Door
    leave: Door
    actor_name: str
    actor_id: int
    actor_at: tuple[int, int]
    stand: tuple[int, int]
    sprite: str
    dry_tags: frozenset[int]
    confirmed_opponent: tuple[str, str, int]
    approved_existing_local_scripts: frozenset[str] = frozenset()


def _door(room, data, target):
    if (not isinstance(data, Door) or not isinstance(data.name, str) or not data.name
            or type(data.eid) is not int or data.eid <= 0 or not isinstance(data.arrival, tuple)
            or len(data.arrival) != 3 or any(type(n) is not int for n in data.arrival)
            or data.arrival[-1] not in (2, 4, 6, 8)):
        raise ValueError("Use as portas e retornos nativos existentes")
    _event(room, data.name, data.eid)
    if _exact_transfer(room, data.name, (target, *data.arrival)) != data.trigger:
        raise ValueError("Porta revisada não corresponde; não alterar saída nem mapa anterior")


def _positions(room, scripts):
    used = set()
    for eid, ev in _attrs(room)["@events"].items():
        a = ev.attrs
        at = a["@x"], a["@y"]
        if type(eid) is not int or eid <= 0 or a["@id"] != eid or at in used:
            raise ValueError("Identidade anterior ou posição de evento ambígua")
        used.add(at)
        for pg in a["@pages"]:
            for cmd in pg.attrs["@list"]:
                c = cmd.attrs
                if c.get("@code") in (117, 301):
                    raise ValueError("Evento comum ou batalha prévia não está no escopo")
                if c.get("@code") in (355, 655):
                    parts = c.get("@parameters", ())
                    if len(parts) != 1 or text(parts[0]) not in scripts or CONFLICT.search(text(parts[0])):
                        raise ValueError("Chamada de batalha concorrente ou script não revisado")
    return used


def build(*, stage_rows: list[dict], approved_existing_roles: dict[str, int], tower, approach,
          native_tilesets: list, approved_sprite_names: frozenset[str],
          approved_compiled_opponents: frozenset[tuple[str, str, int]], review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_TOWER_EXHIBITION_INPUTS", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or any(type(mid) is not int or not 1 <= mid <= 999
            or 609 <= mid <= 621 for mid in (review.tower_id, review.approach_id))
            or review.tower_id == review.approach_id
            or approved_existing_roles != {TOWER: review.tower_id, APPROACH: review.approach_id}
            or type(review.actor_id) is not int or review.actor_id <= 0
            or type(review.actor_name) is not str or not review.actor_name.strip()
            or type(review.sprite) is not str or ART_NAME.fullmatch(review.sprite) is None
            or review.sprite not in approved_sprite_names or not review.dry_tags
            or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags)
            or type(review.approved_existing_local_scripts) is not frozenset
            or any(type(s) is not str or not s or CONFLICT.search(s)
                   for s in review.approved_existing_local_scripts)):
        raise ValueError("Só use a Torre e aproximação já autorizadas, sem novos IDs")
    record = review.confirmed_opponent
    if (type(record) is not tuple or len(record) != 3 or type(record[0]) is not str or not TYPE.fullmatch(record[0])
            or type(record[1]) is not str or not NAME.fullmatch(record[1])
            or type(record[2]) is not int or not 0 <= record[2] <= 99
            or record not in approved_compiled_opponents):
        raise ValueError("Exige um adversário compilado e aprovado para esta exibição; não crie equipe")
    rows = [r for r in stage_rows if r.get("symbol") in (TOWER, APPROACH)
            or r.get("destination_id") in approved_existing_roles.values()]
    if (len(rows) != 2 or {r.get("symbol"): r.get("destination_id") for r in rows} != approved_existing_roles
            or any(r.get("symbol") == TOWER and r.get("source_id") != SOURCE_ID for r in rows)):
        raise ValueError("O inventário efetivo não prova a Torre e seu acesso regional existente")
    mid = review.tower_id
    _door(approach, review.enter, mid)
    _door(tower, review.leave, review.approach_id)
    _floor(approach, native_tilesets, review.leave.arrival[:2])
    arrival, exit_tile = review.enter.arrival[:2], review.leave.trigger
    for point in (arrival, review.actor_at, review.stand):
        _floor(tower, native_tilesets, point)
    x, y = review.actor_at
    sx, sy = review.stand
    if abs(x-sx) + abs(y-sy) != 1 or len({arrival, exit_tile, review.actor_at, review.stand}) != 4:
        raise ValueError("O balcão não pode ocupar a porta ou chegada")
    used = _positions(tower, review.approved_existing_local_scripts)
    event = _event(tower, review.actor_name, review.actor_id).attrs
    if (event["@x"], event["@y"]) != (x, y) or len(event["@pages"]) != 1:
        raise ValueError("Use o ator preexistente no local exato")
    page = event["@pages"][0].attrs
    cond = page["@condition"].attrs
    if (page.get("@trigger") != 0 or page.get("@move_type") != 0 or page.get("@through") is not False
            or text(page["@graphic"].attrs["@character_name"]) != review.sprite
            or any(cond.get(k) for k in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [cmd.attrs.get("@code") for cmd in page["@list"]] != [0]):
        raise ValueError("Não editar um balcão que já tenha serviço ou progressão")
    surface = _surface(tower, native_tilesets, frozenset(), review.dry_tags)
    if {arrival, review.stand} & used or any(
            surface.get(p, ("unknown",))[0] != "dry" for p in (arrival, review.stand, exit_tile)):
        raise ValueError("A mesma chegada e volta exigem piso livre e seco")
    walk = _graph(surface, arrival, {"dry"}, used)
    ox, oy = exit_tile
    if review.stand not in walk or not any(
            (ox-dx, oy-dy) in walk and not surface[(ox-dx, oy-dy)][1] & step
            and not surface[exit_tile][1] & back for dx, dy, step, back in DIRECTIONS):
        raise ValueError("O treinador deve alcançar tanto o balcão quanto a saída sem lutar")
    copy = deepcopy(tower)
    target = _event(copy, review.actor_name, review.actor_id).attrs["@pages"][0].attrs["@list"]
    trainer_type, name, version = record
    script = f'BlueJohtoTowerExhibition.play({mid},{review.actor_id},{x},{y},{sx},{sy},:{trainer_type},"{name}",{version})'
    target.insert(0, command(355, script.encode("ascii")))
    return {"status": "SOURCE_ONLY_TOWER_EXHIBITION_NOT_INSTALLED", "ready": False,
            "maps": {mid: copy}, "files": {}, "native_optional_organized_battle_only": True,
            "runtime": ("JohtoPilot.rb", "JohtoEliteSeries.rb", "JohtoTowerExhibition.rb")}
