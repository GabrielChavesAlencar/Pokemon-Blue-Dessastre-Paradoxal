"""Optional Friday Lapras for the reviewed B2 native route, no new geometry.

Choice-free core (Friday/level 20, native battle, success/catch/flee) is
attested by the source references in the handoff. Loss/draw treatment has
no default. Without a reviewed local outcome policy emit no event copy.
"""
from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import command
from johto_authored_well import ART_NAME
from johto_national_park import _attrs, _floor
from johto_route42_surf import DIRECTIONS, Shore, _graph, _shore, _surface
from johto_union_depths import NATIVE, PREFIX
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text


ROLE = "JOHTO_UNION_CAVE_B2F"
ORIGIN = NATIVE[ROLE][0]
B2 = NATIVE[ROLE][1]
MODES = frozenset(("SPEND_ON_RETURN", "KEEP_ON_RETURN"))
MAY_CONFLICT = re.compile(r"lapras|WildBattle", re.I)


@dataclass(frozen=True)
class Outcomes:
    # External approvals only; no mapping from HG/SS/Crystal here.
    loss: str
    draw: str


@dataclass(frozen=True)
class Review:
    marker_id: int
    marker_name: str
    marker_at: tuple[int, int]
    shore: Shore
    native_marker_sprite: str
    dry_tags: frozenset[int]
    surf_tags: frozenset[int]
    approved_local_scripts: frozenset[str] = frozenset()


def _baseline(depths, stage_rows):
    if (depths.get("ready") is not False or depths.get("status") != "SOURCE_ONLY_UNION_DEPTHS_NOT_INSTALLED"
            or depths.get("preserves_common_terminals") is not True):
        raise ValueError("Uma chegada física e retorno anteriores são obrigatórios")
    rows = [r for r in stage_rows if r.get("symbol") == ROLE or r.get("source_id") == ORIGIN
            or r.get("destination_id") == B2]
    if len(rows) != 1 or tuple(rows[0].get(k) for k in ("symbol", "source_id", "destination_id")) != (ROLE, ORIGIN, B2):
        raise ValueError("Use a identidade existente de Union Cave B2, sem novo MapID")
    reg = depths.get("pending_registration", {})
    stairs = reg.get("stairs")
    if (reg.get("method") != "BlueJohtoUnionDepths.register" or not isinstance(stairs, list)
            or len(stairs) != 2 or stairs[1][0] != 632 or stairs[1][3][0] != B2):
        raise ValueError("O encontro só desce pela escada anteriormente revisada")
    room = depths["maps"][B2]
    up = _event(room, PREFIX + "UP1").attrs
    page = up["@pages"][0].attrs["@list"]
    fields = page[0].attrs.get("@parameters", ()) if page else ()
    if len(fields) != 6 or fields[:2] != [0, 632]:
        raise ValueError("Preserve a saída física anterior")
    retreat = _exact_transfer(room, PREFIX + "UP1", tuple(fields[1:5]))
    return room, tuple(stairs[1][3][1:3]), retreat


def _positions(room, approved):
    used = set()
    for eid, event in _attrs(room)["@events"].items():
        a = event.attrs
        point = a["@x"], a["@y"]
        if eid != a["@id"] or point in used or MAY_CONFLICT.search(text(a["@name"])):
            raise ValueError("Evento de origem ambíguo ou possível segundo Lapras")
        used.add(point)
        for page in a["@pages"]:
            for command_ in page.attrs["@list"]:
                c = command_.attrs
                if c.get("@code") in (117, 301):
                    raise ValueError("Evento de encontro ou chamada comum não revisados")
                if c.get("@code") in (355, 655):
                    payload = c.get("@parameters", ())
                    if len(payload) != 1 or MAY_CONFLICT.search(text(payload[0])) or text(payload[0]) not in approved:
                        raise ValueError("Não duplicar encontro ou abrir script indireto não revisado")
    return used


def build(*, depths: dict, stage_rows: list[dict], native_tilesets: list,
          approved_marker_sprites: frozenset[str], review: Review | None,
          outcomes: Outcomes | None = None) -> dict:
    sealed = {"status": "SEALED_PENDING_LAPRAS_POSITION_OR_OUTCOME_POLICY", "maps": {}, "files": {}, "ready": False}
    if review is None or outcomes is None:
        return sealed
    if (not isinstance(review, Review) or not isinstance(outcomes, Outcomes)
            or outcomes.loss not in MODES or outcomes.draw not in MODES
            or type(review.marker_id) is not int or review.marker_id <= 0
            or not isinstance(review.marker_name, str) or not review.marker_name.strip()
            or not isinstance(review.native_marker_sprite, str) or not ART_NAME.fullmatch(review.native_marker_sprite)
            or review.native_marker_sprite not in approved_marker_sprites
            or not isinstance(review.shore, Shore) or not review.dry_tags or not review.surf_tags
            or review.dry_tags & {5, 6, 7, 8, 9, 12} or not review.surf_tags <= {6, 7}
            or any(type(n) is not int or n < 0 for n in review.dry_tags | review.surf_tags)
            or not isinstance(review.approved_local_scripts, frozenset)):
        raise ValueError("Somente margem nativa e tratamento pós-derrota/empate aprovados, sem variante padrão")
    room, arrival, retreat = _baseline(depths, stage_rows)
    used = _positions(room, review.approved_local_scripts)
    for p in (arrival, review.marker_at, review.shore.land):
        _floor(room, native_tilesets, p)
    x, y = review.marker_at
    sx, sy = review.shore.land
    if (len({arrival, retreat, review.marker_at, review.shore.land, review.shore.water}) != 5
            or abs(x - sx) + abs(y - sy) != 1 or arrival in used):
        raise ValueError("A margem e a placa não podem ocupar a chegada nem a saída")
    marker = _event(room, review.marker_name, review.marker_id).attrs
    if (marker["@x"], marker["@y"]) != (x, y) or len(marker["@pages"]) != 1:
        raise ValueError("Não mover o ponto previamente aprovado")
    page = marker["@pages"][0].attrs
    cond = page["@condition"].attrs
    if (page.get("@trigger") != 0 or page.get("@move_type") != 0
            or text(page["@graphic"].attrs["@character_name"]) != review.native_marker_sprite
            or any(cond.get(k) for k in ("@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"))
            or [c.attrs.get("@code") for c in page["@list"]] != [0]):
        raise ValueError("Use um ponto neutro existente, não outra ação ou um sprite de Lapras permanente")
    tiles = _surface(room, native_tilesets, review.surf_tags, review.dry_tags)
    _shore(tiles, review.shore, used)
    if any(tiles.get(p, ("unknown",))[0] != "dry" for p in (arrival, retreat)):
        raise ValueError("A volta não pode depender do encontro")
    walk = _graph(tiles, arrival, {"dry"}, used)
    ox, oy = retreat
    if (review.shore.land not in walk or not any(
            (ox-dx, oy-dy) in walk and not tiles[(ox-dx, oy-dy)][1] & out
            and not tiles[retreat][1] & inv for dx, dy, out, inv in DIRECTIONS)):
        raise ValueError("A margem e a saída anterior precisam continuar acessíveis a pé")
    clone = deepcopy(room)
    command_list = _event(clone, review.marker_name, review.marker_id).attrs["@pages"][0].attrs["@list"]
    cmd = f'BlueJohtoUnionLapras.action({B2},{review.marker_id},{x},{y},{sx},{sy},"{outcomes.loss}","{outcomes.draw}")'
    command_list.insert(0, command(355, cmd.encode("ascii")))
    return {"status": "SOURCE_ONLY_UNION_LAPRAS_NOT_INSTALLED", "ready": False,
            "maps": {B2: clone}, "files": {}, "runtime": ("JohtoUnionDepths.rb", "JohtoUnionLapras.rb"),
            "native_friday_and_level_20_no_visual_spawn_or_new_tables": True}
