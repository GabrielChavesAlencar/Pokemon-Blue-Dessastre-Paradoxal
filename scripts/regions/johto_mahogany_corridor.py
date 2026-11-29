"""Native R42–Mahogany–R43–Lake corridor, plus reversible Mt. Mortar rooms."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass

from johto_authored_well import _warp
from johto_coastal_surf import SIDE, STEP, _border_cell
from johto_ecruteak_approach import CITY, PINNED as EAST, _named_commands
from johto_ecruteak_composition import _map_path
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION, SOURCE, _canonical
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, PREFIX as PRIOR_SURF, ROUTE42, Shore, _graph, _shore, _surface
from johto_whirl_island_paths import _node_reachable
from server.ruby_marshal import loads, text

MAHOGANY = "JOHTO_MAHOGANY_TOWN"
R43 = "JOHTO_ROUTE_43"
LAKE = "JOHTO_LAKE_OF_RAGE"
MORTAR = "JOHTO_MT_MORTAR"
B1 = "JOHTO_MT_MORTAR_B1F"
B2 = "JOHTO_MT_MORTAR_B2F"
IDS = {ROUTE42: (127, 648), MAHOGANY: (87, 608), R43: (131, 652), LAKE: (132, 653),
       MORTAR: (128, 649), B1: (129, 650), B2: (130, 651)}
MAINLAND = frozenset((ROUTE42, MAHOGANY, R43, LAKE))
CAVES = frozenset((MORTAR, B1, B2))
FIXED = ((ROUTE42, "East", 0, MAHOGANY, "West", 0),
         (MAHOGANY, "North", 0, R43, "South", 0),
         (R43, "North", 0, LAKE, "South", 21))
OPTIONAL = (R43, "West", 48, ROUTE42, "East", 0)
TUNNELS = ((MORTAR, B1), (B1, B2))
MOUTHS = frozenset(("WEST", "CENTER", "EAST"))
PREFIX = "JH_J14_MAHOGANY_PATH_"
PBS = "PBS/map_connections_johto_mahogany_corridor.txt"


@dataclass(frozen=True)
class MortarMouth:
    route: Endpoint
    cave: Endpoint


@dataclass(frozen=True)
class Reef:
    # Exact native R42 shores and R42/Ecruteak approach; R42 surf was
    # authored before J14. Keep that actual crossing, not a new warp.
    route42_near: Shore
    route42_far: Shore
    lake_shore: Shore
    lake_water_anchor: tuple[int, int]


def _range(sizes, side, name, other, their_side, off, their_off):
    length = sizes[name][0 if side in ("North", "South") else 1]
    other_len = sizes[other][0 if their_side in ("North", "South") else 1]
    return max(0, off - their_off), min(length, other_len + off - their_off)


def _translate(edge, n):
    a, sa, oa, b, sb, ob = edge
    return (IDS[a][n], sa, oa, IDS[b][n], sb, ob)


def _borders(graph, pbs, sizes):
    fields = ("from_id", "from_edge", "from_offset", "to_id", "to_edge", "to_offset")
    if (graph.get("schema"), graph.get("region"), graph.get("source_archive_sha256")) != (1, "JOHTO", SOURCE):
        raise ValueError("Use somente o grafo-fonte v1 revisado de Johto")
    source = [_canonical(tuple(row.get(k) for k in fields)) for row in graph.get("connections", ())]
    if any(source.count(_canonical(_translate(edge, 0))) != 1 for edge in (*FIXED, OPTIONAL)):
        raise ValueError("Os offsets ou as rotas não correspondem ao registro da fonte")
    expected = {_canonical(_translate(edge, 1)): edge for edge in (*FIXED, OPTIONAL)}
    native_ids = {ids[1] for ids in IDS.values()}
    cave_ids = {IDS[role][1] for role in CAVES}
    ends = {(IDS[a][1], sa) for a, sa, _, _, _, _ in (*FIXED, OPTIONAL)}
    ends.update((IDS[b][1], sb) for _, _, _, b, sb, _ in (*FIXED, OPTIONAL))
    seen = set()
    if len({name.casefold() for name in pbs}) != len(pbs):
        raise ValueError("Nomes PBS duplicados")
    for name, blob in pbs.items():
        if name.casefold() == PBS.casefold():
            raise ValueError("O corredor já possui arquivo PBS")
        if not CONNECTION.fullmatch(name):
            continue
        for raw in blob.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            a, sa, oa, b, sb, ob = (column.strip() for column in line.split(","))
            a, b, sa, sb = int(a), int(b), SIDE[sa], SIDE[sb]
            if {a, b} & cave_ids:
                raise ValueError("Uma borda de Mt. Mortar não pode contornar suas saídas revisadas")
            if not ({a, b} <= native_ids or {(a, sa), (b, sb)} & ends):
                continue
            row = _canonical((a, sa, int(oa), b, sb, int(ob)))
            if row not in expected or row in seen:
                raise ValueError("Há uma ligação concorrente ou ambígua, preservada até revisão")
            seen.add(row)
    active = [*FIXED]
    if _canonical(_translate(OPTIONAL, 1)) in seen:
        active.append(OPTIONAL)
    ranges = {}
    for a, sa, oa, b, sb, ob in active:
        for role, side, x, other, oside, y in ((a, sa, oa, b, sb, ob), (b, sb, ob, a, sa, oa)):
            low, high = _range(sizes, side, role, other, oside, x, y)
            if low >= high or any(max(low, v) < min(high, w) for v, w in ranges.get((role, side), ())):
                raise ValueError("Os intervalos de borda MapFactory competem ou não encostam")
            ranges.setdefault((role, side), []).append((low, high))
    new_lines = [",".join(map(str, _translate(edge, 1))) for edge in FIXED
                 if _canonical(_translate(edge, 1)) not in seen]
    return tuple(active), ({PBS: ("\n".join(new_lines) + "\n").encode("utf-8")} if new_lines else {})


def _native_witnesses(edges, marks, sizes, surfaces, used):
    if set(marks) != {(a, b) for a, _, _, b, _, _ in edges}:
        raise ValueError("Forneça pontos emparelhados revisados de cada borda ativa")
    by_map = {}
    for a, sa, oa, b, sb, ob in edges:
        pa, pb = marks[a, b]
        if not all(isinstance(p, tuple) and len(p) == 2 and all(type(n) is int for n in p) for p in (pa, pb)):
            raise ValueError("Cada testemunha da borda exige posição inteira")
        ri = pa[0 if sa in ("North", "South") else 1]
        if (_border_cell(sizes[a], sa, ri) != pa or _border_cell(sizes[b], sb, ri + ob - oa) != pb):
            raise ValueError("A borda não compõe pelos offsets nativos de MapFactory")
        out, back = STEP[sa][2:]
        for role, point, direction in ((a, pa, out), (b, pb, back)):
            tile = surfaces[role].get(point)
            if not tile or tile[0] != "dry" or tile[1] & direction or point in used[role]:
                raise ValueError("A testemunha do corredor deve ser reservada, seca e caminhável nos dois sentidos")
            by_map.setdefault(role, set()).add(point)
    return by_map


def _named_return(route):
    expected = EAST[CITY][1]
    ops = _named_commands(route, PRIOR_SURF + "RETURN", 201)
    if len(ops) != 1 or ops[0][:2] != [0, expected]:
        raise ValueError("A volta autoral da Rota 42 a Ecruteak deve continuar.")
    matches = [e.attrs for e in _attrs(route)["@events"].values()
               if text(e.attrs["@name"]) == PRIOR_SURF + "RETURN"]
    if len(matches) != 1:
        raise ValueError("A porta de retorno existente precisa ser única")
    return matches[0]["@x"], matches[0]["@y"]


def _possible_dry_crossing(surfaces, arcs, start, ends):
    """Conservative land-bypass proof, including optional cave warps.

    Unknown surfaces count as possibly dry. Native scenery/event states
    cannot be relied on as blockers for a shortcut.
    """
    todo = deque([start])
    seen = {start}
    while todo:
        role, point = todo.popleft()
        if role == ROUTE42 and point in ends:
            return True
        kind, mask = surfaces[role][point]
        adjacent = []
        for dx, dy, out, back in DIRECTIONS:
            q = point[0] + dx, point[1] + dy
            other = surfaces[role].get(q)
            if not other or other[0] == "water":
                continue
            if (kind != "unknown" and mask & out) or (other[0] != "unknown" and other[1] & back):
                continue
            adjacent.append((role, q))
        if point in arcs[role]:
            adjacent.append(arcs[role][point])
        for node in adjacent:
            if node not in seen:
                seen.add(node)
                todo.append(node)
    return False


def _cave_escape(surfaces, used, arcs, roots):
    starts = set(roots.values())
    starts.update(dest for role in CAVES for dest in arcs[role].values() if dest[0] in CAVES)
    graph = {}
    for role, point in starts:
        reaches = _node_reachable(surfaces[role], point, used[role], arcs[role])
        graph[role, point] = {arcs[role][trigger] for trigger in reaches}
    def walk(root):
        todo, seen, leave = deque([root]), {root}, set()
        while todo:
            node = todo.popleft()
            for target in graph[node]:
                if target[0] == ROUTE42:
                    leave.add(target)
                elif target not in seen:
                    seen.add(target)
                    todo.append(target)
        return seen, leave
    visits = set()
    for name, root in roots.items():
        seen, exits = walk(root)
        if not exits:
            raise ValueError("Um caminho de Mt. Mortar não consegue voltar à Rota 42: " + name)
        visits.update(role for role, _ in seen)
    if visits != CAVES or any(not walk(root)[1] for root in graph):
        raise ValueError("Todo nível de Mt. Mortar precisa ter volta física e preservar as saídas")


def build(*, stage_rows: list[dict], graph: dict, ecruteak_plan: dict, physical_maps: dict,
          tilesets: list, effective_pbs: dict[str, bytes], reef: Reef,
          border_witnesses: dict, mortar_mouths: dict[str, MortarMouth],
          cave_stairs: dict, dry_tags: frozenset[int], surf_tags: frozenset[int]) -> dict:
    """Pure staging. No invented coordinates, MapIDs, encounters or story flags."""
    roles = {}
    for row in stage_rows:
        symbol = row.get("symbol")
        if symbol in IDS:
            if symbol in roles:
                raise ValueError("Símbolo nativo duplicado")
            roles[symbol] = row.get("source_id"), row.get("destination_id")
    if roles != IDS or set(physical_maps) != set(IDS) - {ROUTE42}:
        raise ValueError("Use somente as identidades físicas revisadas do corredor")
    r42 = IDS[ROUTE42][1]
    if (ecruteak_plan.get("ready") is not False or
            ecruteak_plan.get("status") != "SOURCE_OVERLAY_STAGED_IN_MEMORY_NOT_INSTALLED"):
        raise ValueError("Preserve a composição não instalada de Ecruteak e sua travessia de Surf")
    maps = {**physical_maps, ROUTE42: loads(ecruteak_plan["pending_files"][_map_path(r42)])}
    return42 = _named_return(maps[ROUTE42])
    if (not isinstance(reef, Reef) or not surf_tags or not dry_tags or 0 in surf_tags
            or surf_tags & dry_tags or any(type(n) is not int or n < 0 for n in dry_tags | surf_tags)):
        raise ValueError("Use terreno físico revisado de terra seca e água Surf livre")
    if set(mortar_mouths) != MOUTHS or set(cave_stairs) != set(TUNNELS):
        raise ValueError("Informe as três bocas nativas de Mt. Mortar e as duas escadas internas")
    used, sizes, surfaces = {}, {}, {}
    staged_ids = {role[1] for role in IDS.values()}
    for role, room in maps.items():
        data = _attrs(room)
        taken = set()
        for event in data["@events"].values():
            attrs = event.attrs
            if text(attrs["@name"]).startswith(PREFIX):
                raise ValueError("O corredor já tem seus eventos autorais")
            for page in attrs["@pages"]:
                for op in page.attrs["@list"]:
                    args = op.attrs.get("@parameters", ())
                    if op.attrs.get("@code") == 201 and (not args or args[0] != 0 or args[1] in staged_ids):
                        raise ValueError("Há um destino pré-existente ou ambíguo, não substituir saídas")
            taken.add((attrs["@x"], attrs["@y"]))
        used[role] = taken
        sizes[role] = (data["@width"], data["@height"])
        surfaces[role] = _surface(room, tilesets, surf_tags, dry_tags)
    edges, files = _borders(graph, effective_pbs, sizes)
    landmarks = _native_witnesses(edges, border_witnesses, sizes, surfaces, used)
    for role, shore in ((ROUTE42, reef.route42_near), (ROUTE42, reef.route42_far), (LAKE, reef.lake_shore)):
        _shore(surfaces[role], shore, used[role] | landmarks[role])
        landmarks[role].update((shore.land, shore.water))
    if reef.route42_far.water not in _graph(surfaces[ROUTE42], reef.route42_near.water, {"water"}, used[ROUTE42]):
        raise ValueError("Preserve toda a faixa realmente surfável da Rota 42")
    if reef.lake_water_anchor == reef.lake_shore.water or surfaces[LAKE].get(reef.lake_water_anchor, ("unknown",))[0] != "water":
        raise ValueError("O lago requer água livre nativa além do primeiro tile")
    if reef.lake_water_anchor not in _graph(surfaces[LAKE], reef.lake_shore.water, {"water"}, used[LAKE]):
        raise ValueError("O embarque no lago precisa alcançar água de verdade e permitir volta")
    landmarks[LAKE].add(reef.lake_water_anchor)
    claimed = {role: set(used[role]) | landmarks.get(role, set()) for role in maps}
    arcs = {role: {} for role in {ROUTE42, *CAVES}}

    def point(role, end):
        if not isinstance(end, Endpoint) or end.facing not in (2, 4, 6, 8):
            raise ValueError("Cada porta e degrau precisa de chegada e saída revisadas")
        for mark in (end.trigger, end.landing):
            _floor(maps[role], tilesets, mark)
            if mark in claimed[role] or surfaces[role].get(mark, ("unknown",))[0] != "dry":
                raise ValueError("Uma boca/escada bloqueia outro evento ou não está em terra")
            claimed[role].add(mark)

    roots = {}
    for name, mouth in mortar_mouths.items():
        if not isinstance(mouth, MortarMouth):
            raise ValueError("Forneça os pares de boca de Mt. Mortar")
        point(ROUTE42, mouth.route)
        point(MORTAR, mouth.cave)
        roots[name] = MORTAR, mouth.cave.landing
        arcs[ROUTE42][mouth.route.trigger] = MORTAR, mouth.cave.landing
        arcs[MORTAR][mouth.cave.trigger] = ROUTE42, mouth.route.landing
    for (a, b), (left, right) in cave_stairs.items():
        point(a, left)
        point(b, right)
        arcs[a][left.trigger] = b, right.landing
        arcs[b][right.trigger] = a, left.landing
    _cave_escape(surfaces, used, arcs, roots)
    r42_transfer_tiles = set(arcs[ROUTE42])
    dry_west = _graph(surfaces[ROUTE42], reef.route42_near.land, {"dry"}, used[ROUTE42] | r42_transfer_tiles)
    dry_east = _graph(surfaces[ROUTE42], reef.route42_far.land, {"dry"}, used[ROUTE42] | r42_transfer_tiles)
    for mouth in mortar_mouths.values():
        if mouth.cave.trigger not in _node_reachable(surfaces[MORTAR], mouth.cave.landing,
                                                      used[MORTAR], arcs[MORTAR]):
            raise ValueError("O interior de cada boca precisa permitir sua própria volta")
        if mouth.route.landing not in dry_west | dry_east:
            raise ValueError("Uma saída de Mt. Mortar deixaria o jogador longe das margens seguras")
        if mouth.route.trigger not in _node_reachable(surfaces[ROUTE42], mouth.route.landing,
                                                        used[ROUTE42], arcs[ROUTE42]):
            raise ValueError("A entrada exterior não é alcançável de sua própria margem")

    expected_east = {border_witnesses[a, b][0 if a == ROUTE42 else 1]
                     for a, _, _, b, _, _ in edges if ROUTE42 in (a, b)}
    shore_walk = _graph(surfaces[ROUTE42], reef.route42_far.land, {"dry"}, used[ROUTE42] | set(arcs[ROUTE42]))
    if not expected_east <= shore_walk:
        raise ValueError("A margem leste existente precisa alcançar as bordas a Mahogany/R43")
    reachable_near = _node_reachable(surfaces[ROUTE42], reef.route42_near.land,
                                     (used[ROUTE42] - {return42}) | set(arcs[ROUTE42]), (return42,))
    if surfaces[ROUTE42].get(return42, ("unknown",))[0] != "dry" or return42 not in reachable_near:
        raise ValueError("Não prenda a margem oeste: a volta a Ecruteak deve ficar acessível")
    reach_targets = {reef.route42_far.land, *expected_east}
    # Also forbid pre-Surf access to ANY possibly walkable point on R42's
    # east rail, not just the hand-selected border witness.
    reach_targets.update(p for p, (kind, mask) in surfaces[ROUTE42].items()
                         if p[0] == sizes[ROUTE42][0] - 1 and kind != "water" and (kind == "unknown" or not mask & 4))
    if _possible_dry_crossing(surfaces, arcs, (ROUTE42, reef.route42_near.land), reach_targets):
        raise ValueError("As ligações autorais de Mt. Mortar não podem contornar o Surf da Rota 42")
    for role in (MAHOGANY, R43, LAKE):
        dry = {p for p in landmarks[role] if surfaces[role][p][0] == "dry"}
        if not dry <= _graph(surfaces[role], min(dry), {"dry"}, used[role]):
            raise ValueError("A chegada física não se conecta à volta por terra: " + role)

    output = {role: deepcopy(maps[role]) for role in {ROUTE42, *CAVES}}
    for name, mouth in sorted(mortar_mouths.items()):
        for a, here, b, there in ((ROUTE42, mouth.route, MORTAR, mouth.cave),
                                  (MORTAR, mouth.cave, ROUTE42, mouth.route)):
            mid = IDS[b][1]
            add_event(output[a], PREFIX + f"{name}_TO_{mid}", here.trigger, _warp(mid, there.landing, there.facing))
    for (a, b), (left, right) in cave_stairs.items():
        for role, here, dest, there in ((a, left, b, right), (b, right, a, left)):
            mid = IDS[dest][1]
            add_event(output[role], PREFIX + f"STAIRS_{mid}", here.trigger, _warp(mid, there.landing, there.facing))
    theater = ecruteak_plan["pending_runtime_conditions"]["route42_theater_scope"]
    if (not isinstance(theater, (tuple, list)) or len(theater) != 2 or theater[0] != r42
            or type(theater[1]) is not int or theater[1] in staged_ids):
        raise ValueError("Preserve o Teatro autenticado no escopo de Surf da Rota 42")
    return {"maps": {IDS[key][1]: room for key, room in output.items()}, "files": files,
            "logical_ids": {key: value[1] for key, value in IDS.items()}, "uses_native_route_and_lake_surf": True,
            "reviewed_lake_water_anchor": reef.lake_water_anchor,
            "preserved_existing_ids": (IDS[MAHOGANY][1], IDS[R43][1], IDS[LAKE][1]),
            "required_runtime": ("RegionalPolicy.rb", "JohtoDanceTheater.rb"),
            "pending_lake_surf_registration": {"method": "BlueRegionalPolicy.register_johto_lake_surf",
                                                "lake_map": IDS[LAKE][1], "theater_map": theater[1]},
            "no_story_or_battles": True, "ready": False}
