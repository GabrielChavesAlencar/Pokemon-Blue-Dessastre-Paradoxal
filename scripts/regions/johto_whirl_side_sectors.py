"""Optional dry side sectors off the existing 1F/B1F/B2F Whirl corridors.

Topology fact references at pret/pokeheartgold 1bb969ba758933a0bc319bbf4017ea0a2ffda588:
src/data/map_headers.h and zone_event/{092_W41,118_D40R0101,228_D40R0102,
229_D40R0104}.json. Only four coast mouths and the adjacent internal floors
are relevant here; there is no cartridge geometry, art, script or asset.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from johto_authored_well import _warp
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, _graph, _surface
from johto_whirl_island_guard import HM, _effect_event, _event, _exact_transfer
from johto_whirl_island_paths import B1, B2, B3, FIRST, IDS, PREFIX as BASE, REQUIRED_PAIR, ROUTE41, SIDES
from server.ruby_marshal import text

PREFIX = "JH_J19_WHIRL_SECTOR_"
FLOORS = frozenset((FIRST, B1, B2))
R41 = IDS[ROUTE41][1]
LEVELS = {IDS[s][1]: s for s in FLOORS}
ALL_CAVE_IDS = {*LEVELS, IDS[B3][1]}


@dataclass(frozen=True)
class Branch:
    key: str
    origin: str
    door: Endpoint
    floor: str
    chamber: Endpoint
    anchor: tuple[int, int]


@dataclass(frozen=True)
class Review:
    branches: tuple[Branch, ...]
    dry_tags: frozenset[int]
    surf_tags: frozenset[int]


def _has_script(event, content):
    commands = event.attrs["@pages"][0].attrs["@list"]
    return ([cmd.attrs.get("@code") for cmd in commands] == [355, 0]
            and commands[0].attrs.get("@parameters") == [content.encode("ascii")])


def _route_proof(sealed, field, guard):
    if (sealed.get("logical_ids") != {key: value[1] for key, value in IDS.items()}
            or sealed.get("boarding_enabled") is not False
            or sealed.get("legendary_enabled") is not False or set(sealed.get("sealed_routes", {})) != SIDES
            or field.get("native_whirlpool_field_source") != "JOHTO_J14_WHIRLPOOL_ROUTE41_V1"
            or guard.get("inward_only") is not True or guard.get("legendary_enabled") is not False
            or guard.get("requires_authoritative_coastal_history") is not True
            or any(plan.get("ready") is not False for plan in (sealed, field, guard))):
        raise ValueError("Preserve o caminho original da costa e as quatro guardas J14")
    fp = field.get("pending_registration", {})
    gp = guard.get("pending_inert_registration", {})
    if (fp.get("method") != "BlueJohtoWhirlpoolField.register"
            or gp.get("method") != "BlueJohtoWhirlIslandGuard.register" or fp.get("hm") not in HM
            or fp.get("hm") != gp.get("hm") or set(fp.get("obstacles", {})) != SIDES
            or set(gp.get("mouths", {})) != SIDES):
        raise ValueError("A montagem precisa comprovar o Whirlpool nativo já previsto, sem ativá-lo")
    coast = guard["maps"][R41]
    old_field = field["maps"][R41]
    first = sealed["maps"][IDS[FIRST][1]]
    starts, returns = set(), set()
    for side in sorted(SIDES):
        gate_id, effect_id, arrival, escape, away = gp["mouths"][side]
        pinned = sealed["sealed_routes"][side]
        gate = _event(coast, BASE + side + "_SEALED", gate_id)
        effect = _effect_event(coast, side)
        field_effect = _effect_event(old_field, side)
        obs = fp["obstacles"][side]
        if (len(arrival) != 4 or len(escape) != 4 or len(away) != 2 or
                arrival[0] != IDS[FIRST][1] or escape[0] != R41
                or gate_id != pinned["sealed_event_id"] or tuple(arrival) != tuple(pinned["future_inbound"])
                or tuple(escape) != tuple(pinned["native_escape"])
                or effect_id != effect.attrs["@id"] or effect_id != field_effect.attrs["@id"]
                or len(obs) != 5 or obs[0] != effect_id
                or (effect.attrs["@x"], effect.attrs["@y"]) != tuple(obs[1])
                or (field_effect.attrs["@x"], field_effect.attrs["@y"]) != tuple(obs[1])
                or not _has_script(gate, f"BlueJohtoWhirlIslandGuard.enter({R41},:{side},{gate_id})")
                or not _has_script(effect, f"BlueJohtoWhirlpoolField.interact({R41},:{side},{effect_id})")
                or _exact_transfer(first, BASE + side + "_EXIT", tuple(escape)) != tuple(away)):
            raise ValueError("Não substituir a boca, efeito ou retorno de Whirl Islands: " + side)
        starts.add(tuple(arrival[1:3]))
        returns.add(tuple(away))
    if len(starts) != 4 or len(returns) != 4 or starts & returns:
        raise ValueError("As quatro bocas precisam de quatro chegadas e quatro retornos distintos")
    return starts, returns


def _reject_edges(pbs):
    if len({path.casefold() for path in pbs}) != len(pbs):
        raise ValueError("PBS efetivo ambíguo")
    for path, payload in pbs.items():
        if not CONNECTION.fullmatch(path):
            continue
        for raw in payload.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            cells = [cell.strip() for cell in line.split(",")]
            if len(cells) != 6 or not cells[0].isdecimal() or not cells[3].isdecimal():
                raise ValueError("Borda nativa não pôde ser lida")
            if {int(cells[0]), int(cells[3])} & ALL_CAVE_IDS:
                raise ValueError("Uma borda efetiva chega à ilha fora das bocas anteriores")


def _old_paths(rooms, starts, outer_returns, sealed):
    positions, gates, spawns = ({s: set() for s in FLOORS} for _ in range(3))
    spawns[FIRST].update(starts)
    # B3 remains unchanged; its existing legacy-only landing must retain
    # the exact same B2 egress options as before.
    b3 = sealed["maps"][IDS[B3][1]]
    esc = _event(b3, BASE + "ESCAPE_ONLY")
    args = esc.attrs["@pages"][0].attrs["@list"][0].attrs.get("@parameters", ())
    if len(args) != 6 or args[:2] != [0, IDS[B2][1]]:
        raise ValueError("Preserve a saída legada prévia do B3")
    _exact_transfer(b3, BASE + "ESCAPE_ONLY", tuple(args[1:5]))
    spawns[B2].add(tuple(args[2:4]))
    for role, room in rooms.items():
        for eid, event in _attrs(room)["@events"].items():
            props = event.attrs
            name = text(props["@name"])
            at = props["@x"], props["@y"]
            if (type(eid) is not int or eid <= 0 or eid != props["@id"] or at in positions[role]
                    or name.startswith(PREFIX) or "LUGIA" in name.upper()):
                raise ValueError("Evento efetivo não pertence à camada provisória das ilhas")
            positions[role].add(at)
            for page in props["@pages"]:
                for op in page.attrs["@list"]:
                    if op.attrs.get("@code") != 201:
                        continue
                    data = op.attrs.get("@parameters", ())
                    if not name.startswith(BASE) or len(data) != 6 or data[0] != 0:
                        raise ValueError("Existe uma transferência não assinada no trajeto anterior")
                    if _exact_transfer(room, name, tuple(data[1:5])) != at or at in gates[role]:
                        raise ValueError("Porta anterior não é incondicional ou está duplicada")
                    gates[role].add(at)
                    if role == FIRST and at in outer_returns and data[1] == R41:
                        continue
                    target = LEVELS.get(data[1])
                    if (role, target) not in REQUIRED_PAIR and (target, role) not in REQUIRED_PAIR:
                        raise ValueError("A camada anterior não pode ligar a um setor profundo ou externo")
                    spawns[target].add(tuple(data[2:4]))
    if not all(gates.values()) or not all(spawns.values()):
        raise ValueError("Não completar um corredor anterior incompleto com ramal opcional")
    return positions, gates, spawns


def _touch(surface, walk, point):
    x, y = point
    return any((x - dx, y - dy) in walk and not surface[(x - dx, y - dy)][1] & out
               and not surface[point][1] & back for dx, dy, out, back in DIRECTIONS)


def _safe_leaf(room, component):
    # Don't introduce access to an authored actor/script even by addressing
    # it from a neighboring tile; keep truly quiet side chambers only.
    halo = component | {(x + dx, y + dy) for x, y in component for dx, dy, _, _ in DIRECTIONS}
    if any((e.attrs["@x"], e.attrs["@y"]) in halo for e in _attrs(room)["@events"].values()):
        raise ValueError("A câmara não pode introduzir acesso a eventos anteriores")


def build(*, sealed: dict, field: dict | None, guard: dict | None, native_tilesets: list,
          effective_pbs: dict[str, bytes], review: Review | None) -> dict:
    """Pure staging: only interior map copies, not J14 registration or activation."""
    if review is None or field is None or guard is None:
        return {"status": "SEALED_PENDING_WHIRL_SECTORS_REVIEW", "maps": {}, "files": {}, "ready": False}
    if (not isinstance(review, Review) or not 1 <= len(review.branches) <= 4
            or not review.dry_tags or not review.surf_tags or not review.surf_tags <= {6, 7}
            or review.dry_tags & {6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags | review.surf_tags)):
        raise ValueError("Forneça pisos, água e um pequeno conjunto de ramais revisados")
    starts, exits = _route_proof(sealed, field, guard)
    _reject_edges(effective_pbs)
    rooms = {role: sealed["maps"][IDS[role][1]] for role in FLOORS}
    used, old_gates, old_spawns = _old_paths(rooms, starts, exits, sealed)
    surface = {k: _surface(room, native_tilesets, review.surf_tags, review.dry_tags)
               for k, room in rooms.items()}
    reserved = {s: set(used[s]) | old_spawns[s] for s in FLOORS}
    pads = {s: set() for s in FLOORS}
    known = set()
    for item in review.branches:
        if (not isinstance(item, Branch) or (item.origin, item.floor) not in REQUIRED_PAIR
                or not isinstance(item.key, str) or not 1 <= len(item.key) <= 12
                or not item.key.isascii() or not item.key.isalnum() or item.key.upper() in known):
            raise ValueError("Ramais devem descer a somente um piso adjacente e possuir nome distinto")
        known.add(item.key.upper())
        for role, end, marks in ((item.origin, item.door, ()), (item.floor, item.chamber, (item.anchor,))):
            if not isinstance(end, Endpoint) or end.facing not in (2, 4, 6, 8):
                raise ValueError("Uma escada precisa de chegada e volta confirmadas")
            for point in (end.landing, end.trigger, *marks):
                _floor(rooms[role], native_tilesets, point)
                if point in reserved[role] or surface[role].get(point, ("unknown",))[0] != "dry":
                    raise ValueError("Uma posição nova não pode mover evento, chegada anterior ou piso especial")
                reserved[role].add(point)
            pads[role].add(end.trigger)
    base_components = {s: [] for s in FLOORS}
    for role, arrivals in old_spawns.items():
        tiles = surface[role]
        if any(tiles.get(p, ("unknown",))[0] != "dry" for p in old_gates[role]):
            raise ValueError("Portas e saídas originais exigem uma base seca já revisada")
        for at in arrivals:
            if tiles.get(at, ("unknown",))[0] != "dry" or at in used[role]:
                raise ValueError("Uma chegada anterior precisa continuar em piso seco livre")
            before = _graph(tiles, at, {"dry"}, used[role])
            after = _graph(tiles, at, {"dry"}, used[role] | pads[role])
            original_exits = {p for p in old_gates[role] if _touch(tiles, before, p)}
            if not original_exits or any(not _touch(tiles, after, p) for p in original_exits):
                raise ValueError("Uma escada opcional bloqueia uma volta já existente")
            base_components[role].append(after)
    leaves = {s: set() for s in FLOORS}
    for item in review.branches:
        source, dest = item.origin, item.floor
        if not any(item.door.landing in component and _touch(surface[source], component, item.door.trigger)
                   for component in base_components[source]):
            raise ValueError("A descida precisa começar e devolver ao corredor físico já servido")
        tiles = surface[dest]
        walk = _graph(tiles, item.chamber.landing, {"dry"}, used[dest] | pads[dest])
        if item.anchor not in walk or not _touch(tiles, walk, item.chamber.trigger):
            raise ValueError("A câmara só pode usar uma escada incondicional e acessível para sair")
        # Ignore obstacles and unknown masks for possible leakage into the
        # old corridor, adjoining branches or unintended floors.
        possible = _graph(tiles, item.chamber.landing, {"dry", "water", "unknown"}, exact=False)
        if (possible & (old_spawns[dest] | old_gates[dest] | leaves[dest] |
                       (pads[dest] - {item.chamber.trigger}))
                or any(_touch(tiles, possible, p) for p in
                       old_gates[dest] | (pads[dest] - {item.chamber.trigger}))):
            raise ValueError("O setor pode furar o corredor anterior, outra saída ou uma restrição J14")
        _safe_leaf(rooms[dest], possible)
        leaves[dest].update(possible)
    changed = {role for item in review.branches for role in (item.origin, item.floor)}
    output = {role: deepcopy(rooms[role]) for role in changed}
    for item in review.branches:
        for role, here, target, there, label in (
                (item.origin, item.door, item.floor, item.chamber, "_DOWN"),
                (item.floor, item.chamber, item.origin, item.door, "_RETURN")):
            add_event(output[role], PREFIX + item.key.upper() + label, here.trigger,
                      _warp(IDS[target][1], there.landing, there.facing))
    return {"status": "SOURCE_ONLY_WHIRL_SECTORS_NOT_INSTALLED", "ready": False,
            "maps": {IDS[role][1]: room for role, room in output.items()}, "files": {},
            "preserves_j14_without_rebinding": True, "no_new_exterior_routes_or_deep_access": True}
