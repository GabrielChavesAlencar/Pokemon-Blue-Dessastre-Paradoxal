"""Optional Charcoal from an existing, reviewed Azalea kiln. No map is produced."""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_authored_well import ART_NAME
from johto_national_park import _attrs, _floor
from johto_route42_surf import _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text

TOWN = "JOHTO_AZALEA_TOWN"
KILN = "JOHTO_AZALEA_CHARCOAL_KILN"
TOWN_SOURCE = 82
TOWN_ID = 603
KURT_HOUSE_ID = 696
CONFLICT = re.compile(r"CHARCOAL|BlueJohtoAzalea\.kurt", re.I)


@dataclass(frozen=True)
class Door:
    name: str
    event_id: int
    trigger: tuple[int, int]
    arrival: tuple[int, int, int]


@dataclass(frozen=True)
class Review:
    kiln_id: int
    entrance: Door
    return_door: Door
    actor_name: str
    actor_id: int
    actor_xy: tuple[int, int]
    stand_xy: tuple[int, int]
    sprite: str
    dry_tags: frozenset[int]
    approved_other_local_scripts: frozenset[str] = frozenset()


def _door(room, door, target):
    if (not isinstance(door, Door) or type(door.name) is not str or not door.name
            or type(door.event_id) is not int or door.event_id <= 0
            or type(door.arrival) is not tuple or len(door.arrival) != 3
            or any(type(v) is not int for v in door.arrival) or door.arrival[2] not in (2, 4, 6, 8)):
        raise ValueError("Use somente portas nativas e retornos revisados")
    _event(room, door.name, door.event_id)
    if _exact_transfer(room, door.name, (target, *door.arrival)) != door.trigger:
        raise ValueError("A porta já existente diverge da revisão")


def _existing_events(room, approved_scripts):
    occupied = set()
    for existing in _attrs(room)["@events"].values():
        x, y = existing.attrs["@x"], existing.attrs["@y"]
        if (x, y) in occupied:
            raise ValueError("Posição ambígua entre dois eventos")
        occupied.add((x, y))
        for page in existing.attrs["@pages"]:
            for cmd in page.attrs["@list"]:
                code = cmd.attrs["@code"]
                params = cmd.attrs.get("@parameters", ())
                if code in (117, 126):
                    raise ValueError("Evento comum ou entrega anterior na oficina fora desta revisão")
                if code in (355, 655) and (len(params) != 1 or text(params[0]) not in approved_scripts
                                           or CONFLICT.search(text(params[0]))):
                    raise ValueError("Não sobrepor oficina com scripts não revisados, Kurt ou Charcoal")
    return occupied


def build(*, stage_rows: list[dict], approved_existing_roles: dict[str, int], town, kiln,
          native_tilesets: list, available_sprites: frozenset[str], review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_EXISTING_AZALEA_KILN", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or type(review.kiln_id) is not int
            or not 1 <= review.kiln_id <= 999 or 609 <= review.kiln_id <= 621
            or review.kiln_id in (TOWN_ID, KURT_HOUSE_ID)
            or approved_existing_roles != {TOWN: TOWN_ID, KILN: review.kiln_id}
            or type(review.actor_name) is not str or not review.actor_name.strip()
            or type(review.actor_id) is not int or review.actor_id <= 0
            or type(review.sprite) is not str or ART_NAME.fullmatch(review.sprite) is None
            or review.sprite not in available_sprites
            or type(review.dry_tags) is not frozenset or not review.dry_tags
            or any(type(tag) is not int or tag < 0 for tag in review.dry_tags)
            or review.dry_tags & {5, 6, 7, 8, 9, 12}
            or type(review.approved_other_local_scripts) is not frozenset
            or any(type(s) is not str or not s or CONFLICT.search(s)
                   for s in review.approved_other_local_scripts)):
        raise ValueError("O insumo deve provar a oficina já existente; não atribua MapID nem use a casa de Kurt")
    rows = [r for r in stage_rows if r.get("symbol") in (TOWN, KILN)
            or r.get("destination_id") in {TOWN_ID, review.kiln_id} or r.get("source_id") == TOWN_SOURCE]
    if (len(rows) != 2 or {r.get("symbol"): r.get("destination_id") for r in rows} != approved_existing_roles
            or any((r.get("symbol") == TOWN) != (r.get("source_id") == TOWN_SOURCE) for r in rows)):
        raise ValueError("Inventário de identidades não confirma cidade e oficina distintas")
    _door(town, review.entrance, review.kiln_id)
    _door(kiln, review.return_door, TOWN_ID)
    _floor(town, native_tilesets, review.return_door.arrival[:2])
    spawn, exit_at = review.entrance.arrival[:2], review.return_door.trigger
    actor_xy, stand_xy = review.actor_xy, review.stand_xy
    for point in (spawn, exit_at, actor_xy, stand_xy):
        _floor(kiln, native_tilesets, point)
    if len({spawn, exit_at, actor_xy, stand_xy}) != 4 or sum(
            abs(a - b) for a, b in zip(actor_xy, stand_xy)) != 1:
        raise ValueError("A interação não pode ocupar a porta ou a chegada")
    occupied = _existing_events(kiln, review.approved_other_local_scripts)
    actor = _event(kiln, review.actor_name, review.actor_id).attrs
    if (actor["@x"], actor["@y"]) != actor_xy or len(actor["@pages"]) != 1:
        raise ValueError("Use o ator preexistente no ponto exato")
    pg = actor["@pages"][0].attrs
    cond = pg["@condition"].attrs
    if (pg.get("@trigger") != 0 or pg.get("@move_type") != 0 or pg.get("@through") is not False
            or text(pg["@graphic"].attrs["@character_name"]) != review.sprite
            or any(cond.get(k) for k in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [c.attrs.get("@code") for c in pg["@list"]] != [0]):
        raise ValueError("Só uma página inerte previamente aprovada para o aprendiz pode receber o presente")
    surface = _surface(kiln, native_tilesets, frozenset(), review.dry_tags)
    if ({spawn, stand_xy} & occupied or any(
            surface.get(at, ("unknown",))[0] != "dry" for at in (spawn, exit_at, stand_xy))):
        raise ValueError("A oficina precisa de chegada, interação e retorno a pé")
    if (stand_xy not in _graph(surface, spawn, {"dry"}, occupied)
            or exit_at not in _graph(surface, stand_xy, {"dry"}, occupied - {exit_at})):
        raise ValueError("O aprendiz deve estar acessível sem passar pela saída e manter o retorno")
    out = deepcopy(kiln)
    page = _event(out, review.actor_name, review.actor_id).attrs["@pages"][0].attrs["@list"]
    x, y = actor_xy
    sx, sy = stand_xy
    src = f"BlueJohtoAzaleaCharcoal.interact({review.kiln_id},{review.actor_id},{x},{y},{sx},{sy})"
    page.insert(0, command(355, src.encode("ascii")))
    return {"status": "SOURCE_ONLY_AZALEA_CHARCOAL_NOT_INSTALLED", "ready": False,
            "maps": {review.kiln_id: out}, "files": {},
            "runtime": ("JohtoPilot.rb", "JohtoGoldenrod.rb", "JohtoAzaleaCharcoal.rb")}
