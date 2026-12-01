"""Compile Kalos's authored opening corridor without writing to the game.

Default output is anonymous RMXP geometry and symbolic passages. To bake
native transfers, supply a separate central registry export for this exact
base. Neither mode produces an installer or enables the region.
"""
from __future__ import annotations

import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import tempfile

from build_johto_events import EVENT_CLASSES, event_page, ruby
from kalos_opening_terrain import opening_extension
from kalos_opening_install_plan import metadata_fragment, source_plan
from kalos_opening_battle_data import ENCOUNTERS, bind_battles, pbs_fragments
import kalos_post_viola as post
import kalos_camphrier as west
import kalos_route_seven as bridge
import kalos_connecting as connection
import kalos_ambrette as amb
import kalos_glittering as glitter
import kalos_cyllage as cyllage
import kalos_cyllage_field as cyllage_field
import kalos_coastal_dex as coastal
import kalos_river_services as river
import kalos_geosenge as geo
import kalos_reflection as reflection
import kalos_shalour_gym as shalour_gym
import kalos_shalour_tower as shalour_tower
import kalos_route12_surf as route12_surf
import kalos_tower_mega as tower_mega
import kalos_coumarine_coast as coumarine_coast
import kalos_coumarine_rail as coumarine_rail
import kalos_coumarine_gym as coumarine_gym
import kalos_route13_fly as route13_fly
import kalos_azure_bay as azure_bay
import kalos_mountain_dex as mountain_dex
import kalos_power_plant as power_plant
import kalos_power_generator as power_generator
import kalos_lumiose_north as lumiose_north
import kalos_prism_tower as prism_tower
import kalos_r13_dust as r13_dust
import kalos_laverre_trail as laverre_trail
import kalos_laverre_services as laverre_services
import kalos_laverre_gym as laverre_gym
import kalos_ball_factory as ball_factory
import kalos_autumn_routes as autumn_routes
import kalos_lost_hotel as lost_hotel
import kalos_dendemille as dendemille
import kalos_frost_cavern as frost_cavern
import kalos_route17_trail as route17_trail
import kalos_anistar as anistar
import kalos_lysandre_entry as lysandre_entry
import kalos_lysandre_wings as lysandre_wings
import kalos_flare_hq as flare_hq
import kalos_flare_egress as flare_egress
import kalos_couriway as couriway
import kalos_snowbelle_approach as snowbelle_approach
import kalos_pokemon_village as pokemon_village
import kalos_snowbelle_gym as snowbelle_gym
import kalos_final_routes as final_routes
import kalos_victory_road as victory_road
import kalos_league_entry as league_entry
import kalos_league_wings as league_wings
import kalos_league_diantha as league_diantha
import kalos_league_hall as league_hall
import kalos_terminus as terminus
import kalos_unknown_dungeon as unknown_dungeon
import kalos_sea_spirits_den as sea_den
import kalos_kiloude_train as kiloude_train
import kalos_maison_singles as maison
import kalos_kiloude_rival as kiloude_rival
import kalos_looker_first_case as looker
import kalos_anistar_mega_upgrade as mega_consult
import kalos_friend_safari as friend_safari
import kalos_audio_r07_shalour as ka26_audio
from kalos_opening_story_events import MARKERS, bind_story, route2_gate
from server.ruby_marshal import RubyData, loads
from stage import serialize

ROOT = Path(__file__).resolve().parents[2]
LAYOUT = ROOT / "data/regions/kalos/opening-original-layouts.json"
MAP_FILE = re.compile(r"Map([0-9]+)\.rxdata", re.IGNORECASE)
LABELS = {
    "QUARTO": "Quarto", "TERREO": "Casa (terreo)", "VANIVILLE": "Vaniville",
    "R01": "Rota 1 - Trilha de Vaniville", "AQUACORDE": "Aquacorde",
    "R02": "Rota 2 - Avance Trail", "FLORESTA": "Floresta de Santalune",
    "R03": "Rota 3 - Ouvert Way", "SANTALUNE": "Santalune",
    "CENTRO": "Centro Pokemon de Santalune", "GINASIO": "Ginasio de Santalune",
}
EDGES = (
    ("QUARTO", "TERREO"), ("TERREO", "VANIVILLE"), ("VANIVILLE", "R01"),
    ("R01", "AQUACORDE"), ("AQUACORDE", "R02"), ("R02", "FLORESTA"),
    ("FLORESTA", "R03"), ("R03", "SANTALUNE"), ("SANTALUNE", "CENTRO"),
    ("SANTALUNE", "GINASIO"),
)
ARRIVAL_DIRECTION = {(0, 1): 2, (-1, 0): 4, (1, 0): 6, (0, -1): 8}


def digest(raw):
    return sha256(raw).hexdigest()


def read_inside(root, relative):
    path = root / relative
    if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError(f"Entrada invalida ou ausente: {relative}")
    return path.read_bytes()


def opening_layouts(post_viola=False, camphrier=False, route_seven=False, connecting=False, ambrette=False, glittering=False, cyllage_mode=False, field_mode=False, river_services=False, geosenge=False, reflection_mode=False, shalour_gym_mode=False, shalour_tower_mode=False, route12_surf_mode=False, tower_mega_mode=False, coumarine_coast_mode=False, coumarine_rail_mode=False, coumarine_gym_mode=False, route13_fly_mode=False, azure_bay_mode=False, mountain_dex_mode=False, power_plant_mode=False, power_generator_mode=False, lumiose_north_mode=False, prism_tower_mode=False, r13_dust_mode=False, laverre_trail_mode=False, laverre_services_mode=False, laverre_gym_mode=False, ball_factory_mode=False, autumn_routes_mode=False, lost_hotel_mode=False, dendemille_mode=False, frost_cavern_mode=False, route17_trail_mode=False, anistar_mode=False, lysandre_entry_mode=False, lysandre_wings_mode=False, flare_hq_mode=False, flare_egress_mode=False, couriway_mode=False, snowbelle_approach_mode=False, pokemon_village_mode=False, snowbelle_gym_mode=False, final_routes_mode=False, victory_road_mode=False, league_entry_mode=False, league_wings_mode=False, league_diantha_mode=False, league_hall_mode=False, terminus_mode=False, unknown_dungeon_mode=False, sea_den_mode=False, kiloude_train_mode=False, maison_mode=False, kiloude_rival_mode=False, looker_mode=False, mega_consult_mode=False, friend_safari_mode=False):
    anistar_mode = anistar_mode or mega_consult_mode
    kiloude_rival_mode = kiloude_rival_mode or looker_mode or mega_consult_mode
    maison_mode = maison_mode or kiloude_rival_mode or friend_safari_mode
    kiloude_train_mode = kiloude_train_mode or maison_mode
    azure_bay_mode = azure_bay_mode or sea_den_mode
    league_hall_mode = league_hall_mode or terminus_mode or unknown_dungeon_mode or sea_den_mode or kiloude_train_mode
    league_diantha_mode = league_diantha_mode or league_hall_mode
    league_wings_mode = league_wings_mode or league_diantha_mode
    league_entry_mode = league_entry_mode or league_wings_mode
    victory_road_mode = victory_road_mode or league_entry_mode
    final_routes_mode = final_routes_mode or victory_road_mode
    snowbelle_gym_mode = snowbelle_gym_mode or final_routes_mode
    pokemon_village_mode = pokemon_village_mode or snowbelle_gym_mode
    snowbelle_approach_mode = snowbelle_approach_mode or pokemon_village_mode
    couriway_mode = couriway_mode or snowbelle_approach_mode
    flare_hq_mode = flare_hq_mode or flare_egress_mode
    lysandre_wings_mode = lysandre_wings_mode or flare_hq_mode
    lysandre_entry_mode = lysandre_entry_mode or lysandre_wings_mode
    anistar_mode = anistar_mode or lysandre_entry_mode
    route17_trail_mode = route17_trail_mode or anistar_mode
    frost_cavern_mode = frost_cavern_mode or route17_trail_mode
    dendemille_mode = dendemille_mode or frost_cavern_mode
    lost_hotel_mode = lost_hotel_mode or dendemille_mode
    autumn_routes_mode = autumn_routes_mode or lost_hotel_mode
    ball_factory_mode = ball_factory_mode or autumn_routes_mode
    laverre_gym_mode = laverre_gym_mode or ball_factory_mode
    laverre_services_mode = laverre_services_mode or laverre_gym_mode
    laverre_trail_mode = laverre_trail_mode or laverre_services_mode
    prism_tower_mode = prism_tower_mode or laverre_trail_mode
    lumiose_north_mode = lumiose_north_mode or prism_tower_mode
    power_generator_mode = power_generator_mode or lumiose_north_mode
    power_plant_mode = power_plant_mode or power_generator_mode or r13_dust_mode
    mountain_dex_mode = mountain_dex_mode or power_plant_mode
    route13_fly_mode = route13_fly_mode or mountain_dex_mode
    coumarine_coast_mode = coumarine_coast_mode or azure_bay_mode
    coumarine_gym_mode = coumarine_gym_mode or route13_fly_mode
    coumarine_rail_mode = coumarine_rail_mode or coumarine_gym_mode
    coumarine_coast_mode = coumarine_coast_mode or coumarine_rail_mode
    tower_mega_mode = tower_mega_mode or coumarine_coast_mode
    route12_surf_mode = route12_surf_mode or tower_mega_mode
    shalour_tower_mode = shalour_tower_mode or route12_surf_mode
    shalour_gym_mode = shalour_gym_mode or shalour_tower_mode
    reflection_mode = reflection_mode or shalour_gym_mode
    geosenge = geosenge or reflection_mode
    field_mode = field_mode or geosenge
    cyllage_mode = cyllage_mode or field_mode
    glittering = glittering or cyllage_mode
    ambrette = ambrette or glittering
    connecting = connecting or ambrette
    route_seven = route_seven or connecting or river_services
    original = json.loads(LAYOUT.read_bytes())
    if set(original) != {"QUARTO", "TERREO", "VANIVILLE"}:
        raise ValueError("Os tres mapas de origem nao conferem.")
    for name, layout in original.items():
        layout["kanto_map_role"] = "5" if name == "VANIVILLE" else "7"
        # Legacy exterior layout did not serialize an optional spawn.
        # Normalize before checking ports and writing the detached manifest;
        # an existing start (Quarto) is preserved, not inferred.
        layout.setdefault("new_game_spawn", None)
    original["VANIVILLE"]["links"]["R01"].pop("enabled", None)
    result = original | opening_extension()
    if post_viola or camphrier or route_seven:
        result.update(post.layouts(result))
    if camphrier or route_seven:
        result.update(west.layouts(result))
    if route_seven:
        result.update(bridge.layouts(result))
    if connecting:
        result.update(connection.layouts(result))
    if ambrette:
        result.update(amb.layouts(result))
    if glittering:
        result.update(glitter.layouts(result))
    if cyllage_mode:
        result.update(cyllage.layouts(result))
    if field_mode:
        result.update(cyllage_field.layouts(result))
    if river_services:
        result.update(river.layouts(result))
    if geosenge:
        result.update(geo.layouts(result))
    if reflection_mode:
        result.update(reflection.layouts(result))
    if shalour_gym_mode:
        result.update(shalour_gym.layouts(result))
    if shalour_tower_mode:
        result.update(shalour_tower.layouts(result))
    if route12_surf_mode:
        result.update(route12_surf.layouts(result))
    if tower_mega_mode:
        result.update(tower_mega.layouts(result))
    if coumarine_coast_mode:
        result.update(coumarine_coast.layouts(result))
    if coumarine_rail_mode:
        result.update(coumarine_rail.layouts(result))
    if coumarine_gym_mode:
        result.update(coumarine_gym.layouts(result))
    if route13_fly_mode:
        result.update(route13_fly.layouts(result))
    if azure_bay_mode:
        result.update(azure_bay.layouts(result))
    if mountain_dex_mode:
        result.update(mountain_dex.layouts(result))
    if power_plant_mode:
        result.update(power_plant.layouts(result))
    if power_generator_mode:
        result.update(power_generator.layouts(result))
    if lumiose_north_mode:
        result.update(lumiose_north.layouts(result))
    if prism_tower_mode:
        result.update(prism_tower.layouts(result))
    if laverre_trail_mode:
        result.update(laverre_trail.layouts(result))
    if laverre_services_mode:
        result.update(laverre_services.layouts(result))
    if laverre_gym_mode:
        result.update(laverre_gym.layouts(result))
    if ball_factory_mode:
        result.update(ball_factory.layouts(result))
    if autumn_routes_mode:
        result.update(autumn_routes.layouts(result))
    if lost_hotel_mode:
        result.update(lost_hotel.layouts(result))
    if dendemille_mode:
        result.update(dendemille.layouts(result))
    if frost_cavern_mode:
        result.update(frost_cavern.layouts(result))
    if route17_trail_mode:
        result.update(route17_trail.layouts(result))
    if anistar_mode:
        result.update(anistar.layouts())
    if lysandre_entry_mode:
        result.update(lysandre_entry.layouts(result))
    if lysandre_wings_mode:
        result.update(lysandre_wings.layouts(result))
    if flare_hq_mode:
        result.update(flare_hq.layouts(result))
    if flare_egress_mode:
        result.update(flare_egress.layouts(result))
    if couriway_mode:
        result.update(couriway.layouts())
    if snowbelle_approach_mode:
        result.update(snowbelle_approach.layouts(result))
    if pokemon_village_mode:
        result.update(pokemon_village.layouts(result))
    if snowbelle_gym_mode:
        result.update(snowbelle_gym.layouts(result))
    if final_routes_mode:
        result.update(final_routes.layouts(result))
    if victory_road_mode:
        result.update(victory_road.layouts(result))
    if league_entry_mode:
        result.update(league_entry.layouts(result))
    if league_wings_mode:
        result.update(league_wings.layouts(result))
    if league_diantha_mode:
        result.update(league_diantha.layouts(result))
    if league_hall_mode:
        result.update(league_hall.layouts(result))
    if terminus_mode:
        result.update(terminus.layouts(result))
    if unknown_dungeon_mode:
        result.update(unknown_dungeon.layouts(result))
    if sea_den_mode:
        result.update(sea_den.layouts(result))
    if kiloude_train_mode:
        result.update(kiloude_train.layouts())
    if maison_mode:
        result.update(maison.layouts(result))
    if kiloude_rival_mode:
        result.update(kiloude_rival.layouts(result))
    if looker_mode:
        result.update(looker.layouts(result))
    if friend_safari_mode:
        result.update(friend_safari.layouts(result))
    return result


def reserved_ids(registry, index, indexed, files, labels=LABELS):
    if registry is None:
        return {}
    if (registry.get("schema") != 1 or registry.get("region") != "KALOS"
            or registry.get("status") != "CENTRAL_REGISTRY_RESERVED"
            or registry.get("base_mapinfos_sha256") != digest(index)):
        raise ValueError("Exportacao de reservas ausente ou de outra base.")
    numbers = registry.get("map_ids")
    if (not isinstance(numbers, dict) or set(numbers) != set(labels)
            or any(type(n) is not int or not 1 <= n <= 999 for n in numbers.values())
            or len(set(numbers.values())) != len(labels)):
        raise ValueError("Reserva precisa conter um ID distinto por mapa (1 a 999).")
    overlap = set(numbers.values()) & (set(indexed) | set(files))
    if overlap:
        raise ValueError(f"MapIDs colidem com a instalacao: {sorted(overlap)}")
    return numbers


def read_sheet(game, roles, tilesets, spec):
    role = spec["kanto_map_role"]
    mid = roles[role]
    if type(mid) is not int or not 1 <= mid <= 999:
        raise ValueError(f"MapID de referencia Kanto invalido para {role}")
    donor = loads(read_inside(game, f"Data/Map{mid:03d}.rxdata"))
    if donor.name != "RPG::Map":
        raise ValueError(f"Mapa de referencia Kanto invalido para {role}")
    index = donor.attrs["@tileset_id"]
    sheet = tilesets[index].attrs
    name = sheet["@tileset_name"].decode("utf-8")
    if name not in {p + spec["sheet_role"] for p in ("", "FRLG_Pilot_", "FRLG_Preview_")}:
        raise ValueError(f"Tileset Kanto mudou: {name}")
    art = read_inside(game, f"Graphics/Tilesets/{name}.png")
    if not art.startswith(b"\x89PNG\r\n\x1a\n") or art[12:16] != b"IHDR":
        raise ValueError(f"Tileset invalido: {name}")
    w, h = struct.unpack_from(">II", art, 16)
    if w != 256 or h == 0 or h % 32:
        raise ValueError(f"Dimensoes incompatíveis no tileset {name}")
    used = {tile for (tile,) in struct.iter_unpack("<H", donor.attrs["@data"].data[20:])}
    return index, sheet["@passages"].data, 384 + 8 * (h // 32), used, digest(art), sheet.get("@terrain_tags")


def native_map(layout, sheet):
    sheet_id, passage, max_tile, known, _, _ = sheet
    rows = layout["local_tile_slots"]
    width, height = len(rows[0]), len(rows)
    if not width or not all(len(row) == width for row in rows):
        raise ValueError("Mapa com malha de tiles irregular.")
    size = width * height
    table, walkable = [0] * (size * 3), set()
    for y, row in enumerate(rows):
        for x, cell in enumerate(row):
            tiles = [cell] if type(cell) is int else cell
            masks = set()
            if not 1 <= len(tiles) <= 3:
                raise ValueError(f"Camada invalida em {x},{y}")
            for z, tile in enumerate(tiles):
                if type(tile) is not int:
                    raise ValueError(f"Tile invalido em {x},{y}")
                if tile:
                    if not (384 <= tile < max_tile or tile in layout.get("approved_autotiles", ())) or tile not in known:
                        raise ValueError(f"Tile {tile} nao pertence ao repertorio Kanto.")
                    masks.add(struct.unpack_from("<H", passage, 20 + tile * 2)[0] & 15)
                table[x + y * width + z * size] = tile
            if not masks or masks - {0, 15}:
                raise ValueError(f"Passagem RMXP incompatível em {x},{y}.")
            if 15 not in masks:
                walkable.add((x, y))
    blob = struct.pack("<5i", 3, width, height, 3, len(table))
    blob += struct.pack(f"<{len(table)}H", *table)
    return ruby(
        "RPG::Map", width=width, height=height, tileset_id=sheet_id,
        data=RubyData("Table", blob), events={}, encounter_list=[], encounter_step=30,
        autoplay_bgm=False, autoplay_bgs=False,
        bgm=ruby("RPG::AudioFile", name=b"", volume=100, pitch=100),
        bgs=ruby("RPG::AudioFile", name=b"", volume=80, pitch=100),
    ), walkable


def reachable(start, possible):
    todo, seen = deque([start]), {start}
    while todo:
        x, y = todo.popleft()
        for dx, dy in ARRIVAL_DIRECTION:
            point = (x + dx, y + dy)
            if point in possible and point not in seen:
                seen.add(point)
                todo.append(point)
    return seen


def ports_for(source, layouts, walkable, *, surf_tiles=None):
    links = layouts[source]["links"]
    trigger_tiles, anchors, ports = set(), set(), []
    numbered = [(port.get("event", n), target, port)
                for n, (target, port) in enumerate(sorted(links.items()), 1)]
    event_ids = [n for n, _, _ in numbered]
    if (any(type(n) is not int or not 1 <= n < 100 for n in event_ids)
            or len(set(event_ids)) != len(event_ids)):
        raise ValueError(f"IDs dos portais inválidos ou em conflito: {source}")
    for n, target, port in sorted(numbered):
        trigger = tuple(port["trigger"])
        standing = tuple(port["standing"])
        offset = tuple(b - a for a, b in zip(trigger, standing))
        if (len(trigger) != 2 or len(standing) != 2 or offset not in ARRIVAL_DIRECTION
                or trigger not in walkable or standing not in walkable or trigger in trigger_tiles):
            raise ValueError(f"Porta sem passagem ou adjacencia: {source} -> {target}")
        trigger_tiles.add(trigger)
        anchors.add(standing)
        other = layouts[target]["links"][source]
        arrives = other["standing"]
        facing = ARRIVAL_DIRECTION[tuple(b - a for a, b in zip(other["trigger"], arrives))]
        ports.append({
            "event": n, "target": target, "trigger": trigger, "standing": standing,
            "arrival": arrives, "arrival_direction": facing,
        })
    spawn = layouts[source]["new_game_spawn"]
    if spawn is not None:
        anchors.add(tuple(spawn))
    if not anchors or trigger_tiles & anchors or not anchors <= walkable:
        raise ValueError(f"Portais ou spawn não estão em terra firme: {source}")
    dry = walkable - trigger_tiles
    start = min(anchors)
    if surf_tiles is None:
        if not anchors <= reachable(start, dry):
            raise ValueError(f"Portas ou spawn separam o percurso: {source}")
    elif (len(anchors) != 2 or not surf_tiles or surf_tiles & walkable
          or anchors <= reachable(start, dry)
          or not anchors <= reachable(start, dry | surf_tiles)):
        raise ValueError(f"Travessia Surf precisa unir duas margens isoladas a pé: {source}")
    return ports


def story_sprite(base, requested):
    candidates = (requested,) if requested else MARKERS
    for marker in candidates:
        if not re.fullmatch(r"[A-Za-z0-9 _-]{1,80}", marker):
            raise ValueError("Nome inválido para a imagem de evento de Kalos.")
        try:
            raw = read_inside(base, f"Graphics/Characters/{marker}.png")
        except ValueError:
            continue
        if raw.startswith(bytes.fromhex("89504e470d0a1a0a")):
            return marker
    raise ValueError("Indique um sprite existente via --story-marker.")


def grass_layout(area, spec, sheet):
    # Essentials Grass 2 supplies ordinary land wild encounters; avoid
    # terrain tag 10, which enables double encounters.
    sheet_id, passage, max_tile, known, art_hash, tag_table = sheet
    if tag_table is None:
        raise ValueError("Tileset instalado sem terrenos de encontro.")
    cap = min(max_tile, (len(passage) - 20) // 2, (len(tag_table.data) - 20) // 2)
    candidates = [tile for tile in range(384, cap)
                  if struct.unpack_from("<H", tag_table.data, 20 + tile * 2)[0] == 2
                  and (struct.unpack_from("<H", passage, 20 + tile * 2)[0] & 15) == 0]
    if not candidates:
        raise ValueError("O tileset externo aprovado não tem grama tag 2 transitável.")
    grass = min(candidates, key=lambda tile: (tile not in known, tile))
    rectangles = {
        "R02": ((10, 17, 14, 18), (10, 11, 14, 12), (10, 5, 14, 6)),
        "FLORESTA": ((9, 22, 12, 25), (18, 5, 20, 8), (9, 9, 11, 10)),
        "R03": ((4, 6, 8, 9), (16, 7, 21, 10)),
        "R04": ((5, 6, 7, 7), (23, 6, 25, 7), (4, 21, 9, 23), (21, 21, 26, 23)),
        **geo.GRASS_RECTS,
        **coumarine_coast.GRASS_RECTS,
        **azure_bay.GRASS_RECTS,
        **laverre_trail.GRASS_RECTS,
        **autumn_routes.GRASS_RECTS,
        **route17_trail.GRASS_RECTS,
        **couriway.GRASS_RECTS,
        **snowbelle_approach.GRASS_RECTS,
        **pokemon_village.GRASS_RECTS,
        **final_routes.GRASS_RECTS,
    }
    rows = [list(row) for row in spec["local_tile_slots"]]
    count = 0
    for left, top, right, bottom in rectangles[area]:
        for y in range(top, bottom + 1):
            for x in range(left, right + 1):
                if tuple(rows[y][x]) not in ((385, 0), (401, 0)):
                    continue
                rows[y][x] = (grass, 0)
                count += 1
    if count == 0:
        raise ValueError(f"As áreas de grama não tocam o terreno preparado: {area}")
    return (dict(spec, local_tile_slots=rows),
            (sheet_id, passage, max_tile, known | {grass}, art_hash, tag_table),
            {"tile": grass, "count": count})


def build(base, target, registry=None, *, story=False, marker=None, battles=False,
          post_viola=False, camphrier=False, route_seven=False, connecting=False, ambrette=False,
          glittering=False, cyllage_mode=False, field_mode=False, coastal_dex=False, river_services=False,
          geosenge=False, reflection_mode=False, shalour_gym_mode=False,
          shalour_tower_mode=False, route12_surf_mode=False, tower_mega_mode=False,
          coumarine_coast_mode=False, coumarine_rail_mode=False, coumarine_gym_mode=False,
          route13_fly_mode=False, azure_bay_mode=False, mountain_dex_mode=False, power_plant_mode=False,
          power_generator_mode=False, lumiose_north_mode=False, prism_tower_mode=False,
          r13_dust_mode=False, laverre_trail_mode=False, laverre_services_mode=False,
          laverre_gym_mode=False, ball_factory_mode=False, autumn_routes_mode=False, lost_hotel_mode=False, dendemille_mode=False, frost_cavern_mode=False, route17_trail_mode=False, anistar_mode=False, lysandre_entry_mode=False, lysandre_wings_mode=False, flare_hq_mode=False, flare_egress_mode=False, couriway_mode=False, snowbelle_approach_mode=False, pokemon_village_mode=False, snowbelle_gym_mode=False, final_routes_mode=False, victory_road_mode=False, league_entry_mode=False, league_wings_mode=False, league_diantha_mode=False, league_hall_mode=False, terminus_mode=False, unknown_dungeon_mode=False, sea_den_mode=False, kiloude_train_mode=False, maison_mode=False, kiloude_rival_mode=False, looker_mode=False, mega_consult_mode=False, friend_safari_mode=False):
    anistar_mode = anistar_mode or mega_consult_mode
    kiloude_rival_mode = kiloude_rival_mode or looker_mode or mega_consult_mode
    maison_mode = maison_mode or kiloude_rival_mode or friend_safari_mode
    kiloude_train_mode = kiloude_train_mode or maison_mode
    azure_bay_mode = azure_bay_mode or sea_den_mode
    league_hall_mode = league_hall_mode or terminus_mode or unknown_dungeon_mode or sea_den_mode or kiloude_train_mode
    league_diantha_mode = league_diantha_mode or league_hall_mode
    league_wings_mode = league_wings_mode or league_diantha_mode
    league_entry_mode = league_entry_mode or league_wings_mode
    victory_road_mode = victory_road_mode or league_entry_mode
    final_routes_mode = final_routes_mode or victory_road_mode
    snowbelle_gym_mode = snowbelle_gym_mode or final_routes_mode
    pokemon_village_mode = pokemon_village_mode or snowbelle_gym_mode
    snowbelle_approach_mode = snowbelle_approach_mode or pokemon_village_mode
    couriway_mode = couriway_mode or snowbelle_approach_mode
    flare_hq_mode = flare_hq_mode or flare_egress_mode
    lysandre_wings_mode = lysandre_wings_mode or flare_hq_mode
    lysandre_entry_mode = lysandre_entry_mode or lysandre_wings_mode
    anistar_mode = anistar_mode or lysandre_entry_mode
    route17_trail_mode = route17_trail_mode or anistar_mode
    frost_cavern_mode = frost_cavern_mode or route17_trail_mode
    dendemille_mode = dendemille_mode or frost_cavern_mode
    lost_hotel_mode = lost_hotel_mode or dendemille_mode
    autumn_routes_mode = autumn_routes_mode or lost_hotel_mode
    ball_factory_mode = ball_factory_mode or autumn_routes_mode
    laverre_gym_mode = laverre_gym_mode or ball_factory_mode
    laverre_services_mode = laverre_services_mode or laverre_gym_mode
    laverre_trail_mode = laverre_trail_mode or laverre_services_mode
    prism_tower_mode = prism_tower_mode or laverre_trail_mode
    lumiose_north_mode = lumiose_north_mode or prism_tower_mode
    power_generator_mode = power_generator_mode or lumiose_north_mode
    power_plant_mode = power_plant_mode or power_generator_mode or r13_dust_mode
    mountain_dex_mode = mountain_dex_mode or power_plant_mode
    route13_fly_mode = route13_fly_mode or mountain_dex_mode
    coumarine_coast_mode = coumarine_coast_mode or azure_bay_mode
    coumarine_gym_mode = coumarine_gym_mode or route13_fly_mode
    coumarine_rail_mode = coumarine_rail_mode or coumarine_gym_mode
    coumarine_coast_mode = coumarine_coast_mode or coumarine_rail_mode
    tower_mega_mode = tower_mega_mode or coumarine_coast_mode
    route12_surf_mode = route12_surf_mode or tower_mega_mode
    shalour_tower_mode = shalour_tower_mode or route12_surf_mode
    shalour_gym_mode = shalour_gym_mode or shalour_tower_mode
    reflection_mode = reflection_mode or shalour_gym_mode
    geosenge = geosenge or reflection_mode
    field_mode = field_mode or geosenge
    cyllage_mode = cyllage_mode or field_mode
    glittering = glittering or cyllage_mode
    ambrette = ambrette or glittering
    connecting = connecting or ambrette or coastal_dex
    route_seven = route_seven or connecting or river_services
    camphrier = camphrier or route_seven
    post_viola = post_viola or camphrier
    base = base.resolve(strict=True)
    target = target.resolve()
    if target.exists() or target.is_relative_to(base) or base.is_relative_to(target):
        raise ValueError("Saida deve ser uma pasta nova e separada da instalacao.")
    if not target.parent.is_dir():
        raise ValueError("A pasta pai da saida deve existir.")
    index = read_inside(base, "Data/MapInfos.rxdata")
    indexed = loads(index)
    if not isinstance(indexed, dict):
        raise ValueError("MapInfos invalido.")
    names = {int(m[1]) for path in (base / "Data").iterdir()
             if (m := MAP_FILE.fullmatch(path.name))}
    labels = LABELS | post.LABELS if post_viola else LABELS
    expected_edges = EDGES + post.EDGES if post_viola else EDGES
    if camphrier:
        labels = labels | west.LABELS
        expected_edges += west.EDGES
    if route_seven:
        labels = labels | bridge.LABELS
        expected_edges += bridge.EDGES
    if connecting:
        labels = labels | connection.LABELS
        expected_edges += connection.EDGES
    if ambrette:
        labels = labels | amb.LABELS
        expected_edges += amb.EDGES
    if glittering:
        labels = labels | glitter.LABELS
        expected_edges += glitter.EDGES
    if cyllage_mode:
        labels = labels | cyllage.LABELS
        expected_edges += cyllage.EDGES
    if field_mode:
        labels = labels | cyllage_field.LABELS
        expected_edges += cyllage_field.EDGES
    if river_services:
        labels = labels | river.LABELS
        expected_edges += river.EDGES
    if geosenge:
        labels = labels | geo.LABELS
        expected_edges += geo.EDGES
    if reflection_mode:
        labels = labels | reflection.LABELS
        expected_edges += reflection.EDGES
    if shalour_gym_mode:
        labels = labels | shalour_gym.LABELS
        expected_edges += shalour_gym.EDGES
    if shalour_tower_mode:
        labels = labels | shalour_tower.LABELS
        expected_edges += shalour_tower.EDGES
    if route12_surf_mode:
        labels = labels | route12_surf.LABELS
        expected_edges += route12_surf.EDGES
    if tower_mega_mode:
        labels = labels | tower_mega.LABELS
        expected_edges += tower_mega.EDGES
    if coumarine_coast_mode:
        labels = labels | coumarine_coast.LABELS
        expected_edges += coumarine_coast.EDGES
    if coumarine_rail_mode:
        labels = labels | coumarine_rail.LABELS
        expected_edges += coumarine_rail.EDGES
    if coumarine_gym_mode:
        labels = labels | coumarine_gym.LABELS
        expected_edges += coumarine_gym.EDGES
    if route13_fly_mode:
        labels = labels | route13_fly.LABELS
        expected_edges += route13_fly.EDGES
    if azure_bay_mode:
        labels = labels | azure_bay.LABELS
        expected_edges += azure_bay.EDGES
    if mountain_dex_mode:
        labels = labels | mountain_dex.LABELS
        expected_edges = tuple(edge for edge in expected_edges if edge != mountain_dex.OLD_EDGE)
        expected_edges += mountain_dex.EDGES
    if power_plant_mode:
        labels = labels | power_plant.LABELS
        expected_edges += power_plant.EDGES
    if power_generator_mode:
        labels = labels | power_generator.LABELS
        expected_edges += power_generator.EDGES
    if lumiose_north_mode:
        labels = labels | lumiose_north.LABELS
        expected_edges += lumiose_north.EDGES
    if prism_tower_mode:
        labels = labels | prism_tower.LABELS
        expected_edges += prism_tower.EDGES
    if laverre_trail_mode:
        labels = labels | laverre_trail.LABELS
        expected_edges += laverre_trail.EDGES
    if laverre_services_mode:
        labels = labels | laverre_services.LABELS
        expected_edges += laverre_services.EDGES
    if laverre_gym_mode:
        labels = labels | laverre_gym.LABELS
        expected_edges += laverre_gym.EDGES
    if ball_factory_mode:
        labels = labels | ball_factory.LABELS
        expected_edges += ball_factory.EDGES
    if autumn_routes_mode:
        labels = labels | autumn_routes.LABELS
        expected_edges += autumn_routes.EDGES
    if lost_hotel_mode:
        labels = labels | lost_hotel.LABELS
        expected_edges += lost_hotel.EDGES
    if dendemille_mode:
        labels = labels | dendemille.LABELS
        expected_edges += dendemille.EDGES
    if frost_cavern_mode:
        labels = labels | frost_cavern.LABELS
        expected_edges += frost_cavern.EDGES
    if route17_trail_mode:
        labels = labels | route17_trail.LABELS
        expected_edges += route17_trail.EDGES
    if anistar_mode:
        labels = labels | anistar.LABELS
        expected_edges += anistar.EDGES
    if lysandre_entry_mode:
        labels = labels | lysandre_entry.LABELS
        expected_edges += lysandre_entry.EDGES
    if lysandre_wings_mode:
        labels = labels | lysandre_wings.LABELS
        expected_edges += lysandre_wings.EDGES
    if flare_hq_mode:
        labels = labels | flare_hq.LABELS
        expected_edges += flare_hq.EDGES
    if flare_egress_mode:
        labels = labels | flare_egress.LABELS
        expected_edges += flare_egress.EDGES
    if couriway_mode:
        labels = labels | couriway.LABELS
        expected_edges += couriway.EDGES
    if snowbelle_approach_mode:
        labels = labels | snowbelle_approach.LABELS
        expected_edges += snowbelle_approach.EDGES
    if pokemon_village_mode:
        labels = labels | pokemon_village.LABELS
        expected_edges += pokemon_village.EDGES
    if snowbelle_gym_mode:
        labels = labels | snowbelle_gym.LABELS
        expected_edges += snowbelle_gym.EDGES
    if final_routes_mode:
        labels = labels | final_routes.LABELS
        expected_edges += final_routes.EDGES
    if victory_road_mode:
        labels = labels | victory_road.LABELS
        expected_edges += victory_road.EDGES
    if league_entry_mode:
        labels = labels | league_entry.LABELS
        expected_edges += league_entry.EDGES
    if league_wings_mode:
        labels = labels | league_wings.LABELS
        expected_edges += league_wings.EDGES
    if league_diantha_mode:
        labels = labels | league_diantha.LABELS
        expected_edges += league_diantha.EDGES
    if league_hall_mode:
        labels = labels | league_hall.LABELS
        expected_edges += league_hall.EDGES
    if terminus_mode:
        labels = labels | terminus.LABELS
        expected_edges += terminus.EDGES
    if unknown_dungeon_mode:
        labels = labels | unknown_dungeon.LABELS
        expected_edges += unknown_dungeon.EDGES
    if sea_den_mode:
        labels = labels | sea_den.LABELS
        expected_edges += sea_den.EDGES
    if kiloude_train_mode:
        labels = labels | kiloude_train.LABELS
        expected_edges += kiloude_train.EDGES
    if maison_mode:
        labels = labels | maison.LABELS
        expected_edges += maison.EDGES
    if kiloude_rival_mode:
        labels = labels | kiloude_rival.LABELS
        expected_edges += kiloude_rival.EDGES
    if looker_mode:
        labels = labels | looker.LABELS
        expected_edges += looker.EDGES
    if friend_safari_mode:
        labels = labels | friend_safari.LABELS
        expected_edges += friend_safari.EDGES
    route13_gate = mountain_dex.CITY_GATE if mountain_dex_mode else route13_fly.GATE
    ids = reserved_ids(registry, index, indexed, names, labels)
    if (post_viola or couriway_mode) and ids and not battles:
        raise ValueError("O pacote pós-Viola ou Couriway com MapIDs exige história e batalhas.")
    if battles and not story:
        raise ValueError("Batalhas aprovadas dependem dos eventos da história.")
    if story and not ids:
        raise ValueError("Eventos da história exigem as reservas centrais para todos os mapas do lote.")
    sprite = story_sprite(base, marker) if story else None
    boulder_art = cyllage_field.boulder_sprite(base, read_inside) if field_mode and ids else None
    roles = json.loads(read_inside(base, "Data/blue-kanto-install.json"))["maps"]
    tilesets = loads(read_inside(base, "Data/Tilesets.rxdata"))
    layouts = opening_layouts(post_viola, camphrier, route_seven, connecting, ambrette, glittering,
                              cyllage_mode, field_mode, river_services, geosenge, reflection_mode,
                              shalour_gym_mode, shalour_tower_mode, route12_surf_mode, tower_mega_mode,
                              coumarine_coast_mode, coumarine_rail_mode, coumarine_gym_mode, route13_fly_mode,
                              azure_bay_mode, mountain_dex_mode, power_plant_mode, power_generator_mode,
                              lumiose_north_mode, prism_tower_mode, r13_dust_mode, laverre_trail_mode,
                              laverre_services_mode, laverre_gym_mode, ball_factory_mode,
                              autumn_routes_mode, lost_hotel_mode, dendemille_mode, frost_cavern_mode,
                              route17_trail_mode, anistar_mode, lysandre_entry_mode, lysandre_wings_mode, flare_hq_mode,
                              flare_egress_mode, couriway_mode, snowbelle_approach_mode, pokemon_village_mode,
                              snowbelle_gym_mode, final_routes_mode, victory_road_mode,
                              league_entry_mode, league_wings_mode, league_diantha_mode, league_hall_mode, terminus_mode, unknown_dungeon_mode, sea_den_mode, kiloude_train_mode, maison_mode, kiloude_rival_mode, looker_mode, mega_consult_mode, friend_safari_mode)
    edges = {(source, target) for source, layout in layouts.items() for target in layout["links"]}
    if set(layouts) != set(labels) or edges != set(expected_edges) | {(b, a) for a, b in expected_edges}:
        raise ValueError("Grafo do corredor incompleto ou inesperado.")
    files, records = pbs_fragments(base, ids) if battles else {}, {}
    if post_viola and battles:
        files.update(post.draft_pbs(base, ids))
    if camphrier and ids:
        files[west.RUNTIME] = west.runtime_source()
    if route_seven and ids:
        files[bridge.RUNTIME] = bridge.runtime_source()
    if connecting and ids:
        files.update(connection.source_fragments(base, ids))
    if ambrette and ids:
        files[amb.RUNTIME] = amb.runtime_source()
    if glittering and ids:
        files.update(glitter.source_fragments(base, ids))
    if cyllage_mode and ids:
        files.update(cyllage.source_fragments(base))
    if field_mode and ids:
        files[cyllage_field.RUNTIME] = cyllage_field.runtime_source()
    if coastal_dex and ids:
        files.update(coastal.source_fragments(base))
    if river_services and ids:
        files[river.RUNTIME] = river.runtime_source()
    if geosenge and ids:
        files.update(geo.fragments(base, ids))
    if reflection_mode and ids:
        files.update(reflection.fragments(base, ids))
    if shalour_gym_mode and ids:
        files.update(shalour_gym.fragments(base))
    if shalour_tower_mode and ids:
        files.update(shalour_tower.fragments(base))
    if route12_surf_mode and ids:
        files.update(route12_surf.fragments(base, ids, good_rod=coumarine_rail_mode))
    if tower_mega_mode and ids:
        files.update(tower_mega.fragments(base))
    if coumarine_coast_mode and ids:
        files.update(coumarine_coast.fragments(base, ids))
    if coumarine_rail_mode and ids:
        files[coumarine_rail.RUNTIME] = coumarine_rail.runtime_source()
    if coumarine_gym_mode and ids:
        files.update(coumarine_gym.fragments(base))
    if route13_fly_mode and ids:
        files[route13_fly.RUNTIME] = route13_fly.runtime_source()
        files[route13_fly.BINDINGS] = route13_fly.binding_source(layouts, ids)
    if azure_bay_mode and ids:
        files.update(azure_bay.fragments(base, ids))
    if mountain_dex_mode and ids:
        files.update(mountain_dex.source_fragments(base))
    if power_plant_mode and ids:
        files.update(power_plant.fragments(base))
    if power_generator_mode and ids:
        files.update(power_generator.fragments(base))
    if lumiose_north_mode and ids:
        files.update(lumiose_north.fragments(layouts, ids))
    if prism_tower_mode and ids:
        files.update(prism_tower.fragments(base))
    if r13_dust_mode and ids:
        files.update(r13_dust.fragments(base, ids))
    if laverre_trail_mode and ids:
        files.update(laverre_trail.fragments(base, ids))
    if laverre_services_mode and ids:
        files[laverre_services.RUNTIME] = laverre_services.runtime_source()
    if laverre_gym_mode and ids:
        files.update(laverre_gym.fragments(base))
    if ball_factory_mode and ids:
        files.update(ball_factory.fragments(base))
    if autumn_routes_mode and ids:
        files.update(autumn_routes.fragments(base, ids))
    if lost_hotel_mode and ids:
        files.update(lost_hotel.fragments(base, ids))
    if dendemille_mode and ids:
        files[dendemille.RUNTIME] = dendemille.runtime_source()
    if frost_cavern_mode and ids:
        files.update(frost_cavern.fragments(base, ids))
    if route17_trail_mode and ids:
        files.update(route17_trail.fragments(base, ids))
    if anistar_mode and ids:
        files.update(anistar.fragments(base))
    if lysandre_entry_mode and ids:
        files.update(lysandre_entry.fragments(base))
    if lysandre_wings_mode and ids:
        files.update(lysandre_wings.fragments(base))
    if flare_hq_mode and ids:
        files.update(flare_hq.fragments(base))
    if flare_egress_mode and ids:
        files[flare_egress.RUNTIME] = flare_egress.runtime_source()
    if couriway_mode and ids:
        files.update(couriway.fragments(base, ids))
    if snowbelle_approach_mode and ids:
        files.update(snowbelle_approach.fragments(base, ids))
    if pokemon_village_mode and ids:
        files.update(pokemon_village.fragments(base, ids))
    if snowbelle_gym_mode and ids:
        files.update(snowbelle_gym.fragments(base))
    if final_routes_mode and ids:
        files.update(final_routes.fragments(base, ids))
    if victory_road_mode and ids:
        files.update(victory_road.fragments(base, ids))
    if league_entry_mode and ids:
        files.update(league_entry.fragments(base))
    if league_wings_mode and ids:
        files.update(league_wings.fragments(base))
    if league_diantha_mode and ids:
        files.update(league_diantha.fragments(base))
    if league_hall_mode and ids:
        files.update(league_hall.fragments(base))
    if terminus_mode and ids:
        files.update(terminus.fragments(base))
    if unknown_dungeon_mode and ids:
        files.update(unknown_dungeon.fragments(base))
    if sea_den_mode and ids:
        files.update(sea_den.fragments())
    if kiloude_train_mode and ids:
        files.update(kiloude_train.fragments())
    if maison_mode and ids:
        files.update(maison.fragments())
    if kiloude_rival_mode and ids:
        files.update(kiloude_rival.fragments())
    if looker_mode and ids:
        files.update(looker.fragments())
    if mega_consult_mode and ids:
        files.update(mega_consult.fragments())
    if friend_safari_mode and ids:
        files.update(friend_safari.fragments())
    next_order = max((entry.attrs["@order"] for entry in indexed.values()), default=0)
    for source in labels:
        spec = layouts[source]
        if (connecting or victory_road_mode) and spec.get("automatic_cave_palette"):
            spec = connection.adapt_cave(base, roles, tilesets, spec, read_inside)
        frost_ice = None
        local_waterfall = None
        if frost_cavern_mode and source == frost_cavern.ICE_AREA:
            spec, sheet, frost_ice = frost_cavern.ice_layout(spec, base, roles, tilesets, read_inside, read_sheet)
        else:
            sheet = read_sheet(base, roles, tilesets, spec)
        grass, water = None, None
        if final_routes_mode and source == final_routes.WATERFALL_AREA:
            spec, sheet, local_waterfall = final_routes.waterfall_layout(spec, sheet, tilesets, base, read_inside)
        bay_cells = azure_bay.sea_cells(source) if azure_bay_mode else set()
        ponds = laverre_trail.water_cells(source) if laverre_trail_mode else set()
        stream = couriway.water_cells(source) if couriway_mode else set()
        wetland = snowbelle_approach.water_cells(source) if snowbelle_approach_mode else set()
        village_pond = pokemon_village.water_cells(source) if pokemon_village_mode else set()
        if route12_surf_mode and source == "R12_OESTE":
            spec, sheet, water = route12_surf.water_layout(spec, sheet, tilesets, base, read_inside)
        elif kiloude_rival_mode and source == kiloude_rival.POND:
            spec, sheet, water = route12_surf.water_layout(spec, sheet, tilesets, base, read_inside,
                                                          cells=kiloude_rival.WATER)
        elif bay_cells or ponds or stream or wetland or village_pond:
            spec, sheet, water = route12_surf.water_layout(spec, sheet, tilesets, base, read_inside,
                                                          cells=bay_cells or ponds or stream or wetland or village_pond)
        if battles and (source in ENCOUNTERS or (post_viola and source == "R04")
                        or (geosenge and source in geo.GRASS)
                        or (coumarine_coast_mode and source in coumarine_coast.GRASS_RECTS)
                        or (azure_bay_mode and source in azure_bay.GRASS_RECTS)
                        or (laverre_trail_mode and source in laverre_trail.GRASS_RECTS)
                        or (autumn_routes_mode and source in autumn_routes.GRASS_RECTS)
                        or (route17_trail_mode and source in route17_trail.GRASS_RECTS)
                        or (couriway_mode and source in couriway.GRASS_RECTS)
                        or (snowbelle_approach_mode and source in snowbelle_approach.GRASS_RECTS)
                        or (pokemon_village_mode and source in pokemon_village.GRASS_RECTS)
                        or (final_routes_mode and source in final_routes.GRASS_RECTS)):
            spec, sheet, grass = grass_layout(source, spec, sheet)
        obj, walkable = native_map(spec, sheet)
        surf_tiles = route12_surf.water_cells() if coumarine_coast_mode and source == "R12_OESTE" else None
        if azure_bay_mode and (source == azure_bay.SURF_REQUIRED or (sea_den_mode and source == sea_den.BAY)):
            surf_tiles = bay_cells
        if unknown_dungeon_mode and source == unknown_dungeon.VILLAGE:
            surf_tiles = village_pond
        ports = ports_for(source, layouts, walkable, surf_tiles=surf_tiles)
        authored, fights, extension_events = [], [], []
        west_events, bridge_events, connection_events = [], [], []
        ambrette_events, glittering_events, cyllage_events, field_events = [], [], [], []
        coastal_events, river_events, geo_events, reflection_events = [], [], [], []
        shalour_events, tower_events, route12_events, mega_events, coast_events = [], [], [], [], []
        rail_events, ramos_events, route13_events, azure_events = [], [], [], []
        mountain_events, power_events, generator_events, lumiose_events = [], [], [], []
        prism_events, laverre_events, laverre_service_events = [], [], []
        laverre_gym_events = []
        ball_factory_events = []
        autumn_routes_events = []
        lost_hotel_events = []
        dendemille_events = []
        frost_cavern_events = []
        route17_events = []
        anistar_events = []
        lysandre_entry_events = []
        lysandre_wings_events = []
        flare_hq_events = []
        flare_egress_events = []
        couriway_events = []
        snowbelle_approach_events = []
        pokemon_village_events = []
        snowbelle_gym_events = []
        final_routes_events = []
        victory_road_events = []
        league_entry_events = []
        league_wings_events = []
        league_diantha_events = []
        league_hall_events = []
        terminus_events = []
        unknown_dungeon_events = []
        sea_den_events = []
        kiloude_train_events = []
        maison_events = []
        kiloude_rival_events = []
        looker_events = []
        anistar_mega_consult_events = []
        friend_safari_events = []
        if post_viola and source == "SANTALUNE":
            for port in ports:
                if port["target"] == "R04":
                    port["requires_regional_badge"] = "KALOS:BUG"
        if camphrier:
            for port in ports:
                requirement = west.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if route_seven:
            for port in ports:
                if (source, port["target"]) == bridge.BRIDGE:
                    port["requires_kalos_story"] = "r07_snorlax_result: defeated or caught"
        if glittering:
            for port in ports:
                if (source, port["target"]) == glitter.GATE:
                    port["requires_kalos_story"] = "glittering_flare_entrance"
        if cyllage_mode:
            for port in ports:
                if (source, port["target"]) == cyllage.GATE:
                    port["requires_kalos_story"] = "glittering_fossil after three Flare wins"
        if field_mode:
            for port in ports:
                if (source, port["target"]) == cyllage_field.GATE:
                    port["requires_regional_badge"] = "KALOS:CLIFF"
        if geosenge:
            for port in ports:
                requirement = geo.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if shalour_gym_mode:
            for port in ports:
                requirement = shalour_gym.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if route12_surf_mode:
            for port in ports:
                if (source, port["target"]) == route12_surf.GATE:
                    port["requires_regional_badge"] = "KALOS:RUMBLE"
                    port["requires_kalos_story"] = ("real Mega tutorial, local Surf HM handoff"
                                                    if tower_mega_mode else "local Surf HM handoff")
        if tower_mega_mode:
            for port in ports:
                if (source, port["target"]) == tower_mega.GATE:
                    port["requires_regional_badge"] = "KALOS:RUMBLE"
        if coumarine_rail_mode:
            for port in ports:
                if (source, port["target"]) in coumarine_rail.MONORAIL:
                    port["interaction"] = "conductor_confirmation"
        if coumarine_gym_mode:
            for port in ports:
                requirement = coumarine_gym.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if route13_fly_mode:
            for port in ports:
                if (source, port["target"]) == route13_gate:
                    port["requires_regional_badge"] = "KALOS:PLANT"
        if power_plant_mode:
            for port in ports:
                requirement = power_plant.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if power_generator_mode:
            for port in ports:
                requirement = power_generator.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if lumiose_north_mode:
            for port in ports:
                if (source, port["target"]) in lumiose_north.GATED:
                    port["requires_kalos_story"] = "persistent restored power grid"
        if prism_tower_mode:
            for port in ports:
                requirement = prism_tower.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if laverre_trail_mode:
            for port in ports:
                if (source, port["target"]) == laverre_trail.GATE:
                    port["requires_regional_badge"] = "KALOS:VOLTAGE"
                    port["requires_kalos_story"] = "persistent restored power grid and genuine Clemont victory"
        if laverre_gym_mode:
            for port in ports:
                requirement = laverre_gym.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if ball_factory_mode:
            for port in ports:
                edge = (source, port["target"])
                requirement = ball_factory.GATES.get(edge)
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
                    if edge == ball_factory.EDGES[0]:
                        port["requires_regional_badge"] = "KALOS:FAIRY"
        if autumn_routes_mode:
            for port in ports:
                if (source, port["target"]) in autumn_routes.GATED:
                    port["requires_regional_badge"] = "KALOS:FAIRY"
                    port["requires_kalos_story"] = "native local Voltage, Fairy and verified factory restored"
        if lost_hotel_mode:
            for port in ports:
                requirement = lost_hotel.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if dendemille_mode:
            for port in ports:
                if (source, port["target"]) == dendemille.GATE:
                    port["requires_kalos_story"] = "verified post-factory regional progression via Route 15"
        if frost_cavern_mode:
            for port in ports:
                if (source, port["target"]) == frost_cavern.GATE:
                    port["requires_kalos_story"] = "verified Dendemille and post-factory regional progression"
        if route17_trail_mode:
            for port in ports:
                if (source, port["target"]) == route17_trail.GATE:
                    port["requires_kalos_story"] = "Frost Cavern native Flare wins and Abomasnow rescued"
        if anistar_mode:
            for port in ports:
                if (source, port["target"]) == anistar.GATE:
                    port["requires_kalos_story"] = "native observatory challenger wins and ordered alignment"
        if lysandre_entry_mode:
            for port in ports:
                requirement = lysandre_entry.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_regional_badge"] = "KALOS:PSYCHIC"
                    port["requires_kalos_story"] = requirement[1]
        if lysandre_wings_mode:
            for port in ports:
                requirement = lysandre_wings.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if flare_hq_mode:
            for port in ports:
                requirement = flare_hq.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if flare_egress_mode:
            for port in ports:
                if (source, port["target"]) in flare_egress.REENTRY_GATES:
                    port["requires_kalos_story"] = "complete and genuine HQ perimeter proof; outbound stays open"
        if snowbelle_gym_mode:
            for port in ports:
                requirement = snowbelle_gym.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if final_routes_mode:
            for port in ports:
                if (source, port["target"]) in final_routes.INBOUND_GATES:
                    port["requires_regional_badge"] = "KALOS:ICEBERG"
                    port["requires_kalos_story"] = "native Wulfric victory and regional Iceberg"
        if victory_road_mode:
            for port in ports:
                requirement = victory_road.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if league_entry_mode:
            for port in ports:
                requirement = league_entry.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if league_wings_mode:
            for port in ports:
                if (source, port["target"]) in league_wings.GATES:
                    port["requires_kalos_story"] = "same authenticated active League attempt"
        if league_diantha_mode:
            for port in ports:
                if (source, port["target"]) == league_diantha.GATE:
                    port["requires_kalos_story"] = "all four native League wins in the same active attempt"
        if league_hall_mode:
            for port in ports:
                requirement = league_hall.GATES.get((source, port["target"]))
                if requirement:
                    port["requires_kalos_story"] = requirement[1]
        if terminus_mode:
            for port in ports:
                if (source, port["target"]) == terminus.GATE:
                    port["requires_kalos_story"] = "authentic local Hall champion archive"
        if unknown_dungeon_mode:
            for port in ports:
                if (source, port["target"]) == unknown_dungeon.GATE:
                    port["requires_kalos_story"] = "authentic local Hall archive and learned native Surf"
        if sea_den_mode:
            for port in ports:
                if (source, port["target"]) == sea_den.GATE:
                    port["requires_kalos_story"] = "authentic local Hall, original Kalos starter, trained Surf; preview only"
        if kiloude_train_mode:
            for port in ports:
                if (source, port["target"]) == kiloude_train.GATE:
                    port["requires_kalos_story"] = "authentic local Hall plus native Sycamore-issued TMV pass"
        if maison_mode:
            for port in ports:
                if (source, port["target"]) in maison.GATES:
                    port["requires_kalos_story"] = "real Kiloude terminal arrival with native TMV pass and Hall"
        if kiloude_rival_mode:
            for port in ports:
                if (source, port["target"]) == kiloude_rival.EDGE:
                    port["requires_kalos_story"] = "authentic local Hall, TMV arrival, Kalos starter, and completed native Maison battle (win or loss)"
        if friend_safari_mode:
            for port in ports:
                if (source, port["target"]) == friend_safari.GATE:
                    port["requires_kalos_story"] = "local Hall, verified TMV arrival, observation marker only"
        if ids:
            for port in ports:
                target_area, event_id = port["target"], port["event"]
                page = event_page(warp=(ids[target_area], *port["arrival"]), touch=True)
                page.attrs["@list"][0].attrs["@parameters"][4] = port["arrival_direction"]
                if coumarine_rail_mode:
                    rail_direction = coumarine_rail.MONORAIL.get((source, target_area))
                    if rail_direction:
                        page = coumarine_rail.conductor_page(port, ids, sprite, rail_direction)
                if story and source == "AQUACORDE" and target_area == "R02":
                    route2_gate(page)
                if post_viola and source == "SANTALUNE" and target_area == "R04":
                    post.gate_r04(page)
                if camphrier:
                    condition = west.GATES.get((source, target_area))
                    if condition:
                        west.apply_gate(page, condition[0])
                if route_seven and (source, target_area) == bridge.BRIDGE:
                    bridge.apply_gate(page)
                if glittering and (source, target_area) == glitter.GATE:
                    glitter.apply_gate(page)
                if cyllage_mode and (source, target_area) == cyllage.GATE:
                    cyllage.apply_gate(page)
                if field_mode and (source, target_area) == cyllage_field.GATE:
                    cyllage_field.apply_gate(page)
                if geosenge:
                    geo_condition = geo.GATES.get((source, target_area))
                    if geo_condition:
                        geo.gate(page, geo_condition[0])
                if shalour_gym_mode:
                    gym_condition = shalour_gym.GATES.get((source, target_area))
                    if gym_condition:
                        shalour_gym.gate(page, gym_condition[0])
                if route12_surf_mode and (source, target_area) == route12_surf.GATE:
                    route12_surf.gate(page, mega_required=tower_mega_mode)
                if tower_mega_mode and (source, target_area) == tower_mega.GATE:
                    tower_mega.gate(page)
                if coumarine_gym_mode:
                    ramos_condition = coumarine_gym.GATES.get((source, target_area))
                    if ramos_condition:
                        coumarine_gym.gate(page, ramos_condition[0])
                if route13_fly_mode and (source, target_area) == route13_gate:
                    route13_fly.gate(page)
                if power_plant_mode:
                    power_condition = power_plant.GATES.get((source, target_area))
                    if power_condition:
                        power_plant.gate(page, power_condition[0])
                if power_generator_mode:
                    power_condition = power_generator.GATES.get((source, target_area))
                    if power_condition:
                        power_generator.gate(page, power_condition[0])
                if lumiose_north_mode and (source, target_area) in lumiose_north.GATED:
                    lumiose_north.gate(page)
                if prism_tower_mode:
                    prism_condition = prism_tower.GATES.get((source, target_area))
                    if prism_condition:
                        prism_tower.gate(page, prism_condition[0])
                if laverre_trail_mode and (source, target_area) == laverre_trail.GATE:
                    laverre_trail.gate(page)
                if laverre_gym_mode:
                    fairy_condition = laverre_gym.GATES.get((source, target_area))
                    if fairy_condition:
                        laverre_gym.gate(page, fairy_condition[0])
                if ball_factory_mode:
                    factory_condition = ball_factory.GATES.get((source, target_area))
                    if factory_condition:
                        ball_factory.gate(page, factory_condition[0])
                if autumn_routes_mode and (source, target_area) in autumn_routes.GATED:
                    autumn_routes.gate(page)
                if lost_hotel_mode:
                    hotel_condition = lost_hotel.GATES.get((source, target_area))
                    if hotel_condition:
                        lost_hotel.gate(page, hotel_condition[0])
                if dendemille_mode and (source, target_area) == dendemille.GATE:
                    dendemille.gate(page)
                if frost_cavern_mode and (source, target_area) == frost_cavern.GATE:
                    frost_cavern.gate(page)
                if route17_trail_mode and (source, target_area) == route17_trail.GATE:
                    route17_trail.gate(page)
                if anistar_mode and (source, target_area) == anistar.GATE:
                    anistar.gate(page)
                if lysandre_entry_mode:
                    lysandre_condition = lysandre_entry.GATES.get((source, target_area))
                    if lysandre_condition:
                        lysandre_entry.gate(page, lysandre_condition[0])
                if lysandre_wings_mode:
                    wings_condition = lysandre_wings.GATES.get((source, target_area))
                    if wings_condition:
                        lysandre_wings.gate(page, wings_condition[0])
                if flare_hq_mode:
                    hq_condition = flare_hq.GATES.get((source, target_area))
                    if hq_condition:
                        flare_hq.gate(page, hq_condition[0])
                if flare_egress_mode and (source, target_area) in flare_egress.REENTRY_GATES:
                    flare_egress.gate(page)
                if snowbelle_gym_mode:
                    iceberg_condition = snowbelle_gym.GATES.get((source, target_area))
                    if iceberg_condition:
                        snowbelle_gym.gate(page, iceberg_condition[0])
                if final_routes_mode and (source, target_area) in final_routes.INBOUND_GATES:
                    final_routes.gate(page)
                if victory_road_mode:
                    victory_condition = victory_road.GATES.get((source, target_area))
                    if victory_condition:
                        victory_road.gate(page, victory_condition[0])
                if league_entry_mode:
                    league_condition = league_entry.GATES.get((source, target_area))
                    if league_condition:
                        league_entry.gate(page, league_condition[0])
                if league_wings_mode and (source, target_area) in league_wings.GATES:
                    league_wings.gate(page)
                if league_diantha_mode and (source, target_area) == league_diantha.GATE:
                    league_diantha.gate(page)
                if league_hall_mode:
                    hall_condition = league_hall.GATES.get((source, target_area))
                    if hall_condition:
                        league_hall.gate(page, hall_condition[0])
                if terminus_mode and (source, target_area) == terminus.GATE:
                    terminus.gate(page)
                if unknown_dungeon_mode and (source, target_area) == unknown_dungeon.GATE:
                    unknown_dungeon.gate(page)
                if sea_den_mode and (source, target_area) == sea_den.GATE:
                    sea_den.gate(page)
                if kiloude_train_mode and (source, target_area) == kiloude_train.GATE:
                    kiloude_train.gate(page)
                if maison_mode and (source, target_area) in maison.GATES:
                    maison.gate(page)
                if kiloude_rival_mode and (source, target_area) == kiloude_rival.EDGE:
                    kiloude_rival.gate(page)
                if friend_safari_mode and (source, target_area) == friend_safari.GATE:
                    friend_safari.gate(page)
                x, y = port["trigger"]
                obj.attrs["@events"][event_id] = ruby(
                    "RPG::Event", id=event_id, name=f"Kalos Portal {target_area}".encode(),
                    x=x, y=y, pages=[page],
                )
            if story:
                authored = bind_story(obj, source, walkable, ports, sprite)
            if battles:
                fights = bind_battles(obj, source, walkable, ports, sprite)
            if post_viola:
                extension_events = post.bind_events(obj, source, walkable, ports, sprite)
            if camphrier:
                west_events = west.bind_events(obj, source, walkable, ports, sprite)
            if route_seven:
                bridge_events = bridge.bind_events(obj, source, walkable, ports, sprite)
            if connecting:
                connection_events = connection.bind_events(obj, source, walkable, ports, sprite)
            if ambrette:
                ambrette_events = amb.bind_events(obj, source, walkable, ports, sprite)
            if glittering:
                glittering_events = glitter.bind_events(obj, source, walkable, ports, sprite)
            if cyllage_mode:
                cyllage_events = cyllage.bind_events(obj, source, walkable, ports, sprite)
            if field_mode:
                field_events = cyllage_field.bind_events(obj, source, walkable, ports, sprite, boulder_art)
            if coastal_dex:
                coastal_events = coastal.bind_events(obj, source, walkable, ports, sprite)
            if river_services:
                river_events = river.bind_events(obj, source, walkable, ports, sprite)
            if geosenge:
                geo_events = geo.bind(obj, source, walkable, ports, sprite)
            if reflection_mode:
                reflection_events = reflection.bind(obj, source, walkable, ports, sprite)
            if shalour_gym_mode:
                shalour_events = shalour_gym.bind(obj, source, walkable, ports, sprite)
            if shalour_tower_mode:
                tower_events = shalour_tower.bind(obj, source, walkable, ports, sprite)
            if route12_surf_mode:
                route12_events = route12_surf.bind(obj, source, walkable, ports, sprite,
                                                     mega_required=tower_mega_mode)
            if tower_mega_mode:
                mega_events = tower_mega.bind(obj, source, walkable, ports, sprite)
            if coumarine_coast_mode:
                coast_events = coumarine_coast.bind(obj, source, walkable, ports, sprite)
            if coumarine_rail_mode:
                rail_events = coumarine_rail.bind(obj, source, walkable, ports, sprite)
            if coumarine_gym_mode:
                ramos_events = coumarine_gym.bind(obj, source, walkable, ports, sprite)
            if route13_fly_mode:
                route13_events = route13_fly.bind(obj, source, walkable, ports, sprite, ids)
            if azure_bay_mode:
                azure_events = azure_bay.bind(obj, source, walkable, ports, sprite)
            if mountain_dex_mode:
                mountain_events = mountain_dex.bind(obj, source, walkable, ports, sprite)
            if power_plant_mode:
                power_events = power_plant.bind(obj, source, walkable, ports, sprite)
            if power_generator_mode:
                generator_events = power_generator.bind(obj, source, walkable, ports, sprite)
            if lumiose_north_mode:
                lumiose_events = lumiose_north.bind(obj, source, walkable, ports, sprite)
            if prism_tower_mode:
                prism_events = prism_tower.bind(obj, source, walkable, ports, sprite)
            if laverre_trail_mode:
                laverre_events = laverre_trail.bind(obj, source, walkable, ports, sprite)
            if laverre_services_mode:
                laverre_service_events = laverre_services.bind(obj, source, walkable, ports, sprite)
            if laverre_gym_mode:
                laverre_gym_events = laverre_gym.bind(obj, source, walkable, ports, sprite)
            if ball_factory_mode:
                ball_factory_events = ball_factory.bind(obj, source, walkable, ports, sprite)
            if autumn_routes_mode:
                autumn_routes_events = autumn_routes.bind(obj, source, walkable, ports, sprite)
            if lost_hotel_mode:
                lost_hotel_events = lost_hotel.bind(obj, source, walkable, ports, sprite, boulder_art)
            if dendemille_mode:
                dendemille_events = dendemille.bind(obj, source, walkable, ports, sprite)
            if frost_cavern_mode:
                frost_cavern_events = frost_cavern.bind(obj, source, walkable, ports, sprite)
            if route17_trail_mode:
                route17_events = route17_trail.bind(obj, source, walkable, ports, sprite)
            if anistar_mode:
                anistar_events = anistar.bind(obj, source, walkable, ports, sprite)
            if lysandre_entry_mode:
                lysandre_entry_events = lysandre_entry.bind(obj, source, walkable, ports, sprite)
            if lysandre_wings_mode:
                lysandre_wings_events = lysandre_wings.bind(obj, source, walkable, ports, sprite)
            if flare_hq_mode:
                flare_hq_events = flare_hq.bind(obj, source, walkable, ports, sprite)
            if flare_egress_mode:
                flare_egress_events = flare_egress.bind(obj, source, walkable, ports, sprite)
            if couriway_mode:
                couriway_events = couriway.bind(obj, source, walkable, ports, sprite)
            if snowbelle_approach_mode:
                snowbelle_approach_events = snowbelle_approach.bind(obj, source, walkable, ports, sprite)
            if pokemon_village_mode:
                pokemon_village_events = pokemon_village.bind(obj, source, walkable, ports, sprite)
            if snowbelle_gym_mode:
                snowbelle_gym_events = snowbelle_gym.bind(obj, source, walkable, ports, sprite)
            if final_routes_mode:
                final_routes_events = final_routes.bind(obj, source, walkable, ports, sprite, ids[source],
                                                        local_waterfall)
            if victory_road_mode:
                victory_road_events = victory_road.bind(obj, source, walkable, ports, sprite)
            if league_entry_mode:
                league_entry_events = league_entry.bind(obj, source, walkable, ports, sprite)
            if league_wings_mode:
                league_wings_events = league_wings.bind(obj, source, walkable, ports, sprite)
            if league_diantha_mode:
                league_diantha_events = league_diantha.bind(obj, source, walkable, ports, sprite)
            if league_hall_mode:
                league_hall_events = league_hall.bind(obj, source, walkable, ports, sprite)
            if terminus_mode:
                terminus_events = terminus.bind(obj, source, walkable, ports, sprite)
            if unknown_dungeon_mode:
                unknown_dungeon_events = unknown_dungeon.bind(obj, source, walkable, ports, sprite, ids, reachable)
            if sea_den_mode:
                sea_den_events = sea_den.bind(obj, source, walkable, ports, sprite, ids, reachable)
            if kiloude_train_mode:
                kiloude_train_events = kiloude_train.bind(obj, source, walkable, ports, sprite)
            if maison_mode:
                maison_events = maison.bind(obj, source, walkable, ports, sprite)
            if kiloude_rival_mode:
                kiloude_rival_events = kiloude_rival.bind(obj, source, walkable, ports, sprite)
            if looker_mode:
                looker_events = looker.bind(obj, source, walkable, ports, sprite)
            if mega_consult_mode:
                anistar_mega_consult_events = mega_consult.bind(obj, source, walkable, ports, sprite)
            if friend_safari_mode:
                friend_safari_events = friend_safari.bind(obj, source, walkable, ports, sprite)
            next_order += 1
            indexed[ids[source]] = ruby(
                "RPG::MapInfo", name=f"Kalos - {labels[source]}".encode("ascii"),
                parent_id=0, order=next_order, expanded=False, scroll_x=0, scroll_y=0,
            )
        dust_field = r13_dust.field_record(obj, source, walkable, ports) if r13_dust_mode else None
        filename = f"Map{ids[source]:03d}.rxdata" if ids else f"{source}.rxdata"
        files[filename] = serialize(obj, EVENT_CLASSES)
        records[source] = {
            "file": filename, "sha256": digest(files[filename]), "ports": ports,
            "tileset_sha256": sheet[4], "landmarks": spec.get("landmarks", {}),
            "spawn": spec["new_game_spawn"], "story_events": authored,
            "battle_events": fights, "grass": grass,
            **({"post_viola_events": extension_events} if post_viola else {}),
            **({"camphrier_events": west_events} if camphrier else {}),
            **({"route_seven_events": bridge_events} if route_seven else {}),
            **({"connecting_events": connection_events} if connecting else {}),
            **({"ambrette_events": ambrette_events} if ambrette else {}),
            **({"glittering_events": glittering_events} if glittering else {}),
            **({"cyllage_events": cyllage_events} if cyllage_mode else {}),
            **({"cyllage_field_events": field_events} if field_mode else {}),
            **({"coastal_dex_events": coastal_events} if coastal_dex else {}),
            **({"river_service_events": river_events} if river_services else {}),
            **({"geosenge_events": geo_events} if geosenge else {}),
            **({"reflection_events": reflection_events} if reflection_mode else {}),
            **({"shalour_gym_events": shalour_events} if shalour_gym_mode else {}),
            **({"shalour_tower_events": tower_events} if shalour_tower_mode else {}),
            **({"route12_surf_events": route12_events} if route12_surf_mode else {}),
            **({"tower_mega_events": mega_events} if tower_mega_mode else {}),
            **({"coumarine_coast_events": coast_events} if coumarine_coast_mode else {}),
            **({"coumarine_rail_events": rail_events} if coumarine_rail_mode else {}),
            **({"coumarine_gym_events": ramos_events} if coumarine_gym_mode else {}),
            **({"route13_fly_events": route13_events} if route13_fly_mode else {}),
            **({"azure_bay_events": azure_events} if azure_bay_mode else {}),
            **({"mountain_dex_events": mountain_events} if mountain_dex_mode else {}),
            **({"power_plant_events": power_events} if power_plant_mode else {}),
            **({"power_generator_events": generator_events} if power_generator_mode else {}),
            **({"lumiose_north_events": lumiose_events} if lumiose_north_mode else {}),
            **({"prism_tower_events": prism_events} if prism_tower_mode else {}),
            **({"r13_dust_field": dust_field} if dust_field else {}),
            **({"laverre_trail_events": laverre_events} if laverre_trail_mode else {}),
            **({"laverre_service_events": laverre_service_events} if laverre_services_mode else {}),
            **({"laverre_gym_events": laverre_gym_events} if laverre_gym_mode else {}),
            **({"ball_factory_events": ball_factory_events} if ball_factory_mode else {}),
            **({"autumn_routes_events": autumn_routes_events} if autumn_routes_mode else {}),
            **({"lost_hotel_events": lost_hotel_events} if lost_hotel_mode else {}),
            **({"dendemille_events": dendemille_events} if dendemille_mode else {}),
            **({"frost_cavern_events": frost_cavern_events} if frost_cavern_mode else {}),
            **({"route17_events": route17_events} if route17_trail_mode else {}),
            **({"anistar_events": anistar_events} if anistar_mode else {}),
            **({"lysandre_entry_events": lysandre_entry_events} if lysandre_entry_mode else {}),
            **({"lysandre_wings_events": lysandre_wings_events} if lysandre_wings_mode else {}),
            **({"flare_hq_events": flare_hq_events} if flare_hq_mode else {}),
            **({"flare_egress_events": flare_egress_events} if flare_egress_mode else {}),
            **({"couriway_events": couriway_events} if couriway_mode else {}),
            **({"snowbelle_approach_events": snowbelle_approach_events} if snowbelle_approach_mode else {}),
            **({"pokemon_village_events": pokemon_village_events} if pokemon_village_mode else {}),
            **({"snowbelle_gym_events": snowbelle_gym_events} if snowbelle_gym_mode else {}),
            **({"final_routes_events": final_routes_events} if final_routes_mode else {}),
            **({"victory_road_events": victory_road_events} if victory_road_mode else {}),
            **({"league_entry_events": league_entry_events} if league_entry_mode else {}),
            **({"league_wings_events": league_wings_events} if league_wings_mode else {}),
            **({"league_diantha_events": league_diantha_events} if league_diantha_mode else {}),
            **({"league_hall_events": league_hall_events} if league_hall_mode else {}),
            **({"terminus_events": terminus_events} if terminus_mode else {}),
            **({"unknown_dungeon_events": unknown_dungeon_events} if unknown_dungeon_mode else {}),
            **({"sea_den_events": sea_den_events} if sea_den_mode else {}),
            **({"kiloude_train_events": kiloude_train_events} if kiloude_train_mode else {}),
            **({"maison_events": maison_events} if maison_mode else {}),
            **({"kiloude_rival_events": kiloude_rival_events} if kiloude_rival_mode else {}),
            **({"looker_events": looker_events} if looker_mode else {}),
            **({"anistar_mega_consult_events": anistar_mega_consult_events} if mega_consult_mode else {}),
            **({"friend_safari_events": friend_safari_events} if friend_safari_mode else {}),
            **({"local_waterfall": local_waterfall} if local_waterfall is not None else {}),
            **({"native_ice": frost_ice} if frost_ice else {}),
            **({"surf_water": water} if water else {}),
        }
    if ids:
        files["MapInfos.rxdata"] = serialize(indexed)
    if story:
        files["KalosOpeningStory.rb"] = Path(__file__).with_name("KalosOpeningStory.rb").read_bytes()
    if ids:
        extra_metadata = ((post.META_LABELS if post_viola else {})
                          | (west.META_LABELS if camphrier else {})
                          | (bridge.META_LABELS if route_seven else {})
                          | (connection.META_LABELS if connecting else {})
                          | (amb.META_LABELS if ambrette else {})
                          | (glitter.META_LABELS if glittering else {})
                          | (cyllage.META_LABELS if cyllage_mode else {})
                          | (cyllage_field.META_LABELS if field_mode else {})
                          | (river.META_LABELS if river_services else {})
                          | (geo.META_LABELS if geosenge else {})
                          | (reflection.META_LABELS if reflection_mode else {})
                          | (shalour_gym.META_LABELS if shalour_gym_mode else {})
                          | (shalour_tower.META_LABELS if shalour_tower_mode else {})
                          | (route12_surf.META_LABELS if route12_surf_mode else {})
                          | (tower_mega.META_LABELS if tower_mega_mode else {})
                          | (coumarine_coast.META_LABELS if coumarine_coast_mode else {})
                          | (coumarine_rail.META_LABELS if coumarine_rail_mode else {})
                          | (coumarine_gym.META_LABELS if coumarine_gym_mode else {})
                          | (route13_fly.META_LABELS if route13_fly_mode else {})
                          | (azure_bay.META_LABELS if azure_bay_mode else {})
                          | (mountain_dex.META_LABELS if mountain_dex_mode else {})
                          | (power_plant.META_LABELS if power_plant_mode else {})
                          | (power_generator.META_LABELS if power_generator_mode else {})
                          | (lumiose_north.META_LABELS if lumiose_north_mode else {})
                          | (prism_tower.META_LABELS if prism_tower_mode else {})
                          | (laverre_trail.META_LABELS if laverre_trail_mode else {})
                          | (laverre_services.META_LABELS if laverre_services_mode else {})
                          | (laverre_gym.META_LABELS if laverre_gym_mode else {})
                          | (ball_factory.META_LABELS if ball_factory_mode else {})
                          | (autumn_routes.META_LABELS if autumn_routes_mode else {})
                          | (lost_hotel.META_LABELS if lost_hotel_mode else {})
                          | (dendemille.META_LABELS if dendemille_mode else {})
                          | (frost_cavern.META_LABELS if frost_cavern_mode else {})
                          | (route17_trail.META_LABELS if route17_trail_mode else {})
                          | (anistar.META_LABELS if anistar_mode else {})
                          | (lysandre_entry.META_LABELS if lysandre_entry_mode else {})
                          | (lysandre_wings.META_LABELS if lysandre_wings_mode else {})
                          | (flare_hq.META_LABELS if flare_hq_mode else {})
                          | (flare_egress.META_LABELS if flare_egress_mode else {})
                          | (couriway.META_LABELS if couriway_mode else {})
                          | (snowbelle_approach.META_LABELS if snowbelle_approach_mode else {})
                          | (pokemon_village.META_LABELS if pokemon_village_mode else {})
                          | (snowbelle_gym.META_LABELS if snowbelle_gym_mode else {})
                          | (final_routes.META_LABELS if final_routes_mode else {})
                          | (victory_road.META_LABELS if victory_road_mode else {})
                          | (league_entry.META_LABELS if league_entry_mode else {})
                          | (league_wings.META_LABELS if league_wings_mode else {})
                          | (league_diantha.META_LABELS if league_diantha_mode else {})
                          | (league_hall.META_LABELS if league_hall_mode else {})
                          | (terminus.META_LABELS if terminus_mode else {})
                          | (unknown_dungeon.META_LABELS if unknown_dungeon_mode else {})
                          | (sea_den.META_LABELS if sea_den_mode else {})
                          | (kiloude_train.META_LABELS if kiloude_train_mode else {})
                          | (maison.META_LABELS if maison_mode else {})
                          | (kiloude_rival.META_LABELS if kiloude_rival_mode else {})
                          | (looker.META_LABELS if looker_mode else {})
                          | (friend_safari.META_LABELS if friend_safari_mode else {}))
        files["PBS/map_metadata_kalos_opening.txt"] = metadata_fragment(base, ids, layouts, extra=extra_metadata)
        ownership = source_plan(base, ids, records, files, index=index, story=story,
                                battles=battles, reservations=registry,
                                extra_pbs=((post.PBS_NAMES if post_viola else ())
                                           + (connection.PBS_NAMES if connecting else ())
                                           + (glitter.PBS_NAMES if glittering else ())
                                           + (cyllage.PBS_NAMES if cyllage_mode else ())
                                           + (geo.PBS_NAMES if geosenge else ())
                                           + (reflection.PBS_NAMES if reflection_mode else ())
                                           + (shalour_gym.PBS_NAMES if shalour_gym_mode else ())
                                           + (shalour_tower.PBS_NAMES if shalour_tower_mode else ())
                                           + (route12_surf.PBS_NAMES if route12_surf_mode else ())
                                           + (tower_mega.PBS_NAMES if tower_mega_mode else ())
                                           + (coumarine_coast.PBS_NAMES if coumarine_coast_mode else ())
                                           + (coumarine_gym.PBS_NAMES if coumarine_gym_mode else ())
                                           + (azure_bay.PBS_NAMES if azure_bay_mode else ())
                                           + (power_plant.PBS_NAMES if power_plant_mode else ())
                                           + (power_generator.PBS_NAMES if power_generator_mode else ())
                                           + (prism_tower.PBS_NAMES if prism_tower_mode else ())
                                           + (laverre_trail.PBS_NAMES if laverre_trail_mode else ())
                                           + (laverre_gym.PBS_NAMES if laverre_gym_mode else ())
                                           + (ball_factory.PBS_NAMES if ball_factory_mode else ())
                                           + (autumn_routes.PBS_NAMES if autumn_routes_mode else ())
                                           + (lost_hotel.PBS_NAMES if lost_hotel_mode else ())
                                           + (frost_cavern.PBS_NAMES if frost_cavern_mode else ())
                                           + (route17_trail.PBS_NAMES if route17_trail_mode else ())
                                           + (anistar.PBS_NAMES if anistar_mode else ())
                                           + (lysandre_entry.PBS_NAMES if lysandre_entry_mode else ())
                                           + (lysandre_wings.PBS_NAMES if lysandre_wings_mode else ())
                                           + (flare_hq.PBS_NAMES if flare_hq_mode else ())
                                           + (couriway.PBS_NAMES if couriway_mode else ())
                                           + (snowbelle_approach.PBS_NAMES if snowbelle_approach_mode else ())
                                           + (pokemon_village.PBS_NAMES if pokemon_village_mode else ())
                                           + (snowbelle_gym.PBS_NAMES if snowbelle_gym_mode else ())
                                           + (final_routes.PBS_NAMES if final_routes_mode else ())
                                           + (victory_road.PBS_NAMES if victory_road_mode else ())
                                           + (league_entry.PBS_NAMES if league_entry_mode else ())
                                           + (league_wings.PBS_NAMES if league_wings_mode else ())
                                           + (league_diantha.PBS_NAMES if league_diantha_mode else ())
                                           + (league_hall.PBS_NAMES if league_hall_mode else ())),
                                extra_runtime=((post.RUNTIME,) if post_viola else ())
                                              + ((west.RUNTIME,) if camphrier else ())
                                              + ((bridge.RUNTIME,) if route_seven else ())
                                              + ((connection.RUNTIME,) if connecting else ())
                                              + ((amb.RUNTIME,) if ambrette else ())
                                              + ((glitter.RUNTIME,) if glittering else ())
                                              + ((cyllage.RUNTIME,) if cyllage_mode else ())
                                              + ((cyllage_field.RUNTIME,) if field_mode else ())
                                              + (coastal.UNMOUNTED if coastal_dex else ())
                                              + ((river.RUNTIME,) if river_services else ())
                                              + ((geo.RUNTIME,) if geosenge else ())
                                              + ((reflection.RUNTIME,) if reflection_mode else ())
                                              + ((shalour_gym.RUNTIME,) if shalour_gym_mode else ())
                                              + ((shalour_tower.RUNTIME,) if shalour_tower_mode else ())
                                              + ((route12_surf.RUNTIME,) if route12_surf_mode else ())
                                              + ((tower_mega.RUNTIME,) if tower_mega_mode else ())
                                              + ((coumarine_coast.RUNTIME,) if coumarine_coast_mode else ())
                                              + ((coumarine_rail.RUNTIME,) if coumarine_rail_mode else ())
                                              + ((coumarine_gym.RUNTIME,) if coumarine_gym_mode else ())
                                              + ((route13_fly.BINDINGS, route13_fly.RUNTIME) if route13_fly_mode else ())
                                              + ((azure_bay.RUNTIME,) if azure_bay_mode else ())
                                              + (mountain_dex.UNMOUNTED if mountain_dex_mode else ())
                                              + ((power_plant.RUNTIME,) if power_plant_mode else ())
                                              + ((power_generator.RUNTIME,) if power_generator_mode else ())
                                              + (lumiose_north.UNMOUNTED if lumiose_north_mode else ())
                                              + ((prism_tower.RUNTIME,) if prism_tower_mode else ())
                                              + (r13_dust.UNMOUNTED if r13_dust_mode else ())
                                              + ((laverre_trail.RUNTIME,) if laverre_trail_mode else ())
                                              + ((laverre_services.RUNTIME,) if laverre_services_mode else ())
                                              + ((laverre_gym.RUNTIME,) if laverre_gym_mode else ())
                                              + ((ball_factory.RUNTIME,) if ball_factory_mode else ())
                                              + ((autumn_routes.RUNTIME,) if autumn_routes_mode else ())
                                              + ((lost_hotel.RUNTIME,) if lost_hotel_mode else ())
                                              + ((dendemille.RUNTIME,) if dendemille_mode else ())
                                              + ((frost_cavern.RUNTIME,) if frost_cavern_mode else ())
                                              + ((route17_trail.RUNTIME,) if route17_trail_mode else ())
                                              + ((anistar.RUNTIME,) if anistar_mode else ())
                                              + ((lysandre_entry.RUNTIME,) if lysandre_entry_mode else ())
                                              + ((lysandre_wings.RUNTIME,) if lysandre_wings_mode else ())
                                              + ((flare_hq.RUNTIME,) if flare_hq_mode else ())
                                              + ((flare_egress.RUNTIME,) if flare_egress_mode else ())
                                              + ((couriway.RUNTIME,) if couriway_mode else ())
                                              + ((snowbelle_approach.RUNTIME,) if snowbelle_approach_mode else ())
                                              + ((pokemon_village.RUNTIME,) if pokemon_village_mode else ())
                                              + ((snowbelle_gym.RUNTIME,) if snowbelle_gym_mode else ())
                                              + ((final_routes.RUNTIME,) if final_routes_mode else ())
                                              + ((victory_road.RUNTIME,) if victory_road_mode else ())
                                              + ((league_entry.RUNTIME,) if league_entry_mode else ())
                                              + ((league_wings.RUNTIME,) if league_wings_mode else ())
                                              + ((league_diantha.RUNTIME,) if league_diantha_mode else ())
                                              + ((league_hall.RUNTIME,) if league_hall_mode else ())
                                              + ((terminus.RUNTIME,) if terminus_mode else ())
                                              + ((unknown_dungeon.RUNTIME,) if unknown_dungeon_mode else ())
                                              + ((sea_den.RUNTIME,) if sea_den_mode else ())
                                              + ((kiloude_train.RUNTIME,) if kiloude_train_mode else ())
                                              + ((maison.RUNTIME,) if maison_mode else ())
                                              + ((kiloude_rival.RUNTIME,) if kiloude_rival_mode else ())
                                              + ((looker.RUNTIME,) if looker_mode else ())
                                              + ((mega_consult.RUNTIME,) if mega_consult_mode else ())
                                              + ((friend_safari.RUNTIME,) if friend_safari_mode else ()))
        files["kalos-opening-install-plan.json"] = (
            json.dumps(ownership, indent=2, sort_keys=True) + "\n").encode()
    manifest = {
        "schema": 1, "region": "KALOS", "installable": False,
        "status": "RESERVED_IDS_DRAFT" if ids else "SYMBOLIC_GEOMETRY_ONLY",
        "base_mapinfos_sha256": digest(index), "map_ids": ids, "maps": records,
        "story_events_included": story, "battles_included": battles,
        "runtime_auto_enabled": False,
        "ka26_audio_reference": ka26_audio.project(labels, compiled_events=bool(ids), battle_sources=battles),
        **({"coastal_dex": "UNMOUNTED_EXISTING_SLOT_ONLY"} if coastal_dex else {}),
        **({"r07_services": "UNMOUNTED"} if river_services else {}),
        **({"azure_bay": "UNMOUNTED_NATIVE_SURF"} if azure_bay_mode else {}),
        **({"mountain_dex": "UNMOUNTED_EXISTING_SLOT_ONLY"} if mountain_dex_mode else {}),
        **({"r13_dust": "UNMOUNTED_MAP_LOCAL"} if r13_dust_mode else {}),
        **({"couriway": "ISOLATED_SOURCE_NO_CAMPAIGN_ENTRY"} if couriway_mode else {}),
        **({"snowbelle_approach": "ISOLATED_WITHOUT_GYM"} if snowbelle_approach_mode else {}),
        **({"pokemon_village": "ISOLATED_PHYSICAL_WULFRIC_ENCOUNTER_ONLY"} if pokemon_village_mode else {}),
        **({"snowbelle_gym": "ISOLATED_ICEBERG_WITH_AUTHENTIC_LOCAL_PREREQUISITES"} if snowbelle_gym_mode else {}),
        **({"final_routes": ("ISOLATED_WITH_VICTORY_ROAD_NO_LEAGUE" if victory_road_mode
                             else "ISOLATED_FORECOURT_NO_LEAGUE_OR_CAMPAIGN")} if final_routes_mode else {}),
        **({"victory_road": ("ISOLATED_WITH_PARTIAL_LEAGUE" if league_entry_mode
                             else "ISOLATED_WITHOUT_LEAGUE_ENTRY")} if victory_road_mode else {}),
        **({"league_diantha": ("ISOLATED_BATTLE_AND_LOCAL_HALL" if league_hall_mode
                              else "ISOLATED_BATTLE_NO_HALL")} if league_diantha_mode else {}),
        **({"league_hall": "ISOLATED_LOCAL_MEMORIAL_NO_GLOBAL_CHAMPION"} if league_hall_mode else {}),
        **({"terminus": "ISOLATED_R18_STATIC_ZYGARDE_KO_HOLD_NO_RESPAWN_POLICY"} if terminus_mode else {}),
        **({"unknown_dungeon": "ISOLATED_VILLAGE_NATIVE_SURF_MEWTWO_NO_RESPAWN_OR_STONE"} if unknown_dungeon_mode else {}),
        **({"sea_den": "ISOLATED_PHYSICAL_PREVIEW_NO_ROAMER_PROOF_OR_BATTLE"} if sea_den_mode else {}),
        **({"kiloude_train": "ISOLATED_TMV_NATIVE_PASS_REQUIRED_NO_GLOBAL_LUMIOSE_LINK"}
           if kiloude_train_mode else {}),
        **({"maison": "ISOLATED_SINGLES_PROFILE_REQUIRED_NO_TOWER_BP_OR_PRIZES"} if maison_mode else {}),
        **({"kiloude_rival": "ISOLATED_NATIVE_ROSTER_REQUIRED_NO_MEGA_REWARD"} if kiloude_rival_mode else {}),
        **({"looker_first_case": "ISOLATED_SOURCE_INERT_UNTIL_NATIVE_ANISTAR_MEGA_PROOF"} if looker_mode else {}),
        **({"anistar_mega_consult": "ISOLATED_SYCAMORE_NO_NATIVE_UPGRADE_PRODUCER"} if mega_consult_mode else {}),
        **({"friend_safari": "ISOLATED_OBSERVATION_NO_ENCOUNTERS_OR_PERSONAL_CONTACTS"} if friend_safari_mode else {}),
        **({"league_entry": ("ISOLATED_LEAGUE_AND_LOCAL_EPILOGUE" if league_hall_mode
                             else "ISOLATED_FOUR_CHAMBERS_AND_DIANTHA_NO_HALL" if league_diantha_mode
                             else "ISOLATED_FOUR_CHAMBERS_NO_CHAMPION" if league_wings_mode
                             else "ISOLATED_MALVA_SIEBOLD_ONLY")} if league_entry_mode else {}),
        **({"expansion": ("FLARE_HQ_SERVICE_EGRESS" if flare_egress_mode else "FLARE_HQ_PERIMETER" if flare_hq_mode
                           else "LYSANDRE_WINGS" if lysandre_wings_mode
                           else "LYSANDRE_RECEPTION" if lysandre_entry_mode
                           else "ANISTAR_ISOLATED" if anistar_mode
                           else "ROUTE17_FOOT_APPROACH" if route17_trail_mode
                           else "FROST_CAVERN" if frost_cavern_mode
                           else "DENDEMILLE" if dendemille_mode
                           else "LOST_HOTEL" if lost_hotel_mode
                           else "AUTUMN_ROUTES" if autumn_routes_mode
                           else "BALL_FACTORY" if ball_factory_mode
                           else "LAVERRE_GYM" if laverre_gym_mode
                           else "LAVERRE_SERVICES" if laverre_services_mode
                           else "LAVERRE_TRAIL" if laverre_trail_mode
                           else "PRISM_TOWER" if prism_tower_mode
                           else "LUMIOSE_NORTH" if lumiose_north_mode
                           else "POWER_GENERATOR" if power_generator_mode
                           else "POWER_PLANT_ACCESS" if power_plant_mode
                           else "ROUTE13_FLY" if route13_fly_mode
                           else "COUMARINE_GYM" if coumarine_gym_mode
                           else "COUMARINE_RAIL" if coumarine_rail_mode
                           else "COUMARINE_COAST" if coumarine_coast_mode
                           else "TOWER_MEGA" if tower_mega_mode
                           else "ROUTE12_SURF" if route12_surf_mode
                           else "SHALOUR_TOWER" if shalour_tower_mode
                           else "SHALOUR_GYM" if shalour_gym_mode
                           else "REFLECTION" if reflection_mode
                           else "GEOSENGE" if geosenge
                           else "CYLLAGE_FIELD" if field_mode
                           else "CYLLAGE" if cyllage_mode
                           else "GLITTERING" if glittering
                           else "AMBRETTE" if ambrette else
                           "CONNECTING" if connecting else "ROUTE_SEVEN" if route_seven
                           else "CAMPHRIER" if camphrier else "POST_VIOLA")}
           if post_viola else {}),
        "files": {name: digest(raw) for name, raw in files.items()},
    }
    files["kalos-opening.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    with tempfile.TemporaryDirectory(prefix=".kalos-opening-", dir=target.parent) as work:
        complete = Path(work) / "complete"
        complete.mkdir()
        for name, raw in files.items():
            output = complete / name
            output.parent.mkdir(exist_ok=True)
            output.write_bytes(raw)
        if read_inside(base, "Data/MapInfos.rxdata") != index or target.exists():
            raise ValueError("Instalacao ou destino mudou durante a compilacao.")
        complete.rename(target)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--central-reservations", type=Path)
    parser.add_argument("--story", action="store_true",
                        help="Include seven draft story events; do not load the runtime.")
    parser.add_argument("--battles", action="store_true", help="Stage first Kalos trainer and encounter PBS.")
    parser.add_argument("--post-viola", action="store_true",
                        help="Include R04, Lumiose south and Sycamore (draft, never enable).")
    parser.add_argument("--camphrier", action="store_true",
                        help="Include the Camphrier and Parfum Palace draft (implies --post-viola).")
    parser.add_argument("--route-seven", action="store_true",
                        help="Include the Snorlax bridge and west bank draft (implies --camphrier).")
    parser.add_argument("--connecting", action="store_true",
                        help="Include Château and the southern cave to the Route 8 bluff.")
    parser.add_argument("--ambrette", action="store_true",
                        help="Include Ambrette and Route 8 coast (implies --connecting).")
    parser.add_argument("--glittering", action="store_true",
                        help="Include Route 9 and Glittering Cave (implies --ambrette).")
    parser.add_argument("--cyllage", action="store_true",
                        help="Include coast-to-Cyllage and Grant (implies --glittering).")
    parser.add_argument("--cyllage-field", action="store_true",
                        help="Include Cyllage bike/Strength and Route 10 (implies --cyllage).")
    parser.add_argument("--coastal-dex", action="store_true",
                        help="Apply the unmounted Coastal Dex adapter on Route 8 (implies --connecting).")
    parser.add_argument("--r07-services", action="store_true",
                        help="Include the independent Kalos Day Care and berry plots (implies --route-seven).")
    parser.add_argument("--geosenge", action="store_true",
                        help="Include Menhir/Geosenge/Route 11 (implies --cyllage-field).")
    parser.add_argument("--reflection", action="store_true",
                        help="Include the Reflection Cave traverse and Shalour (implies --geosenge).")
    parser.add_argument("--shalour-gym", action="store_true",
                        help="Include the Shalour Gym source (implies --reflection; Tower gate stays closed).")
    parser.add_argument("--shalour-tower", action="store_true",
                        help="Include the initial Tower rival encounter (implies --shalour-gym).")
    parser.add_argument("--route12-surf", action="store_true",
                        help="Include Shalour Surf and original western Route 12 (implies --shalour-tower).")
    parser.add_argument("--tower-mega", action="store_true",
                        help="Include the real Mega tutorial before the Surf handoff (implies --route12-surf).")
    parser.add_argument("--coumarine-coast", action="store_true",
                        help="Include east Route 12, Baa de Mer Ranch and the marina (implies --tower-mega).")
    parser.add_argument("--coumarine-rail", action="store_true",
                        help="Include two stations, rail service and hill town (implies --coumarine-coast).")
    parser.add_argument("--coumarine-gym", action="store_true",
                        help="Include Coumarine rival and Ramos (implies --coumarine-rail).")
    parser.add_argument("--route13-fly", action="store_true",
                        help="Include northern Route 13 and two local Fly landing sites (implies --coumarine-gym).")
    parser.add_argument("--azure-bay", action="store_true",
                        help="Include the independent Azure Bay branch (implies --coumarine-coast).")
    parser.add_argument("--mountain-dex", action="store_true",
                        help="Include the Coumarine gate and existing-slot-only Mountain Dex (implies --route13-fly).")
    parser.add_argument("--power-plant", action="store_true",
                        help="Include south Route 13 and initial Power Plant (implies --mountain-dex).")
    parser.add_argument("--power-generator", action="store_true",
                        help="Include the generator battles, command room and grid restoration (implies --power-plant).")
    parser.add_argument("--lumiose-north", action="store_true",
                        help="Include North Boulevard and power-gated local Lumiose cabs (implies --power-generator).")
    parser.add_argument("--prism-tower", action="store_true",
                        help="Include the native quiz and Clemont (implies --lumiose-north).")
    parser.add_argument("--r13-dust", action="store_true",
                        help="Include opt-in local wind and dust encounters on R13 (implies --power-plant).")
    parser.add_argument("--laverre-trail", action="store_true",
                        help="Include Route 14 and Laverre south approach (implies --prism-tower).")
    parser.add_argument("--laverre-services", action="store_true",
                        help="Include Laverre plaza, Center and Fan Club (implies --laverre-trail).")
    parser.add_argument("--friend-safari-isolated", action="store_true",
                        help="Include the isolated Friend Safari reception/observation only (implies Kiloude TMV and terminal reception source).")
    parser.add_argument("--anistar-mega-consult-isolated", action="store_true",
                        help="Include Sycamore at the isolated sundial; no upgrade (implies Kiloude rival and Anistar).")
    parser.add_argument("--looker-first-case-isolated", action="store_true",
                        help="Include the station-side isolated agency without supplying the Mega proof.")
    parser.add_argument("--kiloude-rival-isolated", action="store_true",
                        help="Include the postgame north pond and guarded native rival (implies Maison).")
    parser.add_argument("--maison-singles-isolated", action="store_true",
                        help="Include Maison lobby and first local singles slice, no opponent data (implies TMV).")
    parser.add_argument("--kiloude-train-isolated", action="store_true",
                        help="Include isolated TMV and Kiloude plaza (implies local Hall source; requires native pass).")
    parser.add_argument("--sea-spirits-den-isolated", action="store_true",
                        help="Include isolated Azure Bay observation only (implies Hall and Azure Bay source).")
    parser.add_argument("--unknown-dungeon-isolated", action="store_true",
                        help="Include the isolated native Surf route to Mewtwo (implies --league-hall-isolated).")
    parser.add_argument("--terminus-isolated", action="store_true",
                        help="Include isolated R18 Terminus Cave and gated Zygarde (implies --league-hall-isolated).")
    parser.add_argument("--league-hall-isolated", action="store_true",
                        help="Include only local same-attempt Hall, AZ and memorial; no global career flag.")
    parser.add_argument("--league-diantha-isolated", action="store_true",
                        help="Include isolated Diantha after four native wins; no Hall.")
    parser.add_argument("--league-wings-isolated", action="store_true",
                        help="Include Wikstrom/Drasna in the same isolated attempt, without a champion door.")
    parser.add_argument("--league-entry-isolated", action="store_true",
                        help="Include the isolated League lobby, Malva and Siebold only.")
    parser.add_argument("--victory-road-isolated", action="store_true",
                        help="Include the badge gate, Victory Road and rival, without League or campaign access.")
    parser.add_argument("--final-routes-isolated", action="store_true",
                        help="Include R21/R22 and the local Waterfall branch, without League or campaign access.")
    parser.add_argument("--snowbelle-gym", action="store_true",
                        help="Include the isolated Snowbelle Gym and Wulfric battle (implies --pokemon-village).")
    parser.add_argument("--pokemon-village", action="store_true",
                        help="Include isolated Route 20/Village and the physical Wulfric scene.")
    parser.add_argument("--snowbelle-approach", action="store_true",
                        help="Include isolated Route 19 and Snowbelle services (implies --couriway-isolated).")
    parser.add_argument("--couriway-isolated", action="store_true",
                        help="Include isolated R18/Couriway; no campaign link.")
    parser.add_argument("--flare-hq-egress", action="store_true",
                        help="Include a safe HQ service exit, not the crisis ending (implies --flare-hq-perimeter).")
    parser.add_argument("--flare-hq-perimeter", action="store_true",
                        help="Include Xerosic and Geosenge perimeter, no climax (implies --lysandre-wings).")
    parser.add_argument("--lysandre-wings", action="store_true",
                        help="Include lab wings and the access-controlled elevator (implies --lysandre-entry).")
    parser.add_argument("--lysandre-entry", action="store_true",
                        help="Include the Café and lab reception (no connection to isolated Anistar).")
    parser.add_argument("--anistar-isolated", action="store_true",
                        help="Include an isolated Anistar cluster without a Route 17 transfer.")
    parser.add_argument("--route17-approach", action="store_true",
                        help="Include the Route 17 foot approach only (implies --frost-cavern).")
    parser.add_argument("--frost-cavern", action="store_true",
                        help="Include Frost Cavern and the Abomasnow rescue (implies --dendemille).")
    parser.add_argument("--dendemille", action="store_true",
                        help="Include Dendemille services via Route 15 (implies --lost-hotel).")
    parser.add_argument("--lost-hotel", action="store_true",
                        help="Include the two unconnected Lost Hotel wings (implies --autumn-routes).")
    parser.add_argument("--autumn-routes", action="store_true",
                        help="Include Route 15 and Route 16 frontiers (implies --ball-factory).")
    parser.add_argument("--ball-factory", action="store_true",
                        help="Include the Poké Ball Factory crisis (implies --laverre-gym).")
    parser.add_argument("--laverre-gym", action="store_true",
                        help="Include the door puzzle, Valerie and Fairy (implies --laverre-services).")
    parser.add_argument("--story-marker", help="Name of a local installed character PNG (without extension).")
    args = parser.parse_args(argv)
    if args.story_marker and not args.story:
        parser.error("--story-marker requires --story")
    try:
        registry = json.loads(args.central_reservations.read_bytes()) if args.central_reservations else None
        build(args.game, args.output, registry, story=args.story, marker=args.story_marker,
              battles=args.battles, post_viola=args.post_viola, camphrier=args.camphrier,
              route_seven=args.route_seven, connecting=args.connecting,
              ambrette=args.ambrette, glittering=args.glittering,
              cyllage_mode=args.cyllage, field_mode=args.cyllage_field,
              coastal_dex=args.coastal_dex, river_services=args.r07_services,
              geosenge=args.geosenge, reflection_mode=args.reflection,
              shalour_gym_mode=args.shalour_gym, shalour_tower_mode=args.shalour_tower,
              route12_surf_mode=args.route12_surf, tower_mega_mode=args.tower_mega,
              coumarine_coast_mode=args.coumarine_coast, coumarine_rail_mode=args.coumarine_rail,
              coumarine_gym_mode=args.coumarine_gym, route13_fly_mode=args.route13_fly,
              azure_bay_mode=args.azure_bay, mountain_dex_mode=args.mountain_dex,
              power_plant_mode=args.power_plant, power_generator_mode=args.power_generator,
              lumiose_north_mode=args.lumiose_north, prism_tower_mode=args.prism_tower,
              r13_dust_mode=args.r13_dust, laverre_trail_mode=args.laverre_trail,
              laverre_services_mode=args.laverre_services, laverre_gym_mode=args.laverre_gym,
              ball_factory_mode=args.ball_factory, autumn_routes_mode=args.autumn_routes,
              lost_hotel_mode=args.lost_hotel, dendemille_mode=args.dendemille,
              frost_cavern_mode=args.frost_cavern, route17_trail_mode=args.route17_approach,
              anistar_mode=args.anistar_isolated, lysandre_entry_mode=args.lysandre_entry,
              lysandre_wings_mode=args.lysandre_wings, flare_hq_mode=args.flare_hq_perimeter, flare_egress_mode=args.flare_hq_egress, couriway_mode=args.couriway_isolated, snowbelle_approach_mode=args.snowbelle_approach, pokemon_village_mode=args.pokemon_village, snowbelle_gym_mode=args.snowbelle_gym,
              final_routes_mode=args.final_routes_isolated, victory_road_mode=args.victory_road_isolated, league_entry_mode=args.league_entry_isolated, league_wings_mode=args.league_wings_isolated,
              league_diantha_mode=args.league_diantha_isolated, league_hall_mode=args.league_hall_isolated,
              terminus_mode=args.terminus_isolated, unknown_dungeon_mode=args.unknown_dungeon_isolated,
              sea_den_mode=args.sea_spirits_den_isolated, kiloude_train_mode=args.kiloude_train_isolated,
              maison_mode=args.maison_singles_isolated, kiloude_rival_mode=args.kiloude_rival_isolated, looker_mode=args.looker_first_case_isolated, mega_consult_mode=args.anistar_mega_consult_isolated, friend_safari_mode=args.friend_safari_isolated)
    except (OSError, ValueError, KeyError, IndexError, AttributeError, TypeError, struct.error) as error:
        parser.exit(2, f"Kalos: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
