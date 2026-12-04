"""K01 E/D: source-only ownership/callback and approved donor-recipe audit."""
from argparse import ArgumentParser
import ast
from collections import Counter
from hashlib import sha256
from importlib import import_module
from inspect import signature
import json
from pathlib import Path, PurePosixPath
import re

from qa.kalos_campaign.audit_inventory import opening_layouts, require, rows_from

PROJECT = Path(__file__).resolve().parents[2]
# Structured source declarations for the critical R12-to-Hall path. This list
# excludes dynamic and earlier sections, which still need their own review.
BINDERS = {
    "kalos_route12_surf": "EVENTS", "kalos_coumarine_coast": "EVENTS",
    "kalos_coumarine_gym": "ACTIONS", "kalos_prism_tower": "ACTIONS",
    "kalos_laverre_trail": "ACTIONS", "kalos_laverre_gym": "ACTIONS",
    "kalos_ball_factory": "ACTIONS", "kalos_autumn_routes": "ACTIONS",
    "kalos_dendemille": "ACTIONS", "kalos_frost_cavern": "ACTIONS",
    "kalos_route17_trail": "ACTIONS", "kalos_anistar": "ACTIONS",
    "kalos_lysandre_entry": "ACTIONS", "kalos_lysandre_wings": "ACTIONS",
    "kalos_flare_hq": "ACTIONS", "kalos_couriway": "ACTIONS",
    "kalos_snowbelle_approach": "ACTIONS", "kalos_snowbelle_gym": "ACTIONS",
    "kalos_final_routes": "ACTIONS", "kalos_victory_road": "ACTIONS",
    "kalos_league_entry": "ACTIONS", "kalos_league_wings": "ACTIONS",
    "kalos_league_diantha": "ACTIONS", "kalos_league_hall": "ACTIONS",
}
CALL = re.compile(r"([a-z_][a-zA-Z0-9_]*[!?]?)(?:\([a-z0-9_,: -]*\))?\Z")
RUNTIME_NAME = re.compile(r"Kalos[A-Za-z0-9]+\.rb\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
MEMBER = re.compile(r"Graphics/(?:Autotiles|Characters|Tilesets)/[A-Za-z0-9_ -]+\.png\Z")
OFFICIAL_ARCHIVE_SHA = "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
DECADES_PIN = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
ROLE_FILES = {"Data/Map005.rxdata", "Data/Map007.rxdata", "Data/Map036.rxdata", "Data/Tilesets.rxdata"}
BLOCKED_ASSETS = ("KA18 exact Serena/Calem battle back sprites",
                  "KA19 mounted Mamoswine charset and reviewed snow/boulders",
                  "KA21 approved R22 waterfall palette receipt")


def dispatch_module(source_text):
    targets = set()
    for node in ast.walk(ast.parse(source_text)):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.func.id != "event_page":
            continue
        for kw in node.keywords:
            if kw.arg != "script" or not isinstance(kw.value, ast.JoinedStr) or len(kw.value.values) != 2:
                continue
            prefix, callback = kw.value.values
            if (isinstance(prefix, ast.Constant) and type(prefix.value) is str and
                isinstance(callback, ast.FormattedValue) and isinstance(callback.value, ast.Name) and
                callback.value.id in ("callback", "script", "handler") and
                re.fullmatch(r"BlueKalos[A-Za-z0-9]+\.", prefix.value)):
                targets.add(prefix.value[:-1])
    require(len(targets) == 1, "Missing or ambiguous generated event dispatch module")
    return next(iter(targets))


def event_binding_sources(project=PROJECT):
    regions = (project / "scripts/regions").resolve()
    for source, attribute in BINDERS.items():
        mod = import_module(source)
        author = Path(mod.__file__)
        require(author.resolve().is_relative_to(regions), "Binder escaped current source: " + source)
        target = dispatch_module(author.read_text(encoding="utf-8-sig"))
        # League Wings shares the entry runtime's attempt state; use the generated
        # module reference, not the binder's separate helper runtime filename.
        path = regions / (target.removeprefix("Blue") + ".rb")
        require(RUNTIME_NAME.fullmatch(path.name) and path.is_file() and not path.is_symlink(),
                "Binder runtime escaped current source: " + source)
        ruby = path.read_text(encoding="utf-8-sig")
        require(re.search(r"^module " + target + r"\s*$", ruby, re.M), "Runtime declares a different module")
        methods = set(re.findall(r"^ +def self\.([a-z_][a-zA-Z0-9_]*[!?]?)(?=\s|\(|$)", ruby, re.M))
        yield source, getattr(mod, attribute), methods


def events(rows, layouts, bindings):
    owned = {r["symbol"] for r in rows}
    used, covered, seen, counts = set(), set(), set(), Counter()
    for name, data, methods in bindings:
        require(name in BINDERS and name not in seen and isinstance(data, dict), "Unknown binder table: " + name)
        seen.add(name)
        for area, authored in data.items():
            require(area in owned and area in layouts, "Event map outside Kalos: " + area)
            layout = layouts[area]
            width, height = len(layout["local_tile_slots"][0]), len(layout["local_tile_slots"])
            portals = {tuple(link["trigger"]) for link in layout["links"].values()}
            for number, point, label, callback in authored:
                key = (area, number)
                require(type(number) is int and number >= 100 and key not in used,
                        "Duplicate or reserved authored event ID: " + str(key))
                require(len(point) == 2 and 0 <= point[0] < width and 0 <= point[1] < height
                        and tuple(point) not in portals and bool(label), "Invalid event point: " + str(key))
                match = CALL.fullmatch(callback) if type(callback) is str else None
                require(match and match.group(1) in methods, f"No real callback for {key}: {callback}")
                counts[name] += 1
                used.add(key)
                covered.add(area)
    require(seen == set(BINDERS), "Declared core binder coverage drift")
    return {"scope": "structured_declared_sources_not_native_and_not_all_campaign_events",
            "declaration_tables": len(seen), "maps_with_checked_declarations": len(covered),
            "rows": len(used), "callbacks_by_source": dict(counts)}


def donors(windows, kanto):
    archive = windows["frlg_archive"]
    require(archive["sha256"] == kanto["sha256"] == OFFICIAL_ARCHIVE_SHA and
            archive["size"] == 155411292 and windows["upstream_commit"] == DECADES_PIN,
            "Donor provenance pin differs")
    require(kanto["author"] == "TheTinfoilTemplar" and kanto["source"] == "https://eeveeexpo.com/resources/1797/"
            and "do not redistribute the archive" in kanto["policy"], "Original source usage policy absent")
    files = windows["author_files"]
    require({path for path in files if path.startswith("Data/")} == ROLE_FILES,
            "Donor role maps/tables differ")
    types = Counter()
    for relative, stamp in files.items():
        require(relative in ROLE_FILES or MEMBER.fullmatch(relative), "Unauthorized donor member: " + relative)
        require(type(stamp) is list and len(stamp) == 2 and type(stamp[0]) is int
                and 0 < stamp[0] <= 32*1024*1024 and type(stamp[1]) is str and HASH.fullmatch(stamp[1]),
                "Malformed size or hash on " + relative)
        types[PurePosixPath(relative).parts[0]] += 1
    return {"scope": "donor_metadata_only_no_assets_loaded", "declared_members": len(files),
            "type_counts": dict(types), "blocked_assets": BLOCKED_ASSETS}


def run(mode, ledger, approved_kanto, project=PROJECT):
    if mode == "events":
        rows = rows_from(ledger.read_bytes())
        layouts = opening_layouts(**dict.fromkeys(signature(opening_layouts).parameters, True))
        return events(rows, layouts, event_binding_sources(project))
    if mode == "donors":
        win = json.loads((project / "qa/kalos_fossil_windows/windows_sources.json").read_bytes())
        return donors(win, json.loads(approved_kanto.read_bytes()))
    raise ValueError("Unknown K01 audit gate")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("events", "donors"))
    p.add_argument("ledger", type=Path)
    p.add_argument("approved_kanto", type=Path)
    result = run(**vars(p.parse_args()))
    print(json.dumps(result, sort_keys=True))
    print("KALOS_K01_DECLARED_EVENT_BASELINE_OK" if "rows" in result else
          "KALOS_K01_PINNED_DONOR_POLICY_AND_FILELIST_OK")
