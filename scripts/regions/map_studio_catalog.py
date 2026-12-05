"""Discover the maps installed in each RPG Maker XP game."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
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
MAP_FILE = re.compile(r"Map([0-9]{3,4})\.rxdata")
RECEIPT = re.compile(r"blue-([a-z]+)(?:-[a-z0-9]+)*\.json")
REGION_TAG = re.compile(r"^\[([a-z]+)(?: [^\]]+)?\]", re.I)
REGION_FOLDER = re.compile(r"^([a-z]+)(?: Region| Region Maps)?$", re.I)
HASH_FIELDS = ("file_hashes", "installed_sha256", "hashes", "files")
LAB_SCHEMA = "blue-mapid-lab-deployment-v1"
LAB_REGIONS = {0: "KANTO", 1: "JOHTO", 2: "HOENN", 3: "SINNOH",
               4: "UNOVA", 5: "KALOS", 9: "DECADES"}
STORY_PATHS = {
    "JOHTO": (
        ("New Bark Town", "new bark"), ("Rota 29", "route 29"),
        ("Cherrygrove City", "cherrygrove"), ("Rota 30", "route 30"),
        ("Rota 31", "route 31|dark cave west"), ("Violet City", "violet|sprout tower"),
        ("Rota 32", "route 32"), ("Union Cave e Rota 33", "union cave|route 33"),
        ("Azalea Town", "azalea|slowpoke well|ilex forest"), ("Rota 34", "route 34"),
        ("Goldenrod City", "goldenrod"), ("Parque Nacional e Rotas 35–37", "route 35|route 36|route 37|national park"),
        ("Ecruteak City", "ecruteak|tower path"), ("Olivine City", "route 38|route 39|olivine"),
        ("Cianwood City", "route 40|route 41|whirl islands|cianwood|cliff edge"),
        ("Mahogany Town", "route 42|route 43|mt mortar|mahogany|lake of rage"),
        ("Blackthorn City", "route 44|ice path|blackthorn|dragon s den|route 45|route 46"),
        ("Liga e Mt. Silver", "route 26|route 27|route 28|tohjo falls|whiteport|mt silver"),
        ("Áreas opcionais", "route 47|route 48|battle tower|peaceful garden"),
    ),
    "HOENN": (
        ("Littleroot e Oldale", "littleroot|oldale|route 101|route 102|route 103|birch"),
        ("Petalburg e o bosque", "petalburg|route 104"),
        ("Rustboro e Rusturf Tunnel", "rustboro|rusturf|route 116|devon"),
        ("Dewford e Slateport", "dewford|slateport|granite cave|route 105|route 106|route 107|route 108|route 109"),
        ("Mauville e Wattson", "mauville|wattson|verdanturf|route 110|route 117"),
        ("Mt. Chimney e Lavaridge", "chimney|lavaridge|fallarbor|meteor falls|route 111|route 112|route 113|route 114|route 115"),
        ("Norman, Fortree e Lilycove", "fortree|lilycove|weather institute|route 118|route 119|route 120|route 121|route 123"),
        ("Team Aqua, Team Magma e Mossdeep", "mt pyre|mossdeep|route 122|route 124|route 125|aqua hideout|magma hideout"),
        ("Sootopolis, Rayquaza e Liga", "sootopolis|seafloor cavern|sky pillar|ever grande|victory road|route 126|route 127|route 128|route 129|route 130|route 131|route 132|route 133|route 134"),
    ),
    "SINNOH": (
        ("Twinleaf Town", "twinleaf|player bedroom|player house|barry house|lake verity|verity lakefront|route 201"),
        ("Sandgem e Jubilife", "sandgem|rowan|jubilife|route 202|route 203|route 204"),
        ("Oreburgh", "oreburgh|ravaged path|route 207"),
        ("Floaroma e Eterna", "floaroma|eterna|windworks|route 205|route 206"),
        ("Hearthome a Pastoria", "hearthome|solaceon|veilstone|pastoria|route 208|route 209|route 210|route 212|route 213|route 214|route 215"),
        ("Canalave e Snowpoint", "canalave|snowpoint|acuity|route 216|route 217|route 218"),
        ("Galactic e Giratina", "galactic|turnback|valor|coronet|distortion"),
        ("Sunyshore e Liga", "sunyshore|victory road|route 222|route 223|league"),
        ("Pós-jogo", "stark mountain|fight area|survival area|resort area|route 225|route 226|route 227|route 228|route 229|route 230"),
    ),
    "UNOVA": (
        ("Nuvema Town", "nuvema|player bedroom|player house"), ("Rota 1", "route 01|route 1|rota 1"),
        ("Accumula Town", "accumula"), ("Striaton City", "striaton"), ("Nacrene City", "nacrene"),
        ("Castelia City", "castelia"), ("Nimbasa City", "nimbasa"), ("Driftveil City", "driftveil"),
        ("Mistralton City", "mistralton"), ("Icirrus City", "icirrus"), ("Opelucid City", "opelucid"),
    ),
    "KALOS": (
        ("Vaniville", "vaniville|quarto|terreo"), ("Rota 1", "r01"), ("Aquacorde", "aquacorde"),
        ("Rota 2 e Floresta", "r02|floresta"), ("Rota 3", "r03"), ("Santalune", "santalune|=centro|=ginasio"),
        ("Lumiose e Camphrier", "r04|r05|r06|r07|lumiose|camphrier|shabboneau|parfum|berry|chateau|caverna conexao|lab sycamore"),
        ("Costa: Ambrette a Geosenge", "r08|r09|r10|r11|ambrette|cyllage|geosenge|reflexos|lab fosseis|cintilante"),
        ("Shalour e Coumarine", "r12|r13|shalour|coumarine|azure|rancho|usina"),
        ("Montanha: Laverre a Anistar", "r14|r15|r16|r17|laverre|fabrica pokebolas|dendemille|anistar|lost hotel|frost"),
        ("Team Flare, Snowbelle e Liga", "r18|r19|r20|r21|r22|hq flare|lysandre|couriway|snowbelle|liga kalos|vitoria"),
        ("Pós-jogo em Kiloude", "kiloude|looker|gruta desconhecida|gruta do espirito"),
    ),
}


def _signature(name):
    plain = unicodedata.normalize("NFKD", REGION_TAG.sub("", name)).encode("ascii", "ignore").decode()
    plain = re.sub(r"[^a-z0-9]+", " ", plain.lower()).strip()
    plain = re.sub(r"^(bluelab )?(johto|hoenn|sinnoh|unova|kalos) ", "", plain)
    return re.sub(r"\brota (?=\d)", "route ", plain)


def story_path(region, names):
    signatures = [_signature(name) for name in names]
    for rank, (label, aliases) in enumerate(STORY_PATHS.get(region, ())):
        if any((name == alias[1:] if alias.startswith("=") else f" {alias} " in f" {name} ")
               for alias in aliases.split("|") for name in signatures):
            return label, rank
    return None


def deployment_runtime(local_appdata):
    """Read the installer pointer and the active package's pinned file list."""
    if not local_appdata:
        return None
    root = Path(local_appdata).resolve() / "BlueMapIDLabDeployment"
    try:
        marker = root / ".mapid-deployment"
        state = root / "state.json"
        if (root.resolve() != root or marker.is_symlink() or state.is_symlink()
                or marker.read_bytes() != LAB_SCHEMA.encode("ascii") or state.stat().st_size > 32_000):
            return None
        pointer = json.loads(state.read_bytes())
        revision = pointer["current"]["revision"]
        if pointer["schema"] != LAB_SCHEMA or not re.fullmatch(r"[a-f0-9]{40}", revision):
            return None
        version = root / "versions" / revision
        manifest = version / "manifest.json"
        game = version / "runtime"
        if (game.resolve() != game or manifest.is_symlink() or manifest.stat().st_size > 16_000_000
                or not installed_game(game)):
            return None
        raw = manifest.read_bytes()
        if hashlib.sha256(raw).hexdigest() != pointer["current"]["manifest_sha256"]:
            return None
        package = json.loads(raw)
        if package.get("schema") == LAB_SCHEMA and package.get("revision") == revision:
            files = package["files"]
            if isinstance(files, dict) and {"Data/MapInfos.rxdata", "Data/Tilesets.rxdata"} <= files.keys():
                return game, files
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None


def mapid_runtime_path(game):
    folder = game.resolve()
    return (folder.name == "runtime" and folder.parent.parent.name == "versions"
            and folder.parent.parent.parent.name == "BlueMapIDLabDeployment"
            and re.fullmatch(r"[a-f0-9]{40}", folder.parent.name) is not None)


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
                mid = int(match[1])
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
        labels = {str(key): (story, rank) for rank, (story, source) in enumerate(chapters) for key in source}
        for receipt in receipts["HOENN"]:
            mapping = receipt.get("maps")
            if isinstance(mapping, dict):
                stories.update({("HOENN", mid): labels[key] for key, mid in mapping.items()
                                if key in labels and type(mid) is int})
    coverage = project / "data/regions/sinnoh-coverage.json"
    if receipts["SINNOH"] and coverage.is_file():
        data = json.loads(coverage.read_text(encoding="utf-8-sig"))
        labels = {"SINNOH_" + area["symbol"]: (phase["section"], rank)
                  for rank, phase in enumerate(data["phases"]) for area in phase["areas"]}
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


def catalog(game, fallback="DECADES", *, project=None, deployment_files=None):
    data = game / "Data"
    if not has_local_data(game):
        raise ValueError("A pasta Data do perfil está redirecionada.")
    files = {}
    for path in data.glob("Map*.rxdata"):
        match = MAP_FILE.fullmatch(path.name)
        if (match and path.is_file() and not path.is_symlink()
                and (deployment_files is None or f"Data/{path.name}" in deployment_files)):
            mid = int(match[1])
            if mid and path.name == f"Map{mid:03}.rxdata":
                files[mid] = path
    index = data / "MapInfos.rxdata"
    raw_index = index.read_bytes() if index.is_file() and not index.is_symlink() else None
    if deployment_files is not None:
        expected = deployment_files["Data/MapInfos.rxdata"]
        if not raw_index or not isinstance(expected, dict) or hashlib.sha256(raw_index).hexdigest() != expected.get("sha256"):
            return []
    infos = loads(raw_index) if raw_index is not None else {}
    if not isinstance(infos, dict):
        raise ValueError("Índice MapInfos.rxdata inválido.")
    attrs = {key: value.attrs for key, value in infos.items()
             if type(key) is int and isinstance(value, RubyObject)}
    claims, verified, receipts = _read_receipts(data, files)
    stories = _story_labels(project or game.parent, receipts)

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
        if deployment_files is not None and mid not in attrs:
            continue
        chain = ancestry(mid)
        entry = attrs.get(mid, {})
        name = text(entry.get("@name")).strip() or f"Map{mid:03}"
        region = (LAB_REGIONS.get(mid // 1000, UNKNOWN)
                  if deployment_files is not None else identify(mid, chain))
        groups = []
        for parent in reversed(chain):
            label = text(attrs[parent].get("@name")).strip()
            if label and not _tag(label):
                groups.append(label)
            elif REGION_TAG.match(label):
                area = REGION_TAG.sub("", label).strip()
                if area:
                    groups.append(area)
        names = [*groups, REGION_TAG.sub("", name).strip()]
        order = entry.get("@order")
        order = order if type(order) is int else 100_000
        parent_order = attrs.get(chain[-1], {}).get("@order") if chain else order
        parent_order = parent_order if type(parent_order) is int else order
        chapter = stories.get((region, mid)) or story_path(region, names)
        story, rank = chapter or (next((label for label in names if label), name), 1_000_000 + parent_order)
        rows.append({"id": mid, "name": name, "region": region, "story": story,
                     "area": " / ".join(groups), "story_order": rank, "order": order,
                     "story_hub": _signature(name) == _signature(story),
                     "read_only": deployment_files is not None or mid > 999 or mapid_runtime_path(game),
                     "johto_patch": (region == "JOHTO" and 600 <= mid <= 699
                                     and mid in attrs and "JOHTO" in claims[mid])})
    return sorted(rows, key=lambda row: (row["story_order"], not row["story_hub"], row["order"], row["id"]))
