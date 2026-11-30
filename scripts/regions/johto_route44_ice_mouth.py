"""Source-only J16.1, native map data; no map allocation or preview bypass."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import PROTECTED, _warp
from johto_mahogany_corridor import IDS as MAHOGANY_IDS, MAHOGANY, R43
from johto_national_park import Endpoint, _attrs, _floor
from johto_olivine_approach import CONNECTION
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, _graph, _surface
from server.ruby_marshal import text

ROUTE = "JOHTO_ROUTE_44"
ICE = "JOHTO_ICE_PATH"
PREFIX = "JH_J16_R44_"
SOURCE_IDS = {ROUTE: 133, ICE: 134}
ENTRY_NAMES = ("TOWN_GATE", "ICE_MOUTH")


def _reject_native_shortcuts(effective_pbs, installed_maps, guarded, neighborhood):
    """Do not erase existing connections. Hold integration for owner review."""
    if len({k.casefold() for k in effective_pbs}) != len(effective_pbs):
        raise ValueError("Arquivos PBS efetivos com identidade duplicada")
    for path, contents in effective_pbs.items():
        if not CONNECTION.fullmatch(path):
            continue
        for row in contents.decode("utf-8-sig").splitlines():
            body = row.partition("#")[0].strip()
            if not body:
                continue
            cols = [column.strip() for column in body.split(",")]
            if len(cols) != 6 or not cols[0].isdecimal() or not cols[3].isdecimal():
                raise ValueError("Uma borda nativa não pôde ser comprovada")
            if {int(cols[0]), int(cols[3])} & guarded:
                raise ValueError("Borda concorrente para Rota 44/Ice Path. Não copie ligações brutas de Mahogany/R43")
    for mid, room in installed_maps.items():
        for event in _attrs(room)["@events"].values():
            if mid in neighborhood and text(event.attrs.get("@name")).startswith(PREFIX):
                raise ValueError("O mapa já contém o corredor autoral")
            for page in event.attrs["@pages"]:
                for op in page.attrs["@list"]:
                    if op.attrs.get("@code") != 201:
                        continue
                    params = op.attrs.get("@parameters", ())
                    direct = len(params) == 6 and params[0] == 0 and type(params[1]) is int
                    if direct and params[1] in guarded:
                        raise ValueError("Transferência antiga concorrente para a Rota 44/Ice Path")
                    if not direct and mid in neighborhood:
                        raise ValueError("Transferência local ambígua exige revisão antes da montagem")


def _ensure_geometry(room, native_tilesets, dry_tags, walks, ends):
    props = _attrs(room)
    surface = _surface(room, native_tilesets, frozenset(), dry_tags)
    occupied = {(ev.attrs["@x"], ev.attrs["@y"]) for ev in props["@events"].values()}
    triggers, landings = [], []
    for side in ends:
        if not isinstance(side, Endpoint) or type(side.facing) is not int or side.facing not in (2, 4, 6, 8):
            raise ValueError("Cada transição precisa de coordenadas e direção revisadas")
        triggers.append(side.trigger)
        landings.append(side.landing)
    claimed = (*walks, *triggers, *landings)
    for point in claimed:
        _floor(room, native_tilesets, point)
        if surface.get(point, ("unknown",))[0] != "dry":
            raise ValueError("Os retornos e a entrada de Ice Path exigem passagem a pé em piso seco")
    if len(set(claimed)) != len(claimed) or set(claimed) & occupied:
        raise ValueError("Não conflite com eventos, retornos ou pontos já existentes")
    blocked = occupied | set(triggers)
    root = landings[0]
    reachable = _graph(surface, root, {"dry"}, blocked)
    if not set((*walks, *landings)) <= reachable:
        raise ValueError("Todas as âncoras e retornos precisam estar no mesmo caminho seguro")
    for x, y in triggers:
        tag, target_mask = surface[(x, y)]
        if not any((x - dx, y - dy) in reachable and not (surface[(x - dx, y - dy)][1] & ahead)
                   and not (target_mask & back) for dx, dy, ahead, back in DIRECTIONS):
            raise ValueError("Uma porta não é acessível do caminho revisado")
    return True


def build(*, mahal_corridor: dict, finale: dict, stage_rows: list[dict], reviewed_binding: dict[str, int],
          effective_pbs: dict[str, bytes], effective_maps: dict[int, object],
          local_reviewed_walking_marks: dict[str, tuple], native_tilesets: list, dry_tags: frozenset[int],
          town: Endpoint, route_west: Endpoint, route_east: Endpoint, ice_west: Endpoint) -> dict:
    if (mahal_corridor.get("ready") is not False or
            mahal_corridor.get("uses_native_route_and_lake_surf") is not True or
            finale.get("ready") is not False or finale.get("preserves_lobby_and_quiz") is not True or
            finale["pending_registration"]["method"] != "BlueJohtoRadioFinale.register"):
        raise ValueError("Exige o corredor original de Mahogany e a restauração autoral da Rádio")
    city = MAHOGANY_IDS[MAHOGANY][1]
    r43 = MAHOGANY_IDS[R43][1]
    if mahal_corridor["logical_ids"].get(MAHOGANY) != city or mahal_corridor["logical_ids"].get(R43) != r43:
        raise ValueError("Não mude as identidades de Mahogany e da Rota 43")
    if set(reviewed_binding) != {ROUTE, ICE}:
        raise ValueError("Autorize as duas identidades físicas existentes pelo registro central")
    r44, ice = (reviewed_binding[key] for key in (ROUTE, ICE))
    if (len({city, r43, r44, ice}) != 4 or any(type(mid) is not int or not 1 <= mid <= 999 or
            mid in PROTECTED or mid in finale["maps"] or mid in mahal_corridor["logical_ids"].values()
            for mid in (r44, ice))):
        raise ValueError("Não introduza IDs novos nem sobreponha mapas das outras regiões")
    rows = {}
    for row in stage_rows:
        key = row.get("symbol")
        if key not in {MAHOGANY, ROUTE, ICE}:
            continue
        if key in rows:
            raise ValueError("Há mais de uma identidade para o mesmo mapa")
        rows[key] = (row.get("source_id"), row.get("destination_id"))
    if rows != {MAHOGANY: MAHOGANY_IDS[MAHOGANY], ROUTE: (SOURCE_IDS[ROUTE], r44),
                ICE: (SOURCE_IDS[ICE], ice)}:
        raise ValueError("A entrada Ice Path é a face oeste da 1F v1, não outro mapa ou outro piso")
    if not {city, r43, r44, ice} <= set(effective_maps):
        raise ValueError("A montagem deve incluir a vizinhança nativa revisada e todos os mapas efetivos")
    if not dry_tags or any(type(tag) is not int or tag < 0 for tag in dry_tags):
        raise ValueError("Use apenas etiquetas nativas de piso seco revisado")
    if set(local_reviewed_walking_marks) != {MAHOGANY, ROUTE, ICE} or any(
            not isinstance(marks, tuple) or not marks for marks in local_reviewed_walking_marks.values()):
        raise ValueError("Preserve o caminho e os retornos usando pontos físicos revisados em cada mapa")
    _reject_native_shortcuts(effective_pbs, effective_maps, {r44, ice}, {city, r43, r44, ice})
    for key, mid, ends in ((MAHOGANY, city, (town,)), (ROUTE, r44, (route_west, route_east)),
                           (ICE, ice, (ice_west,))):
        _ensure_geometry(effective_maps[mid], native_tilesets, dry_tags, local_reviewed_walking_marks[key], ends)
    maps = {mid: deepcopy(effective_maps[mid]) for mid in (city, r44, ice)}
    endpoints = ((city, town, r44, route_west), (r44, route_east, ice, ice_west))
    registrations = []
    for index, (current, here, target, there) in enumerate(endpoints):
        name = ENTRY_NAMES[index]
        gate = add_event(maps[current], PREFIX + name, here.trigger,
                         event_page(script=f"BlueJohtoRoute44Ice.enter({index})", touch=True))
        registrations.append([current, gate.attrs["@id"], list(here.trigger),
                              [target, *there.landing, there.facing]])
        add_event(maps[target], PREFIX + ("BACK_TO_MAHOGANY" if index == 0 else "BACK_TO_R44"),
                  there.trigger, _warp(current, here.landing, here.facing))
    return {"maps": maps, "files": {}, "logical_ids": {MAHOGANY: city, ROUTE: r44, ICE: ice},
            "runtime": ("JohtoBlackthorn.rb", "JohtoRadioFinale.rb", "JohtoRoute44Ice.rb"),
            "pending_registration": {"method": "BlueJohtoRoute44Ice.register", "links": registrations},
            "first_approach_only": True, "preserves_legacy_flags_and_exits": True, "ready": False}
