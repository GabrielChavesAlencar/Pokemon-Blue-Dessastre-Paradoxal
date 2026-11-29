"""Source-only native coastal visit/return proof and Fly reward placement."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME
from johto_chuck_gym import PREFIX as GYM, SYMBOL as GYM_ROOM
from johto_cianwood_pharmacy import CIANWOOD, NATIVE as CIANWOOD_IDS, PREFIX as PHARMACY
from johto_coastal_surf import EDGES as OCEAN_EDGES, IDS as COAST_IDS, ROUTE40, ROUTE41, STEP, _border_cell
from johto_ecruteak_approach import _named_commands
from johto_national_park import _attrs, _floor
from johto_olivine_approach import EDGES as LAND_EDGES, OLIVINE, PINNED as LAND_IDS, ROUTE39
from johto_olivine_services import PREFIX as SERVICES
from johto_opening import add_event
from johto_route42_surf import DIRECTIONS, _graph, _surface
from server.ruby_marshal import text

EVENT = "JH_J12_CIANWOOD_FLY_REWARD"
ALIASES = frozenset(("HM02", "HMFLY"))
DEG = {"North": 8, "South": 2, "West": 4, "East": 6}


def _roles(services, gym, coast, route39):
    if any(plan.get("ready") is not False for plan in (services, gym, coast)) or coast.get("native_crossing_only") is not True:
        raise ValueError("Use as composições costeiras reais ainda não instaladas")
    ids = {role: data[1] for role, data in COAST_IDS.items()}
    ids[ROUTE39] = LAND_IDS[ROUTE39][1]
    if (services["logical_ids"].get(OLIVINE) != ids[OLIVINE]
            or gym["logical_ids"].get(CIANWOOD) != ids[CIANWOOD]
            or any(coast["logical_ids"].get(role) != ids[role] for role in COAST_IDS)):
        raise ValueError("As identidades nativas da dupla Olivine/Cianwood não correspondem")
    maps = {OLIVINE: services["maps"][ids[OLIVINE]], CIANWOOD: gym["maps"][ids[CIANWOOD]],
            ROUTE40: coast["maps"][ids[ROUTE40]], ROUTE41: coast["maps"][ids[ROUTE41]], ROUTE39: route39}
    entrances = ((CIANWOOD, GYM + "ENTER", gym["logical_ids"].get(GYM_ROOM)),
                 (OLIVINE, SERVICES + "OLIVINE_POKEMON_CENTER", services["logical_ids"].get("JOHTO_OLIVINE_POKEMON_CENTER")))
    for role, name, mid in entrances:
        raw = _named_commands(maps[role], name, 201)
        if type(mid) is not int or len(raw) != 1 or raw[0][:2] != [0, mid]:
            raise ValueError("Não substitua o ginásio de Chuck nem o Centro de Olivine")
    pharmacy = _named_commands(maps[CIANWOOD], PHARMACY + "ENTER", 201)
    if len(pharmacy) != 1 or len(pharmacy[0]) < 5 or pharmacy[0][0] != 0:
        raise ValueError("Não substitua a farmácia existente")
    return ids, maps


def _arrival_table(ids, sizes, surfaces, occupied):
    # Native offset transform: adjacent rail cell index + to_offset - from_offset.
    land = LAND_EDGES[1]
    if (land[0], land[3]) != (LAND_IDS[ROUTE39][0], LAND_IDS[OLIVINE][0]):
        raise ValueError("O acesso original pela Rota 39 foi redefinido")
    edges = (*OCEAN_EDGES, (ROUTE39, land[1], land[2], OLIVINE, land[4], land[5]))
    stamps = {}
    for a, sa, oa, b, sb, ob in edges:
        out, back = STEP[sa][2:]
        count = sizes[a][0 if sa in ("North", "South") else 1]
        need_dry = a == ROUTE39
        need_wet = {a, b} == {ROUTE40, ROUTE41}
        forward, reverse = [], []
        for index in range(count):
            pa, pb = _border_cell(sizes[a], sa, index), _border_cell(sizes[b], sb, index + ob - oa)
            if (a, pa) in occupied or (b, pb) in occupied:
                continue
            left, right = surfaces[a].get(pa), surfaces[b].get(pb)
            if not (left and right and left[0] == right[0] and left[0] in ("water", "dry")):
                continue
            wet = left[0] == "water"
            if (need_dry and wet) or (need_wet and not wet) or left[1] & out or right[1] & back:
                continue
            forward.append([*pb, DEG[sa], wet])
            reverse.append([*pa, DEG[sb], wet])
        if not forward:
            raise ValueError("Não há testemunha real e recíproca de uma borda costeira")
        stamps[ids[a], ids[b]] = forward
        if a != ROUTE39:
            stamps[ids[b], ids[a]] = reverse
    return tuple([a, b, rows] for (a, b), rows in sorted(stamps.items()))


def build(*, olivine_services: dict, cianwood_gym: dict, coast: dict, route39,
          native_tilesets: list, fly_destinations: dict, native_town_map_fly_spots: dict,
          hm_item: str, registered_hm_moves: dict[str, str], fly_attendant_at: tuple[int, int],
          fly_attendant_sprite: str, approved_character_names: frozenset[str],
          dry_tags: frozenset[int], surf_tags: frozenset[int],
          safe_city_anchors: dict[str, tuple[int, int]]) -> dict:
    """Stage certified bindings and one native reward event, without registration.

    Town map fly destinations are exactly the reviewed native triples; no
    generated spot or inferred coordinate. The two anchors are dry reviewed
    points linking the towns to their existing coastal sidewalks.
    """
    ids, maps = _roles(olivine_services, cianwood_gym, coast, route39)
    if hm_item not in ALIASES or registered_hm_moves.get(hm_item) != "FLY":
        raise ValueError("Informe HM02 ou HMFLY realmente registrada como HM de Fly")
    if (not dry_tags or not surf_tags or 0 in surf_tags or dry_tags & surf_tags
            or any(type(tag) is not int or tag < 0 for tag in dry_tags | surf_tags)):
        raise ValueError("Forneça terreno seco e água Surf aprovados nas duas cidades")
    cities = {OLIVINE, CIANWOOD}
    if set(fly_destinations) != cities or set(safe_city_anchors) != cities:
        raise ValueError("Fly é limitado a alvos nativos de Olivine e Cianwood")
    if (not isinstance(fly_attendant_sprite, str) or ART_NAME.fullmatch(fly_attendant_sprite) is None
            or fly_attendant_sprite not in approved_character_names):
        raise ValueError("O NPC de Fly precisa de sprite existente e autorizado")
    occupied = set()
    sizes, surfaces = {}, {}
    for role, room in maps.items():
        props = _attrs(room)
        sizes[role] = (props["@width"], props["@height"])
        surfaces[role] = _surface(room, native_tilesets, surf_tags, dry_tags)
        for evt in props["@events"].values():
            if text(evt.attrs["@name"]) == EVENT:
                raise ValueError("O prêmio de Fly já está montado")
            occupied.add((role, (evt.attrs["@x"], evt.attrs["@y"])))
    stamps = _arrival_table(ids, sizes, surfaces, occupied)
    city_locations = {}
    for role in sorted(cities):
        target = fly_destinations[role]
        if (not isinstance(target, tuple) or len(target) != 3 or any(type(n) is not int for n in target)
                or target[0] != ids[role] or target not in native_town_map_fly_spots.get(ids[role], ())):
            raise ValueError("O destino deve coincidir exatamente com o catálogo nativo revisado")
        room = maps[role]
        landing, anchor = target[1:], safe_city_anchors[role]
        for point in (landing, anchor):
            _floor(room, native_tilesets, point)
            if (role, point) in occupied or surfaces[role].get(point, ("unknown",))[0] != "dry":
                raise ValueError("Fly requer piso seguro, fora de zonas de evento, nas duas cidades")
        blocked = {point for tag, point in occupied if tag == role}
        if role == CIANWOOD:
            _floor(room, native_tilesets, fly_attendant_at)
            if (fly_attendant_at in blocked or fly_attendant_at in (anchor, landing)
                    or surfaces[role].get(fly_attendant_at, ("unknown",))[0] != "dry"):
                raise ValueError("O NPC não pode bloquear chegada, passagem, praia ou acesso existente")
            if any(b == ids[CIANWOOD] and any(row[:2] == list(fly_attendant_at) for row in rows)
                   for _, b, rows in stamps):
                raise ValueError("O NPC não pode ocupar uma chegada nativa certificada")
            blocked.add(fly_attendant_at)
        dry = _graph(surfaces[role], anchor, {"dry"}, blocked)
        if landing not in dry:
            raise ValueError("Toda chegada Fly precisa de saída pela malha seca existente")
        if role == CIANWOOD and not any((fly_attendant_at[0] + dx, fly_attendant_at[1] + dy) in dry
                                       for dx, dy, _, _ in DIRECTIONS):
            raise ValueError("O prêmio de Fly precisa ser acessível pelo passeio seco de Cianwood")
        city_locations[ids[role]] = list(target)
    city = deepcopy(maps[CIANWOOD])
    add_event(city, EVENT, fly_attendant_at, event_page(
        script=f"BlueJohtoCoastalReturn.reward({ids[CIANWOOD]})", sprite=fly_attendant_sprite))
    return {"maps": {ids[CIANWOOD]: city}, "files": {},
            "pending_runtime": ("JohtoCoastalReturn.rb", "RegionalPolicy.rb"),
            "pending_registration": {"method": "BlueJohtoCoastalReturn.register",
                                     "hm": hm_item, "native_city_landings": city_locations,
                                     "certified_seam_arrivals": stamps},
            "no_early_heal": True, "native_coast_only": True, "ready": False}
