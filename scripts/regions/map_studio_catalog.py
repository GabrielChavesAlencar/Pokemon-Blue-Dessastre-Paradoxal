"""Discover the maps installed in each RPG Maker XP game."""
from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from server.ruby_marshal import RubyObject, loads, text

REGISTRY = Path("site/public/data/regions.json")
REGIONS = {key: key.title() for key in (
    "DECADES", "KANTO", "JOHTO", "HOENN", "SINNOH", "UNOVA", "KALOS",
    "ALOLA", "GALAR", "PALDEA", "HISUI", "SEVII",
)}
REGIONS["SEVII"] = "Ilhas Sevii"
UNKNOWN = "SEM_REGIAO"
MAP_FILE = re.compile(r"Map(\d{3}\.rxdata)")
RECEIPT = re.compile(r"blue-([a-z]+)(?:-[a-z0-9]+)*\.json")
REGION_TAG = re.compile(r"^\[([a-z]+)(?: [^\]]+)?\]", re.I)
REGION_FOLDER = re.compile(r"^([a-z]+)(?: Region| Region Maps)?$", re.I)
HASH_FIELDS = ("file_hashes", "installed_sha256", "hashes", "files")


def region_labels(project):
    labels = dict(REGIONS)
    registry = project / REGISTRY
    if registry.is_file():
        data = json.loads(registry.read_text(encoding="utf-8-sig"))
        labels.update({key: row["name"] for key, row in data["regions"].items()})
    return {**labels, UNKNOWN: "Sem região identificada"}


def has_local_data(game):
    # Windows may pass an 8.3 alias for the game directory (including %TEMP%).
    # Resolve that directory first, then detect redirects of its Data child.
    data = game.resolve() / "Data"
    return data.resolve() == data


def installed_game(game):
    return (has_local_data(game)
            and (game / "Data/Tilesets.rxdata").is_file())


def profiles(project, game, extra=()):
    result = {"principal": (game, "Campanha principal", "DECADES")}
    seen = {game}
    folder = project / ".blue-work/region-profiles"
    candidates = [(key, folder / key.lower() / "game") for key in REGIONS]
    for key, path in [*candidates, *extra]:
        path = path.resolve()
        if path not in seen and installed_game(path):
            result[f"perfil-{len(result)}"] = (path, f"{REGIONS[key]} · perfil separado", key)
            seen.add(path)
    return result


def _read_receipts(data, files):
    claims = defaultdict(set)
    verified = defaultdict(set)
    hashes = {}
    receipts = defaultdict(list)
    for path in sorted(data.glob("blue-*.json")):
        match = RECEIPT.fullmatch(path.name)
        if not match or path.is_symlink() or path.stat().st_size > 4_000_000:
            continue
        region = match[1].upper()
        if region not in REGIONS:
            continue
        try:
            receipt = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(receipt, dict):
            continue
        receipts[region].append(receipt)
        by_id = receipt.get("maps")
        ids = list(by_id.values()) if isinstance(by_id, dict) else []
        if isinstance(receipt.get("map_ids"), list):
            ids.extend(receipt["map_ids"])
        for mid in ids:
            if type(mid) is int and mid in files:
                claims[mid].add(region)
        for field in HASH_FIELDS:
            entries = receipt.get(field)
            if not isinstance(entries, dict):
                continue
            for relative, expected in entries.items():
                name = relative.replace("\\", "/").rsplit("/", 1)[-1]
                match = MAP_FILE.fullmatch(name)
                if not match:
                    continue
                mid = int(name[3:6])
                if mid not in files or not isinstance(expected, str):
                    continue
                claims[mid].add(region)
                if mid not in hashes:
                    hashes[mid] = hashlib.sha256(files[mid].read_bytes()).hexdigest()
                if expected == hashes[mid]:
                    verified[mid].add(region)
    return claims, verified, receipts


def _story_labels(project, receipts):
    stories = {}
    if receipts["HOENN"]:
        from hoenn_stage3 import SOURCE_MAPS_STAGE3
        from hoenn_stage4 import SOURCE_MAPS_STAGE4
        from hoenn_stage5 import SOURCE_MAPS_STAGE5
        from hoenn_stage6 import SOURCE_MAPS_STAGE6
        from hoenn_stage7 import SOURCE_MAPS_STAGE7
        from hoenn_stage8 import SOURCE_MAPS_STAGE8
        from hoenn_stage9 import SOURCE_MAPS_STAGE9
        from hoenn_stage10 import SOURCE_MAPS_STAGE10

        chapters = (
            ("Littleroot e Oldale", (7, 8, 11, 12, 13, 14, 101, 102, 103)),
            ("Petalburg e o bosque", SOURCE_MAPS_STAGE3),
            ("Rustboro e Rusturf Tunnel", SOURCE_MAPS_STAGE4),
            ("Dewford e Slateport", SOURCE_MAPS_STAGE5),
            ("Mauville e Wattson", SOURCE_MAPS_STAGE6),
            ("Mt. Chimney e Lavaridge", SOURCE_MAPS_STAGE7),
            ("Norman, Fortree e Lilycove", SOURCE_MAPS_STAGE8),
            ("Team Aqua, Team Magma e Mossdeep", SOURCE_MAPS_STAGE9),
            ("Sootopolis, Rayquaza e Liga", SOURCE_MAPS_STAGE10),
        )
        labels = {str(key): story for story, source in chapters for key in source}
        for receipt in receipts["HOENN"]:
            mapping = receipt.get("maps")
            if isinstance(mapping, dict):
                stories.update({("HOENN", mid): labels[key] for key, mid in mapping.items()
                                if key in labels and type(mid) is int})
    coverage = project / "data/regions/sinnoh-coverage.json"
    if receipts["SINNOH"] and coverage.is_file():
        data = json.loads(coverage.read_text(encoding="utf-8-sig"))
        labels = {"SINNOH_" + area["symbol"]: phase["section"]
                  for phase in data["phases"] for area in phase["areas"]}
        for receipt in receipts["SINNOH"]:
            mapping = receipt.get("map_symbols")
            if isinstance(mapping, dict):
                for key, mid in mapping.items():
                    # Segments and floors share the chapter of their parent symbol.
                    symbol = re.sub(r"_(SEGMENT|SOURCE)_\d+$", "", key)
                    if symbol in labels and type(mid) is int:
                        stories["SINNOH", mid] = labels[symbol]
    return stories


def _tag(name):
    match = REGION_TAG.match(name) or REGION_FOLDER.fullmatch(name)
    return match[1].upper() if match and match[1].upper() in REGIONS else None


def catalog(game, fallback="DECADES", *, project=None):
    data = game / "Data"
    if not has_local_data(game):
        raise ValueError("A pasta Data do perfil está redirecionada.")
    files = {int(path.name[3:6]): path for path in data.glob("Map*.rxdata")
             if MAP_FILE.fullmatch(path.name) and path.is_file() and not path.is_symlink()
             and int(path.name[3:6]) > 0}
    index = data / "MapInfos.rxdata"
    infos = loads(index.read_bytes()) if index.is_file() and not index.is_symlink() else {}
    if not isinstance(infos, dict):
        raise ValueError("Índice MapInfos.rxdata inválido.")
    attrs = {key: value.attrs for key, value in infos.items()
             if type(key) is int and isinstance(value, RubyObject)}
    claims, verified, receipts = _read_receipts(data, files)
    stories = _story_labels(project or game.parent, receipts)
    parents = {entry.get("@parent_id") for entry in attrs.values()
               if type(entry.get("@parent_id")) is int}

    def ancestry(mid):
        chain = []
        seen = {mid}
        entry = attrs.get(mid, {})
        parent = entry.get("@parent_id")
        while type(parent) is int and parent in attrs and parent not in seen:
            seen.add(parent)
            chain.append(parent)
            parent = attrs[parent].get("@parent_id")
        return chain

    def identify(mid, chain):
        for key in [mid, *chain]:
            named = _tag(text(attrs.get(key, {}).get("@name")))
            ownership = verified[key] or claims[key]
            if len(verified[key]) == 1:
                return next(iter(verified[key]))
            if named and (not ownership or named in ownership):
                return named
            if ownership:
                return next(iter(ownership)) if len(ownership) == 1 else UNKNOWN
        return fallback

    rows = []
    for mid in files:
        chain = ancestry(mid)
        entry = attrs.get(mid, {})
        name = text(entry.get("@name")).strip() or f"Map{mid:03}"
        region = identify(mid, chain)
        groups = []
        for parent in reversed(chain):
            label = text(attrs[parent].get("@name")).strip()
            if label and not _tag(label):
                groups.append(label)
            elif REGION_TAG.match(label):
                area = REGION_TAG.sub("", label).strip()
                if area:
                    groups.append(area)
        if not groups and mid in parents:
            groups.append(REGION_TAG.sub("", name).strip())
        order = entry.get("@order")
        story = stories.get((region, mid)) or " / ".join(groups)
        rows.append({"id": mid, "name": name, "region": region, "story": story,
                     "order": order if type(order) is int else 1_000_000,
                     "johto_patch": (region == "JOHTO" and 600 <= mid <= 699
                                     and mid in attrs and "JOHTO" in claims[mid])})
    return sorted(rows, key=lambda row: (row["order"], row["id"]))
