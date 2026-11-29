"""Four sealed Whirl Islands entrances and reciprocal cave source links."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass

from build_johto_events import event_page
from johto_authored_well import ART_NAME, _warp
from johto_coastal_surf import IDS as COAST, PREFIX as COAST_EVENT, ROUTE41
from johto_ecruteak_approach import _named_commands
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, Shore, _graph, _shore, _surface
from server.ruby_marshal import text

FIRST = "JOHTO_WHIRL_ISLANDS"
B1 = "JOHTO_WHIRL_ISLANDS_B1F"
B2 = "JOHTO_WHIRL_ISLANDS_B2F"
B3 = "JOHTO_WHIRL_ISLANDS_B3F"
IDS = {ROUTE41: COAST[ROUTE41], FIRST: (123, 644), B1: (124, 645), B2: (125, 646), B3: (126, 647)}
SIDES = frozenset(("NW", "NE", "SW", "SE"))
CAVE = frozenset((FIRST, B1, B2, B3))
REQUIRED_PAIR = frozenset(((FIRST, B1), (B1, B2)))
PREFIX = "JH_J13_WHIRL_"


@dataclass(frozen=True)
class Mouth:
    # Positions on the approved existing Route 41 geography.
    seal_at: tuple[int, int]
    outside: Shore
    facing: int
    # Position pair within one of the already authored portions of 1F.
    inside: Endpoint


@dataclass(frozen=True)
class Stair:
    label: str
    first_role: str
    first: Endpoint
    next_role: str
    next: Endpoint


def _existing(maps, pbs):
    # Don't overwrite an existing user/plugin entrance or open a PBS bypass
    # before the explicit future Whirlpool guard. Such inputs need separate
    # reconciliation instead of removing their content here.
    island_ids = {IDS[role][1] for role in CAVE}
    for name, blob in pbs.items():
        if not CONNECTION.fullmatch(name):
            continue
        for raw in blob.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            a, _, _, b, _, _ = (part.strip() for part in line.split(","))
            if {int(a), int(b)} & island_ids:
                raise ValueError("Uma borda preexistente das ilhas exige revisão, sem apagá-la")
    used = {}
    for role, room in maps.items():
        seen = set()
        for evt in _attrs(room)["@events"].values():
            data = evt.attrs
            name = text(data["@name"])
            if name.startswith(PREFIX) or "LUGIA" in name.upper():
                raise ValueError("Mapa já possui entrada autoral ou evento reservado de lendário")
            for page in data["@pages"]:
                for command in page.attrs["@list"]:
                    attrs = command.attrs
                    args = attrs.get("@parameters", ())
                    if attrs.get("@code") == 201 and (not args or args[0] != 0 or args[1] in island_ids):
                        raise ValueError("Há transferência anterior ou ambígua para as ilhas")
                    if attrs.get("@code") in (355, 655) and args:
                        script = text(args[0]).upper()
                        if "LUGIA" in script or "WHIRL_ISLANDS_ENTRY" in script:
                            raise ValueError("Há um evento de acesso/chefe externo sem revisão")
                    # The source wholesaler cannot establish the species of a
                    # conditional native wild-battle event on these rooms.
                    if role in CAVE and attrs.get("@code") == 301:
                        raise ValueError("A ilha já contém uma batalha e não pode ser atribuída a este lote")
            seen.add((data["@x"], data["@y"]))
        used[role] = seen
    return used


def _node_reachable(surface, start, forbidden, targets):
    walk = _graph(surface, start, {"dry"}, forbidden | set(targets))
    reachable = set()
    for target in targets:
        # Watch the disallowed direction on the source/target tiles; no
        # need to assume the game's collision bypasses an event tile.
        mask = surface[target][1]
        for dx, dy, out, back in DIRECTIONS:
            neighbor = (target[0] - dx, target[1] - dy)
            if neighbor in walk and not mask & back and not surface[neighbor][1] & out:
                reachable.add(target)
                break
    return reachable


def _cave_walk(surfaces, used, root_starts, arcs, escape):
    starts = {landing for landing in root_starts.values()}
    starts.update(point for values in arcs.values() for point in values.values() if isinstance(point, tuple))
    starts.add(escape)
    connections = {}
    for node in starts:
        role, point = node
        reached = _node_reachable(surfaces[role], point, used[role], arcs[role])
        connections[node] = tuple(arcs[role][trigger] for trigger in reached)

    def follow(start):
        seen = {start}
        exits = set()
        queue = deque((start,))
        while queue:
            here = queue.popleft()
            for edge in connections[here]:
                if isinstance(edge, str):
                    exits.add(edge)
                elif edge not in seen:
                    seen.add(edge)
                    queue.append(edge)
        return seen, exits

    visited_roles = set()
    for side, node in root_starts.items():
        role, point = node
        own_trigger = next(door for door, target in arcs[role].items() if target == side)
        if own_trigger not in _node_reachable(surfaces[role], point, used[role], arcs[role]):
            raise ValueError("Cada entrada deve poder alcançar a própria saída sem passar por outro gatilho: " + side)
        reached, exits = follow(node)
        if not exits:
            raise ValueError("Uma ramificação pode encalhar sem retorno")
        visited_roles.update(role for role, _ in reached)
    if not {FIRST, B1, B2} <= visited_roles:
        raise ValueError("As escadas devem ligar de verdade os três andares exploráveis")
    # Every intermediate landing, including a legacy position in sealed B3,
    # can still reach at least one exterior exit without any badge or flag.
    if any(not follow(node)[1] for node in starts):
        raise ValueError("Há uma chegada de escada sem saída segura até a costa")


def build(*, stage_rows: list[dict], coastal_overlay: dict, cave_maps: dict,
          native_tilesets: list, effective_pbs: dict[str, bytes],
          entrances: dict[str, Mouth], stairs: tuple[Stair, ...],
          deep_barrier_at: tuple[int, int], legacy_deep_exit_at: tuple[int, int],
          legacy_deep_landing_b2: tuple[int, int], legacy_deep_facing: int,
          reviewed_deep_legacy_landings: tuple[tuple[int, int], ...],
          coast_safe_water: tuple[int, int], reviewed_water_tags: frozenset[int],
          reviewed_dry_tags: frozenset[int], seal_sprite: str,
          approved_character_names: frozenset[str]) -> dict:
    """Build actual outgoing event pages and a future-only list of entrances.

    Caller provides every native tile coordinate from the authorized maps.
    The only new pages on the coast are blocking notices, never a transfer.
    Emit no lead to B3 or legendary event/configuration; support only escape.
    """
    actual = {}
    for row in stage_rows:
        key = row.get("symbol")
        if key in IDS:
            if key in actual:
                raise ValueError("Símbolo Whirl duplicado")
            actual[key] = row.get("source_id"), row.get("destination_id")
    if actual != IDS or set(cave_maps) != CAVE or set(entrances) != SIDES:
        raise ValueError("Use as quatro identidades insulares físicas e as quatro saídas NW/NE/SW/SE")
    coast_id = IDS[ROUTE41][1]
    if (coastal_overlay.get("ready") is not False or coastal_overlay.get("native_crossing_only") is not True
            or coastal_overlay.get("logical_ids", {}).get(ROUTE41) != coast_id):
        raise ValueError("Preserve a Rota 41 costeira anterior")
    route = coastal_overlay["maps"][coast_id]
    swimmer = _named_commands(route, COAST_EVENT + ROUTE41, 355)
    if swimmer != [[f"BlueJohtoCoastalSurf.challenge({coast_id})".encode("ascii")]]:
        raise ValueError("Não substitua o nadador da rota")
    maps = {**cave_maps, ROUTE41: route}
    if (not reviewed_water_tags or not reviewed_dry_tags or 0 in reviewed_water_tags
            or reviewed_water_tags & reviewed_dry_tags
            or any(type(t) is not int or t < 0 for t in reviewed_water_tags | reviewed_dry_tags)):
        raise ValueError("Só valem tags revisadas de água livre e piso seco; nunca corrente/Whirlpool")
    if not isinstance(seal_sprite, str) or not ART_NAME.fullmatch(seal_sprite) or seal_sprite not in approved_character_names:
        raise ValueError("Use um sprite nativo aprovado para as quatro barreiras")
    used = _existing(maps, effective_pbs)
    surfaces = {role: _surface(room, native_tilesets, reviewed_water_tags, reviewed_dry_tags)
                for role, room in maps.items()}
    claimed = {role: set(points) for role, points in used.items()}

    def dry(role, point):
        _floor(maps[role], native_tilesets, point)
        if point in claimed[role] or surfaces[role].get(point, ("unknown",))[0] != "dry":
            raise ValueError("Ponto de saída/escada em conflito ou sem piso seco: " + role)
        claimed[role].add(point)

    def endpoint(role, item):
        if not isinstance(item, Endpoint) or item.facing not in (2, 4, 6, 8):
            raise ValueError("Forneça degraus, chegada e direção de retorno revisados")
        dry(role, item.trigger)
        dry(role, item.landing)

    if (not isinstance(coast_safe_water, tuple) or len(coast_safe_water) != 2
            or not all(type(v) is int for v in coast_safe_water)
            or coast_safe_water in claimed[ROUTE41]
            or surfaces[ROUTE41].get(coast_safe_water, ("unknown",))[0] != "water"):
        raise ValueError("O retorno exige uma testemunha na faixa navegável já revisada da Rota 41")
    shelters = {}
    arcs = {role: {} for role in CAVE}
    for side, gate in entrances.items():
        if not isinstance(gate, Mouth) or gate.facing not in (2, 4, 6, 8):
            raise ValueError("Cada boca precisa de margem exterior e eixo interior revisados")
        dry(ROUTE41, gate.seal_at)
        _shore(surfaces[ROUTE41], gate.outside, claimed[ROUTE41] | {coast_safe_water})
        dry(ROUTE41, gate.outside.land)
        claimed[ROUTE41].add(gate.outside.water)
        endpoint(FIRST, gate.inside)
        shelters[side] = FIRST, gate.inside.landing
        arcs[FIRST][gate.inside.trigger] = side
    all_seals = {entry.seal_at for entry in entrances.values()}
    coast_water = _graph(surfaces[ROUTE41], coast_safe_water, {"water"}, used[ROUTE41] | all_seals)
    for gate in entrances.values():
        if gate.outside.water not in coast_water:
            raise ValueError("Uma saída externa exigiria atravessar Whirlpool para escapar")
        dry_around = _graph(surfaces[ROUTE41], gate.outside.land, {"dry"},
                            used[ROUTE41] | (all_seals - {gate.seal_at}))
        if gate.seal_at not in dry_around:
            raise ValueError("A boca fechada não pertence à margem exterior escolhida")

    if not 2 <= len(stairs) <= 12:
        raise ValueError("Forneça um número limitado de escadas entre 1F, B1F e B2F")
    names, pairs = set(), set()
    for item in stairs:
        if (not isinstance(item, Stair) or (item.first_role, item.next_role) not in REQUIRED_PAIR
                or not isinstance(item.label, str) or not item.label.isascii()
                or not item.label.isalnum() or len(item.label) > 16 or item.label.upper() in names):
            raise ValueError("Escada autoral inválida ou duplicada; nenhum acesso a B3")
        names.add(item.label.upper())
        pairs.add((item.first_role, item.next_role))
        endpoint(item.first_role, item.first)
        endpoint(item.next_role, item.next)
        arcs[item.first_role][item.first.trigger] = (item.next_role, item.next.landing)
        arcs[item.next_role][item.next.trigger] = (item.first_role, item.first.landing)
    if pairs != REQUIRED_PAIR:
        raise ValueError("As escadas devem ligar 1F a B1F e B1F a B2F")
    dry(B2, deep_barrier_at)
    dry(B2, legacy_deep_landing_b2)
    dry(B3, legacy_deep_exit_at)
    if legacy_deep_facing not in (2, 4, 6, 8):
        raise ValueError("Escolha direção de saída nativa")
    arcs[B3][legacy_deep_exit_at] = (B2, legacy_deep_landing_b2)
    # Use reviewed legacy spawn/save points, not arbitrary scenic tiles
    # (e.g. priority-zero walls may still carry the native dry TerrainTag).
    # An empty tuple is allowed only when the reviewed package has no prior
    # landing in B3; the explicit escape event is still generated.
    for point in reviewed_deep_legacy_landings:
        dry(B3, point)
    deep_walk = _graph(surfaces[B3], legacy_deep_exit_at, {"dry"}, used[B3])
    if not set(reviewed_deep_legacy_landings) <= deep_walk:
        raise ValueError("Um ponto legado do B3 está isolado de sua única saída")
    used[B2] = used[B2] | {deep_barrier_at}
    _cave_walk(surfaces, used, shelters, arcs, (B2, legacy_deep_landing_b2))

    out = {key: deepcopy(room) for key, room in maps.items()}
    return_targets = {}
    for side, gate in sorted(entrances.items()):
        event = add_event(out[ROUTE41], PREFIX + side + "_SEALED", gate.seal_at, event_page(
            script=f"BlueJohtoWhirlSeals.closed({coast_id},:{side})", sprite=seal_sprite))
        add_event(out[FIRST], PREFIX + side + "_EXIT", gate.inside.trigger,
                  _warp(coast_id, gate.outside.land, gate.facing))
        return_targets[side] = {"sealed_event_id": event.attrs["@id"],
                                "future_inbound": (IDS[FIRST][1], *gate.inside.landing, gate.inside.facing),
                                "native_escape": (coast_id, *gate.outside.land, gate.facing)}
    for item in stairs:
        for role_here, here, role_there, there in (
                (item.first_role, item.first, item.next_role, item.next),
                (item.next_role, item.next, item.first_role, item.first)):
            mid = IDS[role_there][1]
            add_event(out[role_here], PREFIX + item.label.upper() + "_TO_" + str(mid), here.trigger,
                      _warp(mid, there.landing, there.facing))
    add_event(out[B2], PREFIX + "DEEP_CLOSED", deep_barrier_at, event_page(
        script=f"BlueJohtoWhirlSeals.deep({IDS[B2][1]})", sprite=seal_sprite))
    add_event(out[B3], PREFIX + "ESCAPE_ONLY", legacy_deep_exit_at,
              _warp(IDS[B2][1], legacy_deep_landing_b2, legacy_deep_facing))
    return {"maps": {IDS[role][1]: room for role, room in out.items()}, "files": {},
            "logical_ids": {role: pair[1] for role, pair in IDS.items()},
            "runtime": ("JohtoPilot.rb", "JohtoWhirlSeals.rb"),
            "sealed_routes": return_targets, "boarding_enabled": False,
            # The native CoastalReturn records the seam into R41 as an
            # itinerary step (out41), not the older route41_visited switch.
            # A later Whirlpool mount must bind authoritative real arrival;
            # this sealed builder reads/writes neither receipt or flag.
            "requires_future_whirlpool_binding": True, "legendary_enabled": False, "ready": False}
