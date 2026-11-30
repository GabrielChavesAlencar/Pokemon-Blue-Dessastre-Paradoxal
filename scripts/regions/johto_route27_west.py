"""Read-only J18 west approach using an independently approved native seam."""
from __future__ import annotations

from dataclasses import dataclass

from johto_authored_well import PROTECTED
from johto_coastal_surf import STEP
from johto_jasmine_residence import _map_event
from johto_national_park import _attrs, _floor
from johto_olivine_approach import CONNECTION, SOURCE
from johto_route42_surf import DIRECTIONS, Shore, _graph, _shore, _surface
from johto_tohjo_falls import PREFIX as TOHJO, ROUTE

TOWN = "JOHTO_NEW_BARK_TOWN"
SOURCE_PAIR = (79, "East", 0, 99, "West", 0)
LEGACY_TOWN = 600


@dataclass(frozen=True)
class EdgeReview:
    town_shore: Shore
    route_shore: Shore
    # Actual aligned rail cells that can be surfed in both directions.
    pairs: tuple[tuple[tuple[int, int], tuple[int, int]], ...]
    town_walk_anchors: tuple[tuple[int, int], ...]
    route_walk_anchors: tuple[tuple[int, int], ...]
    dry_tags: frozenset[int]
    surf_tags: frozenset[int]


def _canonical(a):
    rev = a[3:] + a[:3]
    return min(a, rev)


def _raw_reference(meta):
    if (meta.get("schema"), meta.get("region"), meta.get("source_archive_sha256")) != (1, "JOHTO", SOURCE):
        raise ValueError("Forneça o registro pinado do pacote Johto v1")
    columns = ("from_id", "from_edge", "from_offset", "to_id", "to_edge", "to_offset")
    rows = [tuple(row.get(k) for k in columns) for row in meta.get("connections", ())]
    if sum(row in (SOURCE_PAIR, SOURCE_PAIR[3:] + SOURCE_PAIR[:3]) for row in rows) != 1:
        raise ValueError("A borda existente não corresponde à referência")


def _existing_edges(pbs, town, route):
    wanted = (town, "East", 0, route, "West", 0)
    count = 0
    if len({name.casefold() for name in pbs}) != len(pbs):
        raise ValueError("Coleção efetiva PBS ambígua")
    for name, data in pbs.items():
        if not CONNECTION.fullmatch(name):
            continue
        for row in data.decode("utf-8-sig").splitlines():
            line = row.partition("#")[0].strip()
            if not line:
                continue
            col = [s.strip() for s in line.split(",")]
            if (len(col) != 6 or not all(col[j].isdecimal() for j in (0, 3))
                    or col[1] not in STEP or col[4] not in STEP):
                raise ValueError("Há borda efetiva ambígua")
            positions = {(int(col[0]), col[1]), (int(col[3]), col[4])}
            if not (positions & {(town, "East"), (route, "West")} or any(mid == route for mid, _ in positions)):
                continue
            try:
                encoded = (int(col[0]), col[1], int(col[2]), int(col[3]), col[4], int(col[5]))
            except ValueError as exc:
                raise ValueError("Offset efetivo não comprovado") from exc
            if _canonical(encoded) != _canonical(wanted):
                raise ValueError("Borda paralela de R27 exige revisão; não abra R26 ou mexa em R29")
            count += 1
    return count == 1


def _used(room):
    return {(ev.attrs["@x"], ev.attrs["@y"]) for ev in _attrs(room)["@events"].values()}


def _walk(room, surface, tilesets, start, anchors, occupied):
    if not anchors or not isinstance(anchors, tuple) or len(set(anchors)) != len(anchors):
        raise ValueError("Preserve as âncoras revisadas e toda a caminhada até a saída")
    for p in (start, *anchors):
        _floor(room, tilesets, p)
        if p in occupied or surface.get(p, ("unknown",))[0] != "dry":
            raise ValueError("Ponto de ida/volta não é solo seco livre")
    live = _graph(surface, start, {"dry"}, occupied)
    if not set(anchors) <= live:
        raise ValueError("Não existe trilha de terra comprovada para as saídas anteriores")
    return live


def _witnesses(review, left, right, used, sizes):
    # In the reviewed effective seam both offsets are zero. Inspect all
    # overlapping rows, not only handpicked representatives.
    only = set()
    for y in range(min(sizes[0][1], sizes[1][1])):
        a, b = (sizes[0][0] - 1, y), (0, y)
        if a not in left or b not in right:
            continue
        ka, pa = left[a]
        kb, pb = right[b]
        pa = 0 if ka == "unknown" and pa != 15 else pa
        pb = 0 if kb == "unknown" and pb != 15 else pb
        if pa & 4 or pb & 2:   # native East (4) and West (2) passage bits
            continue
        if (ka, kb) != ("water", "water") or a in used[0] or b in used[1]:
            raise ValueError("Há um atalho seco, misto ou incerto nessa borda")
        only.add((a, b))
    if not only or len(set(review.pairs)) != len(review.pairs) or only != set(review.pairs):
        raise ValueError("Todos os pontos surfáveis, ida e volta, precisam de revisão explícita")
    return sorted(only)


def prepare(*, tohjo: dict, source_rows: list[dict], registry: dict[str, int], town_geometry,
            native_tilesets: list, effective_pbs: dict[str, bytes], source_graph: dict,
            review: EdgeReview | None) -> dict:
    """Produce no map replacement, PBS or switch. Missing review stays sealed."""
    sealed = {"status": "SEALED_PENDING_NATIVE_SHORE_REVIEW", "ready": False, "files": {}, "maps": {}}
    if review is None:
        return sealed
    if (not isinstance(review, EdgeReview) or set(registry) != {TOWN, ROUTE}
            or tohjo.get("ready") is not False or tohjo.get("leaves_new_bark_route26_and_guardian_unchanged") is not True
            or tohjo["pending_registration"]["method"] != "BlueJohtoTohjoFalls.register"):
        raise ValueError("Exige a montagem anterior de Tohjo e as identidades revisadas")
    town, route = registry[TOWN], registry[ROUTE]
    if (type(town) is not int or type(route) is not int or not all(1 <= i <= 999 for i in (town, route))
            or town == route or route in PROTECTED or (town in PROTECTED and town != LEGACY_TOWN)
            or tohjo["logical_ids"].get(ROUTE) != route):
        raise ValueError("Não atribua números ou reutilize o espaço protegido de Kanto")
    entries = [(row.get("symbol"), row.get("source_id"), row.get("destination_id"))
               for row in source_rows if row.get("symbol") in {TOWN, ROUTE}]
    if len(entries) != 2 or set(entries) != {(TOWN, 79, town), (ROUTE, 99, route)}:
        raise ValueError("A identidade de origem v1 das duas áreas precisa ser inequívoca")
    if (not review.surf_tags or not review.surf_tags <= {6, 7} or not review.dry_tags
            or review.dry_tags & {6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.surf_tags | review.dry_tags)):
        raise ValueError("Use água Surf comum e solo seco efetivamente aprovados")
    if not isinstance(review.pairs, tuple) or not review.pairs or not all(
            isinstance(shore, Shore) for shore in (review.town_shore, review.route_shore)):
        raise ValueError("A travessia requer margens e pares de costa revisados")
    _raw_reference(source_graph)
    if not _existing_edges(effective_pbs, town, route):
        return sealed  # no synthesis of the connection from the raw table
    room = tohjo["maps"][route]
    travel = tohjo["pending_registration"]["links"][0]
    entry = _map_event(room, TOHJO + "GO0").attrs
    target = (entry["@x"], entry["@y"])
    if entry["@id"] != travel[1] or travel[0] != route or list(target) != travel[2]:
        raise ValueError("Preserve a entrada de Tohjo já programada")
    used = (_used(town_geometry), _used(room))
    surfaces = tuple(_surface(r, native_tilesets, review.surf_tags, review.dry_tags) for r in (town_geometry, room))
    sizes = tuple((_attrs(r)["@width"], _attrs(r)["@height"]) for r in (town_geometry, room))
    for native, surf, occupied, shore, anchors in zip(
            (town_geometry, room), surfaces, used, (review.town_shore, review.route_shore),
            (review.town_walk_anchors, review.route_walk_anchors)):
        _shore(surf, shore, occupied)
        if native is room:
            walk = _walk(native, surf, native_tilesets, shore.land, anchors, occupied)
            if surf.get(target, ("unknown",))[0] != "dry" or not any(
                    (target[0] - dx, target[1] - dy) in walk and
                    not surf[target][1] & back and not surf[(target[0] - dx, target[1] - dy)][1] & out
                    for dx, dy, out, back in DIRECTIONS):
                raise ValueError("A margem leste não alcança Tohjo a pé")
        else:
            _walk(native, surf, native_tilesets, shore.land, anchors, occupied)
    matches = _witnesses(review, *surfaces, used, sizes)
    for i, shore in enumerate((review.town_shore, review.route_shore)):
        water = _graph(surfaces[i], shore.water, {"water"}, used[i])
        if any(pair[i] not in water for pair in matches):
            raise ValueError("Alguma borda não tem acesso/retorno pela margem Surf revisada")
    rows = [[left[1], right[1]] for left, right in matches]
    return {"status": "NATIVE_WEST_SEAM_PROOF_ONLY_NOT_INSTALLED", "ready": False, "files": {}, "maps": {},
            "pending_registration": {"method": "BlueJohtoRoute27West.register", "town": town, "route": route,
                                     "town_width": sizes[0][0], "rows": rows,
                                     "west": [list(review.town_shore.land), list(review.town_shore.water)],
                                     "east": [list(review.route_shore.water), list(review.route_shore.land)],
                                     "tohjo": [entry["@id"], list(target)]},
            "no_terrain_change_or_map_connection": True, "global_johto_guardian_gate_untouched": True}
