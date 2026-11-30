"""J19.4 isolated Safari exterior gate↔reception on reviewed map assets.

HGSS reference: pret/pokeheartgold@1bb969ba758933a0bc319bbf4017ea0a2ffda588,
src/data/map_headers.h and fielddata/eventdata/zone_event/{168_D47,
167_D47R0101}.json. The gate and reception are distinct, linked places.
No cart data or offsets are reproduced. R48's v1 native northern edge
goes to Peaceful Garden, not a Safari location; do not repurpose it.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from johto_authored_well import PROTECTED, _warp
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION, ENCOUNTER, HEADER
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whirl_island_guard import _event, _exact_transfer
from server.ruby_marshal import text


GATE = "JOHTO_SAFARI_ZONE_GATE"
DESK = "JOHTO_SAFARI_RECEPTION"
ROLES = frozenset((GATE, DESK))
PREFIX = "JH_J19_SAFARI_RECEPTION_"


@dataclass(frozen=True)
class ExistingDoor:
    name: str
    event_id: int


@dataclass(frozen=True)
class Review:
    # These are already approved map identities from a prior assembly
    # contract; there is deliberately no default or allocation mechanism.
    approved_ids: dict[str, int]
    occupied_live_ids: frozenset[int]
    gate: Endpoint
    desk: Endpoint
    courtyard: tuple[int, int]
    reception_walk: tuple[int, int]
    dry_tags: frozenset[int]
    native_in: ExistingDoor | None = None
    native_out: ExistingDoor | None = None


def _pair(room, witness, there_map, here, there):
    if (not isinstance(witness, ExistingDoor) or not isinstance(witness.name, str)
            or not witness.name or type(witness.event_id) is not int or witness.event_id <= 0):
        raise ValueError("A porta anterior exige nome e ID de evento confirmados")
    _event(room, witness.name, witness.event_id)
    if _exact_transfer(room, witness.name, (there_map, *there.landing, there.facing)) != here.trigger:
        raise ValueError("A porta anterior diverge da geometria física revisada")
    return witness.event_id


def _no_reception_borders_or_encounters(pbs, desk_id):
    if len({name.casefold() for name in pbs}) != len(pbs):
        raise ValueError("Conexões efetivas duplicadas")
    for path, payload in pbs.items():
        if ENCOUNTER.fullmatch(path):
            for raw in payload.decode("utf-8-sig").splitlines():
                match = HEADER.fullmatch(raw.partition("#")[0].strip())
                if match and int(match[1]) == desk_id:
                    raise ValueError("A recepção neutra não pode expor tabela de encontros anterior")
        if not CONNECTION.fullmatch(path):
            continue
        for raw in payload.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            cols = [word.strip() for word in line.split(",")]
            if len(cols) != 6 or not cols[0].isdecimal() or not cols[3].isdecimal():
                raise ValueError("Não foi possível distinguir uma borda efetiva")
            if desk_id in (int(cols[0]), int(cols[3])):
                raise ValueError("A recepção não pode ganhar uma rota exterior diferente da porta local")


def _check_footpath(room, tilesets, endpoint, anchor, dry, desk_id, foyer, entitled):
    room_data = _attrs(room)
    if foyer and room_data.get("@encounter_list"):
        raise ValueError("A recepção neutra não pode conter encontros nativos legados")
    surface = _surface(room, tilesets, frozenset(), dry)
    occupied = set()
    for eid, event in room_data["@events"].items():
        e = event.attrs
        point = e["@x"], e["@y"]
        if (type(eid) is not int or eid <= 0 or eid != e["@id"] or point in occupied
                or text(e.get("@name")).startswith(PREFIX)):
            raise ValueError("O mapa tem identidade de evento ambígua ou o par já foi montado")
        occupied.add(point)
        for page in e["@pages"]:
            for command in page.attrs["@list"]:
                data = command.attrs
                code = data.get("@code")
                args = data.get("@parameters", ())
                if code == 201:
                    direct = len(args) == 6 and args[0] == 0 and type(args[1]) is int
                    if (foyer or not direct or args[1] == desk_id) and eid != entitled:
                        raise ValueError("Não abrir entrada, saída ou ponte a área do Safari não revisada")
                elif foyer and code not in (0, 101, 401, 108, 408):
                    raise ValueError("A recepção neutra só pode preservar decoração e conversa simples")
    a, b = endpoint.trigger, endpoint.landing
    if (len({a, b, anchor}) != 3 or {b, anchor} & occupied
            or (a in occupied) != (entitled is not None)):
        raise ValueError("O corredor e o desembarque devem permanecer livres de eventos anteriores")
    for point in (a, b, anchor):
        _floor(room, tilesets, point)
        if surface.get(point, ("unknown",))[0] != "dry":
            raise ValueError("Use apenas posições de ida e volta comprovadas a pé")
    walk = _graph(surface, b, {"dry"}, occupied | {a})
    x, y = a
    if anchor not in walk or not any(
            (x - dx, y - dy) in walk and not surface[(x - dx, y - dy)][1] & out
            and not surface[a][1] & back for dx, dy, out, back in DIRECTIONS):
        raise ValueError("O visitante precisa alcançar a recepção e poder voltar à mesma porta")


def build(*, staged_ids: dict[str, int], reviewed_maps: dict[str, object],
          effective_pbs: dict[str, bytes], native_tilesets: list, review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_SAFARI_FRONT_GEOMETRY", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or set(reviewed_maps) != ROLES or set(staged_ids) != ROLES
            or set(review.approved_ids) != ROLES or staged_ids != review.approved_ids
            or any(type(i) is not int or not 1 <= i <= 999 or i in PROTECTED for i in staged_ids.values())
            or len(set(staged_ids.values())) != 2 or not isinstance(review.occupied_live_ids, frozenset)
            or any(type(i) is not int or i <= 0 for i in review.occupied_live_ids)
            or not review.dry_tags or review.dry_tags & {6, 7, 8, 9, 12}
            or any(type(i) is not int or i < 0 for i in review.dry_tags)):
        raise ValueError("Use somente o portão e a recepção autorizados, sem IDs novos ou territórios Safari")
    if set(staged_ids.values()) & review.occupied_live_ids:
        return {**sealed, "status": "SEALED_SAFARI_SOURCE_ID_ALREADY_OCCUPIED"}
    if (any(not isinstance(end, Endpoint) or end.facing not in (2, 4, 6, 8)
            for end in (review.gate, review.desk))
            or (review.native_in is None) != (review.native_out is None)):
        raise ValueError("A dupla de ida e volta deve estar inteiramente presente ou inteiramente pendente")
    gate, desk = (reviewed_maps[role] for role in (GATE, DESK))
    gate_id, desk_id = (staged_ids[role] for role in (GATE, DESK))
    _no_reception_borders_or_encounters(effective_pbs, desk_id)
    ids = (None, None)
    if review.native_in is not None:
        ids = (_pair(gate, review.native_in, desk_id, review.gate, review.desk),
               _pair(desk, review.native_out, gate_id, review.desk, review.gate))
    for room, endpoint, anchor, is_foyer, event_id in (
            (gate, review.gate, review.courtyard, False, ids[0]),
            (desk, review.desk, review.reception_walk, True, ids[1])):
        _check_footpath(room, native_tilesets, endpoint, anchor, review.dry_tags, desk_id, is_foyer, event_id)
    changed = {}
    if review.native_in is None:
        changed = {gate_id: deepcopy(gate), desk_id: deepcopy(desk)}
        add_event(changed[gate_id], PREFIX + "ENTER", review.gate.trigger,
                  _warp(desk_id, review.desk.landing, review.desk.facing))
        add_event(changed[desk_id], PREFIX + "RETREAT", review.desk.trigger,
                  _warp(gate_id, review.gate.landing, review.gate.facing))
    return {"status": "SOURCE_ONLY_SAFARI_FRONT_NOT_INSTALLED", "ready": False,
            "maps": changed, "files": {}, "native_pair_reused": review.native_in is not None,
            "outdoor_link_pending": True, "no_safari_zones_encounters_or_services": True}
