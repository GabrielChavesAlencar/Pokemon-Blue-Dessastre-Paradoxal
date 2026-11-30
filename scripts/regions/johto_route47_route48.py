"""J19.4 optional offline staging for the existing Route 47↔48 land edge.

Only the project's pinned v1 graph supplies offsets. HGSS reference
pret/pokeheartgold@1bb969ba758933a0bc319bbf4017ea0a2ffda588,
src/data/map_headers.h, corroborates the two distinct overland routes.
No map asset, geometry or cartridge coordinates are imported.
"""
from __future__ import annotations

from dataclasses import dataclass

from johto_coastal_surf import SIDE, STEP, _border_cell
from johto_national_park import _attrs, _floor
from johto_olivine_approach import CONNECTION, SOURCE, _canonical
from johto_route42_surf import _graph, _surface


R47, R48 = "JOHTO_ROUTE_47", "JOHTO_ROUTE_48"
SOURCES = {R47: 141, R48: 142}
NATIVE = (142, "South", 3, 141, "North", 0)
PATH = "PBS/map_connections_johto_route47_route48.txt"


@dataclass(frozen=True)
class Review:
    # In-map walk positions, not a spawn or registration. Both should be
    # clearly inland from the seam and must remain reachable in both ways.
    route47_anchor: tuple[int, int]
    route48_anchor: tuple[int, int]
    # Pixel-table-derived passage evidence for the complete shared edge.
    # Terrain IDs come from approved project tilesets, not from the cart.
    dry_tags: frozenset[int]
    # Taken from the actual live ID inventory before optional staging;
    # both historical staging IDs must still be unoccupied.
    occupied_live_ids: frozenset[int]
    previously_approved_stage_ids: dict[str, int]


def _source(graph):
    if (graph.get("schema"), graph.get("region"), graph.get("source_archive_sha256")) != (1, "JOHTO", SOURCE):
        raise ValueError("Use o grafo nativo v1 de Johto identificado")
    fields = ("from_id", "from_edge", "from_offset", "to_id", "to_edge", "to_offset")
    rows = [tuple(row.get(key) for key in fields) for row in graph.get("connections", ())]
    exact = [row for row in rows if {row[0], row[3]} == {NATIVE[0], NATIVE[3]}]
    if len(exact) != 1 or exact[0] not in (NATIVE, NATIVE[3:] + NATIVE[:3]):
        raise ValueError("A única borda entre R47/R48 precisa corresponder à fonte")



def _existing(pbs, candidate):
    edge = _canonical(candidate)
    if len({path.casefold() for path in pbs}) != len(pbs):
        raise ValueError("Arquivos de borda efetivos ambíguos")
    found = False
    ids = {candidate[0], candidate[3]}
    for path, data in pbs.items():
        if not CONNECTION.fullmatch(path):
            continue
        for raw in data.decode("utf-8-sig").splitlines():
            line = raw.partition("#")[0].strip()
            if not line:
                continue
            cols = [word.strip() for word in line.split(",")]
            if len(cols) != 6 or not cols[0].isdecimal() or not cols[3].isdecimal() or any(
                    cols[k] not in SIDE for k in (1, 4)):
                raise ValueError("Conexão não interpretável no PBS efetivo")
            a, b = int(cols[0]), int(cols[3])
            if not ({a, b} & ids):
                continue
            record = _canonical((a, SIDE[cols[1]], int(cols[2]), b, SIDE[cols[4]], int(cols[5])))
            if record != edge or found:
                raise ValueError("Uma ligação concorrente tocaria R47/R48; não sobrescreva nem abra o jardim")
            found = True
    if not found and any(name.casefold() == PATH.casefold() for name in pbs):
        raise ValueError("A camada está ocupada; não substituir")
    return found


def _map(room, tilesets, anchor, dry_tags):
    data = _attrs(room)
    surface = _surface(room, tilesets, frozenset(), dry_tags)
    used = {(event.attrs["@x"], event.attrs["@y"]) for event in data["@events"].values()}
    _floor(room, tilesets, anchor)
    if (anchor in used or surface.get(anchor, ("unknown",))[0] != "dry"
            or not 0 < anchor[1] < data["@height"] - 1):
        raise ValueError("Testemunha seca interior não pode ser mapa exterior, salto ou evento")
    # The optional stage deliberately contains no portal override. If the
    # reviewed source contains scripted access, that needs its own lot.
    for event in data["@events"].values():
        for page in event.attrs["@pages"]:
            if any(command.attrs.get("@code") in (117, 201, 355, 655) for command in page.attrs["@list"]):
                raise ValueError("Uma rota contém acesso dinâmico ou transferência não coberta; manter como está")
    walk = _graph(surface, anchor, {"dry"}, used)
    return (data["@width"], data["@height"]), surface, used, walk


def build(*, stage_rows: list[dict], native_maps: dict[str, object], graph: dict,
          effective_pbs: dict[str, bytes], native_tilesets: list, review: Review | None) -> dict:
    """Return only a pending native PBS edge, never map edits or installation."""
    sealed = {"status": "SEALED_PENDING_ROUTE47_48_GEOMETRY", "maps": {}, "files": {}, "ready": False}
    if review is None:
        return sealed
    if (not isinstance(review, Review) or not isinstance(review.occupied_live_ids, frozenset)
            or any(type(n) is not int or n <= 0 for n in review.occupied_live_ids)
            or not review.dry_tags or review.dry_tags & {6, 7, 8, 9, 12}
            or any(type(n) is not int or n < 0 for n in review.dry_tags)
            or set(native_maps) != set(SOURCES)):
        raise ValueError("Forneça os dois mapas aprovados e o inventário real de IDs, sem abrir outras áreas")
    approved = review.previously_approved_stage_ids
    if (not isinstance(approved, dict) or set(approved) != set(SOURCES)
            or any(type(mid) is not int or not 600 <= mid <= 999 or 609 <= mid <= 621
                   for mid in approved.values()) or len(set(approved.values())) != 2):
        raise ValueError("Forneça os dois IDs já aprovados de Johto, sem novos números")
    if review.occupied_live_ids & set(approved.values()):
        return {**sealed, "status": "SEALED_NATIVE_ROUTE_IDS_ALREADY_OCCUPIED"}
    rows = [(row.get("symbol"), (row.get("source_id"), row.get("destination_id")))
            for row in stage_rows if row.get("symbol") in SOURCES]
    if len(rows) != len(SOURCES) or dict(rows) != {k: (src, approved[k]) for k, src in SOURCES.items()}:
        raise ValueError("Os IDs já aprovados de Johto precisam corresponder ao estágio existente")
    _source(graph)
    candidate = (approved[R48], NATIVE[1], NATIVE[2], approved[R47], NATIVE[4], NATIVE[5])
    known = _existing(effective_pbs, candidate)
    a, b = (_map(native_maps[role], native_tilesets, anchor, review.dry_tags) for role, anchor in
            ((R48, review.route48_anchor), (R47, review.route47_anchor)))
    sa, oa, sb, ob = candidate[1], candidate[2], candidate[4], candidate[5]
    left, right = max(0, oa - ob), min(a[0][0], b[0][0] + oa - ob)
    crossings = []
    for i in range(left, right):
        here = _border_cell(a[0], sa, i)
        there = _border_cell(b[0], sb, i + ob - oa)
        ta, tb = a[1].get(here), b[1].get(there)
        toward_a, toward_b = STEP[sa][2], STEP[sb][2]
        # Only a known dry, directionally closed edge can prove a row
        # impassable. Other unknown/overlaid terrain is not treated as wall.
        ca = bool(ta and ta[0] == "dry" and ta[1] & toward_a)
        cb = bool(tb and tb[0] == "dry" and tb[1] & toward_b)
        if ca and cb:
            continue
        if (ca or cb or not ta or not tb or ta[0] != "dry" or tb[0] != "dry"
                or here in a[2] or there in b[2] or here not in a[3] or there not in b[3]):
            raise ValueError("A borda permite pouso não comprovado, obstrução ou travessia sem volta")
        crossings.append((here, there))
    if not crossings:
        raise ValueError("Não há nenhuma célula bidirecional que conecte as duas testemunhas")
    files = {} if known else {PATH: (",".join(map(str, candidate)) + "\n").encode("ascii")}
    return {"status": "SOURCE_ONLY_ROUTE47_48_NOT_INSTALLED", "maps": {}, "files": files, "ready": False,
            "same_native_edge_already_present": known, "reviewed_reciprocal_seam": tuple(crossings),
            "no_safari_cliff_cave_or_other_joins": True}
