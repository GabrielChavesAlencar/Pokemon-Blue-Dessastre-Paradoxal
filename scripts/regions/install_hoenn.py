"""Install or migrate the audited Hoenn catalog in the main Decades game.

Unlike pilot_hoenn.stage, this NEVER copies a game, overwrites System/Scripts,
changes mkxp/save paths, or runs donor event scripts. Dry-run is the default.
The local author's ZIP + pinned Git tree are required for the first import.
No donor assets are committed to Git or redistributed by this utility.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import tempfile
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from audit import ROOT
from hoenn_catalog import (
    CATALOG_REVISION as LATEST_CATALOG_REVISION, LEGACY_SOURCE_IDS, MAP_RANGE, approved_source_ids,
    marker_bytes, validate_manifest, verify_markers,
)
from hoenn_h05_coast import COAST_BORDERS, ROUTES as COAST_ROUTES, coast_overlay, coast_paths, verify_coast
from hoenn_h09 import (
    FALLARBOR_FIELD, ITEMS as FALLARBOR_ITEMS, ROUTE115, ROUTE115_INSTALLED_ART, fallarbor_overlay,
    installed_paths as fallarbor_paths, route115_paths, verify_fallarbor,
)
from hoenn_h10 import FIELD as LAVARIDGE_NORMAN_FIELD, overlay as h10_overlay, paths as h10_paths, verify as verify_h10
from hoenn_h11 import FIELD as WEATHER_FORTREE_FIELD, overlay as h11_overlay, paths as h11_paths, verify as verify_h11
from hoenn_h11_routes import (
    FIELD as H11_ROUTES_FIELD, SLAB as SCORCHED_SLAB, TRAINERS as H11_ROUTES_TRAINERS, overlay as h11_routes_overlay,
    paths as h11_routes_paths, verify as verify_h11_routes,
)
from hoenn_h12_lilycove import (
    FIELD as LILYCOVE_FIELD, overlay as lilycove_overlay,
    paths as lilycove_paths, verify as verify_lilycove,
)
from hoenn_h12_pyre import (
    ADDITIONS as PYRE_MAPS, FIELD as PYRE_FIELD, ITEMS as PYRE_ITEMS, TRAINERS as PYRE_TRAINERS,
    ENCOUNTERS as PYRE_ENCOUNTERS, overlay as pyre_overlay, paths as pyre_paths, verify as verify_pyre,
)
from hoenn_h13_aqua import (
    FIELD as AQUA_HIDEOUT_FIELD, overlay as aqua_overlay, paths as aqua_paths, verify as verify_aqua,
)
from hoenn_h13_mossdeep import (
    FIELD as MOSSDEEP_FIELD, TRAINERS as MOSSDEEP_TRAINERS,
    overlay as mossdeep_overlay, paths as mossdeep_paths, verify as verify_mossdeep,
)
from hoenn_qa_phase1 import check_source, check_tree
from hoenn_stage6 import BIKE_ITEMS, BIKE_PBS
from pilot_hoenn import (
    EVENT_CLASSES, START, UPSTREAM, SOURCE_MAPS, Source, allocate_hoenn_map_ids,
    append_event, build_overlay, command, event_page, hoenn_maps_in_use, open_tile,
    plan_hoenn_map_ids, ruby, serialize,
)
from hoenn_h16_pillar import SKY_PILLAR_ENTRY_FIELD, sky_pillar_entry_overlay, sky_pillar_entry_paths
from hoenn_h17_ever_grande import (
    FIELD as EVER_GRANDE_FIELD, B1F_FIELD, B2F_FIELD, ever_grande_overlay, ever_grande_paths,
    b1f_overlay, b1f_paths, b2f_overlay, b2f_paths, FIELD_MOVES, DARK_FLOORS, b2f_field_overlay,
)
from hoenn_h18_steven import FIELD as STEVEN_FIELD, TRAINERS as STEVEN_TRAINERS, steven_overlay, steven_paths
from hoenn_h16_juan import (
    FIELD as SOOTOPOLIS_TRAINERS_FIELD, TRAINERS as SOOTOPOLIS_TRAINERS,
    gym_trainer_paths, gym_trainers_overlay,
)
from hoenn_h14_dive import (
    FIELD as ROUTE126_DIVE_FIELD, LINKS as DIVE_LINKS, NETWORK_FIELD as DIVE_NETWORK_FIELD,
    ROUTE105_FIELD, ROUTE129_FIELD, network_overlay, network_paths, route105_overlay, route105_paths,
    route129_overlay, route129_paths,
    verify as verify_dive, verify_network,
    CURRENT_FIELD, CURRENT_TRAINERS, current_paths, verify_current_content,
    SHIP_FIELD, SHIP_ACCESS, SHIP_NAMES, ship_paths, ship_overlay,
    SEAFLOOR_ENTRY_FIELD, seafloor_entry_paths, seafloor_entry_overlay,
    ROUTE124_FIELD, ROUTE124_BOTTOM, route124_paths, route124_overlay,
    SOOTOPOLIS_CRISIS_FIELD, sootopolis_crisis_overlay, sootopolis_crisis_paths,
    SEAFLOOR_OBSTACLES_FIELD, seafloor_obstacle_overlay, seafloor_obstacle_paths,
)
from prepare_hoenn_source import inspect_zip
from hoenn_stage10 import LEGACY_VOID_SURF_BORDERS, RESTORED_SURF_BORDERS
from install_kanto import verify_installed as verify_kanto
from server.ruby_marshal import RubyData, RubyObject, loads

MAIN = (ROOT / "game").resolve()
MANIFEST = Path("Data/blue-hoenn-install.json")
START_MARKER = Path("Data/blue-hoenn-start.txt")
READY_MARKER = Path("Data/blue-hoenn-ready.txt")
CONNECTIONS = "PBS/map_connections.txt"
COMPILE_REQUEST = "Data/blue-compile-request.txt"
PLUGIN_CACHE = "Data/PluginScripts.rxdata"
COMPACT = "Data/blue-hoenn-pilot.txt"
MAP_INFOS = "Data/MapInfos.rxdata"
MAP_METADATA = "PBS/map_metadata_hoenn_pilot.txt"
HOENN_BIKES_FIELD = "hoenn_bikes"
CYCLING_COURSE_FIELD = "cycling_course"
CYCLING_COURSE_MAP = 114
CYCLING_HURDLE = (10, 55)
CYCLING_HURDLE_NAME = "HN7_CyclingCourseHurdle"
CYCLING_HURDLE_SCRIPT = "BlueHoennPilot.cycling_course_bump"
CYCLING_HURDLE_SPRITE = "Object rock"
OLDALE = 12
OLDALE_HOUSES = 15
HOUSES_SOURCE = "Data/Map015.rxdata"
HOUSES_SHA = "019abf8ae9c67aaa0bc27f129e1363b1fa2c8587"
HOUSES_NAME = "Casas de Oldale"
# Exterior door, interior exit. Arrival is one floor tile clear of the trigger.
HOUSE_DOORS = (((5, 7), (5, 10)), ((15, 16), (23, 9)))
OLDALE_SIGNS = (("TOWN", 11, 9), ("CENTER", 7, 16), ("MART", 15, 6))
JOURNAL = "Data/.blue-hoenn-install-journal.json"
LOCK = "Data/.blue-hoenn-install.lock"
SURF_LAYOUT = 2
RUSTBORO_LAYOUT = 1
RUSTBORO_LAYOUT_FIELD = "rustboro_layout"
RUSTBORO_LAYOUT_SOURCES = (24, 48, 157)
RUSTBORO_STAIRS = (((4, 19), (4, 3)), ((5, 58), (27, 58)), ((25, 58), (47, 58)))
RUSTURF_ROCKS = ((29, 9), (29, 10))
RUSTURF_GATE_CHECK = b"BlueHoennPilot.rusturf_shortcut_open?"
RUSTURF_GATE_DENIED = b"BlueHoennPilot.rusturf_east_gate"
VERDANTURF_FIELD = "verdanturf_services"
VERDANTURF_MAPS = (48, 132, 133, 157)
VERDANTURF_TRAINER_PBS = "PBS/trainers_hoenn_pilot.txt"
ROUTE117_TRAINERS = (
    ((21, 10), "LASS", "Nara", "trainer_LASS", (("ODDISH", 17), ("ROSELIA", 18))),
    ((46, 8), "YOUNGSTER", "Breno", "trainer_YOUNGSTER", (("POOCHYENA", 17), ("ELECTRIKE", 18))),
)
VERDANTURF_EVENTS = (
    (133, "HN8_DaycareCounter", (4, 6), "BlueHoennPilot.daycare_info", ""),
    (157, "HN8_RusturfWest", (27, 9), "BlueHoennPilot.rusturf_couple", "NPC_DPP_PokeMart_Man"),
    (157, "HN8_RusturfEast", (31, 9), "BlueHoennPilot.rusturf_couple", "trainer_LASS"),
    *((132, f"HN8_Route117_{name}", point, f'BlueHoennPilot.battle_stage3(:{kind}, "{name}", 132)', sprite)
      for point, kind, name, sprite, _team in ROUTE117_TRAINERS),
)
DEWFORD_LAYOUT = 1
DEWFORD_LAYOUT_FIELD = "dewford_layout"
DEWFORD_DARK_SOURCES = (31, 160, 161)
DEWFORD_ACTORS = (
    (28, "HN5_DewfordOldRod", (12, 14), "BlueHoennPilot.old_rod_fisherman", "trainer_FISHERMAN"),
    (30, "HN5_DewfordShore", (8, 5), "BlueHoennPilot.sign_stage5(:DEWFORD_SHORE)", "trainer_LASS"),
    (30, "HN5_DewfordSupplies", (26, 7), "BlueHoennPilot.sign_stage5(:DEWFORD_SUPPLIES)", "trainer_HIKER"),
    (30, "HN5_DewfordPier", (43, 6), "BlueHoennPilot.sign_stage5(:DEWFORD_PIER)", "NPC_DPP_PokeMart_Man"),
)
GRANITE_ITEMS = (
    (160, "B1F_POKE_BALL", (22, 26), "POKEBALL", True),
    (161, "B2F_REPEL", (11, 9), "REPEL", True),
    (161, "B2F_RARE_CANDY", (36, 9), "RARECANDY", True),
    (161, "B2F_EVERSTONE_EAST", (35, 11), "EVERSTONE", False),
    (161, "B2F_EVERSTONE_CENTER", (22, 16), "EVERSTONE", False),
)
DEWFORD_EVENT_SOURCES = (28, 30, 160, 161)
GRANITE_PASSAGE_FIELD = "granite_passage"
GRANITE_PASSAGE_SOURCE = 159
SLATEPORT_SERVICES_FIELD = "slateport_services"
SLATEPORT_ACTORS = (
    (32, "HN6_MarketHerbs", (7, 40), "BlueHoennPilot.slateport_shop(:HERBS)", "trainer_LASS"),
    (32, "HN6_MarketSupplies", (11, 45), "BlueHoennPilot.slateport_shop(:SUPPLIES)", "NPC_DPP_PokeMart_Man"),
    (33, "HN6_HarborDesk", (13, 13), "BlueHoennPilot.slateport_harbor", "trainer_FISHERMAN"),
    (112, "HN6_BeachRefreshments", (8, 5), "BlueHoennPilot.slateport_shop(:REFRESHMENTS)", "NPC_DPP_PokeMart_Man"),
)
SLATEPORT_SERVICE_SOURCES = (32, 33, 112)
COAST_SOURCES = frozenset(COAST_ROUTES)
PLUGIN = "Plugins/ZZZZZ Blue Hoenn Pilot/HoennPilot.rb"
REQUIRED = (
    "Data/MapInfos.rxdata", "Data/Tilesets.rxdata", PLUGIN,
    "PBS/trainers_hoenn_pilot.txt", "PBS/trainer_types_hoenn_pilot.txt",
    "PBS/encounters_hoenn_pilot.txt", "PBS/map_metadata_hoenn_pilot.txt",
    "Data/blue-hoenn-pilot.txt",
)
ALLOWED_REPLACE = frozenset({
    "Data/MapInfos.rxdata", "Data/Tilesets.rxdata", "PBS/map_connections.txt",
})
FORBIDDEN = frozenset({
    "Data/System.rxdata", "Data/Scripts.rxdata", "Game.ini", "mkxp.json",
    "Hoenn pilot.json", "Data/blue-hoenn-test-stops.txt",
    "Data/blue-hoenn-compile-request.txt",
})
HEX = re.compile(r"^[a-f0-9]{64}$")
MIGRATION_BACKUP = re.compile(r"hoenn-v2-\d{8}T\d{12}Z")
MIGRATION_FILES = frozenset({
    CONNECTIONS, COMPILE_REQUEST, PLUGIN_CACHE, PLUGIN, COMPACT,
    MANIFEST.as_posix(), START_MARKER.as_posix(), READY_MARKER.as_posix(),
})


# The historical binary ZIP may still ship the prior catalog. Normal local
# installs and the Android source updater always select the current catalog.
CATALOG_REVISION = (min(8, LATEST_CATALOG_REVISION) if os.getenv("BLUE_HOENN_BINARY_PACKAGE") == "1"
                    else LATEST_CATALOG_REVISION)


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def safe_file(game: Path, relative: str) -> Path:
    path = Path(relative)
    if (path.is_absolute() or ".." in path.parts or not path.parts or
            path.parts[0] not in {"Data", "PBS", "Graphics", "Audio", "Plugins"}):
        raise ValueError(f"Arquivo fora do escopo Hoenn: {relative}")
    target = game / path
    if target.is_symlink() or any(parent.is_symlink() for parent in
                                  list(target.parents)[:-1] if parent != game.parent):
        raise ValueError(f"Symlink recusado: {relative}")
    if not target.resolve().is_relative_to(game):
        raise ValueError(f"Arquivo fora da pasta do jogo: {relative}")
    return target


def atomic(path: Path, contents: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".blue-hoenn-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(contents)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def detect_existing(game: Path) -> str:
    present = (game / MANIFEST).exists() or (game / START_MARKER).exists()
    partial = (game / "Data/blue-hoenn-pilot.txt").exists() or \
              (game / "PBS/trainers_hoenn_pilot.txt").exists() or \
              (game / PLUGIN).exists()
    return "installed" if present else "partial" if partial else "absent"


def verify_installed(game: Path, *, allow_pending: bool = False) -> dict:
    """Read-only after installation; never infer verification from a marker."""
    if not allow_pending and safe_file(game, JOURNAL).exists():
        raise ValueError("A migração de Hoenn precisa ser retomada pelo instalador.")
    proof_file = safe_file(game, MANIFEST.as_posix())
    if not proof_file.is_file():
        raise ValueError("Hoenn ainda não está integrada.")
    data = json.loads(proof_file.read_bytes())
    maps = validate_manifest(data)
    verify_markers(lambda name: safe_file(game, name).read_bytes(), data)
    entries = data.get("installed_sha256")
    if not isinstance(entries, dict) or not entries:
        raise ValueError("Manifesto sem hashes dos arquivos Hoenn.")
    for rel in [*REQUIRED, *(f"Data/Map{mid:03}.rxdata" for mid in maps.values())]:
        path = safe_file(game, rel)
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Arquivo de Hoenn ausente: {rel}")
    for rel in (PLUGIN, COMPACT, "PBS/trainers_hoenn_pilot.txt", "PBS/encounters_hoenn_pilot.txt"):
        path = safe_file(game, rel)
        if not HEX.fullmatch(entries.get(rel, "")) or sha(path.read_bytes()) != entries[rel]:
            raise ValueError(f"Hoenn modificada ou não auditada: {rel}")
    if data["schema"] == 2:
        infos = loads(safe_file(game, "Data/MapInfos.rxdata").read_bytes())
        if not isinstance(infos, dict) or not set(maps.values()) <= infos.keys():
            raise ValueError("MapInfos não contém todos os MapIDs aprovados de Hoenn.")
    if OLDALE_HOUSES in maps:
        verify_oldale_doors(lambda rel: safe_file(game, rel).read_bytes(), maps)
    read = lambda rel: safe_file(game, rel).read_bytes()
    if RUSTBORO_LAYOUT_FIELD in data:
        if type(data[RUSTBORO_LAYOUT_FIELD]) is not int or data[RUSTBORO_LAYOUT_FIELD] != RUSTBORO_LAYOUT:
            raise ValueError("Revisão desconhecida das conexões de Rustboro.")
        verify_rustboro_layout(load_rustboro_maps(read, maps), maps, rusturf_locked=VERDANTURF_FIELD not in data)
    if DEWFORD_LAYOUT_FIELD in data:
        if type(data[DEWFORD_LAYOUT_FIELD]) is not int or data[DEWFORD_LAYOUT_FIELD] != DEWFORD_LAYOUT:
            raise ValueError("Revisão desconhecida do conteúdo de Dewford.")
        verify_dewford_layout(lambda rel: safe_file(game, rel).read_bytes(), maps)
    if GRANITE_PASSAGE_FIELD in data:
        if type(data[GRANITE_PASSAGE_FIELD]) is not int or data[GRANITE_PASSAGE_FIELD] != 1:
            raise ValueError("Revisão desconhecida da passagem de Granite Cave.")
        granite_passage(safe_file(game, map_path(maps[GRANITE_PASSAGE_SOURCE])).read_bytes())
    if SLATEPORT_SERVICES_FIELD in data:
        if type(data[SLATEPORT_SERVICES_FIELD]) is not int or data[SLATEPORT_SERVICES_FIELD] != 1:
            raise ValueError("Revisão desconhecida dos serviços de Slateport.")
        verify_slateport_services(lambda rel: safe_file(game, rel).read_bytes(), maps)
    if HOENN_BIKES_FIELD in data:
        if type(data[HOENN_BIKES_FIELD]) is not int or data[HOENN_BIKES_FIELD] != 1:
            raise ValueError("Revisão desconhecida das bicicletas de Hoenn.")
        bikes = safe_file(game, BIKE_PBS).read_bytes()
        if bikes != BIKE_ITEMS or sha(bikes) != entries.get(BIKE_PBS):
            raise ValueError("O PBS das bicicletas de Hoenn não está auditado.")
        cycling_metadata(safe_file(game, MAP_METADATA).read_bytes(), maps)
    if CYCLING_COURSE_FIELD in data:
        if type(data[CYCLING_COURSE_FIELD]) is not int or data[CYCLING_COURSE_FIELD] != 1:
            raise ValueError("Revisão desconhecida do treino de bicicleta de Hoenn.")
        cycling_course(safe_file(game, map_path(maps[CYCLING_COURSE_MAP])).read_bytes())
    if VERDANTURF_FIELD in data:
        if type(data[VERDANTURF_FIELD]) is not int or data[VERDANTURF_FIELD] != 1:
            raise ValueError("Revisão desconhecida de Verdanturf e Rusturf.")
        verify_verdanturf(read, maps)
    if FALLARBOR_FIELD in data or ROUTE115 in maps:
        if type(data.get(FALLARBOR_FIELD)) is not int or data[FALLARBOR_FIELD] != 1 or ROUTE115 not in maps:
            raise ValueError("Revisão desconhecida de Fallarbor e Mt. Chimney.")
        verify_fallarbor(read, maps)
        for rel in (FALLARBOR_ITEMS, ROUTE115_INSTALLED_ART, MAP_METADATA):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Fallarbor modificado ou não auditado: {rel}.")
    if COAST_SOURCES <= maps.keys():
        verify_coast(lambda rel: safe_file(game, rel).read_bytes(), maps)
    if LAVARIDGE_NORMAN_FIELD in data:
        if type(data[LAVARIDGE_NORMAN_FIELD]) is not int or data[LAVARIDGE_NORMAN_FIELD] != 1 or ROUTE115 not in maps:
            raise ValueError("Revisão desconhecida de Lavaridge e Petalburg.")
        verify_h10(read, maps)
    if WEATHER_FORTREE_FIELD in data:
        if type(data[WEATHER_FORTREE_FIELD]) is not int or data[WEATHER_FORTREE_FIELD] != 1 or ROUTE115 not in maps:
            raise ValueError("Revisão desconhecida do Instituto Meteorológico e de Fortree.")
        verify_h11(read, maps)
        for rel in h11_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Fortree modificado ou não auditado: {rel}.")
    if H11_ROUTES_FIELD in data or SCORCHED_SLAB in maps:
        if (type(data.get(H11_ROUTES_FIELD)) is not int or data[H11_ROUTES_FIELD] != 1 or
                SCORCHED_SLAB not in maps or WEATHER_FORTREE_FIELD not in data):
            raise ValueError("Revisão desconhecida das Rotas 120 e 121.")
        verify_h11_routes(read, maps)
        for rel in h11_routes_paths(maps) - {MAP_INFOS}:
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo das Rotas 120 e 121 modificado ou não auditado: {rel}.")
    if LILYCOVE_FIELD in data:
        if type(data[LILYCOVE_FIELD]) is not int or data[LILYCOVE_FIELD] != 1 or H11_ROUTES_FIELD not in data:
            raise ValueError("Revisão desconhecida dos serviços de Lilycove.")
        verify_lilycove(read, maps)
        for rel in lilycove_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Lilycove modificado ou não auditado: {rel}.")
    if PYRE_FIELD in data or PYRE_MAPS.keys() & maps.keys():
        if (type(data.get(PYRE_FIELD)) is not int or data[PYRE_FIELD] != 1 or
                not PYRE_MAPS.keys() <= maps.keys() or LILYCOVE_FIELD not in data):
            raise ValueError("Revisão desconhecida do corredor de Mt. Pyre.")
        verify_pyre(read, maps)
        for rel in pyre_paths(maps) - {MAP_INFOS}:
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo do corredor H12 modificado ou não auditado: {rel}.")
    if AQUA_HIDEOUT_FIELD in data:
        if type(data[AQUA_HIDEOUT_FIELD]) is not int or data[AQUA_HIDEOUT_FIELD] != 1 or PYRE_FIELD not in data:
            raise ValueError("Revisão desconhecida do esconderijo Aqua.")
        verify_aqua(read, maps)
        for rel in aqua_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo do esconderijo Aqua modificado ou não auditado: {rel}.")
    if MOSSDEEP_FIELD in data:
        if type(data[MOSSDEEP_FIELD]) is not int or data[MOSSDEEP_FIELD] != 1 or AQUA_HIDEOUT_FIELD not in data:
            raise ValueError("Revisão desconhecida de Mossdeep.")
        verify_mossdeep(read, maps)
        for rel in mossdeep_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Mossdeep modificado ou não auditado: {rel}.")
    if ROUTE126_DIVE_FIELD in data:
        if type(data[ROUTE126_DIVE_FIELD]) is not int or data[ROUTE126_DIVE_FIELD] != 1 or MOSSDEEP_FIELD not in data:
            raise ValueError("Revisão desconhecida de Dive na Rota 126.")
        if DIVE_NETWORK_FIELD not in data:
            verify_dive(read, maps)
            if sha(read(MAP_METADATA)) != entries.get(MAP_METADATA):
                raise ValueError("Metadados da Rota 126 modificados ou não auditados.")
    route129 = ROUTE129_FIELD in data
    if route129 and (type(data[ROUTE129_FIELD]) is not int or data[ROUTE129_FIELD] != 1 or
                     DIVE_NETWORK_FIELD not in data):
        raise ValueError("Revisão desconhecida de Dive na Rota 129.")
    route105 = ROUTE105_FIELD in data
    if (256 in maps) != route105 or (route105 and
            (type(data[ROUTE105_FIELD]) is not int or data[ROUTE105_FIELD] != 1 or not route129)):
        raise ValueError("Revisão desconhecida de Dive na Rota 105.")
    ship = SHIP_FIELD in data
    ship_keys = SHIP_NAMES.keys() & maps.keys()
    if (ship_keys and not ship) or (ship and
            (ship_keys != SHIP_NAMES.keys() or type(data[SHIP_FIELD]) is not int or
             data[SHIP_FIELD] != 1 or CURRENT_FIELD not in data)):
        raise ValueError("Revisão desconhecida do Navio Abandonado.")
    route124 = ROUTE124_FIELD in data
    if (ROUTE124_BOTTOM in maps) != route124 or (route124 and
            (type(data[ROUTE124_FIELD]) is not int or data[ROUTE124_FIELD] != 1 or not ship)):
        raise ValueError("Revisão desconhecida da Rota 124 submersa.")
    if DIVE_NETWORK_FIELD in data:
        if type(data[DIVE_NETWORK_FIELD]) is not int or data[DIVE_NETWORK_FIELD] != 1 or ROUTE126_DIVE_FIELD not in data:
            raise ValueError("Revisão desconhecida da malha de Dive.")
        verify_network(read, maps, route129=route129, route105=route105, ship=ship, route124=route124)
        expected = network_paths(maps)
        if route129:
            expected.update(route129_paths(maps))
        if route105:
            expected.update(route105_paths(maps[256], maps[107]))
        if ship:
            expected.update(ship_paths(maps))
        if route124:
            expected.update(route124_paths(maps[ROUTE124_BOTTOM]))
        for rel in expected:
            raw = read(rel)
            digest = entries.get(rel)
            if sha(raw) == digest:
                continue
            if rel == MAP_INFOS:
                from sinnoh_shared import extends_verified_mapinfos

                if extends_verified_mapinfos(game, raw, digest):
                    continue
            raise ValueError(f"Arquivo da malha de Dive modificado ou não auditado: {rel}.")
    if CURRENT_FIELD in data:
        if type(data[CURRENT_FIELD]) is not int or data[CURRENT_FIELD] != 1 or not route105:
            raise ValueError("Revisão desconhecida das correntes de Hoenn.")
        verify_current_content(read, maps)
        for rel in current_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo das correntes modificado ou não auditado: {rel}.")
    if SEAFLOOR_ENTRY_FIELD in data:
        if type(data[SEAFLOOR_ENTRY_FIELD]) is not int or data[SEAFLOOR_ENTRY_FIELD] != 1 or not ship:
            raise ValueError("Revisão desconhecida da entrada da Seafloor Cavern.")
        seafloor_entry_overlay(read, maps)
        for rel in seafloor_entry_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo da entrada da Seafloor alterado ou não auditado: {rel}.")
    if SOOTOPOLIS_CRISIS_FIELD in data:
        if type(data[SOOTOPOLIS_CRISIS_FIELD]) is not int or data[SOOTOPOLIS_CRISIS_FIELD] != 1 or SEAFLOOR_ENTRY_FIELD not in data:
            raise ValueError("Revisão desconhecida da sequência de Sootopolis.")
        sootopolis_crisis_overlay(read, maps)
        for rel in sootopolis_crisis_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo da crise em Sootopolis alterado ou não auditado: {rel}.")
    if SEAFLOOR_OBSTACLES_FIELD in data:
        if type(data[SEAFLOOR_OBSTACLES_FIELD]) is not int or data[SEAFLOOR_OBSTACLES_FIELD] != 1 or SOOTOPOLIS_CRISIS_FIELD not in data:
            raise ValueError("Revisão desconhecida dos obstáculos da Seafloor Cavern.")
        seafloor_obstacle_overlay(read, maps)
        for rel in seafloor_obstacle_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo dos obstáculos da Seafloor Cavern alterado ou não auditado: {rel}.")
    if SKY_PILLAR_ENTRY_FIELD in data:
        if type(data[SKY_PILLAR_ENTRY_FIELD]) is not int or data[SKY_PILLAR_ENTRY_FIELD] != 1 or SOOTOPOLIS_CRISIS_FIELD not in data:
            raise ValueError("Revisão desconhecida da entrada de Sky Pillar.")
        sky_pillar_entry_overlay(read, maps)
        for rel in sky_pillar_entry_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo da entrada de Sky Pillar alterado ou não auditado: {rel}.")
    if SOOTOPOLIS_TRAINERS_FIELD in data:
        if type(data[SOOTOPOLIS_TRAINERS_FIELD]) is not int or data[SOOTOPOLIS_TRAINERS_FIELD] != 1 or SKY_PILLAR_ENTRY_FIELD not in data:
            raise ValueError("Revisão desconhecida dos treinadores de Sootopolis.")
        gym_trainers_overlay(read, maps)
        for rel in gym_trainer_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo do ginásio de Sootopolis alterado ou não auditado: {rel}.")
    if EVER_GRANDE_FIELD in data:
        if type(data[EVER_GRANDE_FIELD]) is not int or data[EVER_GRANDE_FIELD] != 1:
            raise ValueError("Revisão desconhecida de Ever Grande Sul.")
        ever_grande_overlay(read, maps)
        for rel in ever_grande_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Ever Grande alterado ou não auditado: {rel}.")
    if B1F_FIELD in data:
        if type(data[B1F_FIELD]) is not int or data[B1F_FIELD] != 1 or EVER_GRANDE_FIELD not in data:
            raise ValueError("Revisão desconhecida de Victory Road B1F.")
        b1f_overlay(read, maps)
        for rel in b1f_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Victory Road alterado ou não auditado: {rel}.")
    if B2F_FIELD in data:
        if type(data[B2F_FIELD]) is not int or data[B2F_FIELD] != 1 or B1F_FIELD not in data:
            raise ValueError("Revisão desconhecida de Victory Road B2F.")
        b2f_overlay(read, maps)
        for rel in b2f_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo do B2F alterado ou não auditado: {rel}.")
    if FIELD_MOVES in data:
        if type(data[FIELD_MOVES]) is not int or data[FIELD_MOVES] != 1 or B2F_FIELD not in data:
            raise ValueError("Revisão desconhecida das técnicas de Victory Road.")
        b2f_field_overlay(read, maps)
        dark_map_metadata(read(MAP_METADATA), maps, DARK_FLOORS)
        if sha(read(MAP_METADATA)) != entries.get(MAP_METADATA):
            raise ValueError("Metadados de Victory Road alterados ou não auditados.")
    if STEVEN_FIELD in data:
        if type(data[STEVEN_FIELD]) is not int or data[STEVEN_FIELD] != 1 or MOSSDEEP_FIELD not in data:
            raise ValueError("Revisão desconhecida do desafio de Steven.")
        steven_overlay(read, maps)
        for rel in steven_paths(maps):
            if sha(read(rel)) != entries.get(rel):
                raise ValueError(f"Arquivo de Steven alterado ou não auditado: {rel}.")
    return {"status": "integrated_files_ready_for_native_QA", "maps": len(maps),
            "start": data["start"], "town": data["town"], "schema": data["schema"],
            "shared_save": True, "game_exe_tested_here": False}



def reconcile_surf_connections(raw: bytes, mapping: dict[int, int]) -> bytes:
    """Recognize either complete Hoenn layout, preserving every unrelated row."""
    from hoenn_qa_phase2 import ALL_BORDERS

    def row(border):
        a, side_a, offset_a, b, side_b, offset_b = border
        return ",".join(map(str, (mapping[a], side_a, offset_a,
                                  mapping[b], side_b, offset_b)))

    expected = (*ALL_BORDERS, *COAST_BORDERS) if COAST_SOURCES <= mapping.keys() else ALL_BORDERS
    current = Counter(map(row, expected))
    restored = [row(border) for border in RESTORED_SURF_BORDERS]
    obsolete = {row(border) for border in LEGACY_VOID_SURF_BORDERS}
    legacy = current - Counter(restored) + Counter(obsolete)
    owned = set(mapping.values())
    lines = raw.splitlines(keepends=True)
    observed = Counter()
    kept = []
    for index, line in enumerate(lines):
        encoding = "utf-8-sig" if index == 0 else "utf-8"
        cells = [cell.strip() for cell in line.decode(encoding).split("#", 1)[0].split(",")]
        body = ",".join(cells)
        if len(cells) == 6 and any(cell.isdecimal() and int(cell) in owned
                                   for cell in (cells[0], cells[3])):
            observed[body] += 1
        if body not in obsolete:
            kept.append(line)
    if observed == current:
        return raw
    if observed != legacy:
        raise ValueError("As conexões de Hoenn têm uma edição, duplicata ou migração parcial desconhecida.")
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    prefix = b"".join(kept)
    if prefix and not prefix.endswith(b"\n"):
        prefix += newline
    return prefix + newline.join(line.encode("ascii") for line in restored) + newline


@contextmanager
def installation_lock(game: Path):
    # The OS releases the lock if the process exits during a journaled write.
    with safe_file(game, LOCK).open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def optional_bytes(path: Path) -> bytes | None:
    return path.read_bytes() if path.exists() else None


def optional_sha(blob: bytes | None) -> str | None:
    return sha(blob) if blob is not None else None


def migration_backup(name: str) -> Path:
    root = ROOT / ".blue-backups"
    if not isinstance(name, str) or not MIGRATION_BACKUP.fullmatch(name) or root.is_symlink():
        raise ValueError("Pasta de backup da migração de Hoenn inválida.")
    result = root / name
    if result.is_symlink():
        raise ValueError("Pasta de backup indireta da migração de Hoenn.")
    return result


def map_path(map_id: int) -> str:
    return f"Data/Map{map_id:03}.rxdata"


def oldale_doors(mapping: dict[int, int]):
    town, houses = mapping[OLDALE], mapping[OLDALE_HOUSES]
    for number, ((outside_x, outside_y), (inside_x, inside_y)) in enumerate(HOUSE_DOORS, 1):
        yield town, f"HN_OLDALE_HOUSE_{number}", (outside_x, outside_y), (houses, inside_x, inside_y - 1, 8)
        yield houses, f"HN_OLDALE_EXIT_{number}", (inside_x, inside_y), (town, outside_x, outside_y + 1, 2)


def verify_oldale_doors(read, mapping: dict[int, int]) -> None:
    # The native compiler can insert transfer animations into authored pages.
    # Check the actual targets and triggers so that this rewrite is harmless.
    worlds = {mid: loads(read(map_path(mid))) for mid in (mapping[OLDALE], mapping[OLDALE_HOUSES])}
    for source, name, at, target in oldale_doors(mapping):
        matches = [
            event.attrs for event in worlds[source].attrs["@events"].values()
            if event.attrs["@name"] == name.encode("ascii")
        ]
        if len(matches) != 1 or (matches[0]["@x"], matches[0]["@y"]) != at:
            raise ValueError(f"Porta de Oldale ausente ou deslocada: {name}")
        pages = matches[0]["@pages"]
        if len(pages) != 1 or pages[0].attrs["@trigger"] != 1:
            raise ValueError(f"Gatilho de porta de Oldale inválido: {name}")
        transfers = [cmd.attrs["@parameters"][:5] for cmd in pages[0].attrs["@list"]
                     if cmd.attrs["@code"] == 201]
        if transfers != [[0, *target]]:
            raise ValueError(f"Destino de porta de Oldale inválido: {name}")


def oldale_overlay(read, mapping: dict[int, int], source: Source | None = None) -> dict[str, bytes]:
    """Join both Oldale doors to the pinned rooms using the existing Hoenn tileset."""
    candidates = (source.data / HOUSES_SOURCE, source.data / Path(HOUSES_SOURCE).name) if source else ()
    if any(path.exists() or path.is_symlink() for path in candidates):
        raw = source.read(HOUSES_SOURCE)
    else:
        from ensure_hoenn_source import INSTALL_TREE, STAGE, PinnedDownloader
        raw = PinnedDownloader(INSTALL_TREE, STAGE).file(HOUSES_SOURCE).read_bytes()
    if hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() != HOUSES_SHA:
        raise ValueError("Geometria das casas de Oldale fora da revisão auditada.")

    town_id, houses_id = mapping[OLDALE], mapping[OLDALE_HOUSES]
    town_file, houses_file = map_path(town_id), map_path(houses_id)
    town, houses = loads(read(town_file)), loads(raw)
    tiles = loads(read("Data/Tilesets.rxdata"))
    interiors = [index for index, tile in enumerate(tiles) if tile is not None and
                 tile.attrs["@tileset_name"] == b"BLUE_HOENN_RSE_Interior General"]
    if (len(interiors) != 1 or not isinstance(houses, RubyObject) or
            houses.name != "RPG::Map" or houses.attrs["@tileset_id"] != 31):
        raise ValueError("Tileset auditado das casas de Oldale não encontrado.")
    quiet = ruby("RPG::AudioFile", name=b"", volume=100, pitch=100)
    houses.attrs.update({
        "@events": {}, "@tileset_id": interiors[0], "@encounter_list": [],
        "@encounter_step": 30, "@autoplay_bgm": False, "@autoplay_bgs": False,
        "@bgm": quiet, "@bgs": quiet,
    })
    worlds = {town_id: town, houses_id: houses}
    for mid, name, (x, y), (dest, dest_x, dest_y, direction) in oldale_doors(mapping):
        origin, target = worlds[mid], worlds[dest]
        if (not open_tile(origin, tiles[origin.attrs["@tileset_id"]], x, y) or
                not open_tile(target, tiles[target.attrs["@tileset_id"]], dest_x, dest_y)):
            raise ValueError(f"Porta de Oldale bloqueada: {name}")
        if any((event.attrs["@x"], event.attrs["@y"]) == (dest_x, dest_y)
               for event in target.attrs["@events"].values()):
            raise ValueError(f"Chegada de porta de Oldale ocupada: {name}")
        page = event_page(warp=(dest, dest_x, dest_y), touch=True)
        page.attrs["@list"][0].attrs["@parameters"][4] = direction
        append_event(origin, name, x, y, page)

    for sign, x, y in OLDALE_SIGNS:
        page = event_page(script=f"BlueHoennPilot.sign(:OLDALE_{sign})")
        page.attrs["@through"] = True
        append_event(town, f"HN_OLDALE_SIGN_{sign}", x, y, page)

    infos = loads(read(MAP_INFOS))
    if houses_id in infos:
        raise ValueError("MapID das casas de Oldale já registrado.")
    name = HOUSES_NAME.encode("utf-8")
    infos[houses_id] = ruby(
        "RPG::MapInfo", name=name, parent_id=town_id,
        order=max(info.attrs.get("@order", 0) for info in infos.values()) + 1,
        expanded=False, scroll_x=0, scroll_y=0,
    )
    metadata = read(MAP_METADATA)
    if re.search(rb"(?m)^\s*\[0*" + str(houses_id).encode("ascii") + rb"\]", metadata):
        raise ValueError("Metadados das casas de Oldale já registrados.")
    return {
        town_file: serialize(town, EVENT_CLASSES),
        houses_file: serialize(houses, EVENT_CLASSES),
        MAP_INFOS: serialize(infos),
        MAP_METADATA: metadata.rstrip(b"\r\n") + f"\n[{houses_id}]\nName = ".encode("ascii") + name + b"\n",
    }


def load_rustboro_maps(read, mapping):
    return {key: loads(read(map_path(mapping[key]))) for key in RUSTBORO_LAYOUT_SOURCES}


def rustboro_event(world, name, at):
    events = [event.attrs for event in world.attrs["@events"].values()
              if event.attrs["@name"] == name.encode("ascii")]
    if len(events) != 1 or (events[0]["@x"], events[0]["@y"]) != at:
        raise ValueError(f"Evento obrigatório de Rustboro ausente ou deslocado: {name}")
    return events[0]


def rustboro_stairs(map_id):
    for number, (first, second) in enumerate(RUSTBORO_STAIRS, 1):
        yield f"HN4_RustboroStair_{number}_A", first, (map_id, second[0], second[1] + 1)
        yield f"HN4_RustboroStair_{number}_B", second, (map_id, first[0], first[1] + 1)


def rusturf_doors(mapping):
    yield 48, "HN_DOOR_98_A", (8, 1), (mapping[157], 34, 20)
    yield 157, "HN_DOOR_98_B", (34, 21), (mapping[48], 8, 2)


def verify_rustboro_layout(worlds, mapping, *, rusturf_locked: bool = True) -> None:
    transfers = [(24, name, at, dest, False) for name, at, dest in rustboro_stairs(mapping[24])]
    transfers.extend((key, name, at, dest, rusturf_locked) for key, name, at, dest in rusturf_doors(mapping))
    for key, name, at, dest, gated in transfers:
        pages = rustboro_event(worlds[key], name, at)["@pages"]
        if len(pages) != 1 or pages[0].attrs["@trigger"] != 1:
            raise ValueError(f"Gatilho de Rustboro não auditado: {name}")
        commands = [cmd.attrs for cmd in pages[0].attrs["@list"]]
        targets = [(cmd["@parameters"][:4], cmd["@indent"]) for cmd in commands if cmd["@code"] == 201]
        if targets != [([0, *dest], int(gated))]:
            raise ValueError(f"Transferência de Rustboro não auditada: {name}")
        if gated:
            first = commands[0]
            if (first["@code"] != 111 or first["@indent"] != 0 or
                    first["@parameters"] != [12, RUSTURF_GATE_CHECK]):
                raise ValueError(f"Porta de Rusturf sem a condição de Rock Smash: {name}")
    for number, at in enumerate(RUSTURF_ROCKS, 1):
        name = f"HN4_RusturfRock_{number}"
        event = rustboro_event(worlds[157], name, at)
        if len(event["@pages"]) != 2:
            raise ValueError(f"Pedra de Rusturf incompleta: {name}")
        initial, cleared = (p.attrs for p in event["@pages"])
        cleared_condition = cleared["@condition"].attrs
        if (initial["@through"] or initial["@trigger"] != 0 or not cleared["@through"] or
                cleared_condition["@self_switch_valid"] is not True or
                cleared_condition["@self_switch_ch"] != b"A"):
            raise ValueError(f"Bloqueio da pedra de Rusturf inválido: {name}")


def rustboro_overlay(game: Path, read, mapping) -> dict[str, bytes]:
    worlds = load_rustboro_maps(read, mapping)
    houses, tunnel = worlds[24], worlds[157]
    tiles = loads(read("Data/Tilesets.rxdata"))
    house_tiles = tiles[houses.attrs["@tileset_id"]]
    for name, (x, y), (dest, dest_x, dest_y) in rustboro_stairs(mapping[24]):
        if not (open_tile(houses, house_tiles, x, y) and open_tile(houses, house_tiles, dest_x, dest_y)):
            raise ValueError(f"Escada de Rustboro sem piso auditado: {name}")
        append_event(houses, name, x, y, event_page(warp=(dest, dest_x, dest_y), touch=True))

    for key, name, at, dest in rusturf_doors(mapping):
        pages = rustboro_event(worlds[key], name, at)["@pages"]
        if len(pages) != 1 or pages[0].attrs["@trigger"] != 1:
            raise ValueError(f"A porta de Rusturf diverge do gatilho auditado: {name}")
        original = pages[0].attrs["@list"]
        old_targets = [c.attrs["@parameters"][:4] for c in original if c.attrs["@code"] == 201]
        if old_targets != [[0, *dest]]:
            raise ValueError(f"A porta de Rusturf diverge da conexão auditada: {name}")
        denied = command(355, RUSTURF_GATE_DENIED)
        denied.attrs["@indent"] = 1
        wrapped = original[:-1]
        for cmd in wrapped:
            cmd.attrs["@indent"] += 1
        pages[0].attrs["@list"] = [
            command(111, 12, RUSTURF_GATE_CHECK), *wrapped,
            command(411), denied, command(412), command(0),
        ]

    sprite = "Object_RockSmash"
    art = safe_file(game, f"Graphics/Characters/{sprite}.png")
    if not art.is_file() or not art.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Sprite local para Rock Smash ausente.")
    for number, (x, y) in enumerate(RUSTURF_ROCKS, 1):
        if not open_tile(tunnel, tiles[tunnel.attrs["@tileset_id"]], x, y):
            raise ValueError("Piso das pedras de Rusturf indisponível.")
        page = event_page(script="nil", sprite=sprite)
        event_id = append_event(tunnel, f"HN4_RusturfRock_{number}", x, y, page)
        page.attrs["@list"][0] = command(355, f"BlueHoennPilot.rusturf_rock({event_id})".encode("ascii"))
        cleared = event_page(script="nil")
        cleared.attrs["@condition"].attrs["@self_switch_valid"] = True
        cleared.attrs["@through"] = True
        cleared.attrs["@list"] = [command(0)]
        tunnel.attrs["@events"][event_id].attrs["@pages"].append(cleared)

    verify_rustboro_layout(worlds, mapping)
    return {map_path(mapping[key]): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}


def route117_trainer_pbs(raw: bytes, *, apply: bool = False) -> bytes:
    sections = []
    text = raw.replace(b"\r\n", b"\n")
    for _point, kind, name, _sprite, team in ROUTE117_TRAINERS:
        header = f"[{kind},{name},132]".encode("ascii")
        body = b"LoseText = Foi uma boa batalha!\n" + b"".join(
            f"Pokemon = {species},{level}\n".encode("ascii") for species, level in team
        )
        matches = re.findall(rb"(?m)^" + re.escape(header) + rb"\n", text)
        expected = header + b"\n" + body
        if not matches and apply:
            sections.append(expected)
        elif len(matches) != 1 or expected not in text:
            raise ValueError(f"Equipe da Rota 117 fora do contrato: {name}")
    return raw if not sections else raw.rstrip(b"\r\n") + b"\n" + b"".join(sections)


def verify_verdanturf(read, mapping) -> None:
    route117_trainer_pbs(read(VERDANTURF_TRAINER_PBS))
    worlds = {key: loads(read(map_path(mapping[key]))) for key in (132, 133, 157)}
    for key, name, point, script, sprite in VERDANTURF_EVENTS:
        pages = rustboro_event(worlds[key], name, point)["@pages"]
        if len(pages) != 1:
            raise ValueError(f"Evento de Verdanturf com páginas inesperadas: {name}")
        attrs = pages[0].attrs
        commands = attrs["@list"]
        if (attrs["@trigger"] != 0 or attrs["@through"] != (not sprite) or
                attrs["@graphic"].attrs["@character_name"] != sprite.encode("utf-8") or
                len(commands) != 2 or commands[0].attrs["@code"] != 355 or
                commands[0].attrs["@parameters"] != [script.encode("ascii")]):
            raise ValueError(f"Interação de Verdanturf ou Rusturf fora do contrato: {name}")


def verdanturf_overlay(read, mapping) -> dict[str, bytes]:
    worlds = {key: loads(read(map_path(mapping[key]))) for key in VERDANTURF_MAPS}
    for key, name, point, dest in rusturf_doors(mapping):
        pages = rustboro_event(worlds[key], name, point)["@pages"]
        if len(pages) != 1:
            raise ValueError(f"Porta de Verdanturf com páginas inesperadas: {name}")
        attrs = pages[0].attrs
        original = attrs["@list"]
        if (attrs["@trigger"] != 1 or len(original) < 6 or
                original[0].attrs["@code"] != 111 or original[0].attrs["@parameters"] != [12, RUSTURF_GATE_CHECK] or
                [cmd.attrs["@code"] for cmd in original[-4:]] != [411, 355, 412, 0] or
                [cmd.attrs["@parameters"][:4] for cmd in original if cmd.attrs["@code"] == 201] != [[0, *dest]]):
            raise ValueError(f"Transferência original de Rusturf não auditada: {name}")
        exit_path = original[1:-4]
        for cmd in exit_path:
            cmd.attrs["@indent"] -= 1
        attrs["@list"] = [*exit_path, command(0)]

    tiles = loads(read("Data/Tilesets.rxdata"))
    def empty_floor(world, x, y):
        return open_tile(world, tiles[world.attrs["@tileset_id"]], x, y) and not any(
            (event.attrs["@x"], event.attrs["@y"]) == (x, y) for event in world.attrs["@events"].values()
        )

    if not empty_floor(worlds[157], 32, 9):
        raise ValueError("O casal não tem piso seguro para se reunir em Rusturf.")
    for key, name, (x, y), script, sprite in VERDANTURF_EVENTS:
        if not empty_floor(worlds[key], x, y):
            raise ValueError(f"Interação sem piso livre em Verdanturf ou Rusturf: {name}")
        page = event_page(script=script, sprite=sprite)
        page.attrs["@through"] = not sprite
        append_event(worlds[key], name, x, y, page)

    output = {map_path(mapping[key]): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}
    output[VERDANTURF_TRAINER_PBS] = route117_trainer_pbs(read(VERDANTURF_TRAINER_PBS), apply=True)
    verify_verdanturf(output.__getitem__, mapping)
    return output


def cycling_metadata(raw: bytes, mapping: dict[int, int], *, apply: bool = False) -> bytes:
    mid = mapping[114]
    sections = list(re.finditer(
        rb"(?m)^\[0*" + str(mid).encode("ascii") + rb"\][ \t]*(\r?\n)([^\[]*)",
        raw,
    ))
    if len(sections) != 1:
        raise ValueError("Seção de ambiente da Cycling Road ausente ou duplicada.")
    section = sections[0]
    entries = re.findall(rb"(?m)^[ \t]*BicycleAlways[ \t]*=([^\r\n]*)", section[2])
    if len(entries) == 1 and entries[0].split(b"#", 1)[0].strip() == b"true":
        return raw
    if entries or not apply:
        raise ValueError("Configuração de bicicleta obrigatória da Cycling Road inválida.")
    index = section.start(2)
    return raw[:index] + b"BicycleAlways = true" + section[1] + raw[index:]


def cycling_course(raw: bytes, *, apply: bool = False) -> bytes:
    road = loads(raw)
    width, height = road.attrs["@width"], road.attrs["@height"]
    # The course uses the existing paved platform. Protect the landing
    # tiles and the fallback position from placing the rider over water.
    cells = road.attrs["@data"].data
    x, y = CYCLING_HURDLE
    if width <= x + 2 or height <= y:
        raise ValueError("Plataforma de treino de bicicleta ausente.")
    for column in range(x - 1, x + 3):
        index = 20 + 2 * (column + width * (y + 2 * height))
        if struct.unpack_from("<H", cells, index)[0] != 2106:
            raise ValueError("Piso da plataforma de bicicleta fora do trecho auditado.")
    events = road.attrs["@events"]
    near = [event for event in events.values()
            if event.attrs["@y"] == y and x - 1 <= event.attrs["@x"] <= x + 2]
    if not near and apply:
        page = event_page(script=CYCLING_HURDLE_SCRIPT, sprite=CYCLING_HURDLE_SPRITE, touch=True)
        page.attrs["@through"] = False
        append_event(road, CYCLING_HURDLE_NAME, x, y, page)
        return serialize(road, EVENT_CLASSES)
    if len(near) == 1 and near[0].attrs["@x"] == x and near[0].attrs["@name"] == CYCLING_HURDLE_NAME.encode():
        pages = near[0].attrs["@pages"]
        if len(pages) == 1:
            attrs = pages[0].attrs
            commands = attrs["@list"]
            if (attrs["@trigger"] == 1 and attrs["@through"] is False and
                    attrs["@graphic"].attrs["@character_name"] == CYCLING_HURDLE_SPRITE.encode() and
                    len(commands) == 2 and commands[0].attrs["@code"] == 355 and
                    commands[0].attrs["@parameters"] == [CYCLING_HURDLE_SCRIPT.encode()]):
                return raw
    raise ValueError("Obstáculo do treino de bicicleta ausente ou fora da posição auditada.")


def dark_map_metadata(raw: bytes, mapping: dict[int, int], sources: tuple[int, ...],
                      *, apply: bool = False) -> bytes:
    targets = {mapping[key] for key in sources}
    headers = list(re.finditer(rb"(?m)^\[([0-9]+)\][ \t]*(\r?\n)", raw))
    dark_line = re.compile(rb"(?m)^[ \t]*DarkMap[ \t]*=([^\r\n]*)")
    seen = set()
    edits = []
    for index, header in enumerate(headers):
        mid = int(header[1])
        if mid not in targets:
            continue
        if mid in seen:
            raise ValueError(f"Seção de ambiente subterrâneo duplicada: {mid}.")
        seen.add(mid)
        start = header.end()
        end = headers[index + 1].start() if index + 1 < len(headers) else len(raw)
        entries = list(dark_line.finditer(raw, start, end))
        if len(entries) > 1:
            raise ValueError(f"DarkMap duplicado no mapa {mid}.")
        entry = entries[0] if entries else None
        if entry and entry[1].split(b"#", 1)[0].strip() == b"true":
            continue
        if not apply:
            raise ValueError(f"A escuridão não está instalada no mapa {mid}.")
        if entry:
            edits.append((entry.start(), entry.end(), b"DarkMap = true"))
        else:
            edits.append((start, start, b"DarkMap = true" + header[2]))
    if seen != targets:
        raise ValueError("Seções de ambiente subterrâneo ausentes.")
    for start, end, replacement in reversed(edits):
        raw = raw[:start] + replacement + raw[end:]
    return raw


def dewford_metadata(raw: bytes, mapping: dict[int, int], *, apply: bool = False) -> bytes:
    return dark_map_metadata(raw, mapping, DEWFORD_DARK_SOURCES, apply=apply)


def dewford_maps(read, mapping: dict[int, int]) -> dict:
    return {key: loads(read(map_path(mapping[key]))) for key in DEWFORD_EVENT_SOURCES}


def verify_dewford_layout(read, mapping: dict[int, int]) -> None:
    worlds = dewford_maps(read, mapping)
    for key, name, position, handler, _sprite in DEWFORD_ACTORS:
        matches = [e.attrs for e in worlds[key].attrs["@events"].values() if e.attrs["@name"] == name.encode("ascii")]
        if len(matches) != 1 or (matches[0]["@x"], matches[0]["@y"]) != position:
            raise ValueError(f"Personagem de Dewford ausente ou deslocado: {name}.")
        pages = matches[0]["@pages"]
        if (len(pages) != 1 or pages[0].attrs["@trigger"] != 0 or
                not any(cmd.attrs["@code"] == 355 and cmd.attrs["@parameters"] == [handler.encode("ascii")]
                        for cmd in pages[0].attrs["@list"])):
            raise ValueError(f"Personagem de Dewford sem interação auditada: {name}.")
    for key, identifier, position, item, _visible in GRANITE_ITEMS:
        name = f"HN5_Granite_{identifier}".encode("ascii")
        matches = [e.attrs for e in worlds[key].attrs["@events"].values() if e.attrs["@name"] == name]
        if len(matches) != 1 or (matches[0]["@x"], matches[0]["@y"]) != position:
            raise ValueError(f"Item de Granite Cave ausente ou deslocado: {identifier}.")
        pages = matches[0]["@pages"]
        script = granite_pickup(identifier, item, matches[0]["@id"])
        if (len(pages) != 2 or pages[0].attrs["@trigger"] != 0 or
                not any(cmd.attrs["@code"] == 355 and cmd.attrs["@parameters"] == [script]
                        for cmd in pages[0].attrs["@list"]) or
                not pages[1].attrs["@condition"].attrs["@self_switch_valid"] or
                pages[1].attrs["@condition"].attrs["@self_switch_ch"] != b"A"):
            raise ValueError(f"Item de Granite Cave sem recibo auditado: {identifier}.")
    dewford_metadata(read(MAP_METADATA), mapping)


def granite_passage(raw: bytes, *, apply: bool = False) -> bytes:
    """Open one cell between the upper exit from B1F and Steven's corridor."""
    world = loads(raw)
    if not isinstance(world, RubyObject) or world.name != "RPG::Map":
        raise ValueError("Granite Cave 1F inválida.")
    table = world.attrs.get("@data")
    if (not isinstance(table, RubyData) or table.name != "Table" or
            (world.attrs.get("@width"), world.attrs.get("@height")) != (52, 22) or
            len(table.data) != 20 + 2 * 52 * 22 * 3 or
            struct.unpack_from("<5I", table.data) != (3, 52, 22, 3, 52 * 22 * 3)):
        raise ValueError("Dimensões não auditadas em Granite Cave 1F.")
    # (14,14) is a top wall between the upper path (14,13) and the
    # west corridor (13,14). Keep the original floor under that wall.
    offsets = [20 + 2 * (14 + 52 * (14 + 22 * layer)) for layer in range(3)]
    cells = tuple(struct.unpack_from("<H", table.data, offset)[0] for offset in offsets)
    if cells == (441, 0, 0):
        return raw
    if not apply or cells != (441, 434, 0):
        raise ValueError("Passagem de Steven ausente ou fora da geometria auditada.")
    data = bytearray(table.data)
    struct.pack_into("<H", data, offsets[1], 0)
    world.attrs["@data"] = RubyData("Table", bytes(data))
    return serialize(world, EVENT_CLASSES)


def granite_pickup(identifier: str, item: str, event_id: int) -> bytes:
    return f'BlueHoennPilot.pickup(:{item}, "GRANITE_{identifier}", {event_id})'.encode("ascii")


def dewford_overlay(game: Path, read, mapping: dict[int, int]) -> dict[str, bytes]:
    worlds = dewford_maps(read, mapping)
    tiles = loads(read("Data/Tilesets.rxdata"))
    for sprite in {"Object_Ball", *(row[-1] for row in DEWFORD_ACTORS)}:
        art = safe_file(game, f"Graphics/Characters/{sprite}.png")
        if not art.is_file() or not art.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Gráfico local de Dewford ausente: {sprite}.")
    for key, name, (x, y), handler, sprite in DEWFORD_ACTORS:
        world = worlds[key]
        if not open_tile(world, tiles[world.attrs["@tileset_id"]], x, y):
            raise ValueError(f"Personagem de Dewford sem piso auditado: {name}.")
        append_event(world, name, x, y, event_page(script=handler, sprite=sprite))
    for key, identifier, (x, y), item, visible in GRANITE_ITEMS:
        world = worlds[key]
        tileset = tiles[world.attrs["@tileset_id"]]
        if not any(open_tile(world, tileset, px, py) for px, py in
                   ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
            raise ValueError(f"Item de Granite Cave fora do alcance: {identifier}.")
        page = event_page(script="nil", sprite="Object_Ball" if visible else "")
        event_id = append_event(world, f"HN5_Granite_{identifier}", x, y, page)
        page.attrs["@list"][0] = command(355, granite_pickup(identifier, item, event_id))
        collected = event_page(script="nil")
        collected.attrs["@condition"].attrs["@self_switch_valid"] = True
        collected.attrs["@through"] = True
        collected.attrs["@list"] = [command(0)]
        world.attrs["@events"][event_id].attrs["@pages"].append(collected)
    changes = {map_path(mapping[key]): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}
    changes[MAP_METADATA] = dewford_metadata(read(MAP_METADATA), mapping, apply=True)
    verify_dewford_layout(changes.__getitem__, mapping)
    return changes


def slateport_maps(read, mapping: dict[int, int]) -> dict:
    return {key: loads(read(map_path(mapping[key]))) for key in SLATEPORT_SERVICE_SOURCES}


def verify_slateport_services(read, mapping: dict[int, int]) -> None:
    worlds = slateport_maps(read, mapping)
    for key, name, (x, y), handler, sprite in SLATEPORT_ACTORS:
        events = worlds[key].attrs["@events"].values()
        matches = [event.attrs for event in events if event.attrs["@name"] == name.encode("ascii")]
        if len(matches) != 1 or (matches[0]["@x"], matches[0]["@y"]) != (x, y):
            raise ValueError(f"Atendimento de Slateport ausente ou deslocado: {name}.")
        pages = matches[0]["@pages"]
        if (len(pages) != 1 or pages[0].attrs["@trigger"] != 0 or
                pages[0].attrs["@graphic"].attrs["@character_name"] != sprite.encode("ascii") or
                not any(cmd.attrs["@code"] == 355 and cmd.attrs["@parameters"] == [handler.encode("ascii")]
                        for cmd in pages[0].attrs["@list"])):
            raise ValueError(f"Atendimento de Slateport sem interação auditada: {name}.")


def slateport_overlay(game: Path, read, mapping: dict[int, int]) -> dict[str, bytes]:
    worlds = slateport_maps(read, mapping)
    tiles = loads(read("Data/Tilesets.rxdata"))
    for sprite in {row[-1] for row in SLATEPORT_ACTORS}:
        art = safe_file(game, f"Graphics/Characters/{sprite}.png")
        if not art.is_file() or not art.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Gráfico local de Slateport ausente: {sprite}.")
    for key, name, (x, y), handler, sprite in SLATEPORT_ACTORS:
        world = worlds[key]
        tileset = tiles[world.attrs["@tileset_id"]]
        occupied = {(event.attrs["@x"], event.attrs["@y"]) for event in world.attrs["@events"].values()}
        if not open_tile(world, tileset, x, y) or not any(
                (px, py) not in occupied and open_tile(world, tileset, px, py)
                for px, py in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
            raise ValueError(f"Atendimento de Slateport sem piso acessível: {name}.")
        append_event(world, name, x, y, event_page(script=handler, sprite=sprite))
    changes = {map_path(mapping[key]): serialize(world, EVENT_CLASSES) for key, world in worlds.items()}
    verify_slateport_services(changes.__getitem__, mapping)
    return changes


def coast_reader(source: Source | None = None):
    from ensure_hoenn_source import INSTALL_TREE, STAGE, PinnedDownloader

    downloader = None

    def read(relative):
        nonlocal downloader
        if source:
            candidates = (source.data / relative, source.data / Path(relative).name)
            if any(path.exists() or path.is_symlink() for path in candidates):
                return source.read(relative)
        if downloader is None:
            downloader = PinnedDownloader(INSTALL_TREE, STAGE)
        return downloader.file(relative).read_bytes()

    return read


def migration_file_set(transaction: dict, backup: Path) -> frozenset[str]:
    version = transaction.get("schema")
    if version == 1:
        return MIGRATION_FILES
    if version not in range(2, 36):
        raise ValueError("Versão desconhecida de recuperação de Hoenn.")
    previous_raw = safe_file(backup, MANIFEST.as_posix()).read_bytes()
    recorded = transaction["files"].get(MANIFEST.as_posix())
    if not isinstance(recorded, list) or not recorded or sha(previous_raw) != recorded[0]:
        raise ValueError("Manifesto de backup de Hoenn inválido.")
    previous_manifest = json.loads(previous_raw)
    previous = validate_manifest(previous_manifest)
    extras = set()
    houses_id = transaction.get("oldale_houses")
    if version == 2 or houses_id is not None:
        if (OLDALE_HOUSES in previous or type(houses_id) is not int or houses_id not in MAP_RANGE or
                houses_id in previous.values()):
            raise ValueError("MapID novo de Oldale inválido na recuperação.")
        houses_file = map_path(houses_id)
        recorded_houses = transaction["files"].get(houses_file)
        if not isinstance(recorded_houses, list) or len(recorded_houses) != 2 or recorded_houses[0] is not None:
            raise ValueError("Estado anterior das casas de Oldale inválido na recuperação.")
        extras.update((MAP_INFOS, MAP_METADATA, map_path(previous[OLDALE]), houses_file))
    if version == 3 or (version >= 4 and transaction.get("rustboro_layout") is True):
        if RUSTBORO_LAYOUT_FIELD in previous_manifest:
            raise ValueError("O backup de Rustboro contém uma revisão já migrada.")
        extras.update(map_path(previous[key]) for key in RUSTBORO_LAYOUT_SOURCES)
    if version == 4 or (version >= 5 and transaction.get("dewford_layout") is True):
        if DEWFORD_LAYOUT_FIELD in previous_manifest:
            raise ValueError("O backup de Dewford contém uma revisão já migrada.")
        extras.add(MAP_METADATA)
        extras.update(map_path(previous[key]) for key in DEWFORD_EVENT_SOURCES)
    if version == 6 or (version >= 7 and transaction.get("granite_1f") is True):
        if GRANITE_PASSAGE_FIELD in previous_manifest:
            raise ValueError("O backup de Granite Cave contém a passagem já migrada.")
        extras.add(map_path(previous[GRANITE_PASSAGE_SOURCE]))
    if version == 7 or (version >= 8 and transaction.get("slateport_services") is True):
        if SLATEPORT_SERVICES_FIELD in previous_manifest:
            raise ValueError("O backup de Slateport contém os serviços já migrados.")
        extras.update(map_path(previous[key]) for key in SLATEPORT_SERVICE_SOURCES)
    if version == 8 or (version >= 9 and transaction.get("hoenn_bikes") is True):
        bike_hashes = transaction["files"].get(BIKE_PBS)
        if (HOENN_BIKES_FIELD in previous_manifest or not isinstance(bike_hashes, list) or
                len(bike_hashes) != 2 or bike_hashes[0] is not None):
            raise ValueError("O backup das bicicletas de Hoenn não corresponde ao lote inicial.")
        extras.update((MAP_METADATA, BIKE_PBS))
    if version == 9 or (version >= 10 and transaction.get("cycling_practice") is True):
        if CYCLING_COURSE_FIELD in previous_manifest:
            raise ValueError("O backup da Ciclovia contém o treino já migrado.")
        extras.add(map_path(previous[CYCLING_COURSE_MAP]))
    if version == 10 or (version >= 11 and transaction.get("verdanturf") is True):
        if VERDANTURF_FIELD in previous_manifest:
            raise ValueError("O backup de Verdanturf já contém a creche e Rusturf.")
        extras.update(map_path(previous[key]) for key in VERDANTURF_MAPS)
        extras.add(VERDANTURF_TRAINER_PBS)
    if version == 11 or (version >= 12 and "route115" in transaction):
        route_id = transaction.get("route115")
        coastal = transaction.get("coast_maps", {})
        if (FALLARBOR_FIELD in previous_manifest or ROUTE115 in previous or
                type(route_id) is not int or route_id not in MAP_RANGE or route_id in previous.values() or
                route_id == houses_id or not isinstance(coastal, dict) or route_id in coastal.values()):
            raise ValueError("MapID da Rota 115 inválido na recuperação.")
        expected_new = (map_path(route_id), FALLARBOR_ITEMS)
        if any(not isinstance(row := transaction["files"].get(rel), list) or len(row) != 2 or row[0] is not None
               for rel in expected_new):
            raise ValueError("A migração de Fallarbor não pode substituir um mapa ou PBS alheio.")
        extras.update(fallarbor_paths(previous))
        extras.update(route115_paths({ROUTE115: route_id}))
    if version == 12 or (version >= 13 and transaction.get("lavaridge_norman") is True):
        if LAVARIDGE_NORMAN_FIELD in previous_manifest:
            raise ValueError("O backup já contém Lavaridge e Petalburg atualizadas.")
        extras.update(h10_paths(previous))
    if version == 13 or (version >= 14 and transaction.get("weather_fortree") is True):
        if WEATHER_FORTREE_FIELD in previous_manifest:
            raise ValueError("O backup já contém o Instituto Meteorológico e Fortree atualizados.")
        extras.update(h11_paths(previous))
    if version == 14 or (version >= 15 and "scorched_slab" in transaction):
        slab = transaction.get("scorched_slab")
        coastal = transaction.get("coast_maps", {})
        if (SCORCHED_SLAB in previous or H11_ROUTES_FIELD in previous_manifest or
                type(slab) is not int or slab not in MAP_RANGE or slab in previous.values() or
                not isinstance(coastal, dict) or slab in coastal.values() or
                slab in (houses_id, transaction.get("route115"))):
            raise ValueError("MapID da Scorched Slab inválido na recuperação.")
        files = transaction["files"]
        for rel in (map_path(slab), H11_ROUTES_TRAINERS):
            row = files.get(rel)
            if not isinstance(row, list) or len(row) != 2 or row[0] is not None:
                raise ValueError("A migração da Scorched Slab não pode substituir arquivos alheios.")
        extras.update(h11_routes_paths({**previous, SCORCHED_SLAB: slab}))
    if version == 15 or (version >= 16 and transaction.get("lilycove") is True):
        if LILYCOVE_FIELD in previous_manifest:
            raise ValueError("O backup já contém os serviços de Lilycove atualizados.")
        extras.update(lilycove_paths(previous))
    if version == 16 or (version >= 17 and "pyre_maps" in transaction):
        new = transaction.get("pyre_maps")
        coastal = transaction.get("coast_maps", {})
        others = (houses_id, transaction.get("route115"), transaction.get("scorched_slab"))
        if (PYRE_FIELD in previous_manifest or PYRE_MAPS.keys() & previous.keys() or
                not isinstance(new, dict) or new.keys() != {str(key) for key in PYRE_MAPS} or
                not isinstance(coastal, dict) or
                any(type(dest) is not int or dest not in MAP_RANGE or dest in previous.values() or
                    dest in others or dest in coastal.values() for dest in new.values()) or
                len(set(new.values())) != len(new)):
            raise ValueError("MapIDs de Mt. Pyre inválidos na recuperação.")
        files = transaction["files"]
        for rel in (PYRE_ITEMS, PYRE_ENCOUNTERS, PYRE_TRAINERS, *(map_path(dest) for dest in new.values())):
            row = files.get(rel)
            if not isinstance(row, list) or len(row) != 2 or row[0] is not None:
                raise ValueError("O corredor H12 não pode substituir arquivos alheios.")
        extras.update(pyre_paths({**previous, **{int(key): dest for key, dest in new.items()}}))
    if version == 17 or (version >= 18 and transaction.get("aqua_hideout") is True):
        if AQUA_HIDEOUT_FIELD in previous_manifest:
            raise ValueError("O backup já contém o esconderijo Aqua atualizado.")
        extras.update(aqua_paths(previous))
    if version == 18 or (version >= 19 and transaction.get("mossdeep") is True):
        row = transaction["files"].get(MOSSDEEP_TRAINERS)
        if (MOSSDEEP_FIELD in previous_manifest or not isinstance(row, list) or
                len(row) != 2 or row[0] is not None):
            raise ValueError("A migração de Mossdeep não pode substituir o PBS existente.")
        extras.update(mossdeep_paths(previous))
    if version == 19 or (version >= 20 and transaction.get("route126_dive") is True):
        if ROUTE126_DIVE_FIELD in previous_manifest:
            raise ValueError("O backup já contém Dive na Rota 126.")
        extras.add(MAP_METADATA)
    if version == 20 or (version >= 21 and transaction.get("dive_network") is True):
        links = transaction["files"].get(DIVE_LINKS)
        if (DIVE_NETWORK_FIELD in previous_manifest or not isinstance(links, list) or len(links) != 2 or
                links[0] is not None):
            raise ValueError("A migração da malha de Dive não pode sobrescrever um inventário existente.")
        extras.update(network_paths(previous))
    if version == 21 or (version >= 22 and transaction.get("route129_dive") is True):
        if ROUTE129_FIELD in previous_manifest:
            raise ValueError("O backup já contém Dive na Rota 129.")
        extras.update(route129_paths(previous))
    if version == 22 or (version >= 23 and "route105_submerged" in transaction):
        dest = transaction.get("route105_submerged")
        additions = [houses_id, transaction.get("route115"), transaction.get("scorched_slab")]
        for key in ("coast_maps", "pyre_maps"):
            group = transaction.get(key, {})
            if not isinstance(group, dict):
                raise ValueError("MapIDs novos de Hoenn inválidos na recuperação.")
            additions.extend(group.values())
        if (ROUTE105_FIELD in previous_manifest or 256 in previous or type(dest) is not int or
                dest not in MAP_RANGE or dest in previous.values() or dest in additions):
            raise ValueError("MapID submerso da Rota 105 inválido na recuperação.")
        row = transaction["files"].get(map_path(dest))
        if not isinstance(row, list) or len(row) != 2 or row[0] is not None:
            raise ValueError("O mapa submerso da Rota 105 já existia antes da migração.")
        surface = previous.get(107) or transaction.get("coast_maps", {}).get("107")
        if type(surface) is not int or surface not in MAP_RANGE or surface == dest:
            raise ValueError("MapID de superfície da Rota 105 inválido na recuperação.")
        extras.update(route105_paths(dest, surface))
    if version == 23 or (version >= 24 and transaction.get("coast_currents") is True):
        roster = transaction["files"].get(CURRENT_TRAINERS)
        if CURRENT_FIELD in previous_manifest or not isinstance(roster, list) or len(roster) != 2 or roster[0] is not None:
            raise ValueError("A migração das correntes não pode substituir uma equipe existente.")
        extras.update(current_paths(previous))
    if version == 5 or (version >= 6 and "coast_maps" in transaction):
        coastal = transaction.get("coast_maps")
        if (not isinstance(coastal, dict) or set(coastal) != {str(key) for key in COAST_SOURCES} or
                COAST_SOURCES & previous.keys() or
                any(type(dest) is not int or dest not in MAP_RANGE or dest in previous.values()
                    for dest in coastal.values()) or len(set(coastal.values())) != len(coastal) or
                houses_id in coastal.values()):
            raise ValueError("MapIDs costeiros inválidos na recuperação de Hoenn.")
        for dest in coastal.values():
            recorded_map = transaction["files"].get(map_path(dest))
            if not isinstance(recorded_map, list) or len(recorded_map) != 2 or recorded_map[0] is not None:
                raise ValueError("Mapa costeiro já existia antes da migração de Hoenn.")
        extras.update(coast_paths({int(key): dest for key, dest in coastal.items()}))
    if version == 24 or (version >= 25 and "ship_maps" in transaction):
        new = transaction.get("ship_maps")
        occupied = {*previous.values(), houses_id, transaction.get("route115"),
                    transaction.get("scorched_slab"), transaction.get("route105_submerged")}
        for field in ("coast_maps", "pyre_maps"):
            group = transaction.get(field, {})
            if not isinstance(group, dict):
                raise ValueError("MapIDs novos de Hoenn inválidos na recuperação.")
            occupied.update(group.values())
        if (SHIP_FIELD in previous_manifest or SHIP_NAMES.keys() & previous.keys() or
                not isinstance(new, dict) or new.keys() != {str(key) for key in SHIP_NAMES} or
                any(type(mid) is not int or mid not in MAP_RANGE or mid in occupied for mid in new.values()) or
                len(set(new.values())) != len(new)):
            raise ValueError("MapIDs do Navio Abandonado inválidos na recuperação.")
        for mid in new.values():
            row = transaction["files"].get(map_path(mid))
            if not isinstance(row, list) or len(row) != 2 or row[0] is not None:
                raise ValueError("A migração do Navio Abandonado não pode substituir um mapa existente.")
        surface = previous.get(SHIP_ACCESS) or transaction.get("coast_maps", {}).get(str(SHIP_ACCESS))
        if type(surface) is not int or surface not in MAP_RANGE:
            raise ValueError("MapID da Rota 108 inválido na recuperação.")
        extras.update(ship_paths({SHIP_ACCESS: surface, **{int(key): mid for key, mid in new.items()}}))
    if version == 25 or (version >= 26 and transaction.get("seafloor_entry") is True):
        if SEAFLOOR_ENTRY_FIELD in previous_manifest:
            raise ValueError("O backup da Seafloor Cavern já contém a entrada auditada.")
        extras.update(seafloor_entry_paths(previous))
    if version == 26 or (version >= 27 and "route124_submerged" in transaction):
        dest = transaction.get("route124_submerged")
        occupied = {*previous.values(), houses_id, transaction.get("route115"),
                    transaction.get("scorched_slab"), transaction.get("route105_submerged")}
        for key in ("coast_maps", "pyre_maps", "ship_maps"):
            group = transaction.get(key, {})
            if not isinstance(group, dict):
                raise ValueError("MapIDs novos de Hoenn inválidos na recuperação.")
            occupied.update(group.values())
        if (ROUTE124_FIELD in previous_manifest or ROUTE124_BOTTOM in previous or
                type(dest) is not int or dest not in MAP_RANGE or dest in occupied):
            raise ValueError("MapID submerso da Rota 124 inválido na recuperação.")
        row = transaction["files"].get(map_path(dest))
        if not isinstance(row, list) or len(row) != 2 or row[0] is not None:
            raise ValueError("O mapa submerso da Rota 124 já existia antes da migração.")
        extras.update(route124_paths(dest))
    if version == 27 or (version >= 28 and transaction.get("sootopolis_crisis") is True):
        if SOOTOPOLIS_CRISIS_FIELD in previous_manifest:
            raise ValueError("O backup já contém a crise de Sootopolis revisada.")
        extras.update(sootopolis_crisis_paths(previous))
    if version == 28 or (version >= 29 and transaction.get("seafloor_obstacles") is True):
        if SEAFLOOR_OBSTACLES_FIELD in previous_manifest:
            raise ValueError("O backup já contém os obstáculos da Seafloor Cavern revisados.")
        extras.update(seafloor_obstacle_paths(previous))
    if version == 29 or (version >= 30 and transaction.get("sky_pillar_entry") is True):
        if SKY_PILLAR_ENTRY_FIELD in previous_manifest:
            raise ValueError("O backup já contém a entrada de Sky Pillar.")
        extras.update(sky_pillar_entry_paths(previous))
    if version == 30 or (version >= 31 and transaction.get("sootopolis_trainers") is True):
        row = transaction["files"].get(SOOTOPOLIS_TRAINERS)
        if (SOOTOPOLIS_TRAINERS_FIELD in previous_manifest or not isinstance(row, list) or
                len(row) != 2 or row[0] is not None):
            raise ValueError("A migração de Sootopolis não pode substituir um PBS anterior.")
        extras.update(gym_trainer_paths(previous))
    if version == 31 or (version >= 32 and transaction.get("ever_grande_south") is True):
        if EVER_GRANDE_FIELD in previous_manifest:
            raise ValueError("O backup já contém as portas de Ever Grande Sul.")
        extras.update(ever_grande_paths(previous))
    if version == 32 or (version >= 33 and transaction.get("victory_road_b1f") is True):
        if B1F_FIELD in previous_manifest:
            raise ValueError("O backup já contém a passagem do B1F de Victory Road.")
        extras.update(b1f_paths(previous))
    if version == 33 or (version >= 34 and transaction.get("victory_road_b2f") is True):
        if B2F_FIELD in previous_manifest:
            raise ValueError("O backup já contém as rampas do B2F.")
        extras.update(b2f_paths(previous))
    if version == 34 or (version == 35 and transaction.get("victory_road_field_moves") is True):
        if FIELD_MOVES in previous_manifest:
            raise ValueError("O backup já contém as técnicas de Victory Road.")
        extras.update(b2f_paths(previous))
        extras.add(MAP_METADATA)
    if version == 35:
        row = transaction["files"].get(STEVEN_TRAINERS)
        if (STEVEN_FIELD in previous_manifest or not isinstance(row, list) or
                len(row) != 2 or row[0] is not None):
            raise ValueError("O desafio de Steven não pode substituir um PBS anterior.")
        extras.update(steven_paths(previous))
    return MIGRATION_FILES | extras


def recover_migration(game: Path) -> bool:
    journal = safe_file(game, JOURNAL)
    if not journal.exists():
        return False
    transaction = json.loads(journal.read_bytes())
    files = transaction.get("files") if isinstance(transaction, dict) else None
    if not isinstance(files, dict):
        raise ValueError("Registro de recuperação de Hoenn inválido.")
    backup = migration_backup(transaction.get("backup"))
    if set(files) != migration_file_set(transaction, backup):
        raise ValueError("Arquivos inesperados na recuperação de Hoenn.")
    restore = {}
    for rel, hashes in files.items():
        if (not isinstance(hashes, list) or len(hashes) != 2 or
                any(h is not None and (not isinstance(h, str) or not HEX.fullmatch(h)) for h in hashes)):
            raise ValueError("Hashes inválidos no registro de recuperação de Hoenn.")
        before, after = hashes
        path = safe_file(game, rel)
        current = optional_sha(optional_bytes(path))
        if current not in (before, after):
            raise ValueError(f"Arquivo mudou após a interrupção da migração de Hoenn: {rel}")
        if current != before:
            raw = safe_file(backup, rel).read_bytes() if before is not None else None
            if optional_sha(raw) != before:
                raise ValueError(f"Backup de Hoenn não corresponde ao registro: {rel}")
            restore[path] = raw
    for path, raw in reversed(list(restore.items())):
        if raw is None:
            path.unlink(missing_ok=True)
        else:
            atomic(path, raw)
    journal.unlink()
    return True


def commit_migration(
    game: Path, previous: dict, changes: dict, *, oldale_houses: int | None = None,
    rustboro_layout: bool = False, dewford_layout: bool = False,
    coast_maps: dict[int, int] | None = None, granite_1f: bool = False,
    slateport_services: bool = False, hoenn_bikes: bool = False, cycling_practice: bool = False,
    verdanturf: bool = False, route115: int | None = None, lavaridge_norman: bool = False,
    weather_fortree: bool = False, scorched_slab: int | None = None, lilycove: bool = False,
    pyre_maps: dict[int, int] | None = None, aqua_hideout: bool = False, mossdeep: bool = False,
    route126_dive: bool = False, dive_network: bool = False, route129_dive: bool = False,
    route105_submerged: int | None = None, coast_currents: bool = False,
    ship_maps: dict[int, int] | None = None, seafloor_entry: bool = False,
    route124_submerged: int | None = None, sootopolis_crisis: bool = False,
    seafloor_obstacles: bool = False, sky_pillar_entry: bool = False,
    sootopolis_trainers: bool = False, ever_grande_south: bool = False, victory_road_b1f: bool = False,
    victory_road_b2f: bool = False, victory_road_field_moves: bool = False, meteor_falls_steven: bool = False,
) -> tuple[dict, Path]:
    paths = {rel: safe_file(game, rel) for rel in changes}
    backup = migration_backup(datetime.now(timezone.utc).strftime("hoenn-v2-%Y%m%dT%H%M%S%fZ"))
    backup.mkdir(parents=True, exist_ok=False)
    for rel, raw in previous.items():
        if raw is not None:
            atomic(safe_file(backup, rel), raw)
    if any(optional_bytes(path) != previous[rel] for rel, path in paths.items()):
        raise ValueError("A instalação mudou durante a preparação da migração de Hoenn.")
    hashes = {rel: [optional_sha(previous[rel]), optional_sha(raw)] for rel, raw in changes.items()}
    journal = safe_file(game, JOURNAL)
    transaction = {"schema": 1, "backup": backup.name, "files": hashes}
    if oldale_houses is not None:
        transaction.update(schema=2, oldale_houses=oldale_houses)
    if rustboro_layout:
        transaction["schema"] = 3
    if dewford_layout:
        transaction.update(schema=4, rustboro_layout=rustboro_layout)
    if coast_maps:
        transaction.update(schema=5, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           coast_maps={str(key): dest for key, dest in coast_maps.items()})
    if granite_1f:
        transaction.update(schema=6, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout)
    if slateport_services:
        transaction.update(schema=7, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f)
    if hoenn_bikes:
        transaction.update(schema=8, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services)
    if cycling_practice:
        transaction.update(schema=9, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services, hoenn_bikes=hoenn_bikes)
    if verdanturf:
        transaction.update(schema=10, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services,
                           hoenn_bikes=hoenn_bikes, cycling_practice=cycling_practice)
    if route115 is not None:
        transaction.update(schema=11, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services,
                           hoenn_bikes=hoenn_bikes, cycling_practice=cycling_practice,
                           verdanturf=verdanturf, route115=route115)
    if lavaridge_norman:
        transaction.update(schema=12, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services,
                           hoenn_bikes=hoenn_bikes, cycling_practice=cycling_practice,
                           verdanturf=verdanturf)
    if weather_fortree:
        transaction.update(schema=13, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services,
                           hoenn_bikes=hoenn_bikes, cycling_practice=cycling_practice,
                           verdanturf=verdanturf, lavaridge_norman=lavaridge_norman)
    if scorched_slab is not None:
        transaction.update(schema=14, rustboro_layout=rustboro_layout, dewford_layout=dewford_layout,
                           granite_1f=granite_1f, slateport_services=slateport_services,
                           hoenn_bikes=hoenn_bikes, cycling_practice=cycling_practice,
                           verdanturf=verdanturf, lavaridge_norman=lavaridge_norman,
                           weather_fortree=weather_fortree, scorched_slab=scorched_slab)
    if lilycove:
        transaction["schema"] = 15
    if pyre_maps:
        transaction.update(schema=16, lilycove=lilycove, pyre_maps={str(key): dest for key, dest in pyre_maps.items()})
    if aqua_hideout:
        transaction.update(schema=17, lilycove=lilycove)
    if mossdeep:
        transaction.update(schema=18, lilycove=lilycove, aqua_hideout=aqua_hideout)
    if route126_dive:
        transaction.update(schema=19, lilycove=lilycove, aqua_hideout=aqua_hideout, mossdeep=mossdeep)
    if dive_network:
        transaction.update(schema=20, lilycove=lilycove, aqua_hideout=aqua_hideout,
                           mossdeep=mossdeep, route126_dive=route126_dive)
    if route129_dive:
        transaction.update(schema=21, lilycove=lilycove, aqua_hideout=aqua_hideout,
                           mossdeep=mossdeep, route126_dive=route126_dive, dive_network=dive_network)
    if route105_submerged is not None:
        transaction.update(schema=22, lilycove=lilycove, aqua_hideout=aqua_hideout, mossdeep=mossdeep,
                           route126_dive=route126_dive, dive_network=dive_network, route129_dive=route129_dive,
                           route105_submerged=route105_submerged)
    if coast_currents:
        transaction.update(schema=23, lilycove=lilycove, aqua_hideout=aqua_hideout, mossdeep=mossdeep,
                           route126_dive=route126_dive, dive_network=dive_network, route129_dive=route129_dive)
    if ship_maps:
        transaction.update(schema=24, coast_currents=coast_currents,
                           ship_maps={str(key): dest for key, dest in ship_maps.items()})
    if seafloor_entry:
        transaction.update(schema=25, coast_currents=coast_currents)
    if route124_submerged is not None:
        transaction.update(schema=26, route124_submerged=route124_submerged,
                           coast_currents=coast_currents, seafloor_entry=seafloor_entry)
    if sootopolis_crisis:
        transaction.update(schema=27, coast_currents=coast_currents, seafloor_entry=seafloor_entry)
    if seafloor_obstacles:
        transaction.update(schema=28, coast_currents=coast_currents, seafloor_entry=seafloor_entry,
                           sootopolis_crisis=sootopolis_crisis)
    if sky_pillar_entry:
        transaction.update(schema=29, coast_currents=coast_currents, seafloor_entry=seafloor_entry,
                           sootopolis_crisis=sootopolis_crisis, seafloor_obstacles=seafloor_obstacles)
    if sootopolis_trainers:
        transaction.update(schema=30, coast_currents=coast_currents, seafloor_entry=seafloor_entry,
                           sootopolis_crisis=sootopolis_crisis, seafloor_obstacles=seafloor_obstacles,
                           sky_pillar_entry=sky_pillar_entry)
    if ever_grande_south:
        transaction.update(schema=31, coast_currents=coast_currents, seafloor_entry=seafloor_entry,
                           sootopolis_crisis=sootopolis_crisis, seafloor_obstacles=seafloor_obstacles,
                           sky_pillar_entry=sky_pillar_entry, sootopolis_trainers=sootopolis_trainers)
    if victory_road_b1f:
        transaction.update(schema=32, coast_currents=coast_currents, seafloor_entry=seafloor_entry,
                           sootopolis_crisis=sootopolis_crisis, seafloor_obstacles=seafloor_obstacles,
                           sky_pillar_entry=sky_pillar_entry, sootopolis_trainers=sootopolis_trainers,
                           ever_grande_south=ever_grande_south)
    if victory_road_b2f:
        transaction.update(schema=33, coast_currents=coast_currents, seafloor_entry=seafloor_entry,
                           sootopolis_crisis=sootopolis_crisis, seafloor_obstacles=seafloor_obstacles,
                           sky_pillar_entry=sky_pillar_entry, sootopolis_trainers=sootopolis_trainers,
                           ever_grande_south=ever_grande_south, victory_road_b1f=victory_road_b1f)
    if victory_road_field_moves:
        transaction.update(schema=34, victory_road_b2f=victory_road_b2f)
    if meteor_falls_steven:
        transaction.update(schema=35, victory_road_b2f=victory_road_b2f, victory_road_field_moves=victory_road_field_moves)
    if set(changes) != migration_file_set(transaction, backup):
        raise ValueError("Arquivos inesperados na migração de Hoenn.")
    atomic(journal, json.dumps(transaction).encode("utf-8"))
    try:
        for rel, raw in changes.items():
            path = paths[rel]
            if optional_bytes(path) != previous[rel]:
                raise ValueError(f"Arquivo mudou durante a migração de Hoenn: {rel}")
            if raw is None:
                path.unlink(missing_ok=True)
            elif raw != previous[rel]:
                atomic(path, raw)
        result = verify_installed(game, allow_pending=True)
    except BaseException:
        recover_migration(game)
        raise
    journal.unlink()
    return result, backup


def migrate_existing(game: Path, commit: bool) -> dict:
    """Upgrade the receipt and runtime in place, without importing legacy maps again."""
    from hoenn_qa_phase2 import inspect_connections

    result = verify_installed(game)
    previous = {rel: optional_bytes(safe_file(game, rel)) for rel in MIGRATION_FILES}
    proof = json.loads(previous[MANIFEST.as_posix()])
    mapping = validate_manifest(proof)
    approved = approved_source_ids(CATALOG_REVISION)
    pending = approved - set(mapping)
    coast_additions = pending & COAST_SOURCES
    pyre_additions = pending & PYRE_MAPS.keys()
    ship_additions = pending & SHIP_NAMES.keys()
    if (pending - ({OLDALE_HOUSES, ROUTE115, SCORCHED_SLAB, 256, ROUTE124_BOTTOM} | COAST_SOURCES | PYRE_MAPS.keys() |
                   SHIP_NAMES.keys()) or (ship_additions and ship_additions != SHIP_NAMES.keys()) or
            set(mapping) - approved or (pyre_additions and pyre_additions != PYRE_MAPS.keys()) or
            (coast_additions and coast_additions != COAST_SOURCES)):
        raise ValueError("O lote aditivo de mapas de Hoenn não está implementado.")
    ownership = allocate_hoenn_map_ids(game, sorted(approved), previous=mapping)
    houses_id = ownership[OLDALE_HOUSES] if OLDALE_HOUSES in pending else None

    raw = previous[CONNECTIONS]
    if raw is None:
        raise ValueError("PBS de conexões de Hoenn ausente.")
    patched = reconcile_surf_connections(raw, mapping)
    layout = proof.get("surf_connection_layout")
    if layout not in (None, SURF_LAYOUT) or (layout == SURF_LAYOUT and patched != raw):
        raise ValueError("O manifesto de Hoenn declara conexões que não estão instaladas.")
    plugin = Path(__file__).with_name("HoennPilot.rb").read_bytes()
    needs_rustboro = CATALOG_REVISION >= 2 and RUSTBORO_LAYOUT_FIELD not in proof
    needs_dewford = CATALOG_REVISION >= 2 and DEWFORD_LAYOUT_FIELD not in proof
    needs_granite = CATALOG_REVISION >= 2 and GRANITE_PASSAGE_FIELD not in proof
    needs_slateport = CATALOG_REVISION >= 2 and SLATEPORT_SERVICES_FIELD not in proof
    needs_bikes = CATALOG_REVISION >= 2 and HOENN_BIKES_FIELD not in proof
    needs_course = CATALOG_REVISION >= 2 and CYCLING_COURSE_FIELD not in proof
    needs_verdanturf = CATALOG_REVISION >= 2 and VERDANTURF_FIELD not in proof
    needs_fallarbor = ROUTE115 in pending
    needs_h10 = CATALOG_REVISION >= 4 and LAVARIDGE_NORMAN_FIELD not in proof
    needs_h11 = CATALOG_REVISION >= 4 and WEATHER_FORTREE_FIELD not in proof
    needs_h11_routes = SCORCHED_SLAB in pending
    needs_lilycove = CATALOG_REVISION >= 5 and LILYCOVE_FIELD not in proof
    needs_aqua = CATALOG_REVISION >= 6 and AQUA_HIDEOUT_FIELD not in proof
    needs_mossdeep = CATALOG_REVISION >= 6 and MOSSDEEP_FIELD not in proof
    needs_dive = CATALOG_REVISION >= 6 and ROUTE126_DIVE_FIELD not in proof
    needs_network = CATALOG_REVISION >= 6 and DIVE_NETWORK_FIELD not in proof
    needs_route129 = CATALOG_REVISION >= 6 and ROUTE129_FIELD not in proof
    needs_currents = CATALOG_REVISION >= 7 and CURRENT_FIELD not in proof
    needs_seafloor_entry = CATALOG_REVISION >= 8 and SEAFLOOR_ENTRY_FIELD not in proof
    needs_sootopolis_crisis = CATALOG_REVISION >= 8 and SOOTOPOLIS_CRISIS_FIELD not in proof
    needs_seafloor_obstacles = CATALOG_REVISION >= 8 and SEAFLOOR_OBSTACLES_FIELD not in proof
    needs_sky_pillar = CATALOG_REVISION >= 8 and SKY_PILLAR_ENTRY_FIELD not in proof
    needs_sootopolis_trainers = CATALOG_REVISION >= 8 and SOOTOPOLIS_TRAINERS_FIELD not in proof
    needs_ever_grande = CATALOG_REVISION >= 8 and EVER_GRANDE_FIELD not in proof
    needs_b1f = CATALOG_REVISION >= 8 and B1F_FIELD not in proof
    needs_b2f = CATALOG_REVISION >= 8 and B2F_FIELD not in proof
    needs_field_moves = CATALOG_REVISION >= 8 and FIELD_MOVES not in proof
    needs_steven = CATALOG_REVISION >= 8 and STEVEN_FIELD not in proof
    if (proof["schema"] == 2 and proof["catalog_revision"] == CATALOG_REVISION and
            layout == SURF_LAYOUT and previous[PLUGIN] == plugin and
            not any((needs_rustboro, needs_dewford, needs_granite, needs_slateport,
                     needs_bikes, needs_course, needs_verdanturf, needs_fallarbor, needs_h10,
                     needs_h11, needs_h11_routes, needs_lilycove, pyre_additions, needs_aqua, needs_mossdeep, needs_dive, needs_network, needs_route129, needs_currents, needs_seafloor_entry, needs_sootopolis_crisis, needs_seafloor_obstacles,
                     needs_sky_pillar, needs_sootopolis_trainers, needs_ever_grande, needs_b1f, needs_b2f, needs_field_moves, needs_steven))):
        return {**result, "catalog_migration_pending": False, "catalog_changed": False}
    maps = {source: loads(safe_file(game, f"Data/Map{dest:03}.rxdata").read_bytes())
            for source, dest in mapping.items()}
    inspect_connections(patched.decode("utf-8-sig"), mapping, maps,
                        extra_borders=COAST_BORDERS if COAST_SOURCES <= mapping.keys() else ())
    if not commit:
        return {**result, "catalog_migration_pending": True, "catalog_changed": False}

    changed_maps = {}
    if houses_id is not None:
        city = map_path(mapping[OLDALE])
        houses_file = map_path(houses_id)
        for name in (city, houses_file, MAP_INFOS, MAP_METADATA):
            previous[name] = optional_bytes(safe_file(game, name))
        if previous[city] is None:
            raise ValueError("O mapa instalado de Oldale está ausente.")
        if previous[houses_file] is not None:
            raise ValueError("O MapID novo de Oldale já tem arquivo.")

        def read_oldale(rel):
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps = oldale_overlay(read_oldale, ownership)

    if needs_rustboro:
        for key in RUSTBORO_LAYOUT_SOURCES:
            rel = map_path(ownership[key])
            previous[rel] = safe_file(game, rel).read_bytes()

        def read_rustboro(rel):
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(rustboro_overlay(game, read_rustboro, ownership))
        proof[RUSTBORO_LAYOUT_FIELD] = RUSTBORO_LAYOUT

    if needs_dewford:
        for rel in (MAP_METADATA, *(map_path(ownership[key]) for key in DEWFORD_EVENT_SOURCES)):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_dewford(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(dewford_overlay(game, read_dewford, ownership))
        proof[DEWFORD_LAYOUT_FIELD] = DEWFORD_LAYOUT

    if needs_granite:
        rel = map_path(ownership[GRANITE_PASSAGE_SOURCE])
        previous[rel] = safe_file(game, rel).read_bytes()
        changed_maps[rel] = granite_passage(previous[rel], apply=True)
        proof[GRANITE_PASSAGE_FIELD] = 1

    if needs_slateport:
        for key in SLATEPORT_SERVICE_SOURCES:
            rel = map_path(ownership[key])
            previous[rel] = safe_file(game, rel).read_bytes()

        def read_slateport(rel):
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(slateport_overlay(game, read_slateport, ownership))
        proof[SLATEPORT_SERVICES_FIELD] = 1

    if coast_additions:
        for rel in coast_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if any(previous[map_path(ownership[key])] is not None for key in coast_additions):
            raise ValueError("MapID costeiro de Hoenn ocupado durante a migração.")

        def read_coastal(rel):
            if rel == CONNECTIONS:
                return patched
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        expanded = coast_overlay(read_coastal, ownership, coast_reader())
        patched = expanded.pop(CONNECTIONS)
        changed_maps.update(expanded)
        maps.update({key: loads(changed_maps[map_path(ownership[key])]) for key in coast_additions})
        inspect_connections(patched.decode("utf-8-sig"), ownership, maps, extra_borders=COAST_BORDERS)

    if needs_bikes:
        previous[BIKE_PBS] = optional_bytes(safe_file(game, BIKE_PBS))
        if previous[BIKE_PBS] is not None:
            raise ValueError("O instalador encontrou um PBS de bicicletas sem manifesto.")
        if MAP_METADATA not in previous:
            previous[MAP_METADATA] = safe_file(game, MAP_METADATA).read_bytes()
        raw_metadata = changed_maps.get(MAP_METADATA, previous[MAP_METADATA])
        changed_maps[MAP_METADATA] = cycling_metadata(raw_metadata, ownership, apply=True)
        changed_maps[BIKE_PBS] = BIKE_ITEMS
        proof[HOENN_BIKES_FIELD] = 1

    if needs_course:
        rel = map_path(ownership[CYCLING_COURSE_MAP])
        previous[rel] = safe_file(game, rel).read_bytes()
        changed_maps[rel] = cycling_course(previous[rel], apply=True)
        proof[CYCLING_COURSE_FIELD] = 1

    if needs_verdanturf:
        affected = (VERDANTURF_TRAINER_PBS, *(map_path(ownership[key]) for key in VERDANTURF_MAPS))
        for rel in affected:
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_verdanturf(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(verdanturf_overlay(read_verdanturf, ownership))
        proof[VERDANTURF_FIELD] = 1

    if needs_fallarbor:
        for rel in fallarbor_paths(ownership) | route115_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if any(previous[rel] is not None for rel in (map_path(ownership[ROUTE115]), FALLARBOR_ITEMS)):
            raise ValueError("Rota 115 ou PBS de Fallarbor já ocupado durante a migração.")

        def read_fallarbor(rel):
            return changed_maps[rel] if rel in changed_maps else previous[rel]

        changes_fallarbor = fallarbor_overlay(read_fallarbor, ownership, coast_reader())
        for rel, raw in changes_fallarbor.items():
            if rel.startswith("Graphics/") and previous[rel] not in (None, raw):
                raise ValueError(f"Autotile de outra instalação ocupa o destino: {rel}.")
        changed_maps.update(changes_fallarbor)
        proof[FALLARBOR_FIELD] = 1

    if needs_h10:
        for rel in h10_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))

        def read_h10(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(h10_overlay(read_h10, ownership))
        proof[LAVARIDGE_NORMAN_FIELD] = 1

    if needs_h11:
        for rel in h11_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        changed_maps.update(h11_overlay(
            lambda rel: changed_maps.get(rel, previous[rel]), ownership))
        proof[WEATHER_FORTREE_FIELD] = 1

    if needs_h11_routes:
        for rel in h11_routes_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        slab_file = map_path(ownership[SCORCHED_SLAB])
        if previous[slab_file] is not None or previous[H11_ROUTES_TRAINERS] is not None:
            raise ValueError("O MapID ou o PBS novo da Scorched Slab já está ocupado.")

        def read_h11_routes(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(h11_routes_overlay(read_h11_routes, ownership))
        proof[H11_ROUTES_FIELD] = 1

    if needs_lilycove:
        for rel in lilycove_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()
        changed_maps.update(lilycove_overlay(lambda rel: changed_maps.get(rel, previous[rel]), ownership))
        proof[LILYCOVE_FIELD] = 1

    if pyre_additions:
        for rel in pyre_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        fresh = (PYRE_ITEMS, PYRE_ENCOUNTERS, PYRE_TRAINERS, *(map_path(ownership[key]) for key in pyre_additions))
        if any(previous[rel] is not None for rel in fresh):
            raise ValueError("MapID ou PBS do corredor H12 já ocupado.")

        def read_pyre(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(pyre_overlay(read_pyre, ownership))
        proof[PYRE_FIELD] = 1

    if needs_aqua:
        for rel in aqua_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_aqua(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(aqua_overlay(read_aqua, ownership))
        proof[AQUA_HIDEOUT_FIELD] = 1

    if needs_mossdeep:
        for rel in mossdeep_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[MOSSDEEP_TRAINERS] is not None:
            raise ValueError("O PBS novo de Mossdeep já existe.")

        def read_mossdeep(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(mossdeep_overlay(read_mossdeep, ownership))
        proof[MOSSDEEP_FIELD] = 1

    if needs_network:
        for rel in network_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[DIVE_LINKS] is not None:
            raise ValueError("O inventário novo da malha de Dive já existe.")

        def read_dive(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(network_overlay(read_dive, ownership))
        proof[ROUTE126_DIVE_FIELD] = 1
        proof[DIVE_NETWORK_FIELD] = 1

    if needs_route129:
        for rel in route129_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_route129(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(route129_overlay(read_route129, ownership))
        proof[ROUTE129_FIELD] = 1

    if 256 in pending:
        for rel in route105_paths(ownership[256], ownership[107]):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[map_path(ownership[256])] is not None:
            raise ValueError("O mapa submerso da Rota 105 já existe.")

        def read_route105(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(route105_overlay(read_route105, ownership))
        proof[ROUTE105_FIELD] = 1

    if needs_currents:
        for rel in current_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[CURRENT_TRAINERS] is not None:
            raise ValueError("O PBS novo das correntes já existe.")

        def read_currents(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(verify_current_content(read_currents, ownership, apply=True))
        proof[CURRENT_FIELD] = 1

    if ship_additions:
        for rel in ship_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if any(previous[map_path(ownership[key])] is not None for key in ship_additions):
            raise ValueError("Um dos mapas novos do Navio Abandonado já existe.")

        def read_ship(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(ship_overlay(read_ship, ownership))
        proof[SHIP_FIELD] = 1

    if needs_seafloor_entry:
        for rel in seafloor_entry_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_seafloor(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(seafloor_entry_overlay(read_seafloor, ownership, apply=True))
        proof[SEAFLOOR_ENTRY_FIELD] = 1

    if ROUTE124_BOTTOM in pending:
        dest = ownership[ROUTE124_BOTTOM]
        for rel in route124_paths(dest):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[map_path(dest)] is not None:
            raise ValueError("O mapa submerso da Rota 124 já existe.")

        def read_route124(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(route124_overlay(read_route124, ownership, coast_reader()))
        proof[ROUTE124_FIELD] = 1

    if needs_sootopolis_crisis:
        for rel in sootopolis_crisis_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_crisis(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(sootopolis_crisis_overlay(read_crisis, ownership, apply=True))
        proof[SOOTOPOLIS_CRISIS_FIELD] = 1

    if needs_seafloor_obstacles:
        for rel in seafloor_obstacle_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_obstacles(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(seafloor_obstacle_overlay(read_obstacles, ownership, apply=True))
        proof[SEAFLOOR_OBSTACLES_FIELD] = 1

    if needs_sky_pillar:
        for rel in sky_pillar_entry_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_pillar(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(sky_pillar_entry_overlay(read_pillar, ownership, apply=True))
        proof[SKY_PILLAR_ENTRY_FIELD] = 1

    if needs_sootopolis_trainers:
        for rel in gym_trainer_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[SOOTOPOLIS_TRAINERS] is not None:
            raise ValueError("O PBS novo de Sootopolis já existe.")

        def read_gym_trainers(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(gym_trainers_overlay(read_gym_trainers, ownership, apply=True))
        proof[SOOTOPOLIS_TRAINERS_FIELD] = 1

    if needs_ever_grande:
        for rel in ever_grande_paths(ownership):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_ever_grande(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(ever_grande_overlay(read_ever_grande, ownership, apply=True))
        proof[EVER_GRANDE_FIELD] = 1

    if needs_b1f:
        for rel in b1f_paths(ownership):
            previous[rel] = safe_file(game, rel).read_bytes()

        def read_b1f(rel):
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(b1f_overlay(read_b1f, ownership, apply=True))
        proof[B1F_FIELD] = 1

    if needs_b2f:
        for rel in b2f_paths(ownership):
            previous[rel] = safe_file(game, rel).read_bytes()

        def read_b2f(rel):
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(b2f_overlay(read_b2f, ownership, apply=True))
        proof[B2F_FIELD] = 1

    if needs_field_moves:
        for rel in (*b2f_paths(ownership), MAP_METADATA):
            if rel not in previous:
                previous[rel] = safe_file(game, rel).read_bytes()

        def read_field_moves(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return previous[rel] if rel in previous else safe_file(game, rel).read_bytes()

        changed_maps.update(b2f_field_overlay(read_field_moves, ownership, apply=True))
        changed_maps[MAP_METADATA] = dark_map_metadata(read_field_moves(MAP_METADATA), ownership, DARK_FLOORS,
                                                       apply=True)
        proof[FIELD_MOVES] = 1

    if needs_steven:
        for rel in steven_paths(ownership):
            if rel not in previous:
                previous[rel] = optional_bytes(safe_file(game, rel))
        if previous[STEVEN_TRAINERS] is not None:
            raise ValueError("O PBS reservado a Steven já existe.")

        def read_steven(rel):
            if rel in changed_maps:
                return changed_maps[rel]
            return safe_file(game, rel).read_bytes()

        changed_maps.update(steven_overlay(read_steven, ownership, apply=True))
        proof[STEVEN_FIELD] = 1

    proof.update(schema=2, catalog_revision=CATALOG_REVISION,
                 legacy_maps=dict(proof.get("legacy_maps", proof["maps"])),
                 maps={str(key): dest for key, dest in ownership.items()},
                 surf_connection_layout=SURF_LAYOUT)
    proof["installed_sha256"].update({rel: sha(raw) for rel, raw in changed_maps.items()})
    markers = marker_bytes(proof)
    for name, raw in ((PLUGIN, plugin), (COMPACT, markers[COMPACT]), (CONNECTIONS, patched)):
        proof["installed_sha256"][name] = sha(raw)
    # New runtime and compile request precede the menu markers. The journal
    # keeps readers unavailable until final verification and clean commit.
    changes = {
        **changed_maps,
        PLUGIN_CACHE: None, COMPILE_REQUEST: b"compile", CONNECTIONS: patched,
        PLUGIN: plugin, COMPACT: markers[COMPACT],
        MANIFEST.as_posix(): (json.dumps(proof, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        READY_MARKER.as_posix(): markers[READY_MARKER.as_posix()],
        START_MARKER.as_posix(): markers[START_MARKER.as_posix()],
    }
    result, backup = commit_migration(game, previous, changes, oldale_houses=houses_id,
                                      rustboro_layout=needs_rustboro, dewford_layout=needs_dewford,
                                      coast_maps={key: ownership[key] for key in coast_additions},
                                      granite_1f=needs_granite, slateport_services=needs_slateport,
                                      hoenn_bikes=needs_bikes, cycling_practice=needs_course,
                                      verdanturf=needs_verdanturf,
                                      route115=ownership[ROUTE115] if needs_fallarbor else None,
                                      lavaridge_norman=needs_h10, weather_fortree=needs_h11,
                                      scorched_slab=ownership[SCORCHED_SLAB] if needs_h11_routes else None,
                                      lilycove=needs_lilycove,
                                      pyre_maps={key: ownership[key] for key in pyre_additions},
                                      aqua_hideout=needs_aqua, mossdeep=needs_mossdeep,
                                      route126_dive=needs_dive, dive_network=needs_network,
                                      route129_dive=needs_route129,
                                      route105_submerged=ownership[256] if 256 in pending else None,
                                      coast_currents=needs_currents,
                                      ship_maps={key: ownership[key] for key in ship_additions},
                                      seafloor_entry=needs_seafloor_entry,
                                      route124_submerged=ownership.get(ROUTE124_BOTTOM) if ROUTE124_BOTTOM in pending else None,
                                      sootopolis_crisis=needs_sootopolis_crisis,
                                      seafloor_obstacles=needs_seafloor_obstacles,
                                      sky_pillar_entry=needs_sky_pillar,
                                      sootopolis_trainers=needs_sootopolis_trainers,
                                      ever_grande_south=needs_ever_grande,
                                      victory_road_b1f=needs_b1f,
                                      victory_road_b2f=needs_b2f, victory_road_field_moves=needs_field_moves,
                                      meteor_falls_steven=needs_steven)
    return {**result, "catalog_migration_pending": False, "catalog_changed": True, "backup": str(backup)}


def vetted_town(report: dict, overlay: dict[str, bytes]) -> list[int]:
    """Use the builder's passability-verified stop for source Littleroot 7."""
    raw = overlay["Data/blue-hoenn-test-stops.txt"].decode("utf-8").splitlines()
    if len(raw) != len(report["maps"]) + 1 or raw[0] != "BLUE_HOENN_TEST_STOPS_V1":
        raise ValueError("Paradas de QA não foram auditadas para o catálogo de Hoenn.")
    line = next((line for line in raw[1:] if line.startswith("7|")), None)
    if not line:
        raise ValueError("Nenhum ponto seguro de chegada em Littleroot.")
    parts = line.split("|", 5)
    if len(parts) != 6:
        raise ValueError("Parada de Littleroot inválida.")
    src, dest, x, y, direction = map(int, parts[:5])
    if (src != 7 or dest != report["maps"][7] or x < 0 or y < 0 or
            direction not in (2,4,6,8)):
        raise ValueError("Ponto de Littleroot não coincide com o mapa auditado.")
    return [dest, x, y, direction]


def prepare_overlay(game: Path, source: Source) -> tuple[dict[str, bytes], dict]:
    """Compile fresh against the CURRENT Kanto+Decades MapInfos and free IDs."""
    original = {rel: sha((game / rel).read_bytes()) for rel in
                ("Data/MapInfos.rxdata", "Data/Tilesets.rxdata",
                 "PBS/map_connections.txt")}
    overlay, report = build_overlay(game, source)
    if (report.get("source_commit") != UPSTREAM or report.get("region") != "HOENN"
            or set(report.get("maps", {})) != LEGACY_SOURCE_IDS
            or len(set(report["maps"].values())) != len(report["maps"])):
        raise ValueError("Auditoria do gerador de Hoenn incompleta.")
    if not isinstance(report.get("qa12"), dict):
        raise ValueError("Auditoria integrada QA12 não foi gerada.")
    town = vetted_town(report, overlay)
    start = [report["maps"][START[0]], START[1], START[2], 2]
    # Remove ONLY pilot-only output: never change launch settings/save folders.
    files = {rel: blob for rel, blob in overlay.items() if rel not in FORBIDDEN}
    if any(not isinstance(blob, bytes) for blob in files.values()):
        raise ValueError("Arquivo Hoenn sem conteúdo binário estável.")
    if "Data/System.rxdata" in files or "Data/Scripts.rxdata" in files:
        raise ValueError("O jogo principal não pode receber o boot do piloto.")
    mapping = report["maps"]
    approved = approved_source_ids(CATALOG_REVISION)
    pending = approved - mapping.keys()
    if pending:
        infos = loads(files[MAP_INFOS])
        _, occupied, foreign = hoenn_maps_in_use(game, infos)
        mapping = plan_hoenn_map_ids(sorted(approved), occupied, previous=mapping, foreign=foreign)
    if OLDALE_HOUSES in pending:
        files.update(oldale_overlay(files.__getitem__, mapping, source))
    if set(mapping) != approved:
        raise ValueError("O instalador não montou todos os MapKeys aprovados.")
    if CATALOG_REVISION >= 2:
        files.update(rustboro_overlay(game, files.__getitem__, mapping))
        files.update(dewford_overlay(game, files.__getitem__, mapping))
        granite_file = map_path(mapping[GRANITE_PASSAGE_SOURCE])
        files[granite_file] = granite_passage(files[granite_file], apply=True)
        files.update(slateport_overlay(game, files.__getitem__, mapping))
        road_file = map_path(mapping[CYCLING_COURSE_MAP])
        files[road_file] = cycling_course(files[road_file], apply=True)
        files.update(verdanturf_overlay(files.__getitem__, mapping))
    if COAST_SOURCES <= pending:
        files.update(coast_overlay(files.__getitem__, mapping, coast_reader(source)))
    if ROUTE115 in pending:
        files.update(fallarbor_overlay(files.__getitem__, mapping, coast_reader(source)))
        files.update(h10_overlay(files.__getitem__, mapping))
        files.update(h11_overlay(files.__getitem__, mapping))
    if SCORCHED_SLAB in pending:
        files.update(h11_routes_overlay(files.__getitem__, mapping))
    if CATALOG_REVISION >= 5:
        files.update(lilycove_overlay(files.__getitem__, mapping))
    if PYRE_MAPS.keys() <= pending:
        files.update(pyre_overlay(files.__getitem__, mapping))
    if CATALOG_REVISION >= 6:
        files.update(aqua_overlay(files.__getitem__, mapping))
        files.update(mossdeep_overlay(files.__getitem__, mapping))
        files.update(network_overlay(files.__getitem__, mapping))
        files.update(route129_overlay(files.__getitem__, mapping))
    if 256 in pending:
        files.update(route105_overlay(files.__getitem__, mapping))
    if CATALOG_REVISION >= 7:
        files.update(verify_current_content(files.__getitem__, mapping, apply=True))
    if SHIP_NAMES.keys() <= pending:
        files.update(ship_overlay(files.__getitem__, mapping))
    if CATALOG_REVISION >= 8:
        files.update(seafloor_entry_overlay(files.__getitem__, mapping, apply=True))
    if ROUTE124_BOTTOM in pending:
        files.update(route124_overlay(files.__getitem__, mapping, coast_reader(source)))
    if CATALOG_REVISION >= 8:
        files.update(sootopolis_crisis_overlay(files.__getitem__, mapping, apply=True))
        files.update(seafloor_obstacle_overlay(files.__getitem__, mapping, apply=True))
        files.update(sky_pillar_entry_overlay(files.__getitem__, mapping, apply=True))
        files.update(gym_trainers_overlay(files.__getitem__, mapping, apply=True))
        files.update(ever_grande_overlay(files.__getitem__, mapping, apply=True))
        files.update(b1f_overlay(files.__getitem__, mapping, apply=True))
        files.update(b2f_overlay(files.__getitem__, mapping, apply=True))
        files.update(b2f_field_overlay(files.__getitem__, mapping, apply=True))
        files.update(steven_overlay(files.__getitem__, mapping, apply=True))
        files[MAP_METADATA] = dark_map_metadata(files[MAP_METADATA], mapping, DARK_FLOORS, apply=True)
    expected_map_files = {map_path(mid) for mid in mapping.values()}
    generated = {rel for rel in files if re.fullmatch(r"Data/Map\d{3}\.rxdata", rel)}
    if generated != expected_map_files:
        raise ValueError("RXDATA de Hoenn ausentes ou fora do inventário.")
    for rel, blob in files.items():
        dest = safe_file(game, rel)
        if dest.exists() and rel not in ALLOWED_REPLACE and dest.read_bytes() != blob:
            raise ValueError(f"Arquivo existente de outra região não será sobrescrito: {rel}")
    proof = {
        "schema": 2, "region": "HOENN",
        "catalog_revision": CATALOG_REVISION,
        "legacy_maps": {str(k): v for k, v in report["maps"].items() if k in LEGACY_SOURCE_IDS},
        "status": "INTEGRATED_FILES_READY_FOR_NATIVE_QA",
        "source_commit": UPSTREAM,
        "maps": {str(k): v for k, v in mapping.items()},
        "surf_connection_layout": SURF_LAYOUT,
        "start": start, "town": town,
        "installed_sha256": {rel: sha(blob) for rel, blob in files.items()},
        "native_qa_approved": False,
        "source_rights_redistribution_approved": False,
        "pilot_debug_tools_installed": False,
        "base_before_sha256": original,
    }
    if CATALOG_REVISION >= 2:
        proof[RUSTBORO_LAYOUT_FIELD] = RUSTBORO_LAYOUT
        proof[DEWFORD_LAYOUT_FIELD] = DEWFORD_LAYOUT
        proof[GRANITE_PASSAGE_FIELD] = 1
        proof[SLATEPORT_SERVICES_FIELD] = 1
        proof[HOENN_BIKES_FIELD] = 1
        proof[CYCLING_COURSE_FIELD] = 1
        proof[VERDANTURF_FIELD] = 1
    if ROUTE115 in pending:
        proof[FALLARBOR_FIELD] = 1
        proof[LAVARIDGE_NORMAN_FIELD] = 1
        proof[WEATHER_FORTREE_FIELD] = 1
    if SCORCHED_SLAB in pending:
        proof[H11_ROUTES_FIELD] = 1
    if CATALOG_REVISION >= 5:
        proof[LILYCOVE_FIELD] = 1
    if PYRE_MAPS.keys() <= pending:
        proof[PYRE_FIELD] = 1
    if CATALOG_REVISION >= 6:
        proof[AQUA_HIDEOUT_FIELD] = 1
        proof[MOSSDEEP_FIELD] = 1
        proof[ROUTE126_DIVE_FIELD] = 1
        proof[DIVE_NETWORK_FIELD] = 1
        proof[ROUTE129_FIELD] = 1
    if 256 in pending:
        proof[ROUTE105_FIELD] = 1
    if CATALOG_REVISION >= 7:
        proof[CURRENT_FIELD] = 1
    if SHIP_NAMES.keys() <= pending:
        proof[SHIP_FIELD] = 1
    if CATALOG_REVISION >= 8:
        proof[SEAFLOOR_ENTRY_FIELD] = 1
    if ROUTE124_BOTTOM in pending:
        proof[ROUTE124_FIELD] = 1
    if CATALOG_REVISION >= 8:
        proof[SOOTOPOLIS_CRISIS_FIELD] = 1
        proof[SEAFLOOR_OBSTACLES_FIELD] = 1
        proof[SKY_PILLAR_ENTRY_FIELD] = 1
        proof[SOOTOPOLIS_TRAINERS_FIELD] = 1
        proof[EVER_GRANDE_FIELD] = 1
        proof[B1F_FIELD] = 1
        proof[B2F_FIELD] = 1
        proof[FIELD_MOVES] = 1
        proof[STEVEN_FIELD] = 1
    files[COMPACT] = marker_bytes(proof)[COMPACT]
    proof["installed_sha256"][COMPACT] = sha(files[COMPACT])
    return files, proof



def validated_local_source(archive: Path, inventory: Path) -> tuple[Source, str]:
    """Reuse pinned Hoenn data already staged by TESTAR_HOENN.bat.

    A private archive isn't necessary for a second import if the original
    staged files AND their SHA-pinned inventory still exist. This never
    trusts an isolated Game.exe, save, or Hoenn pilot.json for source data.
    """
    from hoenn_qa_phase1 import load_tree
    archive = Path(archive)
    if archive.is_symlink():
        raise ValueError("ZIP de Hoenn por link simbólico recusado.")
    staged = ROOT / ".blue-work" / "hoenn-source"
    if not archive.is_file() and not staged.is_dir():
        raise ValueError(
            "Fonte Hoenn ausente: coloque 'The Pokémon World Project - Hoenn.zip' "
            "na mesma pasta de TESTAR_HOENN.bat ou execute TESTAR_HOENN.bat para "
            "preparar a fonte. Nenhum mapa ou save foi alterado."
        )
    # Even with only the local staged data, obtain the pinned PUBLIC Git
    # inventory when absent; never infer hashes from a forged local manifest.
    check_tree(load_tree(inventory, offline=False))
    if archive.is_file():
        extracted = inspect_zip(archive, extract=True, include_audio=True)
        source = Source(ROOT / extracted["local_stage"], inventory)
        check_source(source)
        return source, "audited_private_zip"

    staged = ROOT / ".blue-work" / "hoenn-source"
    if staged.is_symlink():
        raise ValueError("Pasta da fonte Hoenn por link simbólico recusada.")
    if staged.is_dir():
        candidates = sorted(
            p for p in staged.iterdir()
            if p.is_dir() and not p.is_symlink() and re.fullmatch(r"[a-f0-9]{16}", p.name)
        )
        problems = []
        for directory in candidates:
            try:
                source = Source(directory, inventory)
                check_source(source)
                return source, "audited_staged_source"
            except (OSError, ValueError, KeyError, TypeError) as error:
                problems.append(f"{directory.name}: {error}")
        if problems:
            raise ValueError("Fonte Hoenn local não passou na conferência de hashes: " +
                             " | ".join(problems[:2]))
    raise ValueError(
        "Fonte Hoenn ausente: coloque 'The Pokémon World Project - Hoenn.zip' "
        "na mesma pasta de TESTAR_HOENN.bat ou prepare a fonte com TESTAR_HOENN.bat. "
        "Não é possível liberar viagem sem os mapas aprovados de Hoenn."
    )


def apply(game: Path, archive: Path, inventory: Path, commit: bool = False) -> dict:
    game = game.resolve()
    if game != MAIN or not (game / "Game.exe").is_file():
        raise ValueError("Instalação de Hoenn permitida somente no game/ principal.")
    if commit:
        with installation_lock(game):
            recover_migration(game)
            return apply_catalog(game, archive, inventory, commit=True)
    return apply_catalog(game, archive, inventory, commit=False)


def apply_catalog(game: Path, archive: Path, inventory: Path, commit: bool) -> dict:
    verify_kanto(game)
    status = detect_existing(game)
    if status == "installed":
        return migrate_existing(game, commit)
    if status == "partial":
        raise ValueError("Hoenn parcial/antiga detectada. Revisão manual obrigatória; IDs não serão migrados.")
    source, origin = validated_local_source(archive, inventory)
    files, proof = prepare_overlay(game, source)
    result = {"status": "dry_run", "maps": len(proof["maps"]), "files": len(files),
              "start": proof["start"], "town": proof["town"],
              "shared_save": True, "native_qa_approved": False,
              "source_kind": origin}
    if not commit:
        return result
    # No donor run scripts or binary assets ever leave the local machine.
    for rel, digest in proof["base_before_sha256"].items():
        if sha(safe_file(game, rel).read_bytes()) != digest:
            raise ValueError(f"Base Kanto/Decades mudou durante a auditoria: {rel}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = ROOT / ".blue-backups" / ("hoenn-" + stamp)
    backup.mkdir(parents=True, exist_ok=False)
    extras = [str(MANIFEST), str(READY_MARKER), str(START_MARKER),
              "Data/blue-compile-request.txt", "Data/PluginScripts.rxdata"]
    originals = {}
    for rel in [*files, *extras]:
        path = safe_file(game, rel)
        originals[rel] = path.read_bytes() if path.is_file() else None
        if originals[rel] is not None:
            atomic(backup / rel, originals[rel])
    try:
        for rel, blob in files.items():
            atomic(safe_file(game, rel), blob)
            if sha(safe_file(game, rel).read_bytes()) != proof["installed_sha256"][rel]:
                raise IOError(f"Falha no hash após importar {rel}")
        # Native compiler merges regional PBS on next shared Game.exe launch.
        (game / "Data/PluginScripts.rxdata").unlink(missing_ok=True)
        atomic(game / "Data/blue-compile-request.txt", b"compile")
        atomic(game / MANIFEST, (json.dumps(proof, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        markers = marker_bytes(proof)
        atomic(game / READY_MARKER, markers[READY_MARKER.as_posix()])
        # LAST write is the actual shared title/menu marker.
        atomic(game / START_MARKER, markers[START_MARKER.as_posix()])
        result.update(verify_installed(game))
    except BaseException:
        for rel, blob in reversed(list(originals.items())):
            path = safe_file(game, rel)
            if blob is None:
                path.unlink(missing_ok=True)
            else:
                atomic(path, blob)
        raise
    result["backup"] = str(backup)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=MAIN)
    parser.add_argument("--archive", type=Path,
                        default=ROOT / "The Pokémon World Project - Hoenn.zip")
    parser.add_argument("--inventory", type=Path,
                        default=ROOT / ".blue-work/hoenn-tree-pinned.json")
    parser.add_argument("--apply", action="store_true",
                        help="Permitir integração transacional; padrão somente simular")
    parser.add_argument("--verify-installed", action="store_true",
                        help="Verificar instalação existente sem usar o ZIP")
    args = parser.parse_args()
    try:
        result = (verify_installed(args.game.resolve()) if args.verify_installed else
                  apply(args.game, args.archive, args.inventory, args.apply))
    except (ValueError, KeyError, TypeError, IOError, OSError) as error:
        parser.exit(2, "HOENN BLOQUEADA: " + str(error) + "\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
