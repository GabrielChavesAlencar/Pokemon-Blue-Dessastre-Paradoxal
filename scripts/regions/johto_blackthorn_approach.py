"""J16.3 guarded east approach and reviewed secondary-sector transitions."""
from __future__ import annotations

import hashlib
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import EVENT_CLASSES, event_page
from johto_authored_well import PROTECTED, _warp
from johto_blackthorn_stage_ownership import HASH, KANTO_PUBLISHED, SCOPE, ReviewedOwnership, verify as verify_stage_ownership
from johto_ice_depths import CACHE, OUT, PREFIX as DEPTHS, ROLES, _board
from johto_jasmine_residence import _map_event
from johto_national_park import Endpoint, _attrs
from johto_olivine_approach import CONNECTION
from johto_opening import add_event
from johto_route42_surf import _graph, _surface
from johto_route44_ice_mouth import ICE, _ensure_geometry
from server.ruby_marshal import text
from stage import serialize

B3 = ROLES[-1]
CITY = "JOHTO_BLACKTHORN_CITY"
R45 = "JOHTO_ROUTE_45"
R46 = "JOHTO_ROUTE_46"
CAVE = "JOHTO_DARK_CAVE_EAST"
SOURCE = {CITY: 88, R45: 138, R46: 140, CAVE: 139}
CORE = ((B3, ICE), (ICE, CITY))
SIDE = ((CITY, R45), (R45, R46), (R45, CAVE))
PREFIX = "JH_J16_BLACKTHORN_"
# The B3F is original authored geometry, not a guess about an old map.
BOTTOM_EAST = Endpoint((10, 5), (10, 6), 2)


@dataclass(frozen=True)
class Pair:
    left: Endpoint
    right: Endpoint


def _reject_shortcuts(pbs, maps, protected, staged_ids, side_ids, ice, b1, b2, b3):
    if len({name.casefold() for name in pbs}) != len(pbs):
        raise ValueError("PBS duplicado na composição de Blackthorn")
    for name, data in pbs.items():
        if not CONNECTION.fullmatch(name):
            continue
        for line in data.decode("utf-8-sig").splitlines():
            bare = line.partition("#")[0].strip()
            if not bare:
                continue
            parts = [c.strip() for c in bare.split(",")]
            if len(parts) != 6 or not parts[0].isdecimal() or not parts[3].isdecimal():
                raise ValueError("Borda existente ambígua")
            ends = {int(parts[0]), int(parts[3])}
            if ends & protected:
                raise ValueError("Borda nativa contorna a saída Ice Path; mantenha o corredor separado")
    # Only the previous authored exits can legitimately enter the protected
    # floors before the east approach is composed.
    allowed = {(b1, ice, DEPTHS + "UP0"), (b1, ice, DEPTHS + "RETREAT"),
               (b2, b1, DEPTHS + "UP1"), (b3, b2, DEPTHS + "UP2")}
    for cur, room in maps.items():
        for event in _attrs(room)["@events"].values():
            name = text(event.attrs.get("@name"))
            if cur in staged_ids and name.startswith(PREFIX):
                raise ValueError("O corredor de Blackthorn já foi composto")
            for page in event.attrs["@pages"]:
                for command in page.attrs["@list"]:
                    if command.attrs.get("@code") != 201:
                        continue
                    args = command.attrs.get("@parameters", ())
                    direct = len(args) == 6 and args[0] == 0 and type(args[1]) is int
                    if not direct:
                        if cur in staged_ids:
                            raise ValueError("Transferência variável na área precisa de revisão")
                        continue
                    to = args[1]
                    if to in protected and (cur, to, name) not in allowed:
                        raise ValueError("Transferência concorrente em destino protegido de Blackthorn")
                    if cur in side_ids:
                        raise ValueError("Saída externa de rota/caverna não revisada; não abra atalho para R29 ou Dark Cave oeste")
                    if cur == ice:
                        # Do not carry forward an old east exit, elevator
                        # or same-floor warp that bypasses the new puzzles.
                        if name != "JH_J16_R44_BACK_TO_R44" or to in protected:
                            raise ValueError("A 1F possui um atalho nativo não autorizado")


def _disconnected(room, tilesets, dry_tags, west_points, east_points):
    data = _surface(room, tilesets, frozenset(), dry_tags)
    # Treat water and unknown overlays as potentially passable. A fully
    # blocked native wall remains a wall, regardless of its unknown tag.
    surface = {p: info for p, info in data.items() if info[1] != 15 or info[0] == "dry"}
    if not all(p in surface for p in (*west_points, *east_points)):
        raise ValueError("Oeste e leste precisam das testemunhas físicas")
    for start, target in ((west_points, east_points), (east_points, west_points)):
        for point in start:
            if set(target) & _graph(surface, point, {"dry", "water", "unknown"}, set(), exact=False):
                raise ValueError("A 1F permite atravessar entre os setores sem passar pelos três subsolos")


def serialize_reviewed_map(room):
    """Use the exact authored RPG Maker event schema in the staged receipt."""
    return serialize(room, EVENT_CLASSES)


def verified_detached_copies(approach, stage_rows):
    """Consume, but never bypass, the preceding J16 detached ownership proof."""
    ids = approach.get("logical_ids")
    if (type(ids) is not dict or not {CITY, R45, R46} <= ids.keys()
            or type(approach.get("maps")) is not dict or type(approach.get("pending_registration")) is not dict):
        raise ValueError("Exige uma composição J16 com os mapas e registro anteriormente revisados")
    roles = (CITY, R45, R46, *((CAVE,) if CAVE in ids else ()))
    values = [ids[role] for role in roles]
    if (any(type(mid) is not int or not 1 <= mid <= 999 or mid in KANTO_PUBLISHED for mid in values)
            or len(set(values)) != len(values) or ids[CITY] in PROTECTED):
        raise ValueError("A composição não pode tomar a identidade de Kanto ou Blackthorn")
    expected = {role: ids[role] for role in roles if ids[role] in PROTECTED}
    plan = approach["pending_registration"]
    token = plan.get("isolated_review")
    if not expected:
        if token is not None or plan.get("needs_reviewed_isolated_root"):
            raise ValueError("Prova isolada incompatível com o corredor atual")
        return []
    if (type(token) is not dict or set(token) != {"scope", "copies"} or token["scope"] != SCOPE
            or plan.get("needs_reviewed_isolated_root") is not True
            or type(token["copies"]) is not list or len(token["copies"]) != len(expected)):
        raise ValueError("Exige a prova isolada anterior de posse física")
    seen = set()
    for row in token["copies"]:
        if (type(row) is not list or len(row) != 3 or type(row[0]) is not str
                or row[0] not in expected or row[0] in seen or type(row[1]) is not int
                or row[1] != expected[row[0]] or type(row[2]) is not str or not HASH.fullmatch(row[2])):
            raise ValueError("Prova isolada de mapa ambígua")
        role, mid, digest = row
        seen.add(role)
        evidence = [r for r in stage_rows if r.get("symbol") == role
                    or r.get("source_id") == SOURCE[role] or r.get("destination_id") == mid]
        maps = approach["maps"]
        if (len(evidence) != 1 or tuple(evidence[0].get(k) for k in ("symbol", "source_id", "destination_id"))
                != (role, SOURCE[role], mid) or mid not in maps
                or hashlib.sha256(serialize_reviewed_map(maps[mid])).hexdigest() != digest):
            raise ValueError("Os bytes ou a identidade física da cópia J16 mudaram")
    return token["copies"]


def build(*, approach: dict, depths: dict, stage_rows: list[dict], reviewed_bindings: dict[str, int],
          effective_maps: dict[int, object], effective_pbs: dict[str, bytes],
          native_tilesets: list, dry_tags: frozenset[int], pairs: dict[tuple[str, str], Pair],
          walk_anchors: dict[str, tuple[tuple[int, int], ...]],
          isolated_reuse: ReviewedOwnership | None = None) -> dict:
    if (approach.get("ready") is not False or approach.get("first_approach_only") is not True
            or depths.get("ready") is not False or depths.get("east_still_sealed") is not True
            or depths["pending_registration"]["method"] != "BlueJohtoIceDepths.register"):
        raise ValueError("Exige as duas etapas físicas anteriores")
    if set(pairs) not in (set(CORE), set(CORE + SIDE[:2]), set(CORE + SIDE)):
        raise ValueError("Faça corredores completos: núcleo, R45/R46 juntas e Dark Cave somente a partir de R45")
    keys = {name for edge in pairs for name in edge if name not in (B3, ICE)}
    if set(reviewed_bindings) != keys or set(walk_anchors) != keys | {ICE, B3}:
        raise ValueError("As identidades e âncoras autorizadas devem corresponder aos caminhos solicitados")
    ids = dict(depths["logical_ids"])
    if ids[ICE] != approach["logical_ids"][ICE]:
        raise ValueError("O oeste e o leste são setores do mesmo mapa 1F")
    if (any(type(mid) is not int or not 1 <= mid <= 999 or mid in KANTO_PUBLISHED or mid in ids.values()
            for mid in reviewed_bindings.values()) or len(set(reviewed_bindings.values())) != len(keys)
            or not set(reviewed_bindings.values()) <= set(effective_maps)):
        raise ValueError("Exige mapas existentes revisados, sem MapIDs novos ou compartilhados")
    historical = {role: mid for role, mid in reviewed_bindings.items() if mid in PROTECTED}
    if CITY in historical:
        raise ValueError("A cidade exige um vínculo autorizado fora da faixa histórica")
    if isolated_reuse is None:
        if historical:
            raise ValueError("A faixa histórica só admite reuso isolado com prova de posse; sem alocação")
    else:
        verify_stage_ownership(review=isolated_reuse, bindings=reviewed_bindings, source_roles=SOURCE,
                               stage_rows=stage_rows, effective_maps=effective_maps,
                               native_tilesets=native_tilesets)
    verified = {}
    for row in stage_rows:
        role = row.get("symbol")
        if role not in keys:
            continue
        if role in verified:
            raise ValueError("Identidade física duplicada em Blackthorn")
        verified[role] = (row.get("source_id"), row.get("destination_id"))
    if verified != {role: (SOURCE[role], reviewed_bindings[role]) for role in keys}:
        raise ValueError("Use cidade/rotas/caverna do inventário Johto revisado")
    if not dry_tags or 12 in dry_tags or any(type(tag) is not int or tag < 0 for tag in dry_tags):
        raise ValueError("Entradas e retornos precisam de piso seco reconhecido")
    if any(not isinstance(pair, Pair) for pair in pairs.values()) or pairs[CORE[0]].left != BOTTOM_EAST:
        raise ValueError("A escada leste de B3F usa sua planta original; as outras posições exigem revisão")
    ids.update(reviewed_bindings)
    ice, b1, b2, b3 = [ids[key] for key in (ICE, *ROLES)]
    maps = {**effective_maps, **depths["maps"]}
    scan = {ice, b1, b2, b3, *reviewed_bindings.values()}
    side_ids = {ids[role] for role in (R45, R46, CAVE) if role in keys}
    _reject_shortcuts(effective_pbs, maps, scan, scan, side_ids, ice, b1, b2, b3)
    _, _, b3_floor = _board(2)
    old_hm = _map_event(maps[b3], DEPTHS + "HM").attrs
    old_out = _map_event(maps[b3], DEPTHS + "UP2").attrs
    if ((old_hm["@x"], old_hm["@y"]) != CACHE or (old_out["@x"], old_out["@y"]) != OUT[2]
            or any(b3_floor.get(pt) != "." for pt in (BOTTOM_EAST.trigger, BOTTOM_EAST.landing))):
        raise ValueError("Preserve o retorno, a posição da HM e a planta autoral de B3F")
    west_stair = depths["pending_registration"]["stairs"][0][2]
    west_arrival = approach["pending_registration"]["links"][1][3][1:3]
    west_exit = _map_event(maps[ice], "JH_J16_R44_BACK_TO_R44").attrs
    if ((tuple(west_stair) == tuple(west_arrival)) or tuple(west_stair) == (west_exit["@x"], west_exit["@y"])):
        raise ValueError("A entrada oeste e a sua saída precisam permanecer distintas")
    for role, marks in walk_anchors.items():
        if not isinstance(marks, tuple) or not marks:
            raise ValueError("Indique o caminho e os retornos revisados de cada setor")
        ends = tuple(pair.left if a == role else pair.right for (a, b), pair in pairs.items() if role in (a, b))
        _ensure_geometry(maps[ids[role]], native_tilesets, dry_tags, marks, ends)
        if role == ICE:
            east = (*marks, *(pt for end in ends for pt in (end.trigger, end.landing)))
            _disconnected(maps[ice], native_tilesets, dry_tags,
                          (tuple(west_stair), tuple(west_arrival), (west_exit["@x"], west_exit["@y"])), east)
    # Planner inputs name only the current local sectors, never authorize any
    # route back to R29 or from Dark Cave east to its separate western map.
    output = {ids[role]: deepcopy(maps[ids[role]]) for role in walk_anchors}
    regs = []
    for index, (a, b) in enumerate(CORE + SIDE):
        if (a, b) not in pairs:
            continue
        ea, eb = pairs[a, b].left, pairs[a, b].right
        ma, mb = ids[a], ids[b]
        event = add_event(output[ma], PREFIX + f"GO{index}", ea.trigger,
                          event_page(script=f"BlueJohtoBlackthornApproach.enter({index})", touch=True))
        regs.append([ma, event.attrs["@id"], list(ea.trigger), [mb, *eb.landing, eb.facing]])
        add_event(output[mb], PREFIX + f"BACK{index}", eb.trigger, _warp(ma, ea.landing, ea.facing))
    registration = {"method": "BlueJohtoBlackthornApproach.register", "links": regs}
    if historical:
        # Only the maps already ownership-checked above. Hash the precise
        # final overlay bytes, not the pre-event source copy.
        copies = [[role, historical[role], hashlib.sha256(serialize_reviewed_map(output[historical[role]])).hexdigest()]
                  for role in (R45, R46, CAVE) if role in historical]
        registration["isolated_review"] = {"scope": SCOPE, "copies": copies}
        registration["needs_reviewed_isolated_root"] = True
        # Future detached caller must prove its own reviewed_root and pass
        # that sealed descriptor as the second arg. Old callers fail closed.
    return {"maps": output, "files": {}, "logical_ids": {role: ids[role] for role in walk_anchors},
            "runtime": ("JohtoIceDepths.rb", "JohtoBlackthornApproach.rb"),
            "pending_registration": registration,
            "side_routes": tuple(role for role in (R45, R46, CAVE) if role in keys),
            "preserves_ice_west_and_legacy": True, "no_waterfall_or_clair": True, "ready": False}
