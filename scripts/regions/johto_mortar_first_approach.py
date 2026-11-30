"""J19.3 standalone first approach to Mt. Mortar from the native Route 42.

HGSS fact sources, pret/pokeheartgold 1bb969ba758933a0bc319bbf4017ea0a2ffda588:
src/data/map_headers.h and files/fielddata/eventdata/zone_event/{041_R42,
116_D38R0101}.json. Three approach roles follow the project's J14 grouping
of entry points. No cartridge coordinates, assets, map IDs or events imported.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass

from johto_authored_well import _warp
from johto_ecruteak_approach import CITY, PINNED as ECRUTEAK
from johto_mahogany_corridor import B1, B2, IDS, MORTAR, MOUTHS, PREFIX as FULL, ROUTE42
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION
from johto_opening import add_event
from johto_radio_occupation import _transfer
from johto_route42_surf import DIRECTIONS, PREFIX as SURF, Shore, _graph, _shore, _surface
from server.ruby_marshal import text


PREFIX = "JH_J19_MORTAR_FIRST_"
R42 = IDS[ROUTE42][1]
FIRST = IDS[MORTAR][1]
CAVE_IDS = {IDS[role][1] for role in (MORTAR, B1, B2)}


@dataclass(frozen=True)
class Mouth:
    route: Endpoint
    cave: Endpoint
    # A deliberately reviewed, walkable destination inside the foyer.
    chamber_anchor: tuple[int, int]
    # Both names iff this pair is already unconditionally installed.
    native_in: str | None = None
    native_out: str | None = None


@dataclass(frozen=True)
class Review:
    mouths: dict[str, Mouth]
    near: Shore
    far: Shore
    dry_tags: frozenset[int]
    surf_tags: frozenset[int]


def _door(room, name, here, destination_map, there):
    matches = [e.attrs for e in _attrs(room)["@events"].values() if text(e.attrs.get("@name")) == name]
    if len(matches) != 1 or _transfer(room, name, destination_map) != (
            here.trigger, (*there.landing, there.facing)):
        raise ValueError("A porta existente diverge da boca revisada")
    actor = matches[0]
    commands = actor["@pages"][0].attrs["@list"]
    if [cmd.attrs.get("@code") for cmd in commands] != [201, 0]:
        raise ValueError("Uma boca existente precisa ser uma transferência direta e incondicional")
    return actor["@id"]


def _reject_cave_edges(effective_pbs):
    if len({path.casefold() for path in effective_pbs}) != len(effective_pbs):
        raise ValueError("O conjunto efetivo de conexões é ambíguo")
    for path, payload in effective_pbs.items():
        if not CONNECTION.fullmatch(path):
            continue
        for raw in payload.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            cells = [cell.strip() for cell in line.split(",")]
            if len(cells) != 6 or not cells[0].isdecimal() or not cells[3].isdecimal():
                raise ValueError("Uma borda efetiva não pôde ser lida")
            if CAVE_IDS & {int(cells[0]), int(cells[3])}:
                raise ValueError("Uma conexão exterior já chega à caverna; não sobrepor")


def _positions(room, cave, entitled):
    used = set()
    for eid, e in _attrs(room)["@events"].items():
        actor = e.attrs
        if type(eid) is not int or eid <= 0 or eid != actor["@id"]:
            raise ValueError("Um evento existente tem identidade não canônica")
        name = text(actor.get("@name"))
        if name.startswith((PREFIX, FULL)):
            raise ValueError("Não empilhar esta montagem sobre entradas já geradas")
        point = actor["@x"], actor["@y"]
        if point in used:
            raise ValueError("Eventos sobrepostos exigem revisão local")
        used.add(point)
        for page in actor["@pages"]:
            for cmd in page.attrs["@list"]:
                code = cmd.attrs.get("@code")
                args = cmd.attrs.get("@parameters", ())
                if code == 201:
                    direct = len(args) == 6 and args[0] == 0 and type(args[1]) is int
                    if (cave or not direct or args[1] in CAVE_IDS) and actor["@id"] not in entitled:
                        raise ValueError("Uma transferência efetiva não faz parte das bocas revisadas")
                if cave and code in (117, 355, 655):
                    raise ValueError("Trecho inicial contém um script/evento comum não revisado; não o executar")
    return used


def _approaches(surface, start, trigger, used):
    walk = _graph(surface, start, {"dry"}, used)
    x, y = trigger
    return walk, any(
        (x - dx, y - dy) in walk and not surface[(x - dx, y - dy)][1] & out
        and not surface[trigger][1] & back for dx, dy, out, back in DIRECTIONS
    )


def _potential(surface, start, types):
    # An ambiguous wall is not proof of separation: ignore unknown masks.
    return _graph(surface, start, types, exact=False)


def build(*, stage_rows: list[dict], route42, first_cave, native_tilesets: list,
          effective_pbs: dict[str, bytes], review: Review | None) -> dict:
    """Pure optional alternative to the full J14 Mortar overlay; never install it here."""
    if review is None:
        return {"status": "SEALED_PENDING_MORTAR_FIRST_REVIEW", "maps": {}, "files": {}, "ready": False}
    if (not isinstance(review, Review) or set(review.mouths) != MOUTHS
            or not review.dry_tags or not review.surf_tags or not review.surf_tags <= {6, 7}
            or review.dry_tags & {6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags | review.surf_tags)):
        raise ValueError("Informe três bocas e as classes de terra seca/Surf nativos revisados")
    identities = [(row.get("symbol"), (row.get("source_id"), row.get("destination_id")))
                  for row in stage_rows if row.get("symbol") in (ROUTE42, MORTAR)]
    if len(identities) != 2 or dict(identities) != {role: IDS[role] for role in (ROUTE42, MORTAR)}:
        raise ValueError("Use apenas as duas identidades nativas existentes do catálogo v1")
    _reject_cave_edges(effective_pbs)
    prior_return, _ = _transfer(route42, SURF + "RETURN", ECRUTEAK[CITY][1])
    entitled = {False: set(), True: set()}
    for mouth in review.mouths.values():
        if (not isinstance(mouth, Mouth)
                or any(not isinstance(end, Endpoint) or end.facing not in (2, 4, 6, 8)
                       for end in (mouth.route, mouth.cave))
                or (mouth.native_in is None) != (mouth.native_out is None)):
            raise ValueError("Cada boca precisa de ida e volta próprias, novas ou existentes em par")
        if mouth.native_in is not None:
            if (not isinstance(mouth.native_in, str) or not mouth.native_in
                    or not isinstance(mouth.native_out, str) or not mouth.native_out):
                raise ValueError("Identifique as duas portas originais pelo nome exato")
            for is_cave, room, name, here, dest, there in (
                    (False, route42, mouth.native_in, mouth.route, FIRST, mouth.cave),
                    (True, first_cave, mouth.native_out, mouth.cave, R42, mouth.route)):
                eid = _door(room, name, here, dest, there)
                if eid in entitled[is_cave]:
                    raise ValueError("A mesma porta original não pode ocupar duas bocas")
                entitled[is_cave].add(eid)
    route = _surface(route42, native_tilesets, review.surf_tags, review.dry_tags)
    cave = _surface(first_cave, native_tilesets, review.surf_tags, review.dry_tags)
    route_used = _positions(route42, False, entitled[False])
    cave_used = _positions(first_cave, True, entitled[True])
    route_triggers = {m.route.trigger for m in review.mouths.values()}
    cave_triggers = {m.cave.trigger for m in review.mouths.values()}
    for room, surface, get_marks, occupied in (
            (route42, route, lambda m: (m.route.trigger, m.route.landing), route_used),
            (first_cave, cave, lambda m: (m.cave.trigger, m.cave.landing, m.chamber_anchor), cave_used)):
        claimed = set()
        for m in review.mouths.values():
            for i, point in enumerate(get_marks(m)):
                _floor(room, native_tilesets, point)
                if (point in claimed or surface.get(point, ("unknown",))[0] != "dry"
                        or (point in occupied and not (i == 0 and m.native_in is not None))):
                    raise ValueError("A boca aproxima-se por piso seco e não desloca nenhum evento")
                claimed.add(point)
    if prior_return in route_triggers:
        raise ValueError("O retorno físico para Ecruteak precisa continuar com seu evento")
    _shore(route, review.near, route_used | route_triggers)
    _shore(route, review.far, route_used | route_triggers)
    water_route = _graph(route, review.near.water, {"water"}, route_used)
    if (len({review.near.land, review.near.water, review.far.land, review.far.water}) != 4
            or review.far.water not in water_route
            or review.far.land in _potential(route, review.near.land, {"dry", "unknown"})):
        raise ValueError("Preserve as duas margens e a travessia por Surf da Rota 42")
    dry_route = route_used | route_triggers
    if prior_return not in route or route[prior_return][0] != "dry" or not _approaches(
            route, review.near.land, prior_return, dry_route | {prior_return})[1]:
        raise ValueError("A margem próxima precisa manter a volta à entrada de Ecruteak")
    shores = {name: _graph(route, p.land, {"dry"}, dry_route)
              for name, p in (("WEST", review.near), ("EAST", review.far))}
    for side in ("WEST", "EAST"):
        if review.mouths[side].route.landing not in shores[side]:
            raise ValueError("A boca lateral precisa devolver o jogador à sua margem da Rota 42")
    for name, m in review.mouths.items():
        exterior, reachable = _approaches(route, m.route.landing, m.route.trigger, dry_route)
        if not reachable:
            raise ValueError("A chegada exterior não permite reentrar na mesma boca")
        if name == "CENTER" and not (
                exterior & (shores["WEST"] | shores["EAST"])
                or any(_adjoins_water(route, point, water_route) for point in exterior)):
            raise ValueError("A boca central precisa de uma volta nativa por terra ou à água já surfável")
        inside, outbound = _approaches(cave, m.cave.landing, m.cave.trigger, cave_used | cave_triggers)
        if not outbound or m.chamber_anchor not in inside:
            raise ValueError("O primeiro salão precisa ser explorável e permitir volta sem HM")
        # Cave paths must not bypass an exterior Surf barrier. Existing
        # scenery or events are not counted as guaranteed blockers here.
        possible = _potential(cave, m.cave.landing, {"dry", "water", "unknown"})
        for other in review.mouths.values():
            if (other.cave.trigger in possible or other.cave.landing in possible) and other.route.landing not in exterior:
                raise ValueError("O salão permitiria atravessar uma margem diferente sem o caminho da Rota 42")
    out = {R42: deepcopy(route42), FIRST: deepcopy(first_cave)}
    for name, m in sorted(review.mouths.items()):
        if m.native_in is not None:
            continue
        add_event(out[R42], PREFIX + name + "_IN", m.route.trigger,
                  _warp(FIRST, m.cave.landing, m.cave.facing))
        add_event(out[FIRST], PREFIX + name + "_OUT", m.cave.trigger,
                  _warp(R42, m.route.landing, m.route.facing))
    return {"status": "SOURCE_ONLY_MORTAR_FIRST_NOT_INSTALLED", "maps": out, "files": {}, "ready": False,
            "unchanged_native_returns": True, "no_depths_or_rewards": True}


def _adjoins_water(surface, point, water_route):
    for dx, dy, enter, exit_ in DIRECTIONS:
        water = point[0] + dx, point[1] + dy
        if water in water_route and not surface[point][1] & enter and not surface[water][1] & exit_:
            return True
    return False
