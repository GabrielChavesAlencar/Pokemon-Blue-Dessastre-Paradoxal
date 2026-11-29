"""Emit a symbolic KA14 source inventory to stdout; never opens a game base."""
from __future__ import annotations

import argparse
import json

import kalos_opening_bundle as bundle

# These are the native source sections the builder includes for --tower-mega.
# The independent Route 7 services/Coastal Dex are not implicitly required.
BASE_EXPANSIONS = (
    bundle.post, bundle.west, bundle.bridge, bundle.connection, bundle.amb,
    bundle.glitter, bundle.cyllage, bundle.cyllage_field, bundle.geo,
    bundle.reflection, bundle.shalour_gym, bundle.shalour_tower, bundle.route12_surf,
    bundle.tower_mega,
)
START_FILES = ("KalosOpeningStory.rb", "KalosOpeningBattle.rb")
START_PBS = ("PBS/map_metadata_kalos_opening.txt", "PBS/trainer_types_kalos_opening.txt",
             "PBS/trainers_kalos_opening.txt", "PBS/encounters_kalos_opening.txt")
MILESTONES = (
    ("VANIVILLE_LETTER", "mother's letter delivered; able local party", ("AQUACORDE", "R02")),
    ("KALOS_BUG", "native Viola victory; regional BUG", ("SANTALUNE", "R04")),
    ("SYCAMORE_PARTNER", "Sycamore local partner received", ("LUMIOSE_SUL", "R05")),
    ("SHABBONEAU_BRIEFED", "local keeper briefing", ("R07_LESTE", "R06")),
    ("R07_SNORLAX", "Flute and native Snorlax defeat or capture", bundle.bridge.BRIDGE),
    ("CAVE_FLARE_ENTRANCE", "native first Glittering Cave Flare victory", bundle.glitter.GATE),
    ("CAVE_FOSSIL", "three Flare wins and fossil handoff", bundle.cyllage.GATE),
    ("KALOS_CLIFF", "native Grant victory; regional CLIFF", bundle.cyllage_field.GATE),
    ("R10_FLARE", "three native Flare victories", ("R10", "GEOSENGE")),
    ("GEOSENGE_KORRINA", "native Geosenge Korrina victory", ("GEOSENGE", "R11")),
    ("TOWER_RIVAL", "native Calem or Serena victory", ("SHALOUR", "GINASIO_SHALOUR")),
    ("RINK_TRAINERS", "four native skater victories", ("GINASIO_SHALOUR", "ARENA_SHALOUR")),
    ("KALOS_RUMBLE", "native Shalour Korrina victory; regional Rumble", bundle.tower_mega.GATE),
    ("TOWER_MEGA", "native one-Lucario victory and player Mega counter increment", bundle.route12_surf.GATE),
    ("LOCAL_SURF", "local matching HM handoff and existing Surf field policy", bundle.route12_surf.GATE),
)
AFTER_KA14 = ("eastern Route 12, ranch, Coumarine and Azure Bay",
              "the broader KA15 Mega catalogue, animations, and cross-species behavior")
MISSING_FOR_MOUNT = (
    "approved central export for exactly these symbolic keys and the target base map index",
    "region and source revision binding via kalos_johto_production_maps.Claim",
    "installed compatible Kanto tiles and native catalogue; readiness markers only after authorized installation",
    "native loader, activation, Windows/Android same-source bindings and game evidence",
)


def manifest(*, river_services: bool = False, coastal_dex: bool = False) -> dict:
    """Return a source contract, not registry input and not an install receipt."""
    layouts = bundle.opening_layouts(tower_mega_mode=True, river_services=river_services)
    expansions = BASE_EXPANSIONS + ((bundle.river,) if river_services else ())
    labels = dict(bundle.LABELS)
    pairs = list(bundle.EDGES)
    runtime = list(START_FILES)
    pbs = list(START_PBS)
    for module in expansions:
        overlap = labels.keys() & module.LABELS.keys()
        if overlap:
            raise ValueError(f"Chaves simbólicas colidem: {sorted(overlap)}")
        labels.update(module.LABELS)
        pairs.extend(module.EDGES)
        runtime.append(module.RUNTIME)
        pbs.extend(getattr(module, "PBS_NAMES", ()))
    directions = {(a, b) for a, b in pairs} | {(b, a) for a, b in pairs}
    if len(directions) != 2 * len(pairs) or set(layouts) != set(labels):
        raise ValueError("Geometria e chaves esperadas do recorte KA14 divergiram.")
    actual = {(area, other) for area, layout in layouts.items() for other in layout["links"]}
    if directions != actual or any(edge not in directions for _, _, edge in MILESTONES):
        raise ValueError("Passagens e requisitos simbólicos do recorte KA14 divergiram.")
    prereqs = {}
    for key, summary, edge in MILESTONES:
        prereqs.setdefault(edge, []).append({"milestone": key, "source_requirement": summary})
    maps = {}
    for area, layout in sorted(layouts.items()):
        links = sorted(layout["links"].items())
        event_ids = [link.get("event", n) for n, (_, link) in enumerate(links, start=1)]
        if (any(type(value) is not int or not 1 <= value < 100 for value in event_ids)
                or len(set(event_ids)) != len(event_ids)):
            raise ValueError(f"Portais locais inválidos: {area}")
        maps[area] = {
            "title": labels[area], "physical_map_id": None,
            "portals": [
                {"to": other, "local_event": number,
                 "progression": prereqs.get((area, other), [])}
                for (other, _), number in zip(links, event_ids)
            ],
        }
    unmounted_data = []
    if coastal_dex:
        for name in bundle.coastal.UNMOUNTED:
            if name.endswith(".rb"):
                runtime.append(name)
            else:
                unmounted_data.append(name)
    return {
        "schema": 1, "kind": "KALOS_KA14_SYMBOLIC_SOURCE",
        "region": "KALOS", "status": "SOURCE_ONLY_OFFICIAL_IDS_REQUIRED",
        "installable": False, "runtime_ready": False, "publishable": False,
        "native_validation": "PAUSED_BY_OWNER", "programming_phase_complete": False,
        "symbolic_start": "QUARTO", "central_registry_export": None,
        "map_count": len(maps), "directed_passages": len(directions),
        "maps": maps, "required_official_map_keys": sorted(maps),
        "builder_switches": ["--tower-mega"] + (["--r07-services"] if river_services else [])
                            + (["--coastal-dex"] if coastal_dex else []),
        "source_dependencies": {"runtime": sorted(runtime), "pbs": sorted(pbs),
                                "optional_unmounted_data": sorted(unmounted_data)},
        "missing_before_mount": list(MISSING_FOR_MOUNT),
        "not_in_this_source": list(AFTER_KA14),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--r07-services", action="store_true")
    parser.add_argument("--coastal-dex", action="store_true")
    args = parser.parse_args(argv)
    print(json.dumps(manifest(river_services=args.r07_services, coastal_dex=args.coastal_dex),
                     ensure_ascii=True, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
