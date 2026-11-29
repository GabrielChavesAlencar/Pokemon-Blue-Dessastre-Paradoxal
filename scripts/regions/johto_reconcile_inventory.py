"""Local, read-only Johto 82→100 reconciliation. Does not run Game.exe.

Inspect a previously prepared game tree and (optionally) the original
private OFFLINE12 ZIP. Output is an inventory, not a release receipt,
license grant, map reservation or gameplay proof. No files are written.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from zipfile import BadZipFile

# This importer provides the established project bootstrap, private archive
# verifier, safe file path helper and inert Ruby Marshal reader.
sys.dont_write_bytecode = True
import johto_main_preview as preview


def read(game: Path, name: str, *, required: bool = False, limit: int = 16_000_000):
    path = preview.local_target(game, name)
    if not path.exists() and not required:
        return None
    if not path.is_file() or path.stat().st_size > limit:
        raise ValueError(f"Arquivo ausente, inesperado ou maior que o limite: {name}")
    return path.read_bytes()


def object_attrs(value, name: str) -> dict:
    if not isinstance(value, preview.RubyObject) or value.name != name:
        raise ValueError(f"Objeto RMXP inválido: esperava {name}")
    return value.attrs


def asset(game: Path, directory: str, name: str, extensions: tuple[str, ...]) -> dict:
    # An asset label from Marshal is data, never an unrestricted local path.
    if not name or "/" in name or "\\" in name or ":" in name or name in (".", ".."):
        return {"name": name, "present": False}
    for extension in extensions:
        path = preview.local_target(game, f"{directory}/{name}{extension}")
        if path.is_file():
            return {"name": name, "present": True, "path": path.relative_to(game).as_posix()}
    return {"name": name, "present": False}


def inspect_map(game: Path, blob: bytes, tilesets: list) -> dict:
    props = object_attrs(preview.loads(blob), "RPG::Map")
    width, height, tid = props["@width"], props["@height"], props["@tileset_id"]
    if not (type(width) is int and 3 <= width <= 300
            and type(height) is int and 3 <= height <= 300
            and type(tid) is int and 0 < tid < len(tilesets)):
        raise ValueError("Dimensões ou ID do tileset inválidos")
    geometry = props["@data"]
    shape, _ = preview.visual.table_values(geometry.data, 3)
    if shape != (width, height, 3):
        raise ValueError("Dimensões da tabela de terreno não correspondem ao mapa")

    tileset = object_attrs(tilesets[tid], "RPG::Tileset")
    events, warps, handlers, sprites = [], [], set(), set()
    for eid, event in sorted(props["@events"].items()):
        row = object_attrs(event, "RPG::Event")
        x, y = row["@x"], row["@y"]
        pages = row["@pages"]
        entry = {"id": eid, "name": preview.text(row["@name"]), "at": [x, y],
                 "pages": len(pages), "within_bounds": 0 <= x < width and 0 <= y < height}
        events.append(entry)
        for index, page in enumerate(pages, 1):
            page = object_attrs(page, "RPG::Event::Page")
            graphic = object_attrs(page["@graphic"], "RPG::Event::Page::Graphic")
            name = preview.text(graphic["@character_name"])
            if name:
                sprites.add(name)
            for operation in page["@list"]:
                command = object_attrs(operation, "RPG::EventCommand")
                params = command["@parameters"]
                if command["@code"] == 201:
                    direct = len(params) >= 4 and params[0] == 0 and all(
                        type(x) is int for x in params[1:4])
                    warps.append({"event": eid, "page": index,
                                  "target": list(params[1:4]) if direct else None})
                if command["@code"] in (355, 655) and params:
                    handlers.update(re.findall(
                        r"\bBlueJohto[A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*",
                        preview.text(params[0])))
    tileset_name = preview.text(tileset["@tileset_name"])
    autotiles = sorted({preview.text(s) for s in tileset["@autotile_names"] if s})
    bgm = props.get("@bgm")
    bgm_name = preview.text(object_attrs(bgm, "RPG::AudioFile")["@name"]) if bgm else ""
    return {"sha256": preview.sha(blob), "size": [width, height], "tileset_id": tid,
            "tileset": asset(game, "Graphics/Tilesets", tileset_name, (".png",)),
            "autotiles": [asset(game, "Graphics/Autotiles", x, (".png",)) for x in autotiles],
            "event_sprites": [asset(game, "Graphics/Characters", x, (".png",)) for x in sorted(sprites)],
            "events": events, "event_page_count": sum(x["pages"] for x in events),
            "direct_or_unresolved_warps": warps, "johto_script_handlers": sorted(handlers),
            "bgm": asset(game, "Audio/BGM", bgm_name, (".ogg", ".mp3", ".wav")) if bgm_name else None,
            "autoplay_bgm": bool(props.get("@autoplay_bgm"))}


def pbs_inventory(game: Path, trusted_ids: set[int]) -> dict:
    ordinary_headers, connections, files = {}, [], {}
    for path in sorted(preview.local_target(game, "PBS").glob("*.txt")):
        match = re.fullmatch(r"(trainer_types|trainers|encounters|map_connections|map_metadata)(?:_.*)?\.txt",
                             path.name, re.IGNORECASE)
        if not match or path.is_symlink():
            continue
        rel = f"PBS/{path.name}"
        family = match[1].lower()
        blob = read(game, rel, required=True)
        files[rel] = preview.sha(blob)
        if family == "map_connections":
            for line in blob.decode("utf-8-sig").splitlines():
                cells = [x.strip() for x in line.split("#", 1)[0].split(",")]
                if len(cells) == 6 and cells[0].isdigit() and cells[3].isdigit():
                    if {int(cells[0]), int(cells[3])} & trusted_ids:
                        connections.append({"pbs": rel, "fields": cells})
        elif family == "map_metadata":
            headers = re.findall(r"^\s*\[([0-9]+)\]", blob.decode("utf-8-sig"), flags=re.MULTILINE)
            ordinary_headers[rel] = sorted({int(x) for x in headers} & trusted_ids)
        else:
            headers = preview.johto_qa.pbs_headers(blob, family)
            if family == "encounters":
                ordinary_headers[rel] = sorted(headers & trusted_ids)
            else:
                entries = (x for x in headers
                           if (x[0] if isinstance(x, tuple) else x).startswith("BLUE_JOHTO_"))
                ordinary_headers[rel] = [list(x) if isinstance(x, tuple) else x
                                         for x in sorted(entries, key=lambda x: (isinstance(x, tuple), x))]
    return {"sha256": files, "johto_pbs_sections": ordinary_headers,
            "connections_touching_hash_matched_johto_maps": connections,
            "compiled_runtime_verified": False}


def reconciliation(game: Path, offline12: Path | None = None) -> dict:
    game = game.absolute()
    if game.is_symlink() or not game.is_dir():
        raise ValueError("--game precisa ser a pasta real da cópia preparada")
    ids = sorted(preview.PREVIEW_IDS)
    infos_blob = read(game, "Data/MapInfos.rxdata", required=True)
    tiles_blob = read(game, "Data/Tilesets.rxdata", required=True)
    infos, tilesets = preview.loads(infos_blob), preview.loads(tiles_blob)
    if not isinstance(infos, dict) or not isinstance(tilesets, list):
        raise ValueError("MapInfos/Tilesets principal não corresponde aos tipos RMXP")
    occupants = preview.preview_map_conflicts(game, infos)

    source = json.loads((preview.ROOT / "data/regions/johto-source.json").read_text("utf-8"))["source"]
    offline_files, source_rows, offline_sha = {}, {}, None
    if offline12 is not None:
        if preview.johto_qa.checksum(preview.johto_qa.regular(offline12)) != preview.PINNED_SHA:
            raise ValueError("Somente o pacote OFFLINE12 original de SHA fixo é aceito")
        offline_files, stage, offline_sha = preview.johto_qa.archive_payload(
            offline12, source["archive_sha256"])
        source_rows = {x["destination_id"]: x for x in stage["maps"]}
        if len(stage["maps"]) != len(preview.STAGED_IDS) or set(source_rows) != preview.STAGED_IDS:
            raise ValueError("Inventário privado não corresponde aos 82 MapIDs legados")

    manifest = {}
    proof_state = "no_claim"
    # The receipt is only a provenance input. An occupied MapID alone is not
    # Johto, and a map changed after the receipt remains unattributed here.
    proof_path = game / preview.PROOF
    if proof_path.exists() or proof_path.is_symlink():
        try:
            manifest = preview.scoped_bedroom_proof(
                game, accept_audited_live_maps=True, allow_changed_map_bytes=True) or {}
            if manifest:
                proof_state = "legacy_receipt_identified"
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
            proof_state = "legacy_receipt_invalid"
    known = manifest.get("file_hashes", {})
    matched = set()
    maps = []
    for mid in ids:
        path = f"Data/Map{mid:03}.rxdata"
        from_offline = source_rows.get(mid, {})
        row = {"id": mid, "legacy_input": mid in preview.STAGED_IDS,
               "additional": mid not in preview.STAGED_IDS,
               "authored_label": preview.visual.NEW_MAPS.get(mid, (None, None))[0],
               "authored_parent": preview.visual.NEW_MAPS.get(mid, (None, None))[1],
               "source_id": from_offline.get("source_id"), "source_key": from_offline.get("symbol"),
               "offline12_sha256": preview.sha(offline_files[path]) if path in offline_files else None,
               "occupancy": occupants.get(mid, []), "state": "absent"}
        maps.append(row)
        if row["occupancy"]:
            row["state"] = "occupied_unattributed"
        expect = known.get(path)
        if not isinstance(expect, str) or not re.fullmatch("[a-f0-9]{64}", expect):
            continue
        try:
            native = read(game, path)
            if native is None:
                row["state"] = "receipt_file_missing"
            elif preview.sha(native) != expect:
                row["state"] = "receipt_hash_differs"
                row["observed_sha256"] = preview.sha(native)
            elif mid not in infos:
                row["state"] = "receipt_matches_file_but_not_index"
            else:
                row.update(inspect_map(game, native, tilesets))
                map_info = object_attrs(infos[mid], "RPG::MapInfo")
                row["installed_label"] = preview.text(map_info["@name"])
                row["state"] = "local_johto_receipt_matches"
                matched.add(mid)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, IndexError):
            row["state"] = "receipt_map_cannot_be_read"

    pbs = pbs_inventory(game, matched)
    boot = read(game, f"{preview.PLUGIN}/Boot.rb")
    boot_expected = known.get(f"{preview.PLUGIN}/Boot.rb")
    boot_matches = boot is not None and preview.sha(boot) == boot_expected
    return {
        "schema": 1, "region": "JOHTO", "status": "LOCAL_STATIC_INVENTORY_NOT_ACCEPTANCE",
        "offline12": {"expected_count": len(preview.STAGED_IDS), "file_supplied": offline12 is not None,
                      "archive_sha256": offline_sha, "distribution_approved": False},
        "donor": {"pinned_sha256": source["archive_sha256"], "archive_read": False,
                  "distribution_approved": source["distribution_approved"],
                  "credits_required": source["credits_required"]},
        "shared_preview": {"expected_count": len(ids), "additional_count": len(ids) - len(preview.STAGED_IDS),
                           "local_receipt": proof_state, "matched_rows": len(matched),
                           "missing_or_unattributed_ids": sorted(set(ids) - matched),
                           "map_infos_sha256": preview.sha(infos_blob),
                           "tilesets_sha256": preview.sha(tiles_blob),
                           "boot_sha256": preview.sha(boot) if boot is not None else None,
                           "boot_matches_receipt": boot_matches,
                           "runtime_chunks_present_in_matching_boot": [name for name in preview.RUNTIME
                               if boot_matches and (preview.ROOT / "scripts/regions" / name).read_bytes() in boot]},
        "maps": maps, "pbs": pbs,
        "launch_attempted": False, "native_gameplay_verified": False, "android_verified": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--offline12", type=Path, help="ZIP privado original (opcional; não será extraído)")
    args = parser.parse_args()
    try:
        result = reconciliation(args.game, args.offline12)
    except (ValueError, OSError, TypeError, KeyError, AttributeError, IndexError, BadZipFile) as err:
        parser.exit(2, f"Inventário local Johto indisponível: {err}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
