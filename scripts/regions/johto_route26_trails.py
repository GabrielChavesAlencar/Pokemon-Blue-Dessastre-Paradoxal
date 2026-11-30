"""Optional R26 source-only trainer/natively supported encounter overlay.

Reference chain pinned at pret/pokeheartgold 1bb969ba758933a0bc319bbf4017ea0a2ffda588:
src/data/map_headers.h -> ENCDATA_R26 / 027_R26, the R26 zone event,
trainer constants + trainers.json, and src/field/encounter_check.c.
No Nintendo DS positions/scripts/graphics or source files are imported.
"""
from __future__ import annotations

import re
from collections import defaultdict
from copy import deepcopy

from build_johto_events import event_page
from johto_authored_well import ART_NAME, PROTECTED
from johto_jasmine_residence import _map_event
from johto_opening import add_event
from johto_national_park import _attrs, _floor
from johto_radio_disguise import _walk
from johto_radio_tower_climb import HEADER, PBS
from johto_route26_approach import PREFIX as FROM_ROUTE, ROUTE26
from johto_route42_surf import Shore, _graph, _shore, _surface
from server.ruby_marshal import text
from stage import table_values

REF = "1bb969ba758933a0bc319bbf4017ea0a2ffda588"
PREFIX = "JH_J18_R26_TRAIL_"
TRAINER_FILES = ("PBS/trainer_types_johto_route26_trails.txt", "PBS/trainers_johto_route26_trails.txt")
ENCOUNTER_FILE = "PBS/encounters_johto_route26_water.txt"
LAND_ENCOUNTER_FILE = "PBS/encounters_johto_route26_trails.txt"
NATIVE_GRASS = 2  # TerrainTag::Grass in pinned Essentials v21.1; not TallGrass/UnderwaterGrass.
ENCOUNTERS = re.compile(r"PBS/encounters(?:_[^/]+)?\.txt", re.I)
MAP_HEADER = re.compile(r"^\s*\[(\d+)(?:\s*,[^\]]+)?\]\s*$")
TRAINERS = (
    ("Scott", "BLUE_JOHTO_R26_FISHERMAN", (("QWILFISH", 30), ("QWILFISH", 30), ("SEAKING", 34))),
    ("Vernon", "BLUE_JOHTO_R26_PSYCHIC", (("ESPEON", 36),)),
    ("Joyce", "BLUE_JOHTO_R26_ACE_F", (("PIKACHU", 36), ("BLASTOISE", 36))),
    ("Gaven", "BLUE_JOHTO_R26_ACE_M", (("VICTREEBEL", 32), ("KINGLER", 32), ("FLAREON", 32))),
    ("Jake", "BLUE_JOHTO_R26_ACE_M", (("PARASECT", 33), ("GOLDUCK", 35), ("VAPOREON", 33))),
    ("Jamie", "BLUE_JOHTO_R26_ACE_F", (("RAPIDASH", 36), ("FLAAFFY", 31))),
)
TYPES = {
    "BLUE_JOHTO_R26_FISHERMAN": ("Pescador", "Male"),
    "BLUE_JOHTO_R26_PSYCHIC": ("Psíquico", "Male"),
    "BLUE_JOHTO_R26_ACE_M": ("Treinador de Elite", "Male"),
    "BLUE_JOHTO_R26_ACE_F": ("Treinadora de Elite", "Female"),
}
SURF_WEIGHTS = (60, 30, 5, 4, 1)
ROD_WEIGHTS = (40, 30, 15, 10, 5)
# Grass is emitted only when a caller explicitly supplies one reviewed profile.
# The twenty water/fishing slots do not differ HG/SS. Night fishing
# substitutes SHELLDER into Good slot 4 / Super slot 2, already SHELLDER.
WATER = {
    "Water": (10, SURF_WEIGHTS, (("TENTACOOL", 30), ("TENTACOOL", 25),
                                ("TENTACRUEL", 30), ("TENTACRUEL", 30), ("TENTACRUEL", 30))),
    "OldRod": (25, ROD_WEIGHTS, (("MAGIKARP", 10), ("MAGIKARP", 10), ("MAGIKARP", 10),
                                ("TENTACOOL", 10), ("TENTACOOL", 10))),
    "GoodRod": (50, ROD_WEIGHTS, (("MAGIKARP", 20), ("TENTACOOL", 20), ("CHINCHOU", 20),
                                 ("SHELLDER", 20), ("CHINCHOU", 20))),
    "SuperRod": (75, ROD_WEIGHTS, (("CHINCHOU", 40), ("SHELLDER", 40), ("TENTACRUEL", 40),
                                  ("LANTURN", 40), ("TENTACRUEL", 40))),
}
LAND_REF = {
    "weight": (20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1),
    "rate": 25,
    "levels": (28, 28, 28, 28, 32, 32, 30, 30, 30, 30, 30, 30),
    "HEARTGOLD": {
        "morning_day": ("DODUO", "SANDSLASH", "DODUO", "SANDSLASH", "PONYTA", "PONYTA",
                        "DODUO", "DODUO", "RATICATE", "DODRIO", "RATICATE", "DODRIO"),
        "night": ("RATICATE", "SANDSLASH", "RATICATE", "SANDSLASH", "PONYTA", "PONYTA",
                  "RATICATE", "RATICATE", "QUAGSIRE", "QUAGSIRE", "QUAGSIRE", "QUAGSIRE"),
    },
    "SOULSILVER": {
        "morning_day": ("DODUO", "RATICATE", "DODUO", "RATICATE", "PONYTA", "PONYTA",
                        "DODUO", "DODUO", "RATICATE", "ARBOK", "RATICATE", "ARBOK"),
        "night": ("RATICATE", "RATICATE", "RATICATE", "RATICATE", "PONYTA", "PONYTA",
                  "DODUO", "DODUO", "QUAGSIRE", "ARBOK", "QUAGSIRE", "ARBOK"),
    },
}


def _conflicts(effective_pbs, route, encounters_enabled):
    if len({p.casefold() for p in effective_pbs}) != len(effective_pbs):
        raise ValueError("PBS duplicados não permitem compor a Rota 26")
    known = {name.casefold() for name in TYPES}
    for path, data in effective_pbs.items():
        if path.casefold() in {p.casefold() for p in (*TRAINER_FILES, ENCOUNTER_FILE, LAND_ENCOUNTER_FILE)}:
            raise ValueError("O conteúdo deste lote já existe")
        family = PBS.fullmatch(path)
        encounter = ENCOUNTERS.fullmatch(path)
        if not family and not encounter:
            continue
        for line in data.decode("utf-8-sig").splitlines():
            bare = line.partition("#")[0].strip()
            if family and family[1].casefold() != "items":
                h = HEADER.fullmatch(bare)
                if h and h[1].split(",", 1)[0].strip().casefold() in known:
                    raise ValueError("Dados do treinador já existem no catálogo efetivo")
            elif encounters_enabled and encounter:
                h = MAP_HEADER.fullmatch(bare)
                if h and int(h[1]) == route:
                    raise ValueError("A Rota 26 já tem encontros; não substituir seção instalada")


def _trainer_pbs(species, front_types):
    if not set(TYPES) <= front_types or not {mon for _, _, team in TRAINERS for mon, _ in team} <= species:
        raise ValueError("Os treinadores precisam de espécies e retratos nativos autorizados")
    kinds, rows = [], []
    for key, (title, gender) in TYPES.items():
        kinds += [f"[{key}]", f"Name = {title}", f"Gender = {gender}", ""]
    for name, key, team in TRAINERS:
        rows += [f"[{key},{name}]", "LoseText = Boa viagem pela Rota 26."]
        rows += [f"Pokemon = {mon},{level}" for mon, level in team]
        rows.append("")
    return {TRAINER_FILES[0]: ("\n".join(kinds) + "\n").encode("utf-8"),
            TRAINER_FILES[1]: ("\n".join(rows) + "\n").encode("utf-8")}


def _encounter_pbs(mid, methods, native_species, native_methods):
    if not set(methods) <= native_methods or not {mon for _, _, s in methods.values() for mon, _ in s} <= native_species:
        raise ValueError("Métodos e espécies de encontro precisam existir no compilador nativo")
    output = [f"[{mid:03d}]"]
    for method, (rate, weights, slots) in methods.items():
        if (type(rate) is not int or not 1 <= rate <= 100 or len(slots) != len(weights)
                or any(type(weight) is not int or weight <= 0 for weight in weights)
                or sum(weights) != 100
                or any(type(level) is not int or not 1 <= level <= 100 for _, level in slots)):
            raise ValueError("Distribuição fixa inválida")
        by_species = defaultdict(int)
        for weight, (species, level) in zip(weights, slots):
            by_species[species, level] += weight
        output.append(f"{method},{rate}")
        output.extend(f"    {weight},{species},{level}" for (species, level), weight in by_species.items())
    return ("\n".join(output) + "\n").encode("utf-8")


def _land_tables(profile):
    entry = LAND_REF[profile]
    levels = LAND_REF["levels"]
    specs = (("LandMorning", entry["morning_day"]), ("LandDay", entry["morning_day"]),
             ("LandNight", entry["night"]))
    if any(len(slots) != len(levels) for _, slots in specs):
        raise ValueError("A lista terrestre não corresponde às faixas pinadas")
    return {method: (LAND_REF["rate"], LAND_REF["weight"], tuple(zip(slots, levels)))
            for method, slots in specs}


def _actual_grass(room, tilesets, at):
    _floor(room, tilesets, at)
    attrs = _attrs(room)
    x, y = at
    w, h = attrs["@width"], attrs["@height"]
    _, cells = table_values(attrs["@data"].data, 3)
    _, tag_data = table_values(tilesets[attrs["@tileset_id"]].attrs["@terrain_tags"].data, 1)
    stack = [cells[x + w * (y + h * z)] for z in range(3)]
    if any(i >= len(tag_data) for i in stack if i):
        raise ValueError("Mapa com tile sem TerrainTag efetivo")
    return {tag_data[i] for i in stack if i and tag_data[i]} == {NATIVE_GRASS}


def build(*, approach: dict, native_tilesets: list, dry_tags: frozenset[int], safe_anchors: tuple,
          reviewed_people: dict[str, tuple[int, int]], sprites: dict[str, str],
          approved_character_names: frozenset[str], approved_front_types: frozenset[str],
          native_species: frozenset[str], effective_pbs: dict[str, bytes], native_methods: frozenset[str],
          source_ref: str, water_shore: Shore | None = None, water_anchor: tuple[int, int] | None = None,
          surf_tags: frozenset[int] = frozenset(), land_profile: str | None = None,
          grass_witness: tuple[int, int] | None = None) -> dict:
    if source_ref != REF:
        raise ValueError("Use somente o conjunto integral de evidência HG/SS revisado no commit indicado")
    if (approach.get("ready") is not False or approach.get("preserves_tohjo_exits") is not True
            or approach.get("beyond_gate_still_sealed") is not True
            or approach["pending_registration"]["method"] != "BlueJohtoRoute26Approach.register"):
        raise ValueError("Use somente Rota 26 autoral com saídas conhecidas")
    mid = approach["logical_ids"][ROUTE26]
    if type(mid) is not int or not 1 <= mid <= 999 or mid in PROTECTED:
        raise ValueError("O lote não escolhe MapID nem reutiliza Kanto")
    ids = {name for name, *_ in TRAINERS}
    if (set(reviewed_people) != ids or set(sprites) != ids or not isinstance(safe_anchors, tuple) or not safe_anchors
            or not dry_tags or any(type(x) is not int or x < 0 for x in dry_tags)
            or any(not isinstance(s, str) or not ART_NAME.fullmatch(s) or s not in approved_character_names
                   for s in sprites.values())):
        raise ValueError("São necessárias seis posições aprovadas, sem tradução automática de coordenadas")
    room = approach["maps"][mid]
    if any(text(ev.attrs.get("@name")).startswith(PREFIX) for ev in room.attrs["@events"].values()):
        raise ValueError("Desafiantes autorais já presentes na rota")
    plan = approach["pending_registration"]["links"]
    arrival = tuple(plan[0][3][1:3])
    doors = []
    for index, event_name in enumerate(("RETURN0", "GO1", "GO2")):
        event = _map_event(room, FROM_ROUTE + event_name).attrs
        pt = (event["@x"], event["@y"])
        if index > 0 and (event["@id"] != plan[index][1] or list(pt) != plan[index][2]):
            raise ValueError("Não mude as portas anteriores")
        doors.append(pt)
    points = tuple(reviewed_people[name] for name, *_ in TRAINERS)
    if len(set(points)) != len(TRAINERS):
        raise ValueError("Não posicione dois treinadores no mesmo lugar")
    water_enabled = water_shore is not None
    if water_enabled != (water_anchor is not None) or water_enabled != bool(surf_tags):
        raise ValueError("Água só com margem, âncora e terreno auditados juntos")
    land_enabled = land_profile is not None
    if land_enabled != (grass_witness is not None):
        raise ValueError("Grama só com perfil explícito e ponto real revisado")
    if land_enabled and (type(land_profile) is not str or land_profile not in ("HEARTGOLD", "SOULSILVER")
                         or NATIVE_GRASS not in dry_tags or not _actual_grass(room, native_tilesets, grass_witness)):
        raise ValueError("Confirme uma variante da Rota 26 e grama nativa comum, sem escolher automaticamente")
    anchors = (arrival, *safe_anchors, *((water_shore.land,) if isinstance(water_shore, Shore) else ()),
               *((grass_witness,) if land_enabled else ()))
    _walk(room, native_tilesets, dry_tags, anchors, tuple(doors), points)
    if water_enabled:
        if not isinstance(water_shore, Shore) or not surf_tags <= {6, 7} or dry_tags & surf_tags:
            raise ValueError("Escolha água comum revisada, não corrente/redemoinho")
        surf = _surface(room, native_tilesets, surf_tags, dry_tags)
        taken = {(ev.attrs["@x"], ev.attrs["@y"]) for ev in room.attrs["@events"].values()} | set(points)
        _shore(surf, water_shore, taken)
        if (water_anchor == water_shore.water or surf.get(water_anchor, ("unknown",))[0] != "water"
                or water_anchor not in _graph(surf, water_shore.water, {"water"}, taken)):
            raise ValueError("A margem precisa dar acesso a água efetiva, sem atravessar eventos")
    _conflicts(effective_pbs, mid, water_enabled or land_enabled)
    files = _trainer_pbs(native_species, approved_front_types)
    if land_enabled or water_enabled:
        methods = {}
        if land_enabled:
            methods.update(_land_tables(land_profile))
        if water_enabled:
            methods.update(WATER)
        filename = LAND_ENCOUNTER_FILE if land_enabled else ENCOUNTER_FILE
        files[filename] = _encounter_pbs(mid, methods, native_species, native_methods)
    route = deepcopy(room)
    actors = []
    for index, (name, _, _) in enumerate(TRAINERS):
        neutral = event_page(script="nil", touch=True)
        neutral.attrs["@trigger"] = 0
        new = add_event(route, PREFIX + name, reviewed_people[name], neutral)
        show = event_page(script=f"BlueJohtoRoute26Trails.talk({index})", sprite=sprites[name])
        show.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
        new.attrs["@pages"].append(show)
        actors.append([new.attrs["@id"], list(reviewed_people[name])])
    return {"maps": {mid: route}, "files": files, "logical_ids": {ROUTE26: mid},
            "runtime": ("JohtoRoute26Approach.rb", "JohtoRoute26Trails.rb"),
            "pending_registration": {"method": "BlueJohtoRoute26Trails.register", "mid": mid, "actors": actors},
            "water_encounters_staged": water_enabled, "land_policy_still_unbound": not land_enabled,
            "land_encounter_profile": land_profile, "land_encounters_staged": land_enabled,
            "preserves_old_route_and_exits": True, "ready": False}
