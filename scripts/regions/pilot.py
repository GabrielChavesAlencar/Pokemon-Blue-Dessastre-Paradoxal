"""Prepare and launch the Kanto pilot in a separate copy of the installed Blue game."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from audit import KANTO, ROOT, json_file, load
from export_kanto import LOCATION_NAMES
from pbs import catalogue, read_blocks
from kanto_overworld import (MissingActorGraphic, safely_adapt_source_field_event,
                             source_item_ball, source_npc_dialogue, source_sign_dialogue,
                             source_obstacle, CERULEAN_FURNITURE, source_cerulean_furniture)
from kanto_npc_locale import install_npc_locale, npc_literals
from kanto_locale_audit import write_audit
from kanto_wall_atlas import render_wall_atlas
from server.ruby_marshal import RubyObject, dumps_simple, text
from stage import serialize, stage

SAVE_ORG = "Dessastre Paradoxal Kanto Testes"
SAVE_APP = "Kanto Piloto"
OUTPUT = ROOT / ".blue-work/kanto-pilot"
SOURCE = ROOT / ".blue-work/frlg-source/Essentials FRLG"
PILOT_META = "Kanto pilot.json"
# Changes to any of these inputs require a new isolated pilot build.
PILOT_INPUTS = (
    "scripts/regions/pilot.py",
    "scripts/regions/kanto_wall_atlas.py",
    "scripts/regions/vermilion_interiors.py",
    "scripts/regions/kanto_overworld.py",
    "scripts/regions/kanto_npc_locale.py",
    "scripts/regions/kanto_locale_audit.py",
    "scripts/regions/stage.py",
    "scripts/regions/k04_corridor.py",
    "scripts/regions/k04_gameplay.py",
    "scripts/regions/k04_promotion.py",
    "scripts/regions/k04_flash.py",
    "scripts/regions/KantoK04Field.rb",
    "scripts/regions/build_k05_product.py",
    "scripts/regions/build_k05_city.py",
    "scripts/regions/build_k05_tower.py",
    "scripts/regions/audit_k05_lavender.py",
    "scripts/regions/k05_contract.py",
    "scripts/regions/k05_promotion.py",
    "scripts/regions/k05_lavender_services.py",
    "scripts/regions/k05_tower_actors.py",
    "scripts/regions/KantoK05City.rb",
    "scripts/regions/KantoK05Tower.rb",
    "scripts/regions/pbs.py",
    "scripts/regions/kanto_full_power.py",
    "data/kanto-full-power.json",
    "scripts/regions/export_kanto.py",
    "scripts/regions/KantoPilot.rb",
    "scripts/battle_polish/RegionStart.rb",
    "scripts/battle_polish/RegionalRespawn.rb",
    "scripts/battle_polish/RegionalPolicy.rb",
    "scripts/battle_polish/Regions.rb",
    "scripts/battle_polish/Title.rb",
    "scripts/battle_polish/Story.rb",
    "scripts/battle_polish/PartyExperience.rb",
    "scripts/battle_polish/Balance.rb",
    "scripts/battle_polish/RegionalCards.rb",
    "scripts/battle_polish/KantoDex.rb",
    "scripts/battle_polish/DexControls.rb",
    "scripts/battle_polish/Economy.rb",
    "scripts/battle_polish/Locale.rb",
    "data/pt-br.json",
    "data/kanto-npc-ptbr.json",
    "data/kanto-event-ptbr.json",
    "data/regions/kanto-source.json",
    "data/kanto-music-rules.json",
    "data/kanto-music.json",
    "data/shared-music.json",
    "scripts/music/compile_kanto_music.py",
    "scripts/music/BlueMusic.rb",
)


def build_signature():
    digest = hashlib.sha256()
    for relative in PILOT_INPUTS:
        path = ROOT / relative
        digest.update(relative.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    # The private NPC translation catalog is optional and never committed.
    # Changing it invalidates only the isolated Kanto pilot build.
    local = ROOT / ".blue-work/kanto-npc-ptbr.json"
    digest.update(b"kanto-npc-ptbr.json\0")
    digest.update(hashlib.sha256(local.read_bytes()).digest()
                  if local.is_file() else b"no-local-catalog")
    return digest.hexdigest()


def pilot_is_current(output):
    marker = output / PILOT_META
    if not marker.is_file():
        return False
    try:
        return json.loads(marker.read_text(encoding="utf-8"))["build_signature"] == build_signature()
    except (OSError, ValueError, KeyError, TypeError):
        return False


def revised_path(output):
    suffix = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return output.parent / f"{output.name}-revisao-{suffix}"


EVENT_CLASSES = {
    "RPG::Event", "RPG::Event::Page", "RPG::Event::Page::Condition", "RPG::Event::Page::Graphic",
    "RPG::MoveRoute", "RPG::MoveCommand", "RPG::EventCommand",
}
SYSTEM_CLASSES = {"RPG::System", "RPG::System::Words", "RPG::System::TestBattler"}
TYPES = {
    "RIVAL": "RIVAL1", "BUGCATCHER": "BUGCATCHER",
    "CAMPER": "CAMPER", "LEADER": "LEADER_Brock",
    "LASS": "LASS", "YOUNGSTER": "YOUNGSTER",
    "SUPERNERD": "SUPERNERD", "HIKER": "HIKER",
    "ROCKET": "TEAMROCKET_M", "SWIMMER": "SWIMMER2_M",
    "PICNICKER": "PICNICKER", "LEADER_MISTY": "LEADER_Misty",
    "SAILOR": "SAILOR", "ENGINEER": "ENGINEER",
    "GENTLEMAN": "GENTLEMAN", "FISHERMAN": "FISHERMAN",
    "LEADER_SURGE": "LEADER_Surge",  # Exact original portrait already present in the pinned base.
    "LEADER_ERIKA": "LEADER_Erika",
    "BEAUTY": "BEAUTY",
    "COOLTRAINER_F": "COOLTRAINER_F",
    "LEADER_KOGA": "LEADER_Koga",
    "JUGGLER": "JUGGLER",
    "LEADER_SABRINA": "LEADER_Sabrina",
    "PSYCHIC": "PSYCHIC_M",
    "CHANNELER": "CHANNELER",
    "BLACKBELT": "BLACKBELT",
    "RIVAL_SILPH": "RIVAL2",
    "ROCKETBOSS": "ROCKETBOSS",
    "TAMER": "TAMER",
    # Temporary Decades portraits until separately licensed FRLG trainer art is reviewed.
    "BURGLAR": "SUPERNERD", "SCIENTIST": "SUPERNERD",
    "LEADER_BLAINE": "SUPERNERD",
    "COOLTRAINER_M": "COOLTRAINER_F",  # Provisional battle portrait; authentic male overworld sprites.
    "LEADER_GIOVANNI": "ROCKETBOSS",  # Local fallback battle portrait pending art licensing.
    "POKEMANIAC": "SUPERNERD",
    "COOLCOUPLE": "COOLTRAINER_F",
    "ELITE_LORELEI": "LEADER_Erika",
    "ELITE_BRUNO": "LEADER_Brock",
    "ELITE_AGATHA": "LEADER_Sabrina",
    "ELITE_LANCE": "ROCKETBOSS",
    "CHAMPION_BLUE": "RIVAL1",
}
TRAINERS = {
    24: {16: ("BUGCATCHER", "Rick"), 17: ("BUGCATCHER", "Doug"), 18: ("BUGCATCHER", "Anthony"),
         19: ("BUGCATCHER", "Charlie"), 20: ("BUGCATCHER", "Sammy")},
    28: {6: ("CAMPER", "Liam"), 7: ("LEADER", "Brock")},
}
# These event IDs and trainer roles come from a read-only source map audit.
TRAINERS.update({
    32: {
        1: ("LASS", "Janice"), 2: ("BUGCATCHER", "Colton"),
        3: ("YOUNGSTER", "Ben"), 4: ("LASS", "Sally"),
        5: ("BUGCATCHER", "Greg"), 6: ("BUGCATCHER", "James"),
        7: ("YOUNGSTER", "Calvin"), 8: ("LASS", "Robin"),
    },
    36: {
        1: ("LASS", "Iris"), 3: ("BUGCATCHER", "Kent"),
        4: ("BUGCATCHER", "Robby"), 5: ("SUPERNERD", "Jovan"),
        7: ("LASS", "Miriam"), 8: ("YOUNGSTER", "Josh"),
        9: ("HIKER", "Marcos"),
    },
    38: {
        5: ("ROCKET", "Grunt", 1), 8: ("ROCKET", "Grunt", 2),
        12: ("ROCKET", "Grunt", 3), 18: ("ROCKET", "Grunt", 4),
        19: ("SUPERNERD", "Miguel"),
    },
    42: {
        1: ("LEADER_MISTY", "Misty"), 11: ("SWIMMER", "Luis"),
        16: ("PICNICKER", "Diana"),
    },
})

# Exact Map053/054 event IDs and trainer PBS names audited from the pinned
# FRLG V1.1 source. Map039 Gary is handled as a scripted three-lane scene.
TRAINERS[53] = {
    1: ("CAMPER", "Ethan"), 2: ("LASS", "Reli"),
    3: ("YOUNGSTER", "Timmy"), 4: ("LASS", "Ali"),
    5: ("BUGCATCHER", "Cale"), 7: ("CAMPER", "Shane"),
}
TRAINERS[54] = {
    1: ("HIKER", "Franklin"), 2: ("HIKER", "Wayne"),
    3: ("HIKER", "Nob"), 6: ("LASS", "Haley"),
    7: ("YOUNGSTER", "Chad"), 8: ("CAMPER", "Flint"),
    9: ("YOUNGSTER", "Joey"), 10: ("YOUNGSTER", "Dan"),
    11: ("PICNICKER", "Kelsey"),
}

TRAINERS.update({
    61: {
        8: ("BUGCATCHER", "Keigo"), 9: ("PICNICKER", "Nancy"),
        10: ("CAMPER", "Ricky"), 12: ("BUGCATCHER", "Elijah"),
        13: ("PICNICKER", "Isabelle"), 14: ("CAMPER", "Jeff"),
    },
    67: {
        1: ("SAILOR", "Dwayne"), 2: ("ENGINEER", "Bailey"),
        3: ("GENTLEMAN", "Tucker"), 5: ("LEADER_SURGE", "Lt. Surge"),
    },
    74: {
        30: ("LASS", "Ann"), 31: ("YOUNGSTER", "Tyler"),
        38: ("GENTLEMAN", "Thomas"), 49: ("GENTLEMAN", "Arthur"),
    },
    75: {
        39: ("GENTLEMAN", "Brooks"), 40: ("FISHERMAN", "Dale"),
        44: ("GENTLEMAN", "Lamar"), 46: ("LASS", "Dawn"),
    },
    77: {
        18: ("FISHERMAN", "Barny"), 19: ("SAILOR", "Phillip"),
        21: ("SAILOR", "Huey"), 23: ("SAILOR", "Dylan"),
        24: ("SAILOR", "Duncan"), 25: ("SAILOR", "Leonard"),
    },
    78: {
        9: ("SAILOR", "Trevor"), 10: ("SAILOR", "Edmond"),
    },
})

# Celadon Gym: all eight event IDs and sight values audited in the
# pinned Essentials FRLG 1.1 Map124; no Rocket/Game Corner imports.
TRAINERS[124] = {
    1: ("LEADER_ERIKA", "Erika"),
    7: ("PICNICKER", "Tina"),
    42: ("LASS", "Kay"),
    43: ("BEAUTY", "Bridget"),
    44: ("BEAUTY", "Tamia"),
    45: ("BEAUTY", "Lori"),
    46: ("LASS", "Lisa"),
    47: ("COOLTRAINER_F", "Mary"),
}

# Fuchsia Gym: Map147 anchors verified from pinned FRLG 1.1:
# Koga + six trainers with authored battle wrappers; no source scripts run.
TRAINERS[147] = {
    3: ("JUGGLER", "Nate"),
    4: ("JUGGLER", "Kayden"),
    5: ("JUGGLER", "Kirk"),
    6: ("TAMER", "Edgar"),
    7: ("TAMER", "Phil"),
    8: ("JUGGLER", "Shawn"),
    11: ("LEADER_KOGA", "Koga"),
}

# Verified in read-only FRLG Map171/172 audit. No source Ruby commands run.
TRAINERS[171] = {
    2: ("LEADER_SABRINA", "Sabrina"),
    3: ("PSYCHIC", "Cameron"), 5: ("CHANNELER", "Tasha"),
    6: ("CHANNELER", "Stacy"), 7: ("PSYCHIC", "Preston"),
    8: ("CHANNELER", "Amanda"), 9: ("PSYCHIC", "Johan"),
    13: ("PSYCHIC", "Tyron"),
}
TRAINERS[172] = {
    6: ("BLACKBELT", "Hideki"),
    7: ("BLACKBELT", "Hitoshi"),  # Source event typo: Hitoshii; PBS: Hitoshi.
    9: ("BLACKBELT", "Aaron"), 10: ("BLACKBELT", "Mike"),
    12: ("BLACKBELT", "Koichi"),
}
SILPH_ROCKET_EVENTS = {
    179: {5: 21, 6: 22},
    180: {5: 23}, 181: {5: 24, 7: 25},
    182: {5: 26, 8: 27}, 183: {5: 28, 7: 29},
    184: {5: 30, 6: 31, 10: 32},
    185: {5: 33, 6: 34}, 186: {5: 35, 9: 36},
    187: {6: 37}, 188: {4: 38, 7: 39},
}
for source_id, versions in SILPH_ROCKET_EVENTS.items():
    TRAINERS[source_id] = {eid: ("ROCKET", "Grunt", version)
                           for eid, version in versions.items()}
TRAINERS[188][10] = ("ROCKETBOSS", "Giovanni", 2)

# Phase 12: IDs, coordinates and trainer names verified against the pinned
# FRLG Map199-208 source by audit_cinnabar.py. No source event scripts run.
# Viridian Gym 13: audited event identities and trainer Sight(n) triggers.
# FRLG mistakenly starts Tamer Cole for the event named Jason (8); use the
# distinct [TAMER,Jason] PBS team instead of executing that foreign script.
TRAINERS[13] = {
    2: ("BLACKBELT", "Takashi"),
    3: ("COOLTRAINER_M", "Samuel"),
    4: ("LEADER_GIOVANNI", "Giovanni"),
    5: ("BLACKBELT", "Kiyo"),
    6: ("TAMER", "Cole"),
    7: ("COOLTRAINER_M", "Yuji"),
    8: ("TAMER", "Jason"),
    9: ("BLACKBELT", "Atsushi"),
    10: ("COOLTRAINER_M", "Warren"),
}
VIRIDIAN_GYM_EVENTS = set(TRAINERS[13]) | {11, 16}

# Phase 14 / Victory Road source IDs. Trainer events 15 and 16 on 3F
# are the same original double battle, with one shared victory key.
TRAINERS[211] = {7: ("COOLTRAINER_F", "Naomi"),
                 11: ("COOLTRAINER_M", "Rolando")}
TRAINERS[212] = {9: ("BLACKBELT", "Daisuke"), 11: ("TAMER", "Vincent"),
                 13: ("JUGGLER", "Nelson"), 14: ("JUGGLER", "Gregory"),
                 16: ("POKEMANIAC", "Dawson")}
TRAINERS[213] = {10: ("COOLTRAINER_M", "George"),
                 12: ("COOLTRAINER_F", "Alexa"),
                 13: ("COOLTRAINER_F", "Caroline"),
                 14: ("COOLTRAINER_M", "Colby"),
                 15: ("COOLCOUPLE", "Ray & Tyra"),
                 16: ("COOLCOUPLE", "Ray & Tyra")}

# Only reviewed events may enter the pilot; source global switches,
# rival commands, wall/boulder position checks, credits and story flags
# must never be copied from the FRLG project.
LEAGUE_BADGE_GATES = {17: {4: (1, 5)}, 209: {
    7: (2, 6), 9: (3, 8), 11: (4, 10), 13: (5, 12),
    15: (6, 14), 17: (7, 16), 19: (8, 18),
}}
LEAGUE_BARRIER_GATES = {17: {5: 1}, 209: {
    6: 2, 8: 3, 10: 4, 12: 5, 14: 6, 16: 7, 18: 8,
}}
VICTORY_ROAD_BARRIERS = {211: (14, 15), 212: (21, 22, 24, 25),
                         213: (17, 18)}
VICTORY_ROAD_BOULDERS = {211: (3, 5, 16), 212: (7, 26, 27),
                         213: (6, 7, 8, 19)}
LEAGUE_EVENT_WHITELIST = {
    16: {1},
    17: {1, 3, 4, 5},
    209: {1, 2, 4, *range(6,20)},
    211: {1, 2, 3, 5, 7, 11, 14, 15, 16},
    212: {1,2,3,4,5,6,7,9,11,13,14,16,21,22,24,25,26,27},
    213: {1,2,3,4,5,6,7,8,10,12,13,14,15,16,17,18,19},
    214: {1},
    215: {1,3,4,6,14},
    216: {1,3},
    217: {1,3},
    218: {1,3},
    219: {1,3},
    220: {1,2,6},
    221: {1,2},
}
LEAGUE_NEXT_ROOMS = {
    216: (1,217,6,12), 217:(3,218,6,12), 218:(3,219,23,10),
    219:(3,220,7,19), 220:(2,221,5,12),
}
LEAGUE_TRAINER_SPECS = {
    216:(3,"ELITE_LORELEI","Lorelei",0,0),
    217:(1,"ELITE_BRUNO","Bruno",1,0),
    218:(1,"ELITE_AGATHA","Agatha",2,0),
    219:(1,"ELITE_LANCE","Lance",3,0),
    220:(6,"CHAMPION_BLUE","Blue",4,-1),
}

TRAINERS[202] = {
    4: ("BURGLAR", "Quinn"), 5: ("SUPERNERD", "Erik"),
    6: ("SUPERNERD", "Avery"), 7: ("BURGLAR", "Ramon"),
    8: ("SUPERNERD", "Derek"), 9: ("BURGLAR", "Dusty"),
    10: ("SUPERNERD", "Zac"), 16: ("LEADER_BLAINE", "Blaine"),
}
TRAINERS[205] = {3: ("YOUNGSTER", "Johnson"), 9: ("SCIENTIST", "Ted")}
TRAINERS[206] = {5: ("BURGLAR", "Arnie")}
TRAINERS[207] = {4: ("BURGLAR", "Simon"), 5: ("SCIENTIST", "Braydon")}
TRAINERS[208] = {4: ("BURGLAR", "Lewis"), 5: ("SCIENTIST", "Ivan")}

CINNABAR_GYM_DOORS = {
    1: (20, 21, 22, 23), 2: (1, 25, 26, 27),
    3: (2, 18, 19, 29), 4: (13, 31, 32),
    5: (34, 35, 36, 37), 6: (39, 40, 41, 42),
}
CINNABAR_GYM_QUIZZES = {24: 1, 28: 2, 30: 3, 33: 4, 38: 5, 43: 6}
CINNABAR_GYM_TRAINER_GROUPS = {4: 1, 6: 2, 7: 3, 8: 4, 9: 5, 10: 6}
CINNABAR_DOOR_TO_GROUP = {
    event: group for group, events in CINNABAR_GYM_DOORS.items() for event in events
}
MANSION_DOORS = {
    205: (14, *range(16, 39)),
    206: (*range(9, 14), *range(16, 27)),
    207: tuple(range(10, 21)),
    208: tuple(range(12, 34)),
}
MANSION_STATUES = {205: (4,), 206: (15,), 207: (9,), 208: (10, 11)}
MANSION_WARPS = {
    205: (1, 2, 5, 6), 206: (1, 2, 3, 4),
    207: (1, 2, 3, 21, 22, 23, 24, 25), 208: (1,),
}
CINNABAR_EVENTS = {
    199: {1, 2, 3, 4, 5},
    200: {1, 2}, 201: {1, 2}, 203: {1, 2, 3, 4, 5, 6, 7},
    202: ({3} | set(TRAINERS[202]) | set(CINNABAR_GYM_QUIZZES)
          | set(CINNABAR_DOOR_TO_GROUP)),
}
for _map_id in MANSION_DOORS:
    CINNABAR_EVENTS[_map_id] = (set(MANSION_WARPS[_map_id]) |
                                 set(MANSION_STATUES[_map_id]) |
                                 set(MANSION_DOORS[_map_id]) |
                                 set(TRAINERS[_map_id]) |
                                 ({8} if _map_id == 208 else set()))

SAFFRON_STATIC_EVENTS = {
    168: {6, 10, 12, 13, 14},             # City <-> gym, Silph, Mart, Center, Dojo
    169: {1, 2},                         # Center exit + nurse
    170: {1, 2},                         # Mart exit + clerk
    171: {2, 3, 5, 6, 7, 8, 9, 10, 11, 13, *range(17, 46)},
    172: {1, 2, 4, 6, 7, 9, 10, 12},     # Dojo fights, prizes, exit
    189: {1, 2},                         # Local elevator replaces original warps
}
SILPH_EXTRAS = {(178, 1), (182, 9), (184, 43), (188, 18)}
# Map189 source elevator jumps to unimported Map207..217. Safe
# destinations are interior tiles adjacent to the audited elevator entrances.
SILPH_FLOOR_LANDINGS = {
    178: (22, 5), 179: (22, 5), 180: (22, 5),
    181: (22, 5), 182: (22, 5), 183: (20, 5),
    184: (23, 5), 185: (22, 5), 186: (24, 5),
    187: (13, 5), 188: (13, 5),
}

def league_event_allowed(source_id, event_id):
    return source_id not in LEAGUE_EVENT_WHITELIST or (
        event_id in LEAGUE_EVENT_WHITELIST[source_id]
    )


def viridian_event_allowed(source_id, event_id):
    # Do not leak FRLG Gym plaques, global script page conditions, or its
    # original variable-controlled events into Decades.
    return source_id != 13 or event_id in VIRIDIAN_GYM_EVENTS


def cinnabar_event_allowed(source_id, event_id):
    if source_id in CINNABAR_EVENTS:
        return event_id in CINNABAR_EVENTS[source_id]
    return True


def saffron_event_allowed(source_id, event_id, event):
    if source_obstacle(event) == "cut" or source_sign_dialogue(event):
        return True
    if source_id in SAFFRON_STATIC_EVENTS:
        return event_id in SAFFRON_STATIC_EVENTS[source_id]
    if 178 <= source_id <= 188:
        name = text(event.attrs["@name"])
        return (event_id in TRAINERS.get(source_id, {}) or
                (source_id, event_id) in SILPH_EXTRAS or
                name.startswith(("Stairs ", "Elevator Door", "Warp Tile ", "Locked Door")))
    return True

def silph_locked_group(events, event_id):
    """Group only orthogonally adjacent locked-door event tiles."""
    doors = {eid: (ev.attrs["@x"], ev.attrs["@y"])
             for eid, ev in events.items()
             if text(ev.attrs["@name"]) == "Locked Door"}
    if event_id not in doors:
        raise ValueError(f"Missing audited Silph locked door {event_id}")
    seen, pending = {event_id}, [event_id]
    while pending:
        x, y = doors[pending.pop()]
        for other, (xx, yy) in doors.items():
            if other not in seen and abs(x - xx) + abs(y - yy) == 1:
                seen.add(other)
                pending.append(other)
    return sorted(seen)

SURGE_CANS = {4, 10, *range(22, 35)}
SURGE_LOCKS = {8, *range(11, 20)}

MART = 'pbPokemonMart([:POKEBALL, :POTION, :ANTIDOTE, :PARALYZEHEAL])'
VIRIDIAN_MART = "BlueKantoPilot.viridian_mart"
# The compiled script for source Map036/Event018 is also validated by
# verify_pilot.py. Keep a single canonical callback to avoid false failures
# when its event-id argument changes (e.g. one-shot item persistence).
KANTO_MOONSTONE_CALLBACK = 'BlueKantoPilot.pickup(:MOONSTONE, "KANTO_036_018", 18)'

# Discover *only* the two original Mt. Moon fossil item events. They must be
# grounded in a real FRLG event name or an explicit item-grant script; an NPC
# merely talking about fossils is never an item anchor.
FOSSIL_ITEM_SYMBOLS = ("HELIXFOSSIL", "DOMEFOSSIL")
FOSSIL_REWARD_SCRIPT = re.compile(
    r"(?i)\b(?:pbItemBall|pbReceiveItem|pbAddItem)\s*\(\s*:?(HELIXFOSSIL|DOMEFOSSIL)\b"
)


def source_mt_moon_fossil(event):
    name = re.sub(r"[^A-Z]", "", text(event.attrs["@name"]).upper())
    match = re.fullmatch(r"(?:ITEM)?(HELIXFOSSIL|DOMEFOSSIL)", name)
    candidates = {match.group(1)} if match else set()
    for page in event.attrs["@pages"]:
        for op in page.attrs["@list"]:
            params = op.attrs["@parameters"]
            if op.attrs["@code"] not in (111, 355, 655) or not params:
                continue
            for value in params:
                if not isinstance(value, (str, bytes)):
                    continue
                for item in FOSSIL_REWARD_SCRIPT.findall(text(value)):
                    candidates.add(item.upper())
    return next(iter(candidates)) if len(candidates) == 1 else None



def write_map(path, obj, classes=()):
    path.write_bytes(serialize(obj, classes))


def command(code, *params, indent=0):
    return RubyObject("RPG::EventCommand", {"@code": code, "@indent": indent, "@parameters": list(params)})

def npc_dialogue_calls(source_map, event_id, messages):
    """Safe native callbacks; FRLG text stays in pilot Data, never in script code."""
    return [
        command(355, f"BlueKantoPilot.npc_dialogue({source_map}, {event_id}, {index})".encode("ascii"))
        for index in range(len(messages))
    ] + [command(0)]



def extract_warps(event, mapping):
    for page in event.attrs["@pages"]:
        for op in page.attrs["@list"]:
            row = op.attrs
            if row["@code"] == 201:
                mode, map_id, x, y, direction, fade = row["@parameters"]
                if mode == 0 and map_id in mapping:
                    return command(201, mode, mapping[map_id], x, y, direction, fade)
    return None


def new_event(event, ops, trigger, character):
    clone = copy.deepcopy(event)
    page = clone.attrs["@pages"][0].attrs
    clone.attrs["@pages"] = clone.attrs["@pages"][:1]
    condition = page["@condition"].attrs
    for key in tuple(condition):
        if key.endswith("_valid"):
            condition[key] = False
    graphic = page["@graphic"].attrs
    graphic["@character_name"] = character
    if not character:
        graphic["@tile_id"] = 0
    page["@move_type"] = 0
    page["@move_route"] = RubyObject("RPG::MoveRoute", {
        "@repeat": False, "@skippable": True,
        "@list": [RubyObject("RPG::MoveCommand", {"@code": 0, "@parameters": []})],
    })
    page["@trigger"] = trigger
    page["@through"] = trigger == 1
    page["@direction_fix"] = trigger == 1
    page["@list"] = ops + [command(0)]
    return clone


def restore_route5_daycare_walkway(map_data, source_map):
    """One authored adaptation of the imported map, never the donor or tileset.

    Native K03-A job 140245780145 proves every north approach misses the
    doorstep, blocked by ledge tile 1212 at y=27. Open only the tile directly
    in front of source door [23,25]; leave all neighboring ledges untouched.
    """
    table = map_data.attrs["@data"]
    raw = table.data
    _, width, height, depth, count = struct.unpack_from("<5I", raw)
    if depth != 3 or width <= 26 or height <= 29 or count != width*height*depth:
        raise ValueError("K03-A unexpected Route 5 table")
    original = source_map.attrs["@data"].data
    if raw != original:
        raise ValueError("K03-A staged Route 5 differs from source before walkway")
    def cell(x,y,z):
        return x+width*(y+height*z)
    def stack(x,y):
        return tuple(struct.unpack_from("<H", raw,20+2*cell(x,y,z))[0]
                     for z in range(depth))
    if (stack(23,25) != (434,1954,0) or stack(23,26) != (442,0,0)
            or stack(23,28) != (385,0,0)
            or any(stack(x,27) != (385,1212,0) for x in (22,23,24))):
        raise ValueError("K03-A original door/ledge geometry changed")
    door = source_map.attrs["@events"].get(1)
    if not door or (door.attrs["@x"],door.attrs["@y"]) != (23,25):
        raise ValueError("K03-A source Day Care entrance changed")
    offset = 20+2*cell(23,27,1)
    updated = bytearray(raw)
    struct.pack_into("<H",updated,offset,0)
    table.data = bytes(updated)
    print("KANTO_K03A_DAYCARE_WALKWAY_ADAPTED:" + json.dumps({
        "source_map":56,"xy":[23,27],"layer":1,"before":1212,"after":0,
        "door":[23,25],"tiles_changed":1,"donor_unchanged":True}),flush=True)


VIRIDIAN_SPIN_TILES = {919: 4, 927: 6, 935: 8, 943: 2}


def add_viridian_spin_tiles(map_data, events):
    """Bind the four directional tiles on the pinned FRLG gym floor."""
    table = map_data.attrs["@data"].data
    _, width, height, depth, count = struct.unpack_from("<5I", table)
    cells = struct.unpack_from(f"<{count}H", table, 20)
    next_id = max(events) + 1
    for y in range(height):
        for x in range(width):
            tile_ids = (cells[x + width * (y + height * z)] for z in reversed(range(depth)))
            direction = next((VIRIDIAN_SPIN_TILES[tile] for tile in tile_ids
                              if tile in VIRIDIAN_SPIN_TILES), None)
            if direction is None:
                continue
            anchor = copy.deepcopy(events[11])
            anchor.attrs.update({"@id": next_id, "@x": x, "@y": y, "@name": b"Kanto Spin Tile"})
            events[next_id] = new_event(anchor, [
                command(355, f"BlueKantoPilot.viridian_spin({direction})".encode("ascii"))
            ], 1, b"")
            next_id += 1


def move_actor(event_id, *steps):
    # Through only for the duration of the authored cutscene.
    route = RubyObject("RPG::MoveRoute", {
        "@repeat": False, "@skippable": True,
        "@list": [RubyObject("RPG::MoveCommand", {"@code": step, "@parameters": []})
                  for step in (37, *steps, 38, 0)],
    })
    return command(209, event_id, route, indent=1)


def if_scene(condition, actions):
    return [command(111, 12, condition), *actions, command(0, indent=1), command(412)]


def oak_escort(event_id, lab):
    # Both northbound lanes use the same source path, with a one-tile offset.
    right = 1 if event_id == 11 else 2
    return if_scene(b"!BlueKantoPilot.starter", [
        command(355, b"BlueKantoPilot.oak_warning", indent=1),
        move_actor(-1, 16),
        command(355, b'BlueKantoPilot.show_approaching_oak(true)', indent=1),
        move_actor(12, *([4] * 5), *([3] * right), 4, 16),
        command(210, indent=1),
        command(355, b"BlueKantoPilot.oak_invitation", indent=1),
        move_actor(12, 1, *([2] * right), *([1] * 11), *([3] * 5), 19),
        move_actor(-1, 1, 1, *([2] * right), *([1] * 12), *([3] * 5), 19),
        command(210, indent=1),
        command(355, b'BlueKantoPilot.show_approaching_oak(false)', indent=1),
        command(201, 0, lab, 6, 12, 8, 0, indent=1),
    ])


def update_oak_lab(events, pallet, ball_sprite):
    """Install the lab scenes on a compiled or newly generated Pallet map."""
    def replace_event(event_id, operations, trigger=None):
        event = events[event_id]
        page = event.attrs["@pages"][0].attrs
        events[event_id] = new_event(
            event, operations, page["@trigger"] if trigger is None else trigger,
            page["@graphic"].attrs["@character_name"])
        return events[event_id]

    def hidden_page(event):
        page = copy.deepcopy(event.attrs["@pages"][0])
        page.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
        page.attrs["@graphic"].attrs.update({"@character_name": b"", "@tile_id": 0})
        page.attrs.update({"@trigger": 0, "@through": True, "@list": [command(0)]})
        event.attrs["@pages"].append(page)

    warp = extract_warps(events[1], {pallet: pallet})
    if warp is None:
        raise ValueError("Missing Oak laboratory exit")
    replace_event(1, [warp], 1)
    replace_event(14, [command(355, b"BlueKantoPilot.rival_hint")], 0)
    replace_event(15, [command(355, b"BlueKantoPilot.choose_starter")], 0)

    events.pop(17, None)  # Remove the old escort duplicate when patching an installed pilot.
    intro = copy.deepcopy(events[1])
    intro.attrs.update({"@id": 28, "@name": b"Kanto Lab Escort", "@x": 6, "@y": 12})
    intro = new_event(intro, if_scene(b"BlueKantoPilot.lab_escort_pending?", [
        command(355, b"BlueKantoPilot.position_lab_oak", indent=1),
        move_actor(15, *([4] * 8), 16),
        move_actor(-1, *([4] * 8), 16),
        command(210, indent=1),
        command(355, b"BlueKantoPilot.choose_starter", indent=1),
    ]) + [command(355, b"BlueKantoPilot.finish_lab_escort")], 3, b"")
    intro.attrs["@pages"][0].attrs["@through"] = True
    # Complete the autorun after the first visit to the entrance.
    intro.attrs["@pages"][0].attrs["@list"][-1:-1] = [command(123, b"A", 0)]
    hidden_page(intro)
    events[28] = intro

    for event_id, x, species in ((18, 8, "BULBASAUR"), (19, 9, "SQUIRTLE"), (20, 10, "CHARMANDER")):
        event = copy.deepcopy(events[15])
        event.attrs.update({"@id": event_id, "@name": f"Kanto Starter Ball {species}".encode(),
                            "@x": x, "@y": 4})
        event = new_event(event, [command(355, f"BlueKantoPilot.choose_starter_ball(:{species})".encode())],
                          0, ball_sprite)
        hidden_page(event)
        events[event_id] = event

    for x in (5, 6, 7):
        event_id = 30 + x
        trigger = copy.deepcopy(events[1])
        trigger.attrs.update({"@id": event_id, "@name": b"Kanto Rival Line", "@x": x, "@y": 8})
        right = x - 5
        events[event_id] = new_event(trigger, if_scene(b"BlueKantoPilot.rival_pending?", [
            move_actor(-1, 16),
            move_actor(14, *([3] * right), 1, 1, 1, 16),
            command(210, indent=1),
            command(355, b"BlueKantoPilot.rival", indent=1),
            move_actor(14, 4, 4, 4, *([2] * right), 16),
            command(210, indent=1),
        ]), 1, b"")


def route2_north_columns(source, city_width, route_width):
    """Read the REAL FRLG 10 <-> 18 connection, not an assumed tunnel warp.

    North/South connection offsets refer to positions along the shared edge.
    Coordinates must overlap in the two maps; fail closed on missing data.
    """
    raw = (source / "PBS/map_connections.txt").read_text(encoding="utf-8-sig")
    found = []
    for line in raw.splitlines():
        row = line.split("#", 1)[0].strip()
        if not row:
            continue
        parts = [part.strip() for part in row.split(",")]
        if len(parts) != 6:
            raise ValueError("Malformed FRLG map connection: " + row)
        a, a_side, a_offset, b, b_side, b_offset = parts
        a, b = int(a), int(b)
        if (a, b) == (10, 18):
            city_side, city_offset = a_side, int(a_offset)
            route_side, route_offset = b_side, int(b_offset)
        elif (a, b) == (18, 10):
            city_side, city_offset = b_side, int(b_offset)
            route_side, route_offset = a_side, int(a_offset)
        else:
            continue
        if (city_side, route_side) != ("North", "South"):
            raise ValueError("Viridian -> Route 2 is not a northern connection")
        first = max(0, city_offset - route_offset)
        last = min(city_width, route_width + city_offset - route_offset)
        if first >= last:
            raise ValueError("Viridian -> Route 2 source connection does not overlap")
        found.append(tuple(range(first, last)))
    if len(found) != 1:
        raise ValueError("Expected exactly one source connection Viridian -> Route 2")
    return found[0]


def viridian_route2_block_line(events, city_map):
    """The red screenshot line is level with Viridian's north house/old man.

    Anchor it to the real source Map010 north-house front door (event 2),
    NOT the connection's y=0 and NOT the Forest Gate. The house is east of
    the north/south footpath. Cover the entire five-tile corridor immediately
    west of its entrance. The line is a movement boundary, not spawned events:
    no overlapping source NPCs or invisible collision events can remain.
    """
    door = events.get(2)
    if door is None:
        raise ValueError("Missing original northern Viridian house doorway")
    width = city_map.attrs["@width"]
    height = city_map.attrs["@height"]
    door_x, door_y = door.attrs["@x"], door.attrs["@y"]
    row = door_y - 1   # red marker: one tile north of the house's entry tile
    first, last = door_x - 6, door_x - 1  # 5 columns, last exclusive
    if not (0 < row < height - 1 and 0 <= first < last <= width):
        raise ValueError("Viridian's internal north path is outside the source map")
    # The top connection is farther north; do not recreate the old y=0 gate.
    return row, first, last


def pewter_route3_east_rows(source, city_height, route_height):
    """Find the exact FRLG Pewter(25) <-> Route 3(32) east-west edge."""
    found = []
    lines = (source / "PBS/map_connections.txt").read_text(
        encoding="utf-8-sig").splitlines()
    for line in lines:
        row = line.split("#", 1)[0].strip()
        if not row:
            continue
        parts = [part.strip() for part in row.split(",")]
        if len(parts) != 6:
            raise ValueError("Malformed FRLG map connection: " + row)
        a, a_side, a_offset, b, b_side, b_offset = parts
        if (int(a), int(b)) == (25, 32):
            city_side, city_offset, route_side, route_offset = (
                a_side, int(a_offset), b_side, int(b_offset))
        elif (int(a), int(b)) == (32, 25):
            city_side, city_offset, route_side, route_offset = (
                b_side, int(b_offset), a_side, int(a_offset))
        else:
            continue
        if (city_side, route_side) != ("East", "West"):
            raise ValueError("Pewter -> Route 3 source is not an east-west edge")
        first = max(0, city_offset - route_offset)
        last = min(city_height, route_height + city_offset - route_offset)
        if first >= last:
            raise ValueError("Pewter -> Route 3 has no overlapping rows")
        found.append((first, last))
    if len(found) != 1:
        raise ValueError("Expected exactly one Pewter to Route 3 source connection")
    return found[0]


def install_pewter_route3_gate(source, target, mapping):
    """Native movement guard uses real source dimensions, never fake NPCs."""
    pewter = load(source / "Data/Map025.rxdata").attrs
    route = load(source / "Data/Map032.rxdata").attrs
    first, last = pewter_route3_east_rows(
        source, pewter["@height"], route["@height"])
    (target / "Data/blue-kanto-pewter-route3-gate.txt").write_text(
        f"{mapping[25]}|{pewter['@width']}|{first}|{last}\n", encoding="ascii")


def add_pewter_guard(selected, source_events):
    # Use Oak's aide at the native city's east exit.
    template = source_events[21]
    event = new_event(template, [command(355, b"BlueKantoPilot.pewter_route3_warning")],
                      0, b"NPC_HGSS_Gatehouse_Employee_Man")
    selected[21] = event


def add_pewter_running_shoes_mom(selected, source_events, source, target, actor):
    """Stage the real Pallet mother sprite for her one-time Running Shoes scene.

    An always-invisible, through event shares the east-exit area with the
    existing guard, without changing collision. Ruby displays the graphic
    only during the post-Brock handoff and hides it afterwards.
    """
    mother = load(source / "Data/Map007.rxdata").attrs["@events"].get(13)
    guard = source_events.get(21)
    if mother is None or guard is None:
        raise ValueError("Pallet mother / Pewter guard source events are missing")
    charset = actor(mother).decode("utf-8")
    if not charset.startswith("FRLG_Pilot_"):
        raise ValueError("Unexpected original Kanto mother sprite")
    event = new_event(mother, [], 0, b"")
    event.attrs.update({
        "@id": max(set(source_events) | set(selected)) + 1,
        "@name": b"Kanto Running Shoes Mom",
        "@x": guard.attrs["@x"],
        "@y": guard.attrs["@y"],
    })
    page = event.attrs["@pages"][0].attrs
    page["@through"] = True
    page["@graphic"].attrs["@character_name"] = b""
    page["@graphic"].attrs["@tile_id"] = 0
    selected[event.attrs["@id"]] = event
    (target / "Data/blue-kanto-pewter-mom-sprite.txt").write_text(
        charset + "\n", encoding="utf-8")


def make_viridian_parcel_intro(events):
    """One-time autorun, anchored to the real shopkeeper, never a fake NPC."""
    clerk = events[find_shopkeeper(events)]
    intro = copy.deepcopy(clerk)
    intro.attrs.update({
        "@id": max(events) + 1, "@name": b"Kanto Oak Parcel Intro",
        "@x": clerk.attrs["@x"], "@y": clerk.attrs["@y"],
    })
    intro = new_event(intro, [
        *if_scene(b"BlueKantoPilot.parcel_pickup_pending?", [
            command(355, b"BlueKantoPilot.viridian_parcel_call", indent=1),
            # Let the native game calculate a path from the REAL arrival tile
            # to an adjacent counter tile. Never walk through a shelf.
            command(355, f"BlueKantoPilot.walk_to_viridian_clerk({find_shopkeeper(events)})".encode(), indent=1),
            command(210, indent=1),
            command(355, b"BlueKantoPilot.receive_oak_parcel", indent=1),
        ]),
        command(123, b"A", 0),
    ], 3, b"")
    first_page = intro.attrs["@pages"][0].attrs
    first_page["@through"] = True
    closed = copy.deepcopy(intro.attrs["@pages"][0])
    closed.attrs["@condition"].attrs.update({
        "@self_switch_valid": True, "@self_switch_ch": b"A",
    })
    closed.attrs.update({
        "@trigger": 0, "@through": True, "@list": [command(0)],
    })
    intro.attrs["@pages"].append(closed)
    return intro


def find_shopkeeper(events):
    for event_id, event in events.items():
        for page in event.attrs["@pages"]:
            for op in page.attrs["@list"]:
                if op.attrs["@code"] == 355 and b"pbPokemonMart" in op.attrs["@parameters"][0]:
                    return event_id
    raise ValueError("The Viridian shopkeeper event was not found")


def install_events(source, target, mapping):
    trainer_specs = TRAINERS
    if 79 in mapping:
        from k03e_contract import TRAINERS as ROUTE11_TRAINERS
        trainer_specs = {**TRAINERS, 79: ROUTE11_TRAINERS}
    event_graphics = source / "Graphics/Characters"
    dest_graphics = target / "Graphics/Characters"

    def actor(event):
        raw = event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]
        name = text(raw)
        if not re.fullmatch(r"[\w .()\-]+", name):
            raise ValueError(f"Invalid actor graphic: {name!r}")
        src = event_graphics / (name + ".png")
        if not src.resolve().is_relative_to(event_graphics.resolve()):
            raise ValueError(f"Invalid actor graphic path: {name}")
        if not src.is_file():
            # An optional FRLG NPC may refer to a character sheet installed
            # by Blue but not shipped in the hash-pinned FRLG archive.
            # Reuse that exact sprite only when it really exists.
            local = dest_graphics / (name + ".png")
            if local.resolve().is_relative_to(dest_graphics.resolve()) and local.is_file():
                src = local
            else:
                raise MissingActorGraphic(f"Missing actor graphic: {name}")
        new_name = "FRLG_Pilot_" + name
        shutil.copyfile(src, dest_graphics / (new_name + ".png"))
        return new_name.encode("utf8")

    # This map is used to restore the automatic event for old pilot saves
    # that previously marked its self-switch before the parcel was collected.
    mart_events = load(source / "Data/Map012.rxdata").attrs["@events"]
    mart_intro_event_id = max(mart_events) + 1
    preview_only = set(json_file(KANTO).get("preview_only", []))
    catalogue_items = catalogue(target, "items")
    vermilion = None
    if {68,69,70,71} <= mapping.keys():
        from vermilion_interiors import inspect_source
        vermilion = inspect_source(source)
    if vermilion and not {"BIKEVOUCHER", "OLDROD"} <= catalogue_items:
        raise ValueError("K03-B native reward items absent")
    field_inventory, skipped_items, pending_review, missing_graphics = [], [], [], []
    npc_dialogues = []  # FRLG source text stays only in the locally built pilot.
    if preview_only - mapping.keys():
        raise ValueError("Preview-only map ID is missing from the source manifest")
    for original, destination in mapping.items():
        # Celadon: three maps; Fuchsia: five audited core maps (including
        # Safari Gate informational NPC) with adapted gameplay only.
        # All 53 remaining previews forbid any foreign event.
        # stage() already serializes a blank event table for every imported map.
        if original in preview_only:
            dest_file = target / "Data" / f"Map{destination:03}.rxdata"
            staged_map = load(dest_file)
            if staged_map.attrs["@events"]:
                raise ValueError(f"Phase 09-11 preview map {original} contains foreign events")
            continue
        events = load(source / "Data" / f"Map{original:03}.rxdata").attrs["@events"]
        dest_file = target / "Data" / f"Map{destination:03}.rxdata"
        map_data = load(dest_file)
        selected = {}
        script_events = {5: {9: "BlueRegionTravel.agent(true)"},
                          17: {3: f"BlueKantoPilot.league_route_gate({mapping[209]}, 14, 153, 1)"},
                          209: {
                              2: f"BlueKantoPilot.league_route_gate({mapping[211]}, 18, 25, 8)",
                              4: f"BlueKantoPilot.league_route_gate({mapping[212]}, 55, 17, 8)",
                          },
                          214: {1: f"BlueKantoPilot.league_route_gate({mapping[215]}, 11, 16, 8)"},
                          215: {1: MART,
                                3: f"BlueKantoPilot.league_begin({mapping[216]}, 6, 12)",
                                4: "BlueKantoPilot.heal",
                                14: "BlueKantoPilot.league_guide"},
                          220: {1: "BlueKantoPilot.league_champion_npc"},
                          221: {1: f"BlueKantoPilot.league_finalize({mapping[5]})",
                                2: "BlueKantoPilot.league_oak"},
                         10: {1: f"BlueKantoPilot.viridian_gym_gate({mapping[13]}, 17, 22)"},
                         13: {16: "BlueKantoPilot.viridian_gym_guide"},
                          7: {13: "BlueKantoPilot.mom"},
                          8: {8: "BlueKantoPilot.daisy"},
                          6: {15: "BlueKantoPilot.choose_starter", 14: "BlueKantoPilot.rival"},
                         11: {2: "BlueKantoPilot.heal"},
                         115: {2: "BlueKantoPilot.heal"},
                         145: {2: "BlueKantoPilot.heal"},
                          169: {2: "BlueKantoPilot.heal"},
                          170: {2: MART},
                          172: {1: "BlueKantoPilot.dojo_prize(:HITMONLEE, 1)",
                                2: "BlueKantoPilot.dojo_prize(:HITMONCHAN, 2)"},
                          182: {9: "BlueKantoPilot.silph_card_key"},
                          184: {43: "BlueKantoPilot.silph_rival"},
                          188: {18: "BlueKantoPilot.silph_president"},
                          189: {1: "BlueKantoPilot.silph_elevator",
                                2: "BlueKantoPilot.silph_elevator"},
                          199: {4: f"BlueKantoPilot.cinnabar_gym_gate({mapping[202]}, 25, 23)"},
                          200: {2: "BlueKantoPilot.heal"},
                          201: {2: MART},
                          208: {8: "BlueKantoPilot.mansion_secret_key"},
                         146: {2: MART},
                         152: {3: "BlueKantoPilot.safari_warden"},
                         153: {1: f"BlueKantoPilot.safari_admission({mapping[155]})",
                               3: f"BlueKantoPilot.safari_admission({mapping[155]})",
                               5: "BlueKantoPilot.safari_guide"},
                         161: {24: "BlueKantoPilot.safari_teeth(24)"},
                         163: {3: "BlueKantoPilot.safari_reward"},
                         39: {
                             15: "BlueKantoPilot.cerulean_rival",
                             32: "BlueKantoPilot.cerulean_rival",
                             34: "BlueKantoPilot.cerulean_rival",
                         },
                         53: {6: "BlueKantoPilot.nugget_bridge_rocket"},
                         55: {
                             3: "BlueKantoPilot.bill_request",
                             4: "BlueKantoPilot.bill_computer",
                             8: "BlueKantoPilot.bill_reward",
                         },
                         26: {2: "BlueKantoPilot.heal"},
                         34: {2: "BlueKantoPilot.heal"},
                         40: {2: "BlueKantoPilot.heal"},
                         36: {18: KANTO_MOONSTONE_CALLBACK},
                         58: {3: "BlueKantoPilot.daycare_menu"},
                         65: {2: "BlueKantoPilot.heal"},
                         64: {7: "BlueKantoPilot.ticketmaster"},
                         75: {22: "BlueKantoPilot.ss_anne_rival",
                              26: "BlueKantoPilot.ss_anne_rival",
                              27: "BlueKantoPilot.ss_anne_rival"},
                         76: {2: "BlueKantoPilot.captain"}}
        scripts = dict(script_events.get(original, {}))
        if original in (12, 27, 41, 66):
            scripts[find_shopkeeper(events)] = VIRIDIAN_MART if original == 12 else MART
        if original == 64:
            for event_id in (9, 29, 30):
                if event_id not in events:
                    raise ValueError(f"Missing Vermilion harbor gate {event_id}")
                scripts[event_id] = (
                    f"BlueKantoPilot.harbor_gate({mapping[72]}, 9, 7)"
                )
        # Source-based props at Mt. Moon B2F. Compiled callbacks do not run
        # the foreign FRLG quest or trust its global switches. Fresh imports
        # show the actual fossils; installed older maps use Miguel's fallback.
        fossil_anchors = {}
        if original == 38:
            for candidate_id, candidate in events.items():
                if candidate_id in trainer_specs.get(original, {}):
                    continue
                item = source_mt_moon_fossil(candidate)
                if item:
                    if item in fossil_anchors.values():
                        raise ValueError(f"Duplicate {item} fossil anchor in Map038")
                    fossil_anchors[candidate_id] = item
                    scripts[candidate_id] = (
                        f"BlueKantoPilot.choose_moon_fossil(:{item})"
                    )
        for event_id, spec in trainer_specs.get(original, {}).items():
            kind, name, *versions = spec
            version = versions[0] if versions else 0
            # Map/event identity prevents two NPCs with the same display name
            # from sharing their victory flag. Never key trainer progress by name.
            key = f"KANTO_{original:03d}_{event_id:03d}"
            arguments = f':BLUE_KANTO_{kind}, "{name}", "{key}"'
            arguments += f", {version}" if version else ""
            scripts[event_id] = f"BlueKantoPilot.battle({arguments})"
        for event_id, required in LEAGUE_BARRIER_GATES.get(original, {}).items():
            guard = (4 if original == 17 else event_id + 1)
            scripts[event_id] = f"BlueKantoPilot.league_badge_check({required}, {guard}, {event_id})"
        for guard_id, (required, barrier_id) in LEAGUE_BADGE_GATES.get(original, {}).items():
            scripts[guard_id] = f"BlueKantoPilot.league_badge_check({required}, {guard_id}, {barrier_id})"
        for floor, (eid, next_map, x, y) in LEAGUE_NEXT_ROOMS.items():
            if original == floor:
                stage = ("CHAMPION" if floor == 220 else
                         {216:"LORELEI",217:"BRUNO",218:"AGATHA",219:"LANCE"}[floor])
                scripts[eid] = f'BlueKantoPilot.league_advance("{stage}", {mapping[next_map]}, {x}, {y})'
        if original in LEAGUE_TRAINER_SPECS:
            eid, kind, name, stage, _ = LEAGUE_TRAINER_SPECS[original]
            script = (f'BlueKantoPilot.league_battle("{["LORELEI","BRUNO","AGATHA","LANCE","CHAMPION"][stage]}", '
                      f':BLUE_KANTO_{kind}, "{name}", {mapping[215]})')
            scripts[eid] = script
        if original == 213:
            scripts[15] = "BlueKantoPilot.victory_couple"
            scripts[16] = "BlueKantoPilot.victory_couple"
        if original == 202:
            for gym_id, group in CINNABAR_GYM_TRAINER_GROUPS.items():
                kind, name, *_ = TRAINERS[202][gym_id]
                key = f"KANTO_202_{gym_id:03d}"
                scripts[gym_id] = (
                    f'BlueKantoPilot.cinnabar_trainer(:BLUE_KANTO_{kind}, "{name}", '
                    f'"{key}", {group})'
                )
        if scripts.keys() - events.keys():
            raise ValueError(f"Missing event anchor in map {original}")
        for event_id, event in events.items():
            # Read-only signs and source-authored Cut trees are safe optional
            # objects on functional maps, including reviewed cities/interiors.
            # This does NOT affect any geometry-only preview region.
            passive_field = bool(source_sign_dialogue(event)) or (
                source_obstacle(event) == "cut")
            # Source Map058 exit and caretaker are adapted locally.
            # Do not execute its donor entrance movement/quest scripts.
            if original == 58 and event_id == 4:
                continue
            if original == 58 and event_id not in (1, 3) and not passive_field:
                continue
            if not saffron_event_allowed(original, event_id, event):
                continue
            if not cinnabar_event_allowed(original, event_id) and not passive_field:
                continue
            if not viridian_event_allowed(original, event_id) and not passive_field:
                continue
            if not league_event_allowed(original, event_id) and not passive_field:
                continue
            if vermilion and (original, event_id) in vermilion["rewards"]:
                item = vermilion["rewards"][(original,event_id)]
                selected[event_id] = new_event(event, [
                    command(355, f"BlueKantoPilot.vermilion_gift({original}, {event_id}, :{item})".encode("ascii"))
                ], 0, actor(event))
                continue
            # K02-C source Map039 events and interiors 043–048. Preserve
            # geometry, event IDs, and local transfer coordinates. No donor
            # global switches, mart script, or battle commands are executed.
            if 43 in mapping:
                if (original == 39 and event_id in (13,25,26,37,38)):
                    police = event_id in (13,25)
                    visible = event_id in (13,25,26)
                    # Ship native text in RXDATA itself. JoiPlay must never
                    # evaluate Ruby just to speak to either police actor.
                    if police:
                        message = ("A Equipe Rocket roubou esta casa. Estamos investigando."
                                   if event_id == 13 else
                                   "Pode passar. A investigação continua.")
                        ops = [command(101, message.encode("utf-8"))]
                    else:
                        ops = [command(355, b"BlueKantoPilot.cerulean_rocket")]
                    local = new_event(event, ops,
                                      0 if visible else 2, actor(event) if visible else b"")
                    page = local.attrs["@pages"][0]
                    blank = copy.deepcopy(page)
                    blank.attrs["@graphic"].attrs.update({"@character_name": b"", "@tile_id": 0})
                    blank.attrs.update({"@trigger": 0, "@through": True, "@list": [command(0)]})
                    if event_id == 25:
                        first, second = blank, page
                    else:
                        first, second = page, blank
                    second.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
                    local.attrs["@pages"] = [first,second]
                    selected[event_id] = local
                    continue
                if (original == 39 and event_id in (9,27)) or (original == 48 and event_id == 3):
                    warp = extract_warps(event, mapping)
                    if warp is None:
                        raise ValueError("Missing original guarded Cerulean transfer")
                    warp.attrs["@indent"] = 1
                    graphic = event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]
                    selected[event_id] = new_event(event, if_scene(b"BlueKantoPilot.cerulean_house_entry?", [warp]),
                                                   1, actor(event) if graphic else b"")
                    continue
                if (original,event_id) in ((43,1),(48,1)):
                    callback = "cerulean_bike_exchange" if original == 43 else "cerulean_house_owner"
                    selected[event_id] = new_event(event, [command(355, f"BlueKantoPilot.{callback}".encode())],
                                                   0, actor(event))
                    continue
                optional = {(44,1): "cerulean_badge_guide", (46,2): "cerulean_jynx_trade",
                            (46,5): "cerulean_wall_map", (47,4): "cerulean_wall_map"}
                callback = optional.get((original,event_id))
                if callback:
                    selected[event_id] = new_event(event, [command(355, f"BlueKantoPilot.{callback}".encode())],
                                                   0, actor(event) if (original,event_id) in ((44,1),(46,2)) else b"")
                    continue
                # Original furniture is read-only text, not a donor script.
                if (original, event_id) in CERULEAN_FURNITURE:
                    ops = source_cerulean_furniture(event, original, event_id)
                    literals = npc_literals(ops) if ops else []
                    if not literals:
                        raise ValueError(f"Missing or unsafe Cerulean furniture dialogue {original}/{event_id}")
                    npc_dialogues.append([original,event_id,literals])
                    selected[event_id] = new_event(event, npc_dialogue_calls(original,event_id,literals), 0, b"")
                    field_inventory.append({
                        "source_map": original, "map": destination, "event": event_id,
                        "x": event.attrs["@x"], "y": event.attrs["@y"],
                        "source_name": text(event.attrs["@name"]), "kind": "furniture_dialogue",
                    })
                    continue
            if original in LEAGUE_BARRIER_GATES and event_id in LEAGUE_BARRIER_GATES[original]:
                required = LEAGUE_BARRIER_GATES[original][event_id]
                guard = 4 if original == 17 else event_id + 1
                e = new_event(event, [
                    command(355, f"BlueKantoPilot.league_badge_check({required}, {guard}, {event_id})".encode())
                ], 2, b"")
                e.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(
                    event.attrs["@pages"][0].attrs["@graphic"])
                opened = copy.deepcopy(e.attrs["@pages"][0])
                cond = opened.attrs["@condition"].attrs
                cond["@self_switch_valid"] = True
                cond["@self_switch_ch"] = b"A"
                opened.attrs["@trigger"] = 0
                opened.attrs["@through"] = True
                opened.attrs["@graphic"].attrs["@tile_id"] = 0
                opened.attrs["@graphic"].attrs["@character_name"] = b""
                opened.attrs["@list"] = [command(0)]
                e.attrs["@pages"].append(opened)
                selected[event_id] = e
                continue
            if original in LEAGUE_BADGE_GATES and event_id in LEAGUE_BADGE_GATES[original]:
                required, barrier = LEAGUE_BADGE_GATES[original][event_id]
                e = new_event(event, [
                    command(355, f"BlueKantoPilot.league_badge_check({required}, {event_id}, {barrier})".encode())
                ], 0, actor(event))
                opened = copy.deepcopy(e.attrs["@pages"][0])
                cond = opened.attrs["@condition"].attrs
                cond["@self_switch_valid"] = True
                cond["@self_switch_ch"] = b"A"
                opened.attrs["@trigger"] = 0
                opened.attrs["@through"] = True
                opened.attrs["@list"] = [command(0)]
                e.attrs["@pages"].append(opened)
                selected[event_id] = e
                continue
            if original in VICTORY_ROAD_BARRIERS and event_id in VICTORY_ROAD_BARRIERS[original]:
                barrier_ids = list(VICTORY_ROAD_BARRIERS[original])
                e = new_event(event, [
                    command(355, f"BlueKantoPilot.victory_strength({barrier_ids})".encode())
                ], 0, b"")
                e.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(
                    event.attrs["@pages"][0].attrs["@graphic"])
                opened = copy.deepcopy(e.attrs["@pages"][0])
                cond = opened.attrs["@condition"].attrs
                cond["@self_switch_valid"] = True
                cond["@self_switch_ch"] = b"A"
                opened.attrs["@trigger"] = 0
                opened.attrs["@through"] = True
                opened.attrs["@graphic"].attrs["@tile_id"] = 0
                opened.attrs["@graphic"].attrs["@character_name"] = b""
                opened.attrs["@list"] = [command(0)]
                e.attrs["@pages"].append(opened)
                selected[event_id] = e
                continue
            if original in VICTORY_ROAD_BOULDERS and event_id in VICTORY_ROAD_BOULDERS[original]:
                barrier_ids = list(VICTORY_ROAD_BARRIERS[original])
                base = event.attrs["@pages"][0].attrs["@graphic"]
                ch = base.attrs["@character_name"]
                e = new_event(event, [
                    command(355, f"BlueKantoPilot.victory_strength({barrier_ids})".encode())
                ], 0, actor(event) if ch else b"")
                e.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(base)
                selected[event_id] = e
                continue

            if original == 202 and event_id in CINNABAR_DOOR_TO_GROUP:
                group = CINNABAR_DOOR_TO_GROUP[event_id]
                locked = new_event(event, [
                    command(355, f"BlueKantoPilot.cinnabar_door({group})".encode())
                ], 0, b"")
                locked.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(
                    event.attrs["@pages"][0].attrs["@graphic"])
                opened = copy.deepcopy(locked.attrs["@pages"][0])
                cond = opened.attrs["@condition"].attrs
                cond["@self_switch_valid"] = True
                cond["@self_switch_ch"] = b"A"
                opened.attrs["@through"] = True
                opened.attrs["@graphic"].attrs["@tile_id"] = 0
                opened.attrs["@graphic"].attrs["@character_name"] = b""
                opened.attrs["@list"] = [command(0)]
                locked.attrs["@pages"].append(opened)
                selected[event_id] = locked
                continue
            if original == 202 and event_id in CINNABAR_GYM_QUIZZES:
                group = CINNABAR_GYM_QUIZZES[event_id]
                quiz = new_event(event, [
                    command(355, f"BlueKantoPilot.cinnabar_quiz({group})".encode())
                ], 0, b"")
                quiz.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(
                    event.attrs["@pages"][0].attrs["@graphic"])
                selected[event_id] = quiz
                continue
            if original in MANSION_DOORS and event_id in MANSION_DOORS[original]:
                door_list = list(MANSION_DOORS[original])
                door = new_event(event, [
                    command(355, f"BlueKantoPilot.mansion_door({original}, {door_list})".encode())
                ], 0, b"")
                door.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(
                    event.attrs["@pages"][0].attrs["@graphic"])
                opened = copy.deepcopy(door.attrs["@pages"][0])
                cond = opened.attrs["@condition"].attrs
                cond["@self_switch_valid"] = True
                cond["@self_switch_ch"] = b"A"
                opened.attrs["@graphic"].attrs["@tile_id"] = 0
                opened.attrs["@graphic"].attrs["@character_name"] = b""
                opened.attrs["@through"] = True
                opened.attrs["@list"] = [command(0)]
                door.attrs["@pages"].append(opened)
                selected[event_id] = door
                continue
            if original in MANSION_STATUES and event_id in MANSION_STATUES[original]:
                door_list = list(MANSION_DOORS[original])
                statue = new_event(event, [
                    command(355, f"BlueKantoPilot.mansion_switch({original}, {door_list})".encode())
                ], 0, b"")
                statue.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(
                    event.attrs["@pages"][0].attrs["@graphic"])
                selected[event_id] = statue
                continue
            # Phase 09 selective import: only audited doors, healing, and
            # gym battles. Do not leak Celadon NPCs, items, Rocket, stores,
            # Cut trees, elevators or untranslated foreign story events.
            if original == 114 and event_id not in (3, 20) and not (
                    source_obstacle(event) == "cut" or source_sign_dialogue(event)):
                continue
            if original == 115 and event_id not in (1, 2) and not passive_field:
                continue
            if original == 124 and event_id not in (1, 5, 7, 42, 43, 44, 45, 46, 47) and not passive_field:
                continue
            # Phase 10: audited Fuchsia doors, facilities and local Safari callbacks.
            if original == 144 and event_id not in (5, 17, 18, 22, 24) and not (
                    source_obstacle(event) == "cut" or source_sign_dialogue(event)):
                continue
            if original == 145 and event_id not in (1, 2) and not passive_field:
                continue
            if original == 146 and event_id not in (1, 2) and not passive_field:
                continue
            if original == 147 and event_id not in (3, 4, 5, 6, 7, 8, 9, 11) and not passive_field:
                continue
            if original == 152 and event_id not in (1, 3) and not passive_field:
                continue
            if original == 153 and event_id not in (1, 2, 3, 5) and not passive_field:
                continue
            if 179 <= original <= 188 and text(event.attrs["@name"]) == "Locked Door":
                peers = silph_locked_group(events, event_id)
                expr = f"BlueKantoPilot.silph_door({peers})"
                door = new_event(event, [command(355, expr.encode())], 0, b"")
                opened = copy.deepcopy(door.attrs["@pages"][0])
                cond = opened.attrs["@condition"].attrs
                cond["@self_switch_valid"] = True
                cond["@self_switch_ch"] = b"A"
                opened.attrs["@through"] = True
                opened.attrs["@list"] = [command(0)]
                door.attrs["@pages"].append(opened)
                selected[event_id] = door
                continue
            if original == 67 and event_id in (SURGE_CANS | SURGE_LOCKS):
                # The foreign gym's puzzle depends on game-wide switches.
                # Translate each trash can to a single audited callback, and
                # each barrier to a local self-switch-driven two-page event.
                is_can = event_id in SURGE_CANS
                script = (f"BlueKantoPilot.surge_can({event_id})" if is_can
                          else "BlueKantoPilot.surge_gate")
                original_graphic = event.attrs["@pages"][0].attrs["@graphic"]
                graphic_name = original_graphic.attrs["@character_name"]
                character = actor(event) if graphic_name else b""
                replacement = new_event(event, [command(355, script.encode())], 0, character)
                if not graphic_name:
                    replacement.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(original_graphic)
                if not is_can:
                    opened = copy.deepcopy(replacement.attrs["@pages"][0])
                    c = opened.attrs["@condition"].attrs
                    c["@self_switch_valid"] = True
                    c["@self_switch_ch"] = b"A"
                    g = opened.attrs["@graphic"].attrs
                    g["@tile_id"] = 0
                    g["@character_name"] = b""
                    opened.attrs["@through"] = True
                    opened.attrs["@list"] = [command(0)]
                    replacement.attrs["@pages"].append(opened)
                selected[event_id] = replacement
                continue
            if original == 55 and event_id == 5:
                # The source event is an inaccessible teleporter-stage actor;
                # the reachable Bill actor is Event008 at (7,6).
                continue
            if original == 75 and event_id == 23:
                # Original rival actor: no foreign scripted movement or switches.
                graphic = event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]
                scene = new_event(event, [command(355, b"BlueKantoPilot.ss_anne_rival")],
                                  0, actor(event) if graphic else b"")
                scene.attrs["@pages"][0].attrs["@through"] = True
                done = copy.deepcopy(scene.attrs["@pages"][0])
                done.attrs["@condition"].attrs.update({
                    "@self_switch_valid": True, "@self_switch_ch": b"A"})
                done.attrs["@graphic"].attrs.update({"@character_name": b"", "@tile_id": 0})
                done.attrs.update({"@through": True, "@list": [command(0)]})
                scene.attrs["@pages"].append(done)
                selected[event_id] = scene
                continue
            if event_id in scripts:
                if original == 75 and event_id in (22, 26, 27):
                    if (event.attrs["@x"], event.attrs["@y"]) != ({22:31,26:32,27:33}[event_id],20):
                        raise ValueError("K03-C source rival trigger moved")
                    scene = new_event(event, [command(355, b"BlueKantoPilot.ss_anne_rival")], 1, b"")
                    done = copy.deepcopy(scene.attrs["@pages"][0])
                    done.attrs["@condition"].attrs.update({
                        "@self_switch_valid": True, "@self_switch_ch": b"A"})
                    done.attrs.update({"@trigger": 0, "@through": True, "@list": [command(0)]})
                    scene.attrs["@pages"].append(done)
                    selected[event_id] = scene
                    continue
                if original == 39 and event_id in (15, 32, 34):
                    # Three source-verified triggers across the north bridge:
                    # never execute the source's switches 76/81/86 or Ruby.
                    scene = new_event(event, [
                        command(355, b"BlueKantoPilot.cerulean_rival"),
                    ], 2, b"")
                    done = copy.deepcopy(scene.attrs["@pages"][0])
                    done.attrs["@condition"].attrs.update({
                        "@self_switch_valid": True, "@self_switch_ch": b"A"
                    })
                    done.attrs.update({"@trigger": 0, "@through": True,
                                       "@list": [command(0)]})
                    scene.attrs["@pages"].append(done)
                    selected[event_id] = scene
                    continue
                if original == 53 and event_id == 6:
                    rocket = new_event(event, [
                        command(355, b"BlueKantoPilot.nugget_bridge_rocket")
                    ], 2, actor(event))
                    done = copy.deepcopy(rocket.attrs["@pages"][0])
                    done.attrs["@condition"].attrs.update({
                        "@self_switch_valid": True, "@self_switch_ch": b"A"
                    })
                    done.attrs.update({"@trigger": 0,
                                       "@list": [command(0)]})
                    rocket.attrs["@pages"].append(done)
                    selected[event_id] = rocket
                    continue
                if original == 55 and event_id in (3, 4, 8):
                    # Bill is a regional quest, not source switch 87. The
                    # replacement sprite is visible only after using the PC.
                    screen = new_event(event, [
                        command(355, scripts[event_id].encode("ascii"))
                    ], 0, actor(event) if event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"] else b"")
                    if event_id in (3, 8):
                        second = copy.deepcopy(screen.attrs["@pages"][0])
                        second.attrs["@condition"].attrs.update({
                            "@self_switch_valid": True, "@self_switch_ch": b"A"
                        })
                        if event_id == 3:
                            second.attrs["@graphic"].attrs.update({
                                "@character_name": b"", "@tile_id": 0
                            })
                            second.attrs.update({"@through": True,
                                                 "@list": [command(0)]})
                            screen.attrs["@pages"].append(second)
                        else:
                            # Bill's normal appearance at (7,6) is the
                            # source-verified front-of-room post-quest NPC.
                            # It appears only after the PC restores Bill.
                            screen.attrs["@pages"] = [second]
                    selected[event_id] = screen
                    continue
                if original == 38 and event_id in fossil_anchors:
                    # Keep the native fossil icon/tile, original coordinates,
                    # EventID and page interaction, not an item-ball pickup.
                    item = fossil_anchors[event_id]
                    original_graphic = event.attrs["@pages"][0].attrs["@graphic"]
                    filename = original_graphic.attrs["@character_name"]
                    prop = new_event(
                        event, [command(355, scripts[event_id].encode("ascii"))],
                        0, actor(event) if filename else b"")
                    prop.attrs["@name"] = f"Kanto {'Helix' if item == 'HELIXFOSSIL' else 'Dome'} Fossil".encode("ascii")
                    if not filename:
                        prop.attrs["@pages"][0].attrs["@graphic"] = copy.deepcopy(original_graphic)
                    prop.attrs["@pages"][0].attrs["@through"] = False
                    prop.attrs["@pages"][0].attrs["@direction_fix"] = True
                    hidden = copy.deepcopy(prop.attrs["@pages"][0])
                    hidden.attrs["@condition"].attrs.update({
                        "@self_switch_valid": True, "@self_switch_ch": b"A",
                    })
                    hidden.attrs["@graphic"].attrs.update({
                        "@character_name": b"", "@tile_id": 0,
                    })
                    hidden.attrs.update({"@through": True, "@list": [command(0)]})
                    prop.attrs["@pages"].append(hidden)
                    selected[event_id] = prop
                    continue
                floor_trigger = ((original == 64 and event_id in (9, 29, 30)) or
                                 (original == 153 and event_id == 3) or
                                 (original == 189 and event_id == 1) or
                                 (original == 199 and event_id == 4) or
                                 (original == 17 and event_id == 3) or
                                 (original == 209 and event_id in (2,4)) or
                                 (original == 214 and event_id == 1) or
                                 (original == 215 and event_id == 3) or
                                 (original in LEAGUE_NEXT_ROOMS and
                                  event_id == LEAGUE_NEXT_ROOMS[original][0]) or
                                 (original == 220 and event_id == 6) or
                                 (original == 221 and event_id == 1))
                if event_id in trainer_specs.get(original, {}):
                    kind, trainer_name, *_ = trainer_specs[original][event_id]
                    key = f"KANTO_{original:03d}_{event_id:03d}"
                    # Essentials 21.1 only triggers a Trainer(n) line of sight
                    # when the active RPG Event page uses Event Touch (2).
                    # Preserve Trainer(n)/Sight(n) from the audited FRLG event name;
                    # gym leaders/NPCs without Trainer(n) stay Action Button.
                    source_name = text(event.attrs["@name"])
                    sight = re.search(r"(?i)(?:trainer|sight)\((\d+)\)", source_name)
                    auto = (bool(sight) and
                            event.attrs["@pages"][0].attrs["@trigger"] == 2 and
                            not kind.startswith("LEADER"))
                    ops = []
                    if original == 42 and event_id in (11, 16):
                        # Source Map042's two trainers (Luis/Diana) use one
                        # JoiPlay-safe native wrapper. Optional alert errors
                        # cannot abort the event before TrainerBattle.start,
                        # and losses/errors never set self-switch A.
                        wrapper = (f'BlueKantoPilot.cerulean_gym_trainer('
                                   f':BLUE_KANTO_{kind}, "{trainer_name}", '
                                   f'"{key}", {event_id})')
                        ops.append(command(355, wrapper.encode("ascii")))
                    else:
                        if auto:
                            ops.append(command(355, f"pbTrainerIntro(:BLUE_KANTO_{kind})".encode()))
                            ops.append(command(355, b"pbNoticePlayer(get_self)"))
                        ops.append(command(355, scripts[event_id].encode()))
                        ops.append(command(355,
                            f'BlueKantoPilot.sync_trainer_event("{key}", "{trainer_name}", {event_id})'.encode()))
                        if auto:
                            ops.append(command(355, b"pbTrainerEnd"))
                    trainer = new_event(event, ops, 2 if auto else 0, actor(event))
                    # Self Switch A is set ONLY after a true battle victory or
                    # recognition of the old pre-ID save flag. The second page
                    # keeps the trainer visible but disables the sight trigger.
                    after_win = copy.deepcopy(trainer.attrs["@pages"][0])
                    condition = after_win.attrs["@condition"].attrs
                    condition["@self_switch_valid"] = True
                    condition["@self_switch_ch"] = b"A"
                    after_win.attrs["@trigger"] = 0
                    after_win.attrs["@through"] = False
                    after_win.attrs["@direction_fix"] = False
                    after_win.attrs["@list"] = [
                        command(355, f'BlueKantoPilot.trainer_repeat("{trainer_name}", :BLUE_KANTO_{kind})'.encode()),
                        command(0)]
                    trainer.attrs["@pages"].append(after_win)
                    selected[event_id] = trainer
                else:
                    scripted = new_event(
                        event, [command(355, scripts[event_id].encode())],
                        1 if floor_trigger else 0,
                        b"" if (floor_trigger or
                                not event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"])
                        else actor(event))
                    if (original, event_id) in {(36, 18), (182, 9), (172, 1), (172, 2), (208, 8), (161, 24)}:
                        # A one-time Card Key/Dojo prize no longer appears
                        # after the region-local reward has been recorded.
                        collected = copy.deepcopy(scripted.attrs["@pages"][0])
                        condition = collected.attrs["@condition"].attrs
                        condition["@self_switch_valid"] = True
                        condition["@self_switch_ch"] = b"A"
                        graphic = collected.attrs["@graphic"].attrs
                        graphic["@character_name"] = b""
                        graphic["@tile_id"] = 0
                        collected.attrs["@through"] = True
                        collected.attrs["@list"] = [command(0)]
                        scripted.attrs["@pages"].append(collected)
                    if original == 5 and event_id == 9:
                        scripted.attrs["@name"] = b"Agente Regional"
                    if original == 17 and event_id == 3:
                        scripted.attrs["@pages"][0].attrs["@trigger"] = 1
                    if original == 10 and event_id == 1:
                        # FRLG Map010/1 has a foreign global-switch second
                        # page. Replace that gate with our guarded transfer,
                        # preserving the visible doors6 sprite on Player Touch.
                        local_page = scripted.attrs["@pages"][0].attrs
                        local_page["@trigger"] = 1
                        local_page["@through"] = True
                        local_page["@direction_fix"] = True
                    selected[event_id] = scripted
                continue
            if original == 5 and event_id in (11, 13):
                selected[event_id] = new_event(event, oak_escort(event_id, mapping[6]), 1, b"")
                continue
            if original == 5 and event_id == 12:
                oak = new_event(event, [], 0, actor(event))
                condition = oak.attrs["@pages"][0].attrs["@condition"].attrs
                condition["@self_switch_valid"] = True
                condition["@self_switch_ch"] = b"A"
                selected[event_id] = oak
                continue
            if original == 6 and event_id == 1:
                warp = extract_warps(event, mapping)
                if warp is None:
                    raise ValueError("Missing Oak laboratory exit")
                selected[event_id] = new_event(event, [warp], 1, b"")
                continue
            if original == 7 and event_id == 4:
                warp = extract_warps(event, mapping)
                if warp is None:
                    raise ValueError("Missing Pallet bedroom staircase")
                arrival = if_scene(b"!BlueKantoPilot.met_mom?", [
                    move_actor(13, 3, 4, 4, 18),
                    command(210, indent=1),
                    command(355, b"BlueKantoPilot.meet_mom", indent=1),
                    move_actor(13, 1, 1, 2, 17),
                    command(210, indent=1),
                ])
                selected[event_id] = new_event(event, [warp, *arrival], 1, b"")
                continue
            # Fill the previously empty overworld with events grounded in
            # the real FRLG EventID and coordinates, not guessed item spots.
            # The reviewed story adapters above always take precedence.
            field, missing_graphic = safely_adapt_source_field_event(
                event, original, event_id, catalogue_items,
                actor, new_event, command, if_scene)
            if missing_graphic:
                # Source art missing is common in optional vanilla NPCs.
                # Omit ONLY this optional event, never terminate Testar Kanto.
                # The report permits a later sprite mapping with no guessing.
                missing_graphics.append({
                    "source_map": original, "map": destination,
                    "event": event_id, "x": event.attrs["@x"],
                    "y": event.attrs["@y"], "source_name": text(event.attrs["@name"]),
                    "graphic": text(event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]),
                    "reason": missing_graphic,
                })
                print(f"[KANTO] NPC/item opcional nao importado: mapa {original}, "
                      f"evento {event_id}: {missing_graphic}", flush=True)
            if field:
                adapted, detail = field
                if detail["kind"] in ("npc_dialogue", "sign_dialogue"):
                    # RPG Maker 101/401 and script-generated text can bypass
                    # _INTL/getFromMapHash hooks. Dispatch these *already audited*
                    # passive NPCs to an explicit, locale-aware callback at talk
                    # time. No source Ruby is executed or copied.
                    literal_commands = (source_sign_dialogue(event)
                                        if detail["kind"] == "sign_dialogue"
                                        else source_npc_dialogue(event))
                    literals = npc_literals(literal_commands) if literal_commands else []
                    if literals:
                        npc_dialogues.append([original, event_id, literals])
                        adapted.attrs["@pages"][0].attrs["@list"] = npc_dialogue_calls(
                            original, event_id, literals)
                selected[event_id] = adapted
                field_inventory.append({
                    "source_map": original, "map": destination, "event": event_id,
                    "x": event.attrs["@x"], "y": event.attrs["@y"],
                    "source_name": text(event.attrs["@name"]), **detail,
                })
                continue
            item_candidate = source_item_ball(event)
            if item_candidate and item_candidate[0] not in catalogue_items:
                skipped_items.append({
                    "source_map": original, "event": event_id,
                    "item": item_candidate[0], "reason": "missing Blue item ID",
                })
            warp = extract_warps(event, mapping)
            if warp:
                name = text(event.attrs["@name"])
                # Every source-confirmed ordinary map transfer is Player
                # Touch, including visible house doors in Pewter/Viridian.
                # Locked/scripted puzzle doors were handled earlier and retain
                # their authored interaction requirements.
                graphic = event.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"]
                character = actor(event) if graphic else b""
                trigger = 1
                # Viridian City is the TRUE story gate. The Forest buildings
                # retain their original transfers, without extra tunnel locks.
                operations = [warp]
                if (original, event_id) == (72, 2):
                    warp.attrs["@indent"] = 1
                    operations = if_scene(b"BlueKantoPilot.ss_anne_boarding_allowed?", [warp])
                if (original, event_id) == (75, 15):
                    warp.attrs["@indent"] = 1
                    operations = if_scene(b"BlueKantoPilot.ss_anne_captain_entry?", [warp])
                if original == 10 and warp.attrs["@parameters"][1] == mapping[12]:
                    operations = [
                        command(355, f"BlueKantoPilot.prepare_viridian_mart_visit({mapping[12]}, {mart_intro_event_id})".encode()),
                        warp,
                    ]
                selected[event_id] = new_event(event, operations, trigger, character)
        if original == 56 and 58 in mapping:
            restore_route5_daycare_walkway(map_data, load(source / "Data" / "Map056.rxdata"))
        if original == 13:
            add_viridian_spin_tiles(map_data, selected)
        if original == 209:
            # The source relies on its scripted guard move route. In this
            # pilot the gate stays fixed, so return to the south of it.
            commands = selected[1].attrs["@pages"][0].attrs["@list"]
            exit_warp = next(op for op in commands if op.attrs["@code"] == 201)
            exit_warp.attrs["@parameters"][3:5] = [3, 2]
        if original == 25:
            add_pewter_guard(selected, events)
            add_pewter_running_shoes_mom(selected, events, source, target, actor)
        if original == 10:
            # Keep Route 2's connected map untouched. Store the internal
            # threshold anchored to source north-house door event 2 instead.
            row, first, last = viridian_route2_block_line(events, map_data)
            (target / "Data/blue-kanto-viridian-route2-line.txt").write_text(
                f"{destination}|{row}|{first}|{last}\n", encoding="ascii"
            )
        if original == 12:
            intro = make_viridian_parcel_intro(events)
            if intro.attrs["@id"] in selected:
                raise ValueError("Oak parcel intro conflicts with an existing event")
            selected[intro.attrs["@id"]] = intro
        if original == 7:
            profile = new_event(events[4], [
                command(355, b"BlueKantoPilot.choose_profile"),
                command(123, b"A", 0),
            ], 3, b"")
            profile_id = max(events) + 1
            profile.attrs.update({"@id": profile_id, "@name": b"Kanto Player Profile"})
            closed = copy.deepcopy(profile.attrs["@pages"][0])
            closed.attrs["@condition"].attrs.update({"@self_switch_valid": True, "@self_switch_ch": b"A"})
            closed.attrs.update({"@trigger": 0, "@through": True, "@list": [command(0)]})
            profile.attrs["@pages"][0].attrs["@through"] = True
            profile.attrs["@pages"].append(closed)
            selected[profile_id] = profile
        if original == 6:
            update_oak_lab(selected, mapping[5], actor(events[18]))
        # Inventory of source events not restored in this phase. Save only
        # labels/positions, not potentially unsafe source Ruby scripts.
        for pending_id, pending in events.items():
            if pending_id in selected:
                continue
            pages = pending.attrs["@pages"]
            visible = any(pg.attrs["@graphic"].attrs["@character_name"] or
                          pg.attrs["@graphic"].attrs["@tile_id"]
                          for pg in pages)
            label = text(pending.attrs["@name"])
            if visible or any(token in label.lower() for token in
                              ("item:", "smashrock", "strengthboulder", "trainer")):
                pending_review.append({
                    "source_map": original, "event": pending_id,
                    "x": pending.attrs["@x"], "y": pending.attrs["@y"],
                    "source_name": label,
                    "reason": "requires quest/NPC/field event review",
                })
        # Later authored story adapters may replace a passive source NPC.
        # Keep only runtime translations whose exact native callbacks survive
        # in the final serialized map. Never override the authored scene.
        active_bridges = set()
        for native_id, native_event in selected.items():
            for op in native_event.attrs["@pages"][0].attrs["@list"]:
                if (op.attrs["@code"] == 355 and op.attrs["@parameters"] and
                        text(op.attrs["@parameters"][0]).startswith(
                            f"BlueKantoPilot.npc_dialogue({original}, {native_id},")):
                    active_bridges.add(native_id)
                    break
        npc_dialogues = [
            entry for entry in npc_dialogues
            if entry[0] != original or entry[1] in active_bridges
        ]
        map_data.attrs["@events"] = selected
        write_map(dest_file, map_data, EVENT_CLASSES)
    # Native Ruby Marshal table: only the pilot receives original, audited
    # dialogue. Avoid injecting source text into Ruby script literals or Git.
    (target / "Data/blue-kanto-npc-dialogues.dat").write_bytes(
        dumps_simple(npc_dialogues)
    )
    # The generated report is reproducible for the same audited source and
    # lets testers identify exactly which field events were really installed.
    (target / "Data/blue-kanto-field-events.json").write_text(
        json.dumps({
            "schema": 1, "imported": field_inventory,
            "skipped_items": skipped_items,
            "pending_review": pending_review,
            "missing_graphics": missing_graphics,
            "preview_maps_untouched": sorted(preview_only),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def copy_game(game, target):
    for name in ("Audio", "Data", "Fonts", "Graphics", "PBS", "Plugins"):
        def ignore(folder, names):
            return [item for item in names if item.startswith("blue-") and item != "blue-trainer-album.dat"]
        shutil.copytree(game / name, target / name, ignore=ignore)
    for path in game.iterdir():
        if path.is_file() and (path.suffix.lower() == ".dll" or path.name in {
                "Game.exe", "Game.ini", "mkxp.json", "preload.rb", "soundfont.sf2", "Credits.txt"}):
            shutil.copyfile(path, target / path.name)


def cerulean_voucher_event_witness(source):
    """Read the pinned original shop event; never run donor Ruby."""
    path = source / "Data/Map043.rxdata"
    if not path.is_file():
        return False
    event = load(path).attrs["@events"].get(1)
    if event is None:
        return False
    ev = event.attrs
    if (text(ev["@name"]) != "Bike Shop Owner" or
            (ev["@x"], ev["@y"]) != (9, 3) or not ev["@pages"]):
        return False
    ops = [(op.attrs["@code"], op.attrs.get("@indent", 0),
            tuple(text(v) for v in op.attrs["@parameters"]))
           for op in ev["@pages"][0].attrs["@list"]]
    required = [(111, 0, ("12", "$bag.has?(:BIKEVOUCHER)")),
                (355, 1, ("$bag.remove(:BIKEVOUCHER)",)),
                (355, 1, ("pbReceiveItem(:BICYCLE)",))]
    if not all(ops.count(op) == 1 for op in required):
        return False
    return [ops.index(op) for op in required] == sorted(ops.index(op) for op in required)


def install_cerulean_wall_map(source, target):
    """Verify donor atlas privately; distribute only an original Blue schematic."""
    candidates = []
    atlas_pbs = [path for path in sorted((source / "PBS").glob("*.txt"))
                 if re.fullmatch(r"(?:town_map|townmap)(?:_[^/]+)?\.txt", path.name, re.I)]
    for pbs in atlas_pbs:
        for key, rows in read_blocks(pbs).items():
            fields = {k.strip(): v.split("#", 1)[0].strip() for row in rows
                      for k, sep, v in [row.partition("=")] if sep}
            if fields.get("Name", "").casefold() in ("kanto", "kanto region"):
                candidates.append((key, fields.get("Filename", "")))
    if len(candidates) != 1:
        raise ValueError(f"K02-C expected one source Kanto atlas, got {candidates!r}; "
                         f"PBS files={[path.name for path in atlas_pbs]!r}")
    region, filename = candidates[0]
    filename = filename.strip('"')
    if filename and not Path(filename).suffix:
        filename += ".png"
    if not re.fullmatch(r"[\w .()\-]+\.png", filename, re.I):
        raise ValueError("K02-C invalid original Kanto atlas filename")
    graphics = source / "Graphics"
    # Prefer the standard Essentials location, then its known plugin layout.
    choices = [graphics / "UI/Town Map" / filename,
               graphics / "UI/Town Map/Regions" / filename,
               graphics / "Pictures" / filename]
    found = [path for path in choices if path.is_file() and not path.is_symlink()
             and path.resolve().is_relative_to(graphics.resolve())]
    if not found or any(path.read_bytes() != found[0].read_bytes() for path in found):
        raise ValueError("K02-C missing or ambiguous original Kanto atlas art")
    image = found[0].read_bytes()
    if hashlib.sha256(image).hexdigest() != "d896124bf9f711cf408484e1e4f51056a6f42d72e007b13ab041123bff75dbd5":
        raise ValueError("K02-C original Kanto atlas SHA-256 differs")
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image) < 24:
        raise ValueError("K02-C invalid Kanto atlas PNG")
    destination = target / "Plugins/ZZZZZ Blue Kanto Pilot/KantoWallMap.png"
    destination.parent.mkdir(parents=True, exist_ok=True)
    authored = render_wall_atlas()
    if authored == image:
        raise ValueError("K02-C donor atlas cannot be distributed")
    destination.write_bytes(authored)
    print("KANTO_K02C_WALL_MAP_SOURCE:" + json.dumps({
        "region": region, "source": found[0].relative_to(source).as_posix(),
        "sha256": hashlib.sha256(image).hexdigest(), "private_reference_only": True}), flush=True)
    print("KANTO_K02C_WALL_MAP_DELIVERY:" + json.dumps({
        "kind": "blue_authored_schematic_v1", "donor_pixels": False,
        "sha256": hashlib.sha256(authored).hexdigest()}), flush=True)


def install_cerulean_items(source, target):
    """Supply missing native bike IDs; reconstruct a witnessed missing voucher.

    Never replace base item definitions, import unrelated donor items or
    duplicate an existing Kanto overlay when rebuilding a legacy install.
    The regional travel system already vaults KeyItem/HM records.
    """
    pbs = target / "PBS"
    output = pbs / "items_kanto.txt"
    required = {"BIKEVOUCHER", "BICYCLE"}
    existing = {}
    for path in sorted(pbs.glob("items*.txt")):
        if path == output:
            continue
        for key, rows in read_blocks(path, required).items():
            if key in existing:
                raise ValueError(f"Duplicate native Cerulean item {key}")
            existing[key] = rows
    missing = required - existing.keys()
    donor = {}
    for path in sorted((source / "PBS").glob("items*.txt")):
        for key, rows in read_blocks(path, missing).items():
            if key in donor:
                raise ValueError(f"Duplicate donor Cerulean item {key}")
            donor[key] = rows
    # The pinned FRLG event consumes BIKEVOUCHER, but its PBS omits the
    # definition. Reconstruct only that inert key item, with a live source
    # witness and the native bicycle's key-item pocket. Never grant it here.
    authored = set()
    if missing - donor.keys() == {"BIKEVOUCHER"} and cerulean_voucher_event_witness(source):
        bike = existing.get("BICYCLE", donor.get("BICYCLE", []))
        fields = {k.strip(): v.strip() for row in bike
                  for k, sep, v in [row.partition("=")] if sep}
        pocket = fields.get("Pocket", "")
        if not pocket.isascii() or not pocket.isdigit() or int(pocket) < 1:
            raise ValueError("K02-C cannot determine native key-item pocket")
        donor["BIKEVOUCHER"] = [
            "Name = Bike Voucher", "NamePlural = Bike Vouchers",
            f"Pocket = {pocket}", "Price = 0", "Consumable = false",
            "Flags = KeyItem",
            "Description = A voucher to exchange for a Bicycle at the Cerulean Bike Shop.",
        ]
        authored.add("BIKEVOUCHER")
    if set(donor) != missing:
        raise ValueError(f"K02-C missing original item definitions: {sorted(missing - donor.keys())}")
    effective = {}
    for key, rows in {**existing, **donor}.items():
        fields = {k.strip(): v.split("#", 1)[0].strip() for row in rows
                  for k, sep, v in [row.partition("=")] if sep}
        # Essentials v21.1 GameData::Item initializes an omitted Consumable
        # to !is_important?, and KeyItem is important. Preserve original PBS.
        flags = {v.strip().lower() for v in fields.get("Flags", "").split(",")}
        raw = fields.get("Consumable")
        if ("keyitem" not in flags or (raw is not None and raw.lower() != "false")
                or (key == "BICYCLE" and fields.get("FieldUse") != "Direct")):
            raise ValueError(f"K02-C incompatible regional key item {key}: "
                             f"flags={sorted(flags)}, Consumable={raw!r}, FieldUse={fields.get('FieldUse')!r}")
        effective[key] = {"consumable": False, "explicit": raw is not None,
                          "field_use": fields.get("FieldUse", "None")}
    # Local PBS descriptions and explicit metadata keep the donor's binary
    # item IDs and Essentials handlers, without importing its scripts.
    lines = ["# K02-C: missing native key items only"]
    for key in sorted(donor):
        lines += [f"[{key}]", *donor[key], ""]
    output.write_text("\n".join(lines) + "\n", encoding="utf8")
    print("KANTO_K02C_ITEM_PBS_REPORT:" + json.dumps({
        "existing": sorted(existing), "added": sorted(donor),
        "source": "pinned FRLG PBS", "authored_event_witness": sorted(authored),
        "effective": effective, "native_compiled": False}), flush=True)


def audit_cerulean_reward_item(target):
    # Decades' pinned TM28 is a TR teaching DIG. Preserve its authored
    # machine type, price, and global item policy, rather than replacing it.
    found = []
    for path in sorted((target / "PBS").glob("items*.txt")):
        for rows in read_blocks(path, {"TM28"}).values():
            fields = {k.strip(): v.split("#", 1)[0].strip() for row in rows
                      for k, sep, v in [row.partition("=")] if sep}
            found.append((path.name, fields))
    if len(found) != 1 or found[0][1].get("Move") != "DIG" or found[0][1].get("FieldUse") not in ("TM", "TR"):
        raise ValueError("K02-C requires exactly one native TM28/DIG machine")
    print("KANTO_K02C_REWARD_PBS_REPORT:" + json.dumps({
        "file": found[0][0], "move": "DIG", "field_use": found[0][1]["FieldUse"],
        "native_compiled": False}), flush=True)


def install_pbs(preview, target, mapping, manifest=None):
    manifest = json_file(KANTO) if manifest is None else manifest
    types, names = TYPES, LOCATION_NAMES
    if 79 in mapping:
        from k03e_contract import NAMES
        # The actual Gambler overworld graphic comes from the pinned source;
        # use a verified existing Gentleman battle portrait provisionally.
        types = {**TYPES, "GAMBLER": "GENTLEMAN"}
        names = {**LOCATION_NAMES, **NAMES}
    if 86 in mapping:
        from k04_corridor import MAPS, NAMES
        names = {**names, **dict(zip(MAPS.values(), NAMES))}
    pbs = target / "PBS"
    draft = preview / "drafts"
    for name in ("encounters", "trainers"):
        shutil.copyfile(draft / f"{name}.txt", pbs / f"{name}_kanto.txt")
    shutil.copyfile(preview / "connections-preview.txt", pbs / "map_connections_kanto.txt")

    template_types = set(types.values()) | {"ENGINEER"}
    kinds = read_blocks(pbs / "trainer_types.txt", template_types)
    trainer_types = []
    for kind, base in types.items():
        new_type = f"BLUE_KANTO_{kind}"
        fields = kinds[base]
        if kind == "LEADER_SURGE":
            # The previous Engineer template also set prize money. Retain
            # those settings and change only the display class and portrait.
            display = [line for line in fields if re.match(r"^Name\s*=", line)]
            previous = kinds["ENGINEER"]
            if len(display) != 1 or sum(bool(re.match(r"^Name\s*=", l)) for l in previous) != 1:
                raise ValueError("Missing unique Lt. Surge trainer class")
            fields = [display[0] if re.match(r"^Name\s*=", line) else line for line in previous]
        trainer_types.extend([f"[{new_type}]", *fields, ""])
        graphics = target / "Graphics/Trainers"
        sprite = graphics / f"{base}.png"
        shutil.copyfile(sprite, graphics / f"{new_type}.png")
    (pbs / "trainer_types_kanto.txt").write_text("\n".join(trainer_types), encoding="utf8")
    metadata = []
    source_keys = manifest["maps"]
    for source_id, map_id in mapping.items():
        metadata.extend([f"[{map_id:03}]", f"Name = {names[source_keys[str(source_id)]]}"])
        if source_id in (86, 87, 5, 9, 10, 18, 24, 25, 32, 33, 39, 53, 54, 56, 61, 64, 72, 79, 111, 114, 141, 143, 144, 155, 157, 159, 161, 164, 107, 168, 190, 191, 198, 199, 16, 209, 214):
            metadata.extend(["Outdoor = true", "ShowArea = true"])
        if source_id in (90, 91):
            metadata.extend(["DarkMap = true", "ShowArea = true"])
        if source_id in {*range(155, 164), 153}:
            metadata.append("SafariMap = true")
        metadata.append("")
    (pbs / "map_metadata_kanto.txt").write_text("\n".join(metadata), encoding="utf8")


def install_runtime(target, mapping, game, manifest=None, *, k05_base=False):
    isolated_manifest = None if k05_base else manifest
    manifest = json_file(KANTO) if manifest is None else manifest
    names = LOCATION_NAMES
    save_app = SAVE_APP
    if 79 in mapping:
        from k03e_contract import NAMES
        names = {**LOCATION_NAMES, **NAMES}
        if isolated_manifest is not None:
            save_app = "Kanto K03E CI"
    if 86 in mapping:
        from k04_corridor import MAPS, NAMES
        names = {**names, **dict(zip(MAPS.values(), NAMES))}
    presentation = target / "Plugins/ZZZZ Blue Story and Presentation"
    for name in ("RegionStart.rb", "Regions.rb", "RegionalPolicy.rb", "RegionalRespawn.rb", "Title.rb", "Story.rb", "PartyExperience.rb", "Balance.rb", "RegionalCards.rb",
                 "Economy.rb", "Locale.rb", "KantoDex.rb", "DexControls.rb"):
        shutil.copyfile(ROOT / "scripts/battle_polish" / name, presentation / name)
    plugin = target / "Plugins/ZZZZZ Blue Kanto Pilot"
    plugin.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "scripts/regions/KantoPilot.rb", plugin / "KantoPilot.rb")
    (plugin / "meta.txt").write_text(
        "Name = Blue Kanto Pilot\nVersion = 1.0\nEssentials = 21.1\n"
        "Requires = Blue Battle Presentation and Story\nScripts = KantoPilot.rb\n", encoding="utf8")
    data = target / "Data"
    system = load(data / "System.rxdata")
    system.attrs.update({"@start_map_id": mapping[7], "@start_x": 25, "@start_y": 7})
    write_map(data / "System.rxdata", system, SYSTEM_CLASSES)
    infos = load(data / "MapInfos.rxdata")
    for source_id, key in manifest["maps"].items():
        infos[mapping[int(source_id)]].attrs["@name"] = names[key].encode("utf8")
    write_map(data / "MapInfos.rxdata", infos)
    ini = target / "Game.ini"
    ini.write_text(re.sub(r"(?m)^Title=.*$", f"Title={save_app}", ini.read_text(encoding="utf-8-sig")), encoding="utf8")
    config = target / "mkxp.json"
    config_text = config.read_text(encoding="utf-8-sig")
    if re.search(r'(?m)^\s*"dataPath(?:App|Org)"', config_text):
        raise ValueError("The base already defines a custom save directory in mkxp.json.")
    isolated = json.dumps({"dataPathApp": save_app, "dataPathOrg": SAVE_ORG})[1:-1]
    config_text = config_text.replace("{", "{\n  " + isolated + ",", 1)
    config_text = re.sub(r'(?m)^(\s*"windowTitle"\s*:).*$', r'\1 "Pokémon Blue — Piloto de Kanto",', config_text)
    config.write_text(config_text, encoding="utf8")
    # The standalone pilot must always select Kanto automatically on a new
    # game. The main installation uses this marker only after explicit import.
    (data / "blue-kanto-start.txt").write_text(
        f"BLUE_KANTO_START_V1,KANTO,{mapping[7]},25,7\n", encoding="ascii"
    )
    # Experimental shortcuts are available ONLY in this isolated pilot;
    # install_kanto.py never imports this file into the main campaign.
    stops = [
        ("PALLET", "Pallet Town (Oak)", 5, 28, 14),
        ("PLAYER_HOME", "Casa do jogador (inicio)", 7, 25, 7),
        ("VIRIDIAN", "Viridian City (Ginasio)", 10, 36, 11),
        ("VIR_GYM", "Ginasio Viridian Giovanni (sete insignias)", 13, 17, 22),
        ("PEWTER", "Pewter City (Gym)", 25, 19, 21),
        ("ROUTE4", "Route 4 (Mt Moon exit)", 33, 92, 21),
        ("MOON_CENTER", "Mt Moon Pokemon Center", 34, 7, 8),
        ("MOON_1F", "Mt Moon - 1F", 36, 24, 41),
        ("MOON_B1F", "Mt Moon - B1F", 37, 25, 8),
        ("MOON_B2F", "Mt Moon - B2F", 38, 31, 24),
        ("CERULEAN", "Cerulean City (Center)", 39, 22, 20),
        ("MISTY", "Cerulean Gym (Misty)", 42, 8, 18),
        ("NUGGET", "Rota 24 - Nugget Bridge", 53, 23, 40),
        ("BILL_ROUTE", "Rota 25 - caminho do Bill", 54, 48, 12),
        ("BILL", "Casa do Bill", 55, 7, 8),
        ("ROUTE5", "Route 5 (Underground)", 56, 31, 32),
        ("ROUTE6", "Route 6 (Underground)", 61, 35, 13),
        ("VERMILION", "Vermilion City (Center)", 64, 19, 7),
        ("SURGE", "Vermilion Gym (Lt. Surge)", 67, 5, 19),
        ("HARBOR", "Vermilion Harbor", 72, 9, 7),
        ("SSANNE", "S.S. Anne (1F)", 74, 20, 2),
        ("SSCAPTAIN", "S.S. Anne (Captain)", 76, 4, 8),
        ("SSDECK", "S.S. Anne (Deck)", 78, 58, 3),
        # Phase 09: verified incoming warp coordinates; preview maps have NO events.
        ("ROUTE7", "Rota 7 (cenario, sem eventos)", 111, 15, 25),
        ("CELADON", "Celadon City (cenario)", 114, 48, 17),
        ("ERIKA", "Ginasio Celadon (Erika, sem batalha)", 124, 6, 18),
        ("CEL_CENTER", "Celadon Center (cenario)", 115, 7, 8),
        ("CEL_STORE", "Celadon Loja 1F (cenario)", 117, 2, 14),
        # Phase 10: audited incoming warp coordinates. Core Fuchsia and Koga active.
        ("FUCHSIA", "Fuchsia City (Centro e Ginásio ativos)", 144, 25, 36),
        ("KOGA", "Ginasio Fuchsia Koga (batalha experimental)", 147, 7, 21),
        ("FUCH_CENTER", "Fuchsia Centro Pokemon (cura)", 145, 7, 8),
        ("FUCH_MART", "Fuchsia Mart (loja)", 146, 4, 7),
        ("FUCH_WARDEN", "Casa do Warden (missao da Safari Zone)", 152, 6, 9),
        ("SAF_GATE", "Safari Zone Portao (entrada paga)", 153, 4, 7),
        ("SAF_SOUTH", "Safari Zone Sul (captura)", 155, 26, 31),
        ("SAF_NORTH", "Safari Zone Norte (captura)", 159, 25, 6),
        ("SAF_WEST", "Safari Zone Oeste (captura e Dentes de Ouro)", 161, 14, 9),
        ("ROUTE15", "Rota 15 (cenario)", 164, 16, 25),
        # Phase 11: only audited incoming-warp coordinates, geometry only.
        ("ROUTE8", "Rota 8 (cenario)", 107, 3, 25),
        ("SAFF_WEST", "Portaria Oeste Saffron (cenario)", 112, 11, 5),
        ("SAFFRON", "Saffron City (Centro, Ginasio e Silph)", 168, 28, 4),
        ("SABRINA", "Ginasio Sabrina (Marsh apos Silph)", 171, 15, 23),
        ("SAFF_DOJO", "Fighting Dojo (batalhas)", 172, 5, 13),
        ("SAFF_CENTER", "Saffron Centro Pokemon (cura)", 169, 7, 8),
        ("SILPH_1F", "Silph Co. 1F (escadas)", 178, 8, 20),
        ("SILPH_5F", "Silph Co. 5F (Card Key)", 182, 28, 2),
        ("SILPH_11F", "Silph Co. 11F (Giovanni)", 188, 7, 2),
        ("SILPH_LIFT", "Silph Co. Elevador (local)", 189, 2, 5),
        # Phase 12: source-proven incoming coordinates, isolated pilot only.
        ("ROUTE19", "Rota 19 (cenario aquático)", 190, 11, 24),
        ("ROUTE20", "Rota 20 (cenario aquático)", 191, 72, 55),
        ("SEAFOAM", "Seafoam 1F (cenario, puzzles pendentes)", 193, 11, 24),
        ("CINNABAR", "Cinnabar Island (Centro, Mart e Mansion)", 199, 26, 12),
        ("CIN_CENTER", "Cinnabar Centro Pokémon (cura)", 200, 7, 8),
        ("CIN_GYM", "Ginasio Cinnabar Blaine (Secret Key)", 202, 25, 23),
        ("CIN_LAB", "Laboratorio Cinnabar (sem revival)", 203, 4, 9),
        ("MANSION", "Pokémon Mansion 1F (estátuas)", 205, 8, 33),
        ("MANSION_B1F", "Pokémon Mansion B1F (Secret Key)", 208, 6, 7),
        # Phase 14: source-proven indoor arrival tiles. These test shortcuts
        # never bypass the actual in-room League progress guards.
        ("ROUTE22", "Route 22 (Plateau Gate)", 16, 14, 10),
        ("ROUTE23", "Route 23 (oito guardas)", 209, 14, 153),
        ("ROAD_1F", "Victory Road 1F (mecanismos)", 211, 18, 25),
        ("ROAD_2F", "Victory Road 2F (treinadores)", 212, 8, 14),
        ("INDIGO", "Indigo Plateau", 214, 17, 7),
        ("LEAGUE", "Indigo Lobby (Elite Four)", 215, 11, 16),
        ("LORELEI", "Elite Four Lorelei (primeira sala)", 216, 6, 12),
        ("LANCE", "Elite Four Lance (quarta sala)", 219, 23, 10),
        ("CHAMPION", "Campeao Blue (final)", 220, 7, 19),
        ("HALL", "Hall of Fame Kanto (conclusao)", 221, 5, 12),
    ]
    (data / "blue-kanto-experimental-stops.txt").write_text(
        "".join(f"{code}|{title}|{mapping[old]}|{x}|{y}|2\n"
                for code, title, old, x, y in stops), encoding="utf-8"
    )
    (data / "blue-kanto-silph-floors.txt").write_text(
        "".join(f"{floor}|{mapping[source]}|{x}|{y}|2\n"
                for floor, (source, (x, y)) in enumerate(SILPH_FLOOR_LANDINGS.items(), 1)),
        encoding="ascii",
    )
    # Force compiler to consume new PBS, but keep a real release-mode title after the first boot.
    (data / "blue-compile-request.txt").write_text("compile", encoding="ascii")
    (data / "PluginScripts.rxdata").unlink(missing_ok=True)
    (target / PILOT_META).write_text(json.dumps({
        "save_app": save_app, "save_org": SAVE_ORG,
        "maps": mapping, "build_signature": build_signature(),
        "base_data_sha256": {
            name: hashlib.sha256((game / "Data" / name).read_bytes()).hexdigest()
            for name in ("MapInfos.rxdata", "Tilesets.rxdata")
        },
    }), encoding="utf8")
    # Only the isolated copy receives the generated Kanto soundtrack scope.
    from scripts.music.compile_kanto_music import compile_bytes
    music = target / "Plugins/ZZZZ Blue Music/BlueMusic.rb"
    if music.is_file():
        shutil.copyfile(ROOT / "scripts/music/BlueMusic.rb", music)
    compiled, _ = compile_bytes(ROOT,target,mapping,candidate_manifest=isolated_manifest,k05_base=k05_base)
    (data / "blue-kanto-music.txt").write_bytes(compiled)


def build(source, game, output, existing=None, *, manifest=None, _k05_base=False):
    output = output.resolve()
    if _k05_base:
        from k05_contract import baseline_manifest
        if manifest!=baseline_manifest(json_file(KANTO)) or not output.parent.name.startswith(".k05-active-"):
            raise ValueError("K05 historic generation requires a private baseline path")
    elif manifest is not None:
        from k03e_contract import candidate_manifest, migration_game, migration_pilot
        isolated = (output == (ROOT / ".blue-work/kanto-k03e-functional").resolve()
                    and game.resolve() == (ROOT / "game").resolve())
        migrated = output == migration_pilot(ROOT) and game.resolve() == migration_game(ROOT)
        if (os.getenv("GITHUB_ACTIONS") != "true" or not (isolated or migrated) or
                manifest != candidate_manifest(json_file(KANTO))):
            raise ValueError("K03-E candidate must remain isolated in CI")
    work = (ROOT / ".blue-work").resolve()
    if not output.is_relative_to(work) or output == work or output.exists():
        raise ValueError("Choose a new pilot directory inside .blue-work.")
    if not (game / "Game.exe").is_file():
        raise ValueError("Install and prepare the Blue game first.")
    if not (game / "Plugins/ZZZZ Blue Story and Presentation/Regions.rb").is_file():
        raise ValueError("Prepare the installed Blue game with scripts/launch_game.py --prepare-only first.")
    if not (source / "Data/MapInfos.rxdata").is_file():
        raise ValueError("The editable Essentials FRLG 1.1 project was not found. See docs/CIRCUITO_REGIONAL.md.")
    output.parent.mkdir(parents=True, exist_ok=True)
    if manifest is None:
        current=json_file(KANTO)
        if len(current["maps"])==178:
            from build_k05_product import compose
            from k05_contract import baseline_manifest
            with tempfile.TemporaryDirectory(prefix=".k05-active-",dir=output.parent) as temp:
                baseline=Path(temp)/"baseline"
                build(source,game,baseline,existing=existing,
                      manifest=baseline_manifest(current),_k05_base=True)
                compose(source,baseline,output,current)
            return output
    with tempfile.TemporaryDirectory(prefix=".kanto-build-", dir=output.parent) as tmp:
        preview, target = Path(tmp) / "preview", Path(tmp) / "game"
        plan = stage(ROOT, source, game, preview, existing=existing, manifest=manifest)
        mapping = {row["source_id"]: row["proposed_id"] for row in plan["maps"]}
        target.mkdir()
        copy_game(game, target)
        for folder in ("Data", "Graphics"):
            shutil.copytree(preview / folder, target / folder, dirs_exist_ok=True)
        audit_cerulean_reward_item(target)
        install_cerulean_items(source, target)
        from k04_corridor import MAPS as k04_sources
        k04 = bool(mapping.keys() & k04_sources.keys())
        install_events(source, target, {sid: dst for sid,dst in mapping.items() if sid not in k04_sources})
        install_pewter_route3_gate(source, target, mapping)
        install_pbs(preview, target, mapping, manifest)
        install_npc_locale(ROOT, source, target, use_optional_translator=False)
        # Copy approved F2/F3 BGM and six confirmed F4 ME in this isolated pilot.
        # Hash verification and exclusive copy protect the original game audio.
        from scripts.music.compile_kanto_music import approved_audio_track_numbers
        from scripts.music.install_kanto_music import install as install_kanto_audio
        install_kanto_audio(target, apply=True, numbers=approved_audio_track_numbers(ROOT))
        install_runtime(target, mapping, game, manifest, k05_base=_k05_base)
        if k04:
            from k04_promotion import install
            install(source, target, Path(tmp), mapping, plan)
        install_cerulean_wall_map(source, target)
        write_audit(target, ROOT, manifest=manifest)
        if output.exists():
            raise ValueError("Another pilot already exists at the output path.")
        target.rename(output)
    return output


def launch(output):
    if not (output / PILOT_META).is_file() or not (output / "Game.exe").is_file():
        raise ValueError("This directory is not a prepared Kanto pilot.")
    subprocess.Popen([str(output / "Game.exe")], cwd=output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--game", type=Path, default=ROOT / "game")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--launch", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.launch and output.exists() and not pilot_is_current(output):
        replacement = revised_path(output)
        print(f"[INFO] Piloto antigo detectado; preservando {output}", flush=True)
        print(f"[INFO] Preparando nova copia: {replacement}", flush=True)
        output = replacement
    if not args.launch or not output.exists():
        build(args.source.resolve(), args.game.resolve(), output)
        print(f"Piloto de Kanto preparado em {output}")
    if args.launch:
        launch(output)


if __name__ == "__main__":
    main()
