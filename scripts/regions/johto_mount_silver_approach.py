"""J19.5 optional local land seam between Route 28 and the Mt. Silver exterior.

The offset pair is from data/regions/johto-v1-map-connections.json, not from
the cartridge. pret/pokeheartgold@1bb969ba758933a0bc319bbf4017ea0a2ffda588
src/data/map_headers.h confirms separate Route 28, mountain exterior and
mountain cave areas. No peak, Indigo or interregional entrance is composed.
"""
from __future__ import annotations

from dataclasses import dataclass

from johto_coastal_surf import SIDE, STEP, _border_cell
from johto_national_park import _attrs, _floor
from johto_olivine_approach import CONNECTION, ENCOUNTER, HEADER, SOURCE, _canonical
from johto_route42_surf import _graph, _surface


ROUTE = "JOHTO_ROUTE_28"
BASE = "JOHTO_MT_SILVER"
SOURCES = {ROUTE: 101, BASE: 102}
NATIVE = (102, "East", 0, 101, "West", 0)
PATH = "PBS/map_connections_johto_mount_silver_approach.txt"


@dataclass(frozen=True)
class Review:
    # Read from the previously approved, isolated stage, not a proposed
    # remap. Neither identity is chosen from a number pool here.
    approved_stage_ids: dict[str, int]
    occupied_live_ids: frozenset[int]
    dry_tags: frozenset[int]
    route_inland: tuple[int, int]
    mountain_inland: tuple[int, int]


def _native_graph(graph):
    if (graph.get("schema"), graph.get("region"), graph.get("source_archive_sha256")) != (1, "JOHTO", SOURCE):
        raise ValueError("Use o grafo-fonte v1 explicitamente identificado")
    fields = ("from_id", "from_edge", "from_offset", "to_id", "to_edge", "to_offset")
    edges = [tuple(row.get(field) for field in fields) for row in graph.get("connections", ())]
    relevant = [edge for edge in edges if {edge[0], edge[3]} & set(SOURCES.values())]
    if len(relevant) != 1 or relevant[0] not in (NATIVE, NATIVE[3:] + NATIVE[:3]):
        raise ValueError("Apenas a borda confirmada R28–Mt. Silver exterior pertence a este recorte")


def _prior_stage(stage, maps, ids):
    if (stage.get("schema"), stage.get("region"), stage.get("status"), stage.get("not_playable"),
            stage.get("can_install")) != (1, "JOHTO", "GEOMETRY_PREVIEW_ONLY", True, False):
        raise ValueError("A base deve ser o estágio físico v1 isolado e não instalável")
    matched = [row for row in stage.get("maps", ()) if row.get("symbol") in SOURCES]
    expected = {role: (sid, ids[role], _attrs(maps[role])["@tileset_id"]) for role, sid in SOURCES.items()}
    if (len(matched) != len(SOURCES) or
            any(row.get("events_imported") != 0 for row in matched) or
            {row["symbol"]: (row.get("source_id"), row.get("destination_id"), row.get("tileset_id"))
             for row in matched} != expected):
        raise ValueError("Mapa/tileset não corresponde às duas identidades físicas anteriores")


def _existing(pbs, edge):
    ids = {edge[0], edge[3]}
    if len({path.casefold() for path in pbs}) != len(pbs):
        raise ValueError("O PBS efetivo tem caminhos duplicados")
    found = False
    for path, payload in pbs.items():
        if not (CONNECTION.fullmatch(path) or ENCOUNTER.fullmatch(path)):
            continue
        for raw in payload.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            if ENCOUNTER.fullmatch(path):
                match = HEADER.fullmatch(line)
                if match and int(match[1]) in ids:
                    raise ValueError("O trecho provisório não deve expor encontros não autorizados")
                continue
            cols = [str_.strip() for str_ in line.split(",")]
            if len(cols) != 6 or not cols[0].isdecimal() or not cols[3].isdecimal() or any(
                    cols[i] not in SIDE for i in (1, 4)):
                raise ValueError("Uma borda do PBS é indeterminada")
            a, b = int(cols[0]), int(cols[3])
            if not ({a, b} & ids):
                continue
            actual = (a, SIDE[cols[1]], int(cols[2]), b, SIDE[cols[4]], int(cols[5]))
            if found or _canonical(actual) != _canonical(edge):
                raise ValueError("Não abra acesso alternativo ou concorrente; preserve Kanto e o pico")
            found = True
    if not found and any(path.casefold() == PATH.casefold() for path in pbs):
        raise ValueError("Não substituir um arquivo existente")
    return found


def _land(room, tilesets, anchor, dry):
    data = _attrs(room)
    if data.get("@encounter_list"):
        raise ValueError("O trecho seco não deve expor encontro nativo legado")
    _floor(room, tilesets, anchor)
    surface = _surface(room, tilesets, frozenset(), dry)
    free = {0, 101, 401, 108, 408}
    occupied = set()
    for item in data["@events"].values():
        actor = item.attrs
        occupied.add((actor["@x"], actor["@y"]))
        for page in actor["@pages"]:
            if any(command.attrs.get("@code") not in free for command in page.attrs["@list"]):
                raise ValueError("O circuito exterior não deve expor warp, script, batalha ou recompensa")
    if (surface.get(anchor, ("unknown",))[0] != "dry" or anchor in occupied
            or not 0 < anchor[0] < data["@width"] - 1
            or not 0 < anchor[1] < data["@height"] - 1):
        raise ValueError("A testemunha exterior precisa ficar em chão real, seco e livre")
    return (data["@width"], data["@height"]), surface, _graph(surface, anchor, {"dry"}, occupied)


def build(*, prior_stage: dict, maps: dict[str, object], source_graph: dict,
          effective_pbs: dict[str, bytes], native_tilesets: list, review: Review | None) -> dict:
    sealed = {"status": "SEALED_PENDING_MOUNT_SILVER_EXTERIOR_REVIEW", "ready": False, "maps": {}, "files": {}}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or set(maps) != set(SOURCES)
            or not isinstance(review.approved_stage_ids, dict)
            or set(review.approved_stage_ids) != set(SOURCES)
            or not isinstance(review.occupied_live_ids, frozenset)
            or any(type(n) is not int or n <= 0 for n in review.occupied_live_ids)
            or len(set(review.approved_stage_ids.values())) != 2
            or any(type(mid) is not int or not 600 <= mid <= 999 or 609 <= mid <= 621
                   for mid in review.approved_stage_ids.values())
            or not review.dry_tags or review.dry_tags & {6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags)):
        raise ValueError("Exige somente as duas identidades locais e aprovadas, sem MapID novo")
    ids = review.approved_stage_ids
    if set(ids.values()) & review.occupied_live_ids:
        return {**sealed, "status": "SEALED_MOUNT_SILVER_STAGE_ID_ALREADY_OCCUPIED"}
    _prior_stage(prior_stage, maps, ids)
    _native_graph(source_graph)
    edge = (ids[BASE], "East", 0, ids[ROUTE], "West", 0)
    known = _existing(effective_pbs, edge)
    a, b = (_land(maps[role], native_tilesets, anchor, review.dry_tags) for role, anchor in
            ((BASE, review.mountain_inland), (ROUTE, review.route_inland)))
    pairs = []
    for y in range(min(a[0][1], b[0][1])):
        p, q = _border_cell(a[0], "East", y), _border_cell(b[0], "West", y)
        ta, tb = a[1].get(p), b[1].get(q)
        close_a = bool(ta and ta[0] == "dry" and ta[1] & STEP["East"][2])
        close_b = bool(tb and tb[0] == "dry" and tb[1] & STEP["West"][2])
        if close_a and close_b:
            continue
        # No unknown, one-way ledge, surf, event or unproven landing can be
        # a traversable part of the newly exposed engine seam.
        if close_a or close_b or p not in a[2] or q not in b[2]:
            raise ValueError("A faixa inteira deve ser comprovada como seca e sem pouso unilateral")
        pairs.append((p, q))
    if not pairs:
        raise ValueError("Nenhum retorno físico recíproco entre as testemunhas foi demonstrado")
    return {"status": "SOURCE_ONLY_MOUNT_SILVER_EXTERIOR_NOT_INSTALLED", "ready": False, "maps": {},
            "files": {} if known else {PATH: (",".join(map(str, edge)) + "\n").encode("ascii")},
            "existing_edge_reused": known, "local_reciprocal_passage": tuple(pairs),
            "does_not_link_peak_indigo_global_or_progression": True}
