"""J19.2 Dark Cave local mouths, no east↔west connection or inherited HM guess."""
from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import event_page
from johto_authored_well import PROTECTED, _warp
from johto_blackthorn_approach import CAVE as EAST, PREFIX as APPROACH, R45, R46, verified_detached_copies
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint
from johto_opening import add_event
from johto_radio_occupation import _transfer
from johto_route42_surf import _graph, _surface
from johto_route44_ice_mouth import _ensure_geometry, _reject_native_shortcuts
from johto_blackthorn_approach import serialize_reviewed_map as serialize

R31 = "JOHTO_ROUTE_31"
WEST = "JOHTO_DARK_CAVE_WEST"
PREFIX = "JH_J19_DARK_CAVE_"
ORIGIN = {R31: 106, WEST: 107, R45: 138, EAST: 139, R46: 140}
LEGACY = {R31: 627, WEST: 628}


@dataclass(frozen=True)
class Passage:
    outside: Endpoint
    inside: Endpoint
    outside_walk: tuple[tuple[int, int], ...]
    inside_walk: tuple[tuple[int, int], ...]


def _review_east(previous, ids, maps):
    if (previous.get("ready") is not False or previous.get("preserves_ice_west_and_legacy") is not True
            or previous.get("no_waterfall_or_clair") is not True or
            previous["pending_registration"]["method"] != "BlueJohtoBlackthornApproach.register" or
            any(previous["logical_ids"].get(key) != ids[key] for key in (R45, R46, EAST))
            or set(previous["side_routes"]) != {R45, R46, EAST}):
        raise ValueError("A entrada leste permanece dependente da composição J16.3 verificada")
    r45, east = ids[R45], ids[EAST]
    gate = _map_event(maps[r45], APPROACH + "GO4").attrs
    link = previous["pending_registration"]["links"][4]
    if gate["@id"] != link[1] or link[0] != r45 or link[3][0] != east or [gate["@x"], gate["@y"]] != link[2]:
        raise ValueError("Não substitua a entrada existente de R45")
    _transfer(maps[east], APPROACH + "BACK4", r45)


def _independent(room, tilesets, dry_tags, wet_tags, early, late):
    raw = _surface(room, tilesets, wet_tags, dry_tags)
    surface = raw  # all ambiguous cells conservatively count as potential routes
    # Include any plausible dry/awash/overlaid crossing; guard conditions
    # are not inferred from this geometry and may not be used as walls.
    def nodes(p):
        return (*p.inside_walk, p.inside.trigger, p.inside.landing)
    a, b = nodes(early), nodes(late)
    if set(a) & set(b):
        raise ValueError("Os corredores de R31 e R46 não podem compartilhar pontos")
    for start, target in ((a, b), (b, a)):
        for p in start:
            if set(target) & _graph(surface, p, {"dry", "water", "unknown"}, set(), exact=False):
                raise ValueError("A entrada de R46 criaria atalho; mantenha selada até revisão física/de HM")


def build(*, source_rows: list[dict], registry: dict[str, int], effective_maps: dict[int, object],
          effective_pbs: dict[str, bytes], native_tilesets: list, dry_tags: frozenset[int],
          reviewed_water_tags: frozenset[int], early: Passage | None,
          blackthorn: dict | None = None, late: Passage | None = None) -> dict:
    if early is None:
        return {"status": "SEALED_PENDING_DARK_CAVE_GEOMETRY", "maps": {}, "files": {}, "ready": False}
    if (not isinstance(early, Passage) or (late is not None and not isinstance(late, Passage))
            or blackthorn is None and late is not None):
        raise ValueError("R46 exige o percurso autoral anterior de Blackthorn com R45/R46")
    roles = {R31, WEST} if blackthorn is None else set(ORIGIN)
    if set(registry) != roles or any(registry[key] != value for key, value in LEGACY.items()):
        raise ValueError("Apenas as identidades Johto já conhecidas/autorizadas")
    ids = dict(registry)
    if len(set(ids.values())) != len(roles) or any(type(mid) is not int or not 1 <= mid <= 999 for mid in ids.values()):
        raise ValueError("Não atribua números ou renumere nenhum mapa")
    rows = [(r.get("symbol"), (r.get("source_id"), r.get("destination_id")))
            for r in source_rows if r.get("symbol") in roles]
    if len(rows) != len(roles) or dict(rows) != {key: (ORIGIN[key], ids[key]) for key in roles}:
        raise ValueError("O inventário v1 e registro efetivo divergem")
    maps = {**effective_maps, **(blackthorn["maps"] if blackthorn is not None else {})}
    if not set(ids.values()) <= set(maps) or not dry_tags or dry_tags & {5, 6, 7, 8, 9, 12} or any(
            type(n) is not int or n < 0 for n in dry_tags):
        raise ValueError("Só use geometria efetiva e solo seco aprovado")
    copies = []
    if blackthorn is not None:
        copies = verified_detached_copies(blackthorn, source_rows)
        _review_east(blackthorn, ids, maps)
    west = ids[WEST]
    _reject_native_shortcuts(effective_pbs, maps, {west}, {ids[R31], west, *([] if late is None else [ids[R46]])})
    for event in maps[west].attrs["@events"].values():
        for page in event.attrs["@pages"]:
            if any(command.attrs.get("@code") == 201 for command in page.attrs["@list"]):
                raise ValueError("Há saída nativa anterior no oeste; preserve e revise, não abra outro percurso")
    corridors = ((R31, early),) if late is None else ((R31, early), (R46, late))
    for route, proof in corridors:
        if not proof.inside_walk or not proof.outside_walk:
            raise ValueError("Exige âncoras seguras de ida/volta já revisadas")
        _ensure_geometry(maps[ids[route]], native_tilesets, dry_tags, proof.outside_walk, (proof.outside,))
        _ensure_geometry(maps[west], native_tilesets, dry_tags, proof.inside_walk, (proof.inside,))
    if late is not None:
        if not reviewed_water_tags or not reviewed_water_tags <= {5, 6, 7, 8, 9}:
            raise ValueError("Revise também as camadas aquáticas que poderiam permitir atalho")
        _independent(maps[west], native_tilesets, dry_tags, reviewed_water_tags, early, late)
    result = {west: deepcopy(maps[west]), **{ids[route]: deepcopy(maps[ids[route]]) for route, _ in corridors}}
    regs = []
    for i, (route, pair) in enumerate(corridors):
        mid = ids[route]
        door = add_event(result[mid], PREFIX + f"GO{i}", pair.outside.trigger, event_page(
            script=f"BlueJohtoDarkCave.enter({i})", touch=True))
        add_event(result[west], PREFIX + f"BACK{i}", pair.inside.trigger, _warp(
            mid, pair.outside.landing, pair.outside.facing))
        regs.append([mid, door.attrs["@id"], list(pair.outside.trigger), [west, *pair.inside.landing, pair.inside.facing]])
    output = {"maps": result, "files": {}, "ready": False,
            "status": "PARTIAL_PHYSICAL_MOUTHS_SOURCE_ONLY",
            "runtime": ("JohtoDarkCave.rb",), "existing_east_preserved": blackthorn is not None,
            "r46_staged_conditionally": late is not None, "no_intersector_path": True,
            "pending_registration": {"method": "BlueJohtoDarkCave.register", "links": regs}}
    if late is not None:
        # The detached integrator registers J16 first against the final
        # patched files, then J19. Earlier/eastern map bytes are untouched.
        prerequisite = deepcopy(blackthorn["pending_registration"])
        if copies:
            prerequisite["isolated_review"]["copies"] = [
                [role, mid, hashlib.sha256(serialize(result[mid])).hexdigest() if role == R46 else digest]
                for role, mid, digest in copies
            ]
        output["prerequisite_registration"] = prerequisite
    return output
