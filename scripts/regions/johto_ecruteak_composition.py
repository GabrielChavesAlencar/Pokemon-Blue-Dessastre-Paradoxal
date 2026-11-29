"""Pure, fail-closed composition of the reviewed Ecruteak J11 source slices.

This is not a publisher, updater, ready marker, or installer. It produces
pending bytes on a later explicit call; it has no filesystem entry point,
runtime hooks, slot selection, or automatic application.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

import johto_burned_tower as burned
import johto_dance_theater as dance
import johto_ecruteak_approach as arrival
import johto_morty_gym as morty
import johto_roamer_contract as roaming
import johto_route42_surf as surf
from build_johto_events import ruby
from johto_qa import EVENT_CLASSES
from johto_sudowoodo_corridor import PARK, PINNED as SOUTHERN, ROUTE36, ROUTE37
from stage import serialize
from server.ruby_marshal import RubyObject, loads

REQUIRED_ROOMS = {dance.SYMBOL, burned.FOYER, burned.BASEMENT, morty.SYMBOL}
HEX = re.compile(r"[a-f0-9]{64}")
REF = re.compile(r"[a-f0-9]{40}")
META_PATTERN = re.compile(r"PBS/map_metadata(?:_[^/]+)?\.txt", re.I)
META_HEADER = re.compile(r"^\s*\[\s*([0-9]+)\s*\]\s*(?:#.*)?$")
META = "PBS/map_metadata_johto_ecruteak_j11.txt"
POLICY = "scripts/battle_polish/RegionalPolicy.rb"
FRONT = re.compile(r"Graphics/Trainers/[A-Za-z0-9_]+\.png")
CHAR = re.compile(r"Graphics/Characters/([A-Za-z0-9_ .()-]+)\.png")
PNG = b"\x89PNG\r\n\x1a\n"
CITY = arrival.CITY
CITY_ID = arrival.PINNED[CITY][1]
R42_ID = surf.PINNED[surf.ROUTE42][1]


@dataclass(frozen=True)
class ReviewedInputs:
    registry_ref: str
    binding_ids: dict[str, int]
    source_hashes: dict[str, str]
    native_pbs_hashes: dict[str, str]
    outgoing_pbs_hashes: dict[str, str]
    installed_assets_hashes: dict[str, str]
    assembled_south_hashes: dict[int, str]
    physical_ids: frozenset[int]
    # RMXP can have reviewed editor grouping MapInfos without MapNNN files.
    mapinfo_only_ids: frozenset[int] = frozenset()


@dataclass(frozen=True)
class InteriorMaterial:
    template_map_id: int
    floor: int
    wall: int
    lantern_tile: int | None = None


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _verify(label, incoming, expected):
    if set(incoming) != set(expected):
        raise ValueError(label + ": alterou a lista de arquivos que foi revisada")
    for key, blob in incoming.items():
        digest = expected[key]
        if not isinstance(digest, str) or HEX.fullmatch(digest) is None or not isinstance(blob, bytes) or _sha(blob) != digest:
            raise ValueError(f"{label}: revisão de {key} mudou")


def _selected(label, values, expected):
    if not isinstance(values, dict) or set(values) != set(expected):
        raise ValueError(label + ": argumentos de localização/arte incompletos ou inesperados")
    return values.copy()


def _append_unique(output, additions, original=()):
    blocked = {path.casefold() for path in (*output, *original)}
    for name, data in additions.items():
        if name.casefold() in blocked:
            raise ValueError("Não sobrescrever arquivo PBS ou runtime já presente: " + name)
        output[name] = data
        blocked.add(name.casefold())


def _map_path(mid):
    return f"Data/Map{mid:03d}.rxdata"


def _material(piece: InteriorMaterial, source, tilesets: list) -> dict:
    if not isinstance(piece, InteriorMaterial) or type(piece.template_map_id) is not int:
        raise ValueError("A planta precisa de um modelo nativo auditado")
    template = loads(source[_map_path(piece.template_map_id)])
    if not isinstance(template, RubyObject) or template.name != "RPG::Map":
        raise ValueError("Modelo de interior nativo inválido")
    tid = template.attrs.get("@tileset_id")
    if type(tid) is not int or not 0 < tid < len(tilesets):
        raise ValueError("O modelo de interior não possui tileset conhecido")
    return {"template": template, "interior_tileset": tilesets[tid],
            "floor": piece.floor, "wall": piece.wall}


def _approved_labels(known_infos: dict, rooms: dict[int, str], foyer: int, basement: int) -> bytes:
    if not known_infos or any(mid in known_infos for mid in rooms):
        raise ValueError("A composição de Ecruteak só pode incluir MapInfos novos")
    try:
        order = max(info.attrs["@order"] for info in known_infos.values()) + 1
    except (AttributeError, TypeError, KeyError, ValueError) as exc:
        raise ValueError("MapInfos nativo inconsistente") from exc
    merged = known_infos.copy()
    for mid, label in sorted(rooms.items()):
        merged[mid] = ruby("RPG::MapInfo", name=label.encode("utf-8"),
                           parent_id=(foyer if mid == basement else CITY_ID),
                           order=order, expanded=False, scroll_x=0, scroll_y=0)
        order += 1
    return serialize(merged)


def _new_metadata(rooms: dict[int, str], native_pbs: dict, outgoing_pbs: dict) -> bytes:
    for name, blob in {**native_pbs, **outgoing_pbs}.items():
        if not META_PATTERN.fullmatch(name):
            continue
        for line in blob.decode("utf-8-sig").splitlines():
            h = META_HEADER.fullmatch(line)
            if h and int(h[1]) in rooms:
                raise ValueError("Um novo interior já está no map_metadata: " + name)
    return "".join(f"[{mid:03d}]\nName = {label}\nSnapEdges = true\nBicycle = false\n\n"
                   for mid, label in sorted(rooms.items())).encode("utf-8")


def compose(*, review: ReviewedInputs, source_files: dict[str, bytes],
            native_pbs: dict[str, bytes], outgoing_pbs: dict[str, bytes],
            installed_assets: dict[str, bytes], southern: dict,
            materials: dict[str, InteriorMaterial], registered_species: frozenset[str],
            registered_item_moves: dict[str, str], approach: dict, theater: dict,
            tower: dict, gym: dict, route42: dict, roamer_review: dict | None = None) -> dict:
    """Stage the exact reviewed dependencies once, in order, without activation.

    source_files contains raw MapInfos/Tilesets, native city/Route42,
    reviewed interior donors and the exact Johto stage rows under
    Johto/approved-stage.json. outgoing_pbs is the pending prior Johto
    overlay, including the effective connection files. installed_assets
    is an approved catalog for verification only; no sprites copied.

    Current preview files are not changed. For already occupied Johto
    positions, prospective bytes only come from these scoped builders.
    """
    if not isinstance(review, ReviewedInputs) or not isinstance(review.registry_ref, str) or REF.fullmatch(review.registry_ref) is None:
        raise ValueError("Informe uma revisão oficial de registro e dados de aprovação")
    _verify("Base nativa", source_files, review.source_hashes)
    _verify("PBS nativo", native_pbs, review.native_pbs_hashes)
    _verify("Sobreposição Johto anterior", outgoing_pbs, review.outgoing_pbs_hashes)
    _verify("Sprite autorizado", installed_assets, review.installed_assets_hashes)
    names = set()
    for path, blob in installed_assets.items():
        match = CHAR.fullmatch(path)
        if not (match or FRONT.fullmatch(path)) or not blob.startswith(PNG):
            raise ValueError("Recurso gráfico nativo inesperado: " + path)
        if match:
            names.add(match[1])
    names = frozenset(names)

    south_index = {SOUTHERN[key][1] for key in (PARK, ROUTE36, ROUTE37)}
    south_maps = southern.get("maps", {})
    if not south_index <= set(south_maps) or set(review.assembled_south_hashes) != south_index:
        raise ValueError("Preserve os três mapas montados de J10 em suas revisões revisadas")
    _verify("Corredor sul fixado",
            {mid: serialize(south_maps[mid], EVENT_CLASSES) for mid in south_index},
            review.assembled_south_hashes)
    if set(materials) != {"theater", "tower", "gym"}:
        raise ValueError("Forneça os três materiais físicos revisados")
    city = loads(source_files[_map_path(CITY_ID)])
    route = loads(source_files[_map_path(R42_ID)])
    tilesets = loads(source_files["Data/Tilesets.rxdata"])
    infos = loads(source_files["Data/MapInfos.rxdata"])
    raw_stage = json.loads(source_files["Johto/approved-stage.json"].decode("utf-8-sig"))
    source_rows = raw_stage.get("maps") if isinstance(raw_stage, dict) else None
    if not isinstance(tilesets, list) or not isinstance(infos, dict) or not isinstance(source_rows, list):
        raise ValueError("O inventário nativo e o palco Johto precisam de dados RMXP íntegros")
    rows = [row for row in source_rows if row.get("symbol") == CITY]
    if len(rows) != 1:
        raise ValueError("Use a identidade real de Ecruteak uma única vez")
    row = rows[0]
    if (any(type(mid) is not int or not 1 <= mid <= 999 for mid in review.physical_ids)
            or not {CITY_ID, R42_ID, arrival.PINNED[ROUTE37][1]} <= set(infos) & review.physical_ids
            or set(infos) - review.physical_ids != review.mapinfo_only_ids):
        raise ValueError("MapInfos e inventário dos mapas físicos revisados precisam concordar")
    occupied = frozenset(set(infos) | review.physical_ids)
    binding = review.binding_ids.copy()
    if (set(binding) != REQUIRED_ROOMS or len(set(binding.values())) != len(REQUIRED_ROOMS)
            or any(type(mid) is not int or not 1 <= mid <= 999 or mid in occupied for mid in binding.values())):
        raise ValueError("As quatro reservas individuais precisam ser oficiais, livres e inequívocas")
    if registered_item_moves.get("HM03") != "SURF":
        raise ValueError("O HM03 real de Surf não está no catálogo revisado")

    routes = _selected("Chegada", approach, {"route_endpoint", "city_endpoint", "guide_at", "guide_sprite"})
    interior = _selected("Teatro", theater, {"city_endpoint", "performer_sprite", "rocket_sprite", "spectator_sprite"})
    floors = _selected("Torre", tower, {"city_endpoint", "rival_sprite", "eusine_sprite", "beast_sprites"})
    leader = _selected("Ginásio", gym, {"city_endpoint", "morty_sprite", "guide_sprite"})
    water = _selected("Rota 42", route42, {"city_endpoint", "route_endpoint", "near", "far",
                      "reviewed_surf_tags", "reviewed_dry_tags"})

    # Later mount must still review protected native edges. Effective inputs
    # are explicitly pinned above and neither builder writes back to them.
    effective_connections = {**native_pbs, **outgoing_pbs}
    plan = arrival.build(stage_rows=source_rows, city=city, southern_corridor=southern,
                         tilesets=tilesets, installed_character_names=names,
                         assembled_connection_pbs=effective_connections, **routes)
    map_objects = plan["maps"].copy()
    pbs = {}
    labels = {}
    runtime = set(plan.get("runtime", ()))
    used_front = set()
    required_trainers = []

    def fold(lot, expected):
        if set(lot["maps"]) != set(expected) or (set(lot["maps"]) & set(map_objects)) - {CITY_ID}:
            raise ValueError("Um construtor tentou substituir um mapa fora do seu papel autorizado")
        map_objects.update(lot["maps"])
        _append_unique(pbs, lot.get("files", {}), (*native_pbs, *outgoing_pbs))
        labels.update(lot.get("labels", {}))
        runtime.update(lot.get("runtime", ()))
        runtime.update(lot.get("required_runtime", ()))
        used_front.update(lot.get("required_front_sprites", ()))
        required_trainers.extend(lot.get("required_trainer_keys", ()))

    def context():
        return {"stage_row": row, "city_tilesets": tilesets,
                "occupied_ids": occupied | frozenset(map_objects),
                "installed_character_names": names, "registered_species": registered_species,
                "native_pbs": native_pbs, "overlay_pbs": {**outgoing_pbs, **pbs}}

    dance_plan = dance.build(city=plan["maps"][CITY_ID],
                             reserved_binding={dance.SYMBOL: binding[dance.SYMBOL]},
                             **_material(materials["theater"], source_files, tilesets), **context(), **interior)
    fold(dance_plan, {CITY_ID, binding[dance.SYMBOL]})
    tower_plan = burned.build(dance_overlay=dance_plan,
                              reserved_bindings={x: binding[x] for x in (burned.FOYER, burned.BASEMENT)},
                              **_material(materials["tower"], source_files, tilesets), **context(), **floors)
    fold(tower_plan, {CITY_ID, binding[burned.FOYER], binding[burned.BASEMENT]})
    gym_plan = morty.build(tower_overlay=tower_plan, reserved_binding={morty.SYMBOL: binding[morty.SYMBOL]},
                           lantern_tile=materials["gym"].lantern_tile,
                           **_material(materials["gym"], source_files, tilesets), **context(), **leader)
    fold(gym_plan, {CITY_ID, binding[morty.SYMBOL]})
    route_plan = surf.build(source_rows=source_rows, gym_overlay=gym_plan, route42=route,
                            native_tilesets=tilesets, assembled_connection_pbs=effective_connections, **water)
    fold(route_plan, {CITY_ID, R42_ID})

    if set(labels) != set(binding.values()) or not used_front <= set(installed_assets):
        raise ValueError("Mapas ou retratos de batalha aprovados ficaram faltando na composição")
    if len(required_trainers) != len(set(required_trainers)):
        raise ValueError("Uma identidade de treinador foi repetida entre os lotes")
    _append_unique(pbs, {META: _new_metadata(labels, native_pbs, outgoing_pbs)},
                   (*native_pbs, *outgoing_pbs))

    generated = {}
    roaming_status = "DEFERRED_UNTIL_NATIVE_SLOT_REVIEW"
    if roamer_review is not None:
        args = _selected("Roamers", roamer_review, {"approved", "native_rows", "approved_switches",
                         "reviewed_johto_routes", "local_engine_reset_evidence"})
        if not args["reviewed_johto_routes"] <= occupied:
            raise ValueError("As rotas dos roamers precisam constar do inventário físico revisado")
        plan_roamers = roaming.build(**args)
        generated = plan_roamers["generated"]
        runtime.add("JohtoRoamers.rb")
        roaming_status = "PREPARED_BINDINGS_ONLY_NOT_RELEASED"

    output = {_map_path(mid): serialize(room, EVENT_CLASSES) for mid, room in map_objects.items()}
    output["Data/MapInfos.rxdata"] = _approved_labels(infos, labels, binding[burned.FOYER], binding[burned.BASEMENT])
    output.update(pbs)
    return {
        "status": "SOURCE_OVERLAY_STAGED_IN_MEMORY_NOT_INSTALLED",
        "registry_ref": review.registry_ref,
        "pending_files": output,
        "runtime_paths_to_mount_later": sorted(POLICY if name == "RegionalPolicy.rb" else f"scripts/regions/{name}"
                                               for name in runtime),
        "generated_optional_roamer_source_unmounted": generated,
        "roaming_status": roaming_status,
        "reviewed_map_roles": binding,
        "pending_runtime_conditions": {"required_trainer_keys": required_trainers,
                                       "route42_theater_scope": (R42_ID, binding[dance.SYMBOL])},
        "ready": False,
    }
