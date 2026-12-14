"""Audit MapID Android BGM across a verified delta or a full game tree (no saves read)."""
import argparse
import json
import re
import sys
import tarfile
from collections import Counter
from hashlib import sha256
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads, text

TARGET = {
    349: ("ROCK_TUNNEL_CENTER", "Kanto/1-21. Pokémon Center.mp3", 21),
    350: ("ROCK_TUNNEL_1F", "Kanto/1-34. Mt. Moon.mp3", 34),
    351: ("ROCK_TUNNEL_B1F", "Kanto/1-34. Mt. Moon.mp3", 34),
}
ADJACENT = "Kanto/1-32. Road to Cerulean City - Leaving Mt. Moon.mp3"
OLD_SHA256 = "204a52d5975bd8890093d3dfe68377d04c667211f5969e16b31b72d846173e88"
SHARED = {
    "VIRIDIAN_CITY": "PEWTER_CITY", "UNDERGROUND_NORTH": "PEWTER_CITY",
    "UNDERGROUND_SOUTH": "PEWTER_CITY", "ROUTE_5": "ROUTE_3",
    "ROUTE_6": "ROUTE_3", "UNDERGROUND_TUNNEL": "ROUTE_1",
}
AUDIO_EXT = {".ogg", ".mp3", ".wav", ".mid", ".midi", ".m4a", ".flac", ".opus", ".wma"}
REGIONS = ["Kanto", "Johto", "Hoenn", "Sinnoh", "Unova", "Kalos", "Alola",
           "Galar", "Paldea", "Décadas"]


def attrs(v):
    return getattr(v, "attrs", {})


def kanto(raw):
    if not raw:
        return {}, {}
    header, *lines = raw.decode("utf-8").splitlines()
    if not re.fullmatch(r"BLUE_KANTO_MUSIC_V1\tKANTO\t[0-9a-f]{64}", header):
        raise ValueError("Invalid Kanto music manifest")
    scope, tracks = {}, {}
    for line in lines:
        row = line.split("\t")
        if row[0] == "SCOPE":
            _, mid, symbol, flag = row
            mid = int(mid)
            if mid in scope or flag not in {"0", "1"}:
                raise ValueError(f"Invalid scope: {line}")
            scope[mid] = (symbol, flag == "1")
        elif row[0] == "MAP":
            _, mid, track, volume, pitch = row
            mid = int(mid)
            if mid in tracks or mid not in scope or scope[mid][1]:
                raise ValueError(f"Invalid map: {line}")
            if not 0 <= int(volume) <= 100 or not 50 <= int(pitch) <= 150:
                raise ValueError(f"Invalid MAP levels: {line}")
            tracks[mid] = (track, int(volume), int(pitch))
    return scope, tracks


def stage(raw):
    if sha256(raw).hexdigest() != OLD_SHA256:
        raise ValueError("POCO cue manifest not matching verified preimage; inspect instead of replacing")
    scope, tracks = kanto(raw)
    catalog = json.loads((ROOT / "data/kanto-music.json").read_text(encoding="utf-8"))
    catalog = {entry["number"]: entry for entry in catalog["files"] if entry["kind"] == "BGM"}
    for mid in (347, 348):
        if tracks[mid][0] != ADJACENT:
            raise ValueError("Route 9/10 cue changed")
    for mid, (symbol, cue, number) in TARGET.items():
        if scope.get(mid) != (symbol, False) or mid in tracks:
            raise ValueError(f"Unexpected Rock Tunnel map binding: {mid}")
        if catalog[number]["game_path"] != "Audio/BGM/" + cue:
            raise ValueError(f"Unexpected stock catalog track: {cue}")
        if (cue, 100, 100) not in tracks.values():
            raise ValueError(f"Cue not used by another map in this build: {cue}")
    if not raw.endswith(b"\n"):
        raise ValueError("Unexpected manifest line ending")
    sep = "\r\n" if raw.endswith(b"\r\n") else "\n"
    new = raw + (sep.join(f"MAP\t{mid}\t{cue}\t100\t100"
                         for mid, (_, cue, _) in TARGET.items()) + sep).encode("utf-8")
    new_scope, new_tracks = kanto(new)
    wanted = {mid: (cue, 100, 100) for mid, (_, cue, _) in TARGET.items()}
    if new_scope != scope or new_tracks != tracks | wanted:
        raise ValueError("Patch changed bindings outside the target maps")
    return new


def styles(data):
    if not data:
        return {}
    rows = loads(data)[2]
    result = {}
    for row in rows:
        result.setdefault(int(text(row[0])), (text(row[1]), text(row[2]), int(row[3])))
    return result


def stock(raw):
    result = {}
    if raw is not None:
        original = attrs(loads(raw))
        bgm = attrs(original.get("@bgm"))
        ops = set()
        for event in (original.get("@events") or {}).values():
            for page in attrs(event).get("@pages", []):
                for command in attrs(page).get("@list", []):
                    command = attrs(command)
                    op = command.get("@code")
                    parameters = command.get("@parameters", [])
                    if op in {241, 242}:
                        ops.add(op)
                    if op in {355, 655} and any(
                        re.search(r"pbBGM|bgm_(?:play|fade|stop)|autoplay_bgm", text(p), re.I)
                        for p in parameters
                    ):
                        ops.add("script")
        result = dict(autoplay=bool(original.get("@autoplay_bgm")),
                      track=text(bgm.get("@name")), volume=bgm.get("@volume"),
                      event_audio=sorted(ops, key=str))
    return result


def inventory(path):
    """Names and lengths only; a byte inventory does not prove playable audio."""
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Audio inventory must be an object with relative names as keys")
    for name, size in value.items():
        if type(size) is not int or size < 0 or "\\" in name or ":" in name or any(
            part in {"", ".", ".."} for part in name.split("/")
        ):
            raise ValueError("Invalid name or size in relative audio inventory")
    return {name: size for name, size in value.items()
            if PurePosixPath(name).suffix.lower() in AUDIO_EXT}


def map_metadata(raw):
    if not raw:
        return {}
    records = loads(raw)
    if not isinstance(records, dict):
        raise ValueError("Unexpected compiled map_metadata.dat shape")
    result = {}
    for mid, record in records.items():
        if not isinstance(mid, int):
            raise ValueError("Unexpected compiled map metadata ID")
        item = attrs(record)
        if getattr(record, "name", None) != "GameData::MapMetadata":
            raise ValueError("Unexpected compiled map metadata class")
        flag = item.get("@dark_map")
        if flag is not None and type(flag) is not bool:
            raise ValueError(f"Unexpected compiled darkness flag for {mid}")
        result[mid] = {"dark_map": bool(flag), "dark_map_attribute_present": "@dark_map" in item}
    return result


def locate(audio, cue, exact):
    if not cue or "\\" in cue or ":" in cue or any(
        part in {"", ".", ".."} for part in cue.split("/")
    ):
        return "invalid_cue"
    if audio is None:
        return "asset_tree_not_available"
    if cue in audio and audio[cue]:
        return "present_exact"
    # Native lookup appends extensions even when the cue contains periods.
    # The inventory is evidence of candidate files, not of JoiPlay decoding.
    if not exact:
        found = [name for name, n in audio.items()
                 if n and PurePosixPath(name).suffix.lower() in AUDIO_EXT
                 and str(PurePosixPath(name).with_suffix("")) == cue]
        if len(found) == 1:
            return "present_extension_candidate"
        if len(found) > 1:
            return "multiple_extension_candidates"
    if any(name.casefold() == cue.casefold() or
           (not exact and str(PurePosixPath(name).with_suffix("")).casefold() == cue.casefold())
           for name in audio):
        return "case_extension_or_empty_mismatch"
    return "asset_missing"


def audit(index, reader, raw_cues, audio, style_rows, known_source, overlays=(), metadata=None):
    scope, tracks = kanto(raw_cues)
    by_symbol = {symbol: tracks[mid] for mid, (symbol, skip) in scope.items()
                 if not skip and mid in tracks}
    region_counts = {}
    rows = []
    for mid, info in sorted(index.items()):
        if not isinstance(mid, int) or mid < 0:
            raise ValueError("Unexpected map index key")
        region = REGIONS[mid // 1000] if mid // 1000 < len(REGIONS) else "Especial/fora da faixa"
        canonical = f"Data/Map{mid:03d}.rxdata"
        map_data = reader(canonical)
        alternate = f"Data/Map{mid:04d}.rxdata"
        alternate_available = alternate != canonical and reader(alternate) is not None
        original, error = {}, None
        if map_data is not None:
            try:
                original = stock(map_data)
            except (ValueError, KeyError, TypeError, UnicodeError, AttributeError, IndexError) as exc:
                error = str(exc)
        symbol, preserved = scope.get(mid, ("", False))
        row = {"id": mid, "name": text(attrs(info).get("@name")),
               "compiled_metadata": None if metadata is None else metadata.get(mid),
               "region_by_id": region, "original_metadata": original, "stock_error": error,
               "map_body_in_input": map_data is not None, "canonical_map_path": canonical,
               "noncanonical_map_copy": alternate if alternate_available else None, "symbol": symbol,
               "preserved_kanto_map": preserved, "runtime_overlays_need_review": list(overlays)}
        style = style_rows.get(mid)
        cue = None
        if style is not None:
            mode, candidate, volume = style
            if mode == "mute":
                row["result"] = "explicit_mute_setting"
            elif mode == "custom" and locate(audio, candidate, True) == "present_exact":
                cue = ("custom", candidate, volume, True)
            else:
                row["custom_candidate_state"] = locate(audio, candidate, True)
        elif not preserved and symbol:
            item = tracks.get(mid)
            item = item or by_symbol.get(SHARED.get(symbol))
            if item:
                state = locate(audio, item[0], True)
                if state in {"present_exact", "asset_tree_not_available"}:
                    cue = ("kanto_manifest", item[0], item[1], True)
                else:
                    row["kanto_candidate_state"] = state
        if "result" not in row:
            if not cue and original.get("autoplay") and original.get("track"):
                cue = ("native", original["track"], original["volume"], False)
            if cue:
                origin, path, volume, exact = cue
                row.update(config_source=origin, cue=path, volume=volume,
                           result="configured_volume_zero" if volume == 0 else locate(audio, path, exact))
                if origin == "native":
                    night = path + "_n"
                    row["optional_native_night"] = {"cue": night, "state": locate(audio, night, False)}
            elif map_data is None:
                row["result"] = "map_body_not_available"
            elif error:
                row["result"] = "map_parse_needs_review"
            elif original.get("event_audio"):
                row["result"] = "event_audio_requires_review"
            else:
                row["result"] = "no_static_autoplay_cue"
        rows.append(row)
        region_counts.setdefault(region, Counter())[row["result"]] += 1
    return dict(input_kind=known_source, map_count=len(rows),
                map_bodies_available=sum(row["map_body_in_input"] for row in rows),
                assets_available=audio is not None,
                noncanonical_map_copies=sum(row["noncanonical_map_copy"] is not None for row in rows),
                outcomes=Counter(row["result"] for row in rows),
                by_region=region_counts, maps=rows,
                notes=["Static evidence only; present files are not proof of decoding, playback or device volume.",
                       "Missing autoplay can mean inherited BGM or scripted cues, not necessarily a bug.",
                       "Map IDs' thousand ranges describe this project registry, not runtime region state.",
                       "Kanto candidates require regional runtime activation; regular entry may use a scene or script.",
                       "A POCO source delta is not the installed game or subsequent update. No saves are read."])


def load_archive():
    base = ROOT / "android/poco-20261213"
    cfg = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    packed = (base / cfg["artifact"]["name"]).read_bytes()
    if len(packed) != cfg["artifact"]["bytes"] or sha256(packed).hexdigest() != cfg["artifact"]["sha256"]:
        raise ValueError("Unexpected source delta")
    wanted = re.compile(r"Data/(?:Map[0-9]{3,4}\.rxdata|MapInfos\.rxdata|blue-kanto-music\.txt)")
    files = {}
    with tarfile.open(base / cfg["artifact"]["name"], "r:gz") as archive:
        for member in archive:
            if not wanted.fullmatch(member.name):
                continue
            expected = cfg["files"][member.name]
            if not member.isfile() or member.size != expected["bytes"] or member.name in files:
                raise ValueError(f"Unexpected {member.name}")
            body = archive.extractfile(member).read()
            if sha256(body).hexdigest() != expected["sha256"]:
                raise ValueError(f"Integrity error {member.name}")
            files[member.name] = body
    return files, cfg["maps_in_index"]


def inspect(out, game, audio_inventory=None):
    if game:
        game = game.resolve()
        data = game / "Data"
        if data.is_symlink() or not data.is_dir() or not data.resolve().is_relative_to(game):
            raise ValueError("Missing or non-local Data directory")
        # Enforce Android filename spelling even when the snapshot is inspected on Windows.
        names = {entry.name: entry for entry in data.iterdir()}
        def read(name):
            parts = PurePosixPath(name).parts
            if len(parts) != 2 or parts[0] != "Data":
                return None
            path = names.get(parts[1])
            return path.read_bytes() if path and not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(game) else None
        audio_root = game / "Audio/BGM"
        audio = {p.relative_to(audio_root).as_posix(): p.stat().st_size
                 for p in audio_root.rglob("*") if p.suffix.lower() in AUDIO_EXT and
                 p.is_file() and p.resolve().is_relative_to(game)} if audio_root.is_dir() else None
        if audio_inventory:
            audio = inventory(audio_inventory)
        raw_index = read("Data/MapInfos.rxdata")
        if raw_index is None:
            raise ValueError("Canonical Data/MapInfos.rxdata is absent")
        index = loads(raw_index)
        compiled = read("Data/map_metadata.dat")
        overlays = [path.relative_to(game).as_posix() for path in (game / "Data").glob("blue-mapid-poco-av/*.rb")]
        result = audit(index, read, read("Data/blue-kanto-music.txt"), audio,
                       styles(read("Data/blue-music.rxdata")), "provided_game_tree", overlays,
                       metadata=map_metadata(compiled) if compiled is not None else None)
        result["map_index_sha256"] = sha256(raw_index).hexdigest()
        result["compiled_map_metadata_sha256"] = sha256(compiled).hexdigest() if compiled else None
        result["audio_evidence"] = "names_and_sizes_only" if audio_inventory else "scanned_local_filenames_and_sizes"
        return result
    files, count = load_archive()
    index = loads(files["Data/MapInfos.rxdata"])
    if len(index) != count or not set(TARGET) <= index.keys():
        raise ValueError("Verified index mismatch")
    original = files["Data/blue-kanto-music.txt"]
    patched = stage(original)
    with (out / "blue-kanto-music.txt").open("xb") as handle:
        handle.write(patched)
    return audit(index, files.get, patched, None, {}, "verified_20261213_source_delta")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--game", type=Path, help="No-save full build source; omit to audit archived delta")
    cli.add_argument("--output", type=Path, required=True, help="New empty directory outside the game")
    cli.add_argument("--audio-inventory", type=Path,
                     help="Use a JSON object of Audio/BGM-relative names to lengths rather than copying tracks")
    cli.add_argument("--require-complete", action="store_true",
                     help="Fail if any native map under this exact index is absent/unreadable or no BGM inventory is available")
    args = cli.parse_args()
    if not args.game and (args.audio_inventory or args.require_complete):
        cli.error("--audio-inventory and --require-complete need --game")
    out = args.output.resolve()
    if args.game and out.is_relative_to(args.game.resolve()):
        cli.error("Output cannot be inside the game")
    out.mkdir(parents=True, exist_ok=False)
    result = inspect(out, args.game, args.audio_inventory)
    with (out / "android-bgm-audit.json").open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "maps"}, ensure_ascii=False))
    for row in result["maps"]:
        if row["id"] in TARGET:
            print(json.dumps(row, ensure_ascii=False))
    if args.require_complete and (result["map_bodies_available"] != result["map_count"] or
                                  any(row["stock_error"] for row in result["maps"]) or
                                  not result["assets_available"]):
        raise SystemExit("Incomplete collection; review the report; not an all-map audit")


if __name__ == "__main__":
    main()
