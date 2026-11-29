"""Source-only Johto coastal corridor with native Surf and preserved islands."""
from __future__ import annotations

import csv
import re
from collections import deque
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED
from johto_cianwood_pharmacy import CIANWOOD, NATIVE as CIANWOOD_IDS
from johto_national_park import _attrs
from johto_olivine_approach import CONNECTION, OLIVINE, PINNED as LAND_IDS, SOURCE, _canonical
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, Shore, _shore, _surface
from server.ruby_marshal import text

ROUTE40, ROUTE41 = "JOHTO_ROUTE_40", "JOHTO_ROUTE_41"
IDS = {OLIVINE: LAND_IDS[OLIVINE], ROUTE40: (120, 641), ROUTE41: (122, 643), CIANWOOD: CIANWOOD_IDS}
EDGES = ((ROUTE40, "East", 0, OLIVINE, "West", 0),
         (ROUTE40, "South", 0, ROUTE41, "North", 21),
         (CIANWOOD, "East", 0, ROUTE41, "West", 6))
PREFIX = "JH_J12_COASTAL_SWIMMER_"
CONN_PBS = "PBS/map_connections_johto_coastal_surf.txt"
ENCOUNTERS_PBS = "PBS/encounters_johto_coastal_surf.txt"
TRAINERS_PBS = "PBS/trainers_johto_coastal_surf.txt"
FAMILY = re.compile(r"PBS/(encounters|trainers)(?:_[^/]+)?\.txt", re.I)
HEADER = re.compile(r"^\s*\[\s*(.+?)\s*\]\s*(?:#.*)?$")
SIDE = {name[0]: name for name in ("North", "South", "West", "East")}
SIDE.update({name: name for name in tuple(SIDE.values())})
STEP = {"North": (0, -1, 8, 1), "South": (0, 1, 1, 8),
        "East": (1, 0, 4, 2), "West": (-1, 0, 2, 4)}
SWIMMERS = {ROUTE40: ("SWIMMER_M", "Davi da Costa", (("HORSEA", 21), ("TENTACOOL", 22))),
            ROUTE41: ("SWIMMER_F", "Sol das Ondas", (("STARYU", 22), ("CHINCHOU", 23)))}
WATER = {ROUTE40: ((56, "TENTACOOL", 17, 22), (26, "WINGULL", 18, 22), (18, "TENTACRUEL", 21, 24)),
         ROUTE41: ((48, "TENTACOOL", 19, 23), (26, "TENTACRUEL", 22, 25),
                   (18, "MANTINE", 22, 25), (8, "CHINCHOU", 20, 23))}


def _compile_borders(graph, pbs):
    keys = ("from_id", "from_edge", "from_offset", "to_id", "to_edge", "to_offset")
    if (graph.get("schema"), graph.get("region"), graph.get("source_archive_sha256")) != (1, "JOHTO", SOURCE):
        raise ValueError("Use o grafo-fonte v1 identificado de Johto")
    source = [_canonical(tuple(record.get(k) for k in keys)) for record in graph.get("connections", ())]
    expected = {}
    for a, sa, oa, b, sb, ob in EDGES:
        if source.count(_canonical((IDS[a][0], sa, oa, IDS[b][0], sb, ob))) != 1:
            raise ValueError("A costa não corresponde ao grafo nativo revisado")
        row = (IDS[a][1], sa, oa, IDS[b][1], sb, ob)
        expected[_canonical(row)] = row
    ends = {(mid, side) for a, sa, _, b, sb, _ in expected for mid, side in ((a, sa), (b, sb))}
    region = {ids[1] for ids in IDS.values()}
    native_seen = set()
    for path, blob in pbs.items():
        if path.casefold() == CONN_PBS.casefold():
            raise ValueError("O arquivo autoral da costa já existe")
        if not CONNECTION.fullmatch(path):
            continue
        for raw in blob.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            a, sa, oa, b, sb, ob = (field.strip() for field in line.split(","))
            a, b, sa, sb = int(a), int(b), SIDE[sa], SIDE[sb]
            if not ({(a, sa), (b, sb)} & ends or {a, b} <= region):
                continue
            row = _canonical((a, sa, int(oa), b, sb, int(ob)))
            if row not in expected or row in native_seen:
                raise ValueError("Uma borda existente conflita, está duplicada ou criaria atalho pela costa")
            native_seen.add(row)
    missing = [",".join(map(str, row)) for key, row in expected.items() if key not in native_seen]
    return {CONN_PBS: ("\n".join(missing) + "\n").encode("utf-8")} if missing else {}


def _other_pbs(effective, registered_types, species, existing_water):
    if not set(existing_water) <= set(WATER):
        raise ValueError("Informe reaproveitamento apenas nas rotas aquáticas 40 e 41")
    ids = {IDS[key][1]: key for key in WATER}
    seen, confirmed_water = set(), set()
    trainer_keys = {(kind, name.casefold()) for kind, name, _ in SWIMMERS.values()}
    for path, blob in effective.items():
        if path.casefold() in (TRAINERS_PBS.casefold(), ENCOUNTERS_PBS.casefold()):
            raise ValueError("PBS da costa já presente")
        family = FAMILY.fullmatch(path)
        if not family:
            continue
        active = None
        for line in blob.decode("utf-8-sig").splitlines():
            match = HEADER.fullmatch(line)
            if not match:
                rate = re.fullmatch(r"\s*Water\s*,\s*(\d+)\s*(?:#.*)?", line, re.I)
                if active is not None and rate and int(rate[1]) > 0:
                    confirmed_water.add(active)
                continue
            active = None
            parts = [part.strip() for part in next(csv.reader((match[1],), skipinitialspace=True))]
            if family[1].lower() == "trainers":
                if len(parts) >= 2 and (parts[0].upper(), parts[1].casefold()) in trainer_keys:
                    if len(parts) != 3 or not parts[2].isdecimal() or int(parts[2]) == 0:
                        raise ValueError("Treinador costeiro em conflito com outro cadastro")
            elif parts and parts[0].isdecimal() and (mid := int(parts[0])) in ids:
                if ids[mid] not in existing_water:
                    raise ValueError("Encontros anteriores só podem ser reaproveitados, não substituídos")
                active = ids[mid]
                seen.add(active)
    if seen != set(existing_water) or confirmed_water != seen:
        raise ValueError("As tabelas aquáticas a reaproveitar precisam constar no PBS efetivo")
    needed = {name for _, _, team in SWIMMERS.values() for name, _ in team}
    needed.update(name for route, rows in WATER.items() if route not in seen for _, name, _, _ in rows)
    if not needed <= species or not all(trainer in registered_types for trainer, _, _ in SWIMMERS.values()):
        raise ValueError("Classe de nadador ou espécie nativa pendente")
    encounters = []
    for route, rows in WATER.items():
        if route in seen:
            continue
        encounters.extend((f"[{IDS[route][1]}]", "Water,15"))
        encounters.extend(f"    {weight},{mon},{lo},{hi}" for weight, mon, lo, hi in rows)
    teams = []
    for kind, name, team in SWIMMERS.values():
        teams.extend((f"[{kind},{name}]", "LoseText = Boa travessia, treinador!"))
        teams.extend(f"Pokemon = {species},{level}" for species, level in team)
        teams.append("")
    result = {TRAINERS_PBS: ("\n".join(teams) + "\n").encode("utf-8")}
    if encounters:
        result[ENCOUNTERS_PBS] = ("\n".join(encounters) + "\n").encode("utf-8")
    return result


def _border_cell(size, side, offset):
    width, height = size
    n = width if side in ("North", "South") else height
    if not 0 <= offset < n:
        return None
    if side in ("North", "South"):
        return offset, (0 if side == "North" else height - 1)
    return (0 if side == "West" else width - 1), offset


def _seams(sizes, borders):
    """Translate rail positions with the native MapFactory offset convention.

    Corner anchoring for either direction: the destination's rail index is
    source_index + destination_offset - source_offset. The opposite cardinal
    map dimension supplies the coordinate not on the rail. Enumerate the
    whole overlap, not just the witness, when rejecting a dry shortcut.
    """
    if set(borders) != {(a, b) for a, _, _, b, _, _ in EDGES}:
        raise ValueError("Forneça exatamente os três pares de testemunhas das bordas nativas")
    seam_links = {}
    witnesses = []
    for a, sa, oa, b, sb, ob in EDGES:
        point_a, point_b = borders[a, b]
        count = sizes[a][0 if sa in ("North", "South") else 1]
        candidates = {_border_cell(sizes[a], sa, pos): _border_cell(sizes[b], sb, pos + ob - oa)
                      for pos in range(count)}
        if point_b is None or candidates.get(point_a) != point_b:
            raise ValueError("Os pontos da borda não se alinham pelos offsets originais")
        witnesses.append(((a, point_a), (b, point_b), STEP[sa][2:]))
        for pa, pb in candidates.items():
            if pb is None:
                continue
            out, back = STEP[sa][2:]
            seam_links.setdefault((a, pa), []).append(((b, pb), out, back))
            seam_links.setdefault((b, pb), []).append(((a, pa), back, out))
    return seam_links, witnesses


def _reachable(surface, start, blocked, seams, launches, *, dry_only=False):
    queue, seen = deque([start]), {start}
    while queue:
        key = queue.popleft()
        route, (x, y) = key
        kind, mask = surface[route][x, y]
        nearby = [((route, (x + dx, y + dy)), out, back) for dx, dy, out, back in DIRECTIONS]
        nearby.extend(seams.get(key, ()))
        for target, out, back in nearby:
            to, pt = target
            info = surface[to].get(pt)
            if not info or target in seen or target in blocked:
                continue
            next_kind, next_mask = info
            if dry_only:
                # Ambiguous tiles count as a possible dry bypass, not evidence
                # of Surf. This intentionally fails closed on uncertain maps.
                if next_kind not in ("dry", "unknown"):
                    continue
                if kind == "unknown":
                    start_mask = 0
                else:
                    start_mask = mask
                if next_kind == "unknown":
                    next_mask = 0
            else:
                start_mask = mask
                if next_kind == "unknown":
                    continue
                if next_kind != kind and (key, target) not in launches:
                    continue
            if start_mask & out or next_mask & back:
                continue
            seen.add(target)
            queue.append(target)
    return seen


def build(*, source_rows: list[dict], source_graph: dict, maps: dict, native_tilesets: list,
          effective_pbs: dict[str, bytes], border_witnesses: dict,
          east_shore: tuple[str, Shore], west_shore: tuple[str, Shore],
          reviewed_surf_tags: frozenset[int], reviewed_dry_tags: frozenset[int],
          swimmer_points: dict, swimmer_sprites: dict, approved_character_names: frozenset[str],
          approved_trainer_front_types: frozenset[str], registered_trainer_types: frozenset[str],
          registered_species: frozenset[str], reviewed_islands_clearance: dict,
          theater_map_id: int, reuse_existing_water: frozenset[str] = frozenset()) -> dict:
    """Stage only reviewed geographic and native runtime inputs (never mount).

    maps keyed by four symbolic roles, with any already staged event overlays.
    Only the route copies gain NPCs; Olivine, Cianwood and Whirl Islands remain
    untouched. Water tags cannot include whirlpools, waterfalls or barriers.
    Reviewed Whirl approach tiles (before any gate/waterfall) may be empty explicitly if none
    are currently owned on either of these two route maps; no island warps
    are generated. No shore step or border uses a transfer event.
    """
    found = {}
    for row in source_rows:
        symbol = row.get("symbol")
        if symbol in IDS:
            if symbol in found:
                raise ValueError("Identidade costeira duplicada")
            found[symbol] = row.get("source_id"), row.get("destination_id")
    if found != IDS or set(maps) != set(IDS):
        raise ValueError("Use somente os quatro mapas costeiros nativos e identificados")
    if (type(theater_map_id) is not int or not 1 <= theater_map_id <= 999
            or theater_map_id in PROTECTED or theater_map_id in {row[1] for row in IDS.values()}):
        raise ValueError("A autorização futura de Surf requer o Teatro já aprovado")
    if (not reviewed_surf_tags or not reviewed_dry_tags or 0 in reviewed_surf_tags
            or reviewed_surf_tags & reviewed_dry_tags
            or any(type(tag) is not int or tag < 0 for tag in reviewed_surf_tags | reviewed_dry_tags)):
        raise ValueError("Forneça apenas TerrainTags revisados, disjuntos, de terra e água navegável")
    if set(swimmer_points) != set(SWIMMERS) or set(swimmer_sprites) != set(SWIMMERS):
        raise ValueError("Forneça dois nadadores e suas posições da revisão real")
    if set(reviewed_islands_clearance) != set(SWIMMERS):
        raise ValueError("Registre as áreas de acesso Whirl Islands a preservar, mesmo quando vazias")
    for sprite in swimmer_sprites.values():
        if not isinstance(sprite, str) or ART_NAME.fullmatch(sprite) is None or sprite not in approved_character_names:
            raise ValueError("Os dois nadadores exigem sprites aprovados")
    if not {row[0] for row in SWIMMERS.values()} <= approved_trainer_front_types:
        raise ValueError("Os retratos nativos dos nadadores ainda não foram aprovados")
    if len({name.casefold() for name in effective_pbs}) != len(effective_pbs):
        raise ValueError("PBS efetivo com nome ambíguo")
    pbs = _compile_borders(source_graph, effective_pbs)
    pbs.update(_other_pbs(effective_pbs, registered_trainer_types, registered_species, reuse_existing_water))

    sizes, surfaces, occupied = {}, {}, set()
    for route, room in maps.items():
        attrs = _attrs(room)
        sizes[route] = attrs["@width"], attrs["@height"]
        surfaces[route] = _surface(room, native_tilesets, reviewed_surf_tags, reviewed_dry_tags)
        for event in attrs["@events"].values():
            if text(event.attrs["@name"]).startswith(PREFIX):
                raise ValueError("O nadador autoral já está montado")
            occupied.add((route, (event.attrs["@x"], event.attrs["@y"])))
    all_seams, witnesses = _seams(sizes, border_witnesses)
    for first, last, (out, back) in witnesses:
        a, pa = first
        b, pb = last
        left, right = surfaces[a].get(pa), surfaces[b].get(pb)
        if (not left or not right or left[0] != right[0] or left[0] == "unknown"
                or left[1] & out or right[1] & back or first in occupied or last in occupied):
            raise ValueError("A borda precisa de uma passagem nativa recíproca e do mesmo terreno")
        if {a, b} == {ROUTE40, ROUTE41} and left[0] != "water":
            raise ValueError("A borda entre Rota 40 e Rota 41 precisa ser atravessada a nado")

    if east_shore[0] not in (OLIVINE, ROUTE40) or west_shore[0] not in (ROUTE41, CIANWOOD):
        raise ValueError("Embarque e desembarque exigem margens revisadas dos dois lados")
    launches = set()
    for route, mark in (east_shore, west_shore):
        _shore(surfaces[route], mark, {point for current, point in occupied if current == route})
        launches.update((((route, mark.land), (route, mark.water)),
                         ((route, mark.water), (route, mark.land))))
    start, finish = (east_shore[0], east_shore[1].land), (west_shore[0], west_shore[1].land)
    swimmers = {(route, point) for route, point in swimmer_points.items()}
    protected = {(route, point) for route, points in reviewed_islands_clearance.items() for point in points}
    vital = {p for row in witnesses for p in row[:2]} | {p for launch in launches for p in launch}
    if swimmers & (occupied | vital | protected):
        raise ValueError("Um nadador impediria passagem, embarque, evento ou o acesso existente às ilhas")
    for route, point in swimmers:
        if surfaces[route].get(point, ("unknown",))[0] != "water":
            raise ValueError("Nadadores exigem ponto em água confirmada")
    # Treat existing NPC/warp locations as blocked when finding a guaranteed
    # normal route. When checking possible dry bypass do not rely on them
    # or swimmers as barriers; events can move or be disabled by saves.
    for left, right in ((start, finish), (finish, start)):
        walked = _reachable(surfaces, left, occupied | swimmers, all_seams, launches)
        if right not in walked or not vital <= walked:
            raise ValueError("As duas margens, os três pares de bordas e a volta precisam ser alcançáveis")
        if not protected <= walked:
            raise ValueError("Preserve cada aproximação registrada antes dos redemoinhos")
        for route, point in swimmers:
            if not any((route, (point[0] + dx, point[1] + dy)) in walked and
                       surfaces[route].get((point[0] + dx, point[1] + dy), ("unknown",))[0] == "water"
                       for dx, dy, _, _ in DIRECTIONS):
                raise ValueError("Nenhum lado navegável permite conversar com um nadador")
        if right in _reachable(surfaces, left, set(), all_seams, set(), dry_only=True):
            raise ValueError("Há possível travessia terrestre sem Surf; revise o mapa original")
    result = {}
    for route, point in swimmer_points.items():
        room = deepcopy(maps[route])
        mid = IDS[route][1]
        add_event(room, PREFIX + route, point, event_page(
            script=f"BlueJohtoCoastalSurf.challenge({mid})", sprite=swimmer_sprites[route]))
        result[mid] = room
    return {"maps": result, "files": pbs, "logical_ids": {role: entry[1] for role, entry in IDS.items()},
            "required_runtime": ("JohtoCoastalSurf.rb", "RegionalPolicy.rb", "JohtoDanceTheater.rb"),
            "pending_surf_registration": {"method": "BlueRegionalPolicy.register_johto_coast_surf",
                                          "theater_map_id": theater_map_id},
            "native_crossing_only": True, "retains_whirl_islands": True, "ready": False}
