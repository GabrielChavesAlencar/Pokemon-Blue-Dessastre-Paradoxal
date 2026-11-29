"""Unmounted Ecruteak–Routes 38/39–Olivine source for the existing Johto maps."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from dataclasses import dataclass

from johto_authored_well import _warp
from johto_burned_tower import FOYER as TOWER_FOYER, PREFIX as TOWER
from johto_dance_theater import PREFIX as THEATER, SYMBOL as THEATER_ROOM
from johto_ecruteak_approach import CITY, PINNED as ARRIVAL, ROUTE37, _named_commands
from johto_ecruteak_composition import EVENT_CLASSES, REF, _map_path, _verify
from johto_morty_gym import PREFIX as GYM, SYMBOL as GYM_ROOM
from johto_national_park import Endpoint, _attrs, _floor
from johto_opening import add_event
from johto_route42_surf import PINNED as EASTERN, PREFIX as SURF, ROUTE42, _graph, _surface
from stage import serialize
from server.ruby_marshal import loads, text

ROUTE38 = "JOHTO_ROUTE_38"
ROUTE39 = "JOHTO_ROUTE_39"
OLIVINE = "JOHTO_OLIVINE_CITY"
PINNED = {CITY: ARRIVAL[CITY], ROUTE38: (118, 639), ROUTE39: (119, 640), OLIVINE: (85, 606)}
# Exact rows in data/regions/johto-v1-map-connections.json. Source v1
# contains no Ecruteak–R38 edge; only that link is separately authored.
SOURCE = "5d5697e9c3bf5db6ca7039d4af65697dd8b231f4b1305f14731e35ac324b6715"
EDGES = ((119, "North", 3, 118, "South", 0), (119, "South", 0, 85, "North", 0))
PREFIX = "JH_OLIVINE_APPROACH_"
CONNECTION = re.compile(r"PBS/map_connections(?:_[^/]+)?\.txt", re.I)
ENCOUNTER = re.compile(r"PBS/encounters(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[\s*(\d+)(?:\s*,[^\]]+)?\s*\]$")
CONNECTION_PATH = "PBS/map_connections_johto_olivine_approach.txt"
ENCOUNTER_PATH = "PBS/encounters_johto_olivine_approach.txt"
LAND = {
    ROUTE38: ((38, "RATTATA", 15, 17), (29, "MEOWTH", 15, 17),
              (23, "MAGNEMITE", 16, 18), (10, "FARFETCHD", 16, 18)),
    ROUTE39: ((32, "RATICATE", 16, 18), (28, "MAGNEMITE", 16, 18),
              (20, "MILTANK", 16, 18), (12, "TAUROS", 17, 19), (8, "SNUBBULL", 16, 18)),
}
STAGE_PATH = "Johto/approved-stage.json"
GRAPH_PATH = "data/regions/johto-v1-map-connections.json"
MAP_INFOS = "Data/MapInfos.rxdata"
TILESETS = "Data/Tilesets.rxdata"
ROUTE_SOURCE = (ROUTE38, ROUTE39, OLIVINE)
NATIVE_IDS = {src: dest for src, dest in PINNED.values()}


@dataclass(frozen=True)
class ReviewedInputs:
    registry_ref: str
    native_hashes: dict[str, str]
    effective_pbs_hashes: dict[str, str]
    staged_city_hash: str
    reviewed_dry_tags: frozenset[int]


def _canonical(row):
    reverse = row[3:] + row[:3]
    return min(row, reverse)


def _verify_graph(graph):
    keys = ("from_id", "from_edge", "from_offset", "to_id", "to_edge", "to_offset")
    rows = [tuple(item.get(key) for key in keys) for item in graph.get("connections", ())]
    if (graph.get("schema"), graph.get("region"), graph.get("source_archive_sha256")) != (1, "JOHTO", SOURCE):
        raise ValueError("Forneça o grafo-fonte Johto v1 revisado")
    for row in EDGES:
        if sum(item in (row, row[3:] + row[:3]) for item in rows) != 1:
            raise ValueError("A borda revisada não corresponde ao grafo Johto v1")
    if any({row[0], row[3]} == {PINNED[CITY][0], PINNED[ROUTE38][0]} for row in rows):
        raise ValueError("A ligação Ecruteak–Rota 38 ganhou borda nativa; revise a transição autoral")


def _physical_pbs(pbs, *, allow_owned=False):
    """Leave exact existing native rows in place; never substitute siblings."""
    existing = set()
    expected = {_canonical((NATIVE_IDS[a], sa, oa, NATIVE_IDS[b], sb, ob))
                for a, sa, oa, b, sb, ob in EDGES}
    ends = {(mid, side) for a, sa, _, b, sb, _ in expected for mid, side in ((a, sa), (b, sb))}
    pairs = {frozenset((a, b)) for a, _, _, b, _, _ in expected}
    bridge = {PINNED[CITY][1], PINNED[ROUTE38][1]}
    for path, blob in pbs.items():
        if not CONNECTION.fullmatch(path):
            continue
        owned = path.casefold() == CONNECTION_PATH.casefold()
        if owned and not allow_owned:
            raise ValueError("O arquivo de bordas deste lote já existe")
        for raw in blob.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            a, sa, oa, b, sb, ob = (piece.strip() for piece in line.split(","))
            mid, tid = int(a), int(b)
            through = {mid, tid}
            if through == bridge:
                raise ValueError("A ligação autoral duplicaria uma ligação anterior")
            if not ({(mid, sa), (tid, sb)} & ends or through in pairs):
                if owned:
                    raise ValueError("O arquivo autoral do corredor contém ligação de outro escopo")
                continue
            key = _canonical((mid, sa, int(oa), tid, sb, int(ob)))
            if key not in expected or key in existing:
                raise ValueError("Borda já ocupada ou duplicada; não substitua nem sobreponha: " + path)
            existing.add(key)
    lines = [f"{NATIVE_IDS[a]},{sa},{oa},{NATIVE_IDS[b]},{sb},{ob}"
             for a, sa, oa, b, sb, ob in EDGES
             if _canonical((NATIVE_IDS[a], sa, oa, NATIVE_IDS[b], sb, ob)) not in existing]
    return {CONNECTION_PATH: ("\n".join(lines) + "\n").encode("utf-8")} if lines else {}


def _encounters(pbs, registered_species, reuse_existing_routes):
    reuse_existing_routes = frozenset(reuse_existing_routes)
    if not reuse_existing_routes <= set(LAND):
        raise ValueError("Escolha reaproveitamento somente para Rotas 38/39")
    routes = {PINNED[s][1]: s for s in LAND}
    present = set()
    for path, blob in pbs.items():
        if not ENCOUNTER.fullmatch(path):
            continue
        if path.casefold() == ENCOUNTER_PATH.casefold():
            raise ValueError("O arquivo de encontros deste lote já existe")
        for raw in blob.decode("utf-8-sig").splitlines():
            match = HEADER.fullmatch(raw.partition("#")[0].strip())
            if match and (mid := int(match[1])) in routes:
                route = routes[mid]
                if route not in reuse_existing_routes:
                    raise ValueError("Já há encontros nessa rota; autorize reaproveitamento sem sobrescrita")
                present.add(route)
    if present != reuse_existing_routes:
        raise ValueError("A tabela de encontros a preservar não está no PBS efetivo")
    lines = ["# Encontros originais Blue; não reproduzem as taxas de outros jogos."]
    for route, rows in LAND.items():
        if route in present:
            continue
        needed = {name for _, name, _, _ in rows}
        if not needed <= registered_species:
            raise ValueError("Espécies ausentes para " + route + ": " + ", ".join(sorted(needed - registered_species)))
        lines += [f"[{PINNED[route][1]}]", "Land,21"]
        lines += [f"    {weight},{species},{lo},{hi}" for weight, species, lo, hi in rows]
    return {ENCOUNTER_PATH: ("\n".join(lines) + "\n").encode("utf-8")} if len(lines) > 1 else {}


def _city_links(city, roles):
    expected = {"JH_EC37_RETURN_SOUTH": ARRIVAL[ROUTE37][1],
                THEATER + "ENTER": roles.get(THEATER_ROOM),
                GYM + "ENTER": roles.get(GYM_ROOM),
                SURF + "ENTER": EASTERN[ROUTE42][1]}
    for name, mid in expected.items():
        commands = _named_commands(city, name, 201)
        if type(mid) is not int or len(commands) != 1 or commands[0][:2] != [0, mid]:
            raise ValueError("Preserve a ligação existente de Ecruteak: " + name)
    foyer = roles.get(TOWER_FOYER)
    tower = _named_commands(city, TOWER + "ENTER", 355)
    mid = PINNED[CITY][1]
    if (type(foyer) is not int or len(tower) != 1 or len(tower[0]) != 1
            or not re.fullmatch(rf"BlueJohtoBurnedTower\.enter\({mid},{foyer},\d+,\d+,[2468]\)", text(tower[0][0]))):
        raise ValueError("Preserve a entrada com roteiro da Torre Queimada")


def _occupied(room):
    points = set()
    for event in _attrs(room)["@events"].values():
        attrs = event.attrs
        if text(attrs["@name"]).startswith(PREFIX):
            raise ValueError("Este corredor já foi inserido")
        points.add((attrs["@x"], attrs["@y"]))
    return points


def _native_border(room, side, point):
    data = _attrs(room)
    if (side == "North" and point[1] != 0) or (side == "South" and point[1] != data["@height"] - 1):
        raise ValueError("O ponto revisado não está na borda nativa prevista")


def compose(*, review: ReviewedInputs, source_files: dict[str, bytes], effective_pbs: dict[str, bytes],
            ecruteak_plan: dict, city_endpoint: Endpoint, r38_endpoint: Endpoint,
            border_points: dict[tuple[str, str], tuple[int, int]],
            registered_species: frozenset[str], reuse_existing_routes: frozenset[str] = frozenset()) -> dict:
    """Return pending source bytes only; never mount routes or write previews.

    The four border witnesses are concrete reviewed cells from the native
    geometry, with pairs aligned by the two fixed source offsets. This source
    checks that they are dry and walk-connected on each map; the review must
    still check engine offset alignment, permissions and return routes later.
    """
    if not isinstance(review, ReviewedInputs) or not isinstance(review.registry_ref, str) or not REF.fullmatch(review.registry_ref):
        raise ValueError("É necessária uma revisão do registro central")
    expected_sources = {GRAPH_PATH, STAGE_PATH, MAP_INFOS, TILESETS,
                        *(_map_path(PINNED[s][1]) for s in ROUTE_SOURCE)}
    if set(source_files) != expected_sources:
        raise ValueError("Informe somente os mapas nativos requeridos e seus catálogos")
    if len({p.casefold() for p in effective_pbs}) != len(effective_pbs):
        raise ValueError("Há nomes PBS iguais sem distinção de maiúsculas")
    _verify("Fonte nativa", source_files, review.native_hashes)
    _verify("PBS efetivo", effective_pbs, review.effective_pbs_hashes)
    city_id = PINNED[CITY][1]
    if (ecruteak_plan.get("registry_ref") != review.registry_ref or ecruteak_plan.get("ready") is not False
            or ecruteak_plan.get("status") != "SOURCE_OVERLAY_STAGED_IN_MEMORY_NOT_INSTALLED"):
        raise ValueError("Use somente o plano Ecruteak não instalado e fixado nesta revisão")
    city_blob = ecruteak_plan["pending_files"][_map_path(city_id)]
    _verify("Ecruteak montada em fonte", {city_id: city_blob}, {city_id: review.staged_city_hash})
    stage = json.loads(source_files[STAGE_PATH].decode("utf-8-sig"))
    found = {}
    for row in stage["maps"]:
        if (symbol := row.get("symbol")) in PINNED:
            if symbol in found:
                raise ValueError("Identidade Johto duplicada")
            found[symbol] = row.get("source_id"), row.get("destination_id")
    if found != PINNED:
        raise ValueError("O corredor deve usar as quatro identidades já registradas")
    _verify_graph(json.loads(source_files[GRAPH_PATH].decode("utf-8-sig")))
    infos, tilesets = (loads(source_files[path]) for path in (MAP_INFOS, TILESETS))
    if not isinstance(infos, dict) or not set(NATIVE_IDS.values()) <= set(infos) or not isinstance(tilesets, list):
        raise ValueError("Não é permitido criar/inferir MapIDs no corredor")
    if not review.reviewed_dry_tags or any(type(tag) is not int or tag < 0 for tag in review.reviewed_dry_tags):
        raise ValueError("Informe os TerrainTags nativos de piso seco")
    maps = {symbol: loads(source_files[_map_path(PINNED[symbol][1])]) for symbol in ROUTE_SOURCE}
    maps[CITY] = loads(city_blob)
    _city_links(maps[CITY], ecruteak_plan["reviewed_map_roles"])
    points = {ROUTE38: ("South",), ROUTE39: ("North", "South"), OLIVINE: ("North",)}
    if set(border_points) != {(s, side) for s, sides in points.items() for side in sides}:
        raise ValueError("Informe os quatro pontos revisados de caminhada nas bordas")
    endpoints = {CITY: city_endpoint, ROUTE38: r38_endpoint}
    for symbol, room in maps.items():
        occupied = _occupied(room)
        landmarks = []
        if symbol in endpoints:
            endpoint = endpoints[symbol]
            if not isinstance(endpoint, Endpoint) or endpoint.facing not in (2, 4, 6, 8):
                raise ValueError("Informe extremos do enlace reparado, inclusive direção de retorno")
            landmarks.extend((endpoint.trigger, endpoint.landing))
        for side in points.get(symbol, ()):
            mark = border_points[symbol, side]
            _floor(room, tilesets, mark)
            _native_border(room, side, mark)
            landmarks.append(mark)
        if len(set(landmarks)) != len(landmarks) or occupied.intersection(landmarks):
            raise ValueError("Pontos do corredor sobrepostos ou ocupados: " + symbol)
        for mark in landmarks:
            _floor(room, tilesets, mark)
        surface = _surface(room, tilesets, frozenset(), review.reviewed_dry_tags)
        if any(surface.get(mark, ("unknown",))[0] != "dry" for mark in landmarks):
            raise ValueError("Todos os pontos do corredor precisam ser de piso seco")
        if len(landmarks) > 1:
            blocked = set(occupied)
            # A return landing must not depend on crossing the touch-transfer
            # tile just entered. Then prove the touch tile is approachable
            # from that same landing/corridor separately.
            if symbol == ROUTE38:
                blocked.add(r38_endpoint.trigger)
                dry = _graph(surface, r38_endpoint.landing, {"dry"}, blocked)
                if border_points[ROUTE38, "South"] not in dry:
                    raise ValueError("O retorno de Ecruteak à Rota 38 não pode reativar o teleporte")
            walk = _graph(surface, landmarks[1], {"dry"}, occupied)
            if not set(landmarks) <= walk:
                raise ValueError("Caminhada entre pontos da rota não reconhecida: " + symbol)
    pbs = _physical_pbs(effective_pbs)
    pbs.update(_encounters(effective_pbs, registered_species, reuse_existing_routes))
    outputs = dict(pbs)
    for here, there in ((CITY, ROUTE38), (ROUTE38, CITY)):
        room, src, dst = deepcopy(maps[here]), endpoints[here], endpoints[there]
        add_event(room, PREFIX + "TO_" + there.removeprefix("JOHTO_"), src.trigger,
                  _warp(PINNED[there][1], dst.landing, dst.facing))
        outputs[_map_path(PINNED[here][1])] = serialize(room, EVENT_CLASSES)
    return {"status": "SOURCE_OVERLAY_STAGED_IN_MEMORY_NOT_INSTALLED", "ready": False,
            "registry_ref": review.registry_ref, "pending_files": outputs,
            "preserved_map_ids": (PINNED[ROUTE39][1], PINNED[OLIVINE][1]),
            "uses_native_border_walking": True, "new_map_ids": (),
            "requires_later_engine_alignment_review": True}
