"""Versioned, event-preserving Johto map TILE edits.

Only JSON patches belong in GitHub. Native RXDATA/graphics/Saves remain local.
The same patch is used when constructing Johto from OFFLINE12 and when
refreshing an already installed Blue-Story Game.exe.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from build_johto_elm_lab_v1 import table_values
from johto_opening import set_tiles
from server.ruby_marshal import RubyObject, text

REGION_IDS = frozenset(range(600, 700))
SCHEMA = 1
MAX_EDITS = 9000
RELATIVE = Path("data/regions/johto-map-edits")


class PatchError(ValueError):
    pass


def map_id(value):
    if type(value) is not int or value not in REGION_IDS:
        raise PatchError("Somente mapas Johto Map600–Map699 podem ser editados")
    return value


def patch_path(project: Path, mid: int):
    return Path(project) / RELATIVE / f"Map{map_id(mid):03}.json"


def digest(raw: bytes):
    return hashlib.sha256(raw).hexdigest()


def read_patch(project: Path, mid: int):
    path = patch_path(project, mid)
    if not path.is_file():
        return None
    if path.is_symlink() or path.stat().st_size > 800_000:
        raise PatchError("Patch de Johto inválido ou grande demais")
    return validate_patch_format(json.loads(path.read_text("utf-8")), mid)


def validate_patch_format(data: dict, mid: int):
    mid = map_id(mid)
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or data.get("map_id") != mid:
        raise PatchError("Formato ou MapID do patch Johto inválido")
    name = data.get("tileset")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_ ().-]{1,120}", name):
        raise PatchError("Nome do tileset Johto inválido")
    rows = data.get("edits")
    if not isinstance(rows, list) or len(rows) > MAX_EDITS:
        raise PatchError("Número de alterações Johto inválido")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"x", "y", "z", "before", "after"}:
            raise PatchError("Patch Johto exige x,y,z,before,after")
        if any(type(row[k]) is not int for k in row):
            raise PatchError("Coordenadas/tiles devem ser inteiros")
        if not (0 <= row["x"] < 300 and 0 <= row["y"] < 300
                and 0 <= row["z"] < 3 and 0 <= row["before"] <= 65535
                and 0 <= row["after"] <= 65535):
            raise PatchError("Alteração Johto fora dos limites")
        key = row["x"], row["y"], row["z"]
        if key in seen or row["before"] == row["after"]:
            raise PatchError("Patch Johto duplicado ou sem mudança")
        seen.add(key)
    validate_event_moves(data.get("events", []), limit=300)
    return data


def validate_event_moves(moves, *, limit=10000):
    if not isinstance(moves, list) or len(moves) > 150:
        raise PatchError("Lista de eventos Johto inválida")
    seen_events = set()
    for move in moves:
        if not isinstance(move, dict) or set(move) != {
                "id", "name", "before", "after", "warp_before", "warp_after"}:
            raise PatchError("Patch de evento exige id,nome,posições e transferências")
        eid = move["id"]
        if type(eid) is not int or not 1 <= eid < 100_000 or eid in seen_events:
            raise PatchError("ID de evento Johto inválido ou duplicado")
        seen_events.add(eid)
        if not isinstance(move["name"], str) or not 0 < len(move["name"]) <= 128:
            raise PatchError("Nome do evento inválido")
        for key in ("before", "after"):
            point = move[key]
            if (not isinstance(point, list) or len(point) != 2
                    or any(type(n) is not int or not 0 <= n < limit for n in point)):
                raise PatchError("Posição de evento fora dos limites")
        for key in ("warp_before", "warp_after"):
            dest = move[key]
            if dest is not None and (not isinstance(dest, list) or len(dest) != 3
                    or any(type(n) is not int or not 0 <= n < 10000 for n in dest)):
                raise PatchError("Destino da escada/porta inválido")
        if ((move["warp_before"] is None) != (move["warp_after"] is None)
                or move["warp_before"] is not None
                and move["warp_before"][0] != move["warp_after"][0]):
            raise PatchError("O editor não pode criar transferências nem trocar a região de destino")
        if move["before"] == move["after"] and move["warp_before"] == move["warp_after"]:
            raise PatchError("Evento sem alteração no patch")


def encode_patch(data: dict) -> bytes:
    data = validate_patch_format(data, data["map_id"])
    return (json.dumps(data, ensure_ascii=False, sort_keys=True,
                       indent=2) + "\n").encode("utf-8")


def _protected_positions(map_obj, mid, extra=()):
    protected = set(extra)
    for event in map_obj.attrs.get("@events", {}).values():
        if not isinstance(event, RubyObject):
            raise PatchError("Evento desconhecido no mapa Johto")
        protected.add((event.attrs.get("@x"), event.attrs.get("@y")))
        for page in event.attrs.get("@pages", []):
            for command in page.attrs.get("@list", []):
                if command.attrs.get("@code") != 201:
                    continue
                vals = command.attrs.get("@parameters", [])
                if len(vals) >= 4 and vals[0] == 0 and vals[1] == mid:
                    protected.add((vals[2], vals[3]))
    return protected


def native_tileset(map_obj, tilesets):
    tid = map_obj.attrs.get("@tileset_id")
    if not isinstance(tilesets, list) or type(tid) is not int or not 0 < tid < len(tilesets):
        raise PatchError("Índice do tileset inválido")
    tileset = tilesets[tid]
    if not isinstance(tileset, RubyObject):
        raise PatchError("Tileset inválido")
    return tileset.attrs


def inspect_native_map(map_obj, tilesets):
    if not isinstance(map_obj, RubyObject) or map_obj.name != "RPG::Map":
        raise PatchError("O arquivo não é um mapa RPG::Map válido")
    a = map_obj.attrs
    tileset = native_tileset(map_obj, tilesets)
    name = text(tileset.get("@tileset_name"))
    (width, height, depth), cells = table_values(a["@data"].data, 3)
    if (width, height, depth) != (a["@width"], a["@height"], 3):
        raise PatchError("Dimensões nativas do mapa divergentes")
    _, flags = table_values(tileset["@passages"].data, 1)
    return name, width, height, list(cells), flags


def inspect_map(map_obj, tilesets, mid):
    map_id(mid)
    return inspect_native_map(map_obj, tilesets)


def apply_event_moves(map_obj, mid, w, h, moves, validate_warp=None):
    validate_event_moves(moves)
    events_updated = 0
    for row in moves:
        eid = row["id"]
        event = map_obj.attrs.get("@events", {}).get(eid)
        if not isinstance(event, RubyObject) or text(event.attrs.get("@name")) != row["name"]:
            raise PatchError(f"Map{mid}: evento #{eid} mudou desde o patch")
        if row["name"] == "JH_NEW_GAME_PROFILE":
            raise PatchError("Não mover o inicializador de personagem do quarto")
        old, new = tuple(row["before"]), tuple(row["after"])
        if new[0] >= w or new[1] >= h:
            raise PatchError(f"Map{mid}: evento fora do mapa")
        current = event.attrs["@x"], event.attrs["@y"]
        if current not in (old, new):
            raise PatchError(f"Map{mid}: coordenada atual do evento #{eid} diverge")
        commands = [
            command for page in event.attrs.get("@pages", [])
            for command in page.attrs.get("@list", [])
            if command.attrs.get("@code") == 201
            and len(command.attrs.get("@parameters", [])) >= 4
            and command.attrs["@parameters"][0] == 0
        ]
        if len(commands) > 1:
            raise PatchError("Evento possui múltiplas transferências; editar manualmente no RMXP")
        current_warp = ([*commands[0].attrs["@parameters"][1:4]]
                        if commands else None)
        if current_warp not in (row["warp_before"], row["warp_after"]):
            raise PatchError("Transferência do evento mudou desde a leitura")
        if new != current:
            for other_id, other in map_obj.attrs.get("@events", {}).items():
                if other_id != eid and (other.attrs.get("@x"),other.attrs.get("@y")) == new:
                    raise PatchError("Outro evento já ocupa a posição escolhida")
            event.attrs["@x"], event.attrs["@y"] = new
            events_updated += 1
        if commands and current_warp != row["warp_after"]:
            if validate_warp:
                validate_warp(*row["warp_after"])
            commands[0].attrs["@parameters"][2:4] = row["warp_after"][1:3]
            events_updated += 1
    return events_updated


def apply_native_tiles(map_obj, mid, w, h, cells, flags, edits, extra=()):
    protected = _protected_positions(map_obj, mid, extra)
    changes = []
    for item in edits:
        x, y, z = item["x"], item["y"], item["z"]
        if not 0 <= x < w or not 0 <= y < h or not 0 <= z < 3:
            raise PatchError(f"Map{mid}: coordenada fora do tamanho do mapa")
        old, new = item["before"], item["after"]
        if not 0 <= new <= 65535 or new >= len(flags) and new != 0:
            raise PatchError(f"Map{mid}: tile não existe nesse tileset: {new}")
        if (x, y) in protected and new and (flags[new] & 15) == 15:
            raise PatchError(f"Map{mid}: tile sólido bloquearia spawn/evento/warp em {x},{y}")
        index = x + w * (y + h * z)
        current = cells[index]
        if current == new:
            continue
        if current != old:
            raise PatchError(f"Map{mid} célula {x},{y},{z}: conflito (atual={current}, esperado={old})")
        changes.append((x, y, z, new))
    if changes:
        set_tiles(map_obj, changes)
    return len(changes)


def apply_patch(map_obj, tilesets, mid: int, patch: dict):
    """Idempotent. Refuse cells that other changes edited since the patch base."""
    data = validate_patch_format(patch, mid)
    name, w, h, cells, flags = inspect_map(map_obj, tilesets, mid)
    if data["tileset"] != name:
        raise PatchError(f"Map{mid}: tileset alterado, patch não aplicado ({name})")
    events_updated = apply_event_moves(map_obj, mid, w, h, data.get("events", []))
    spawn = {(6, 7)} if mid == 674 else ()
    return events_updated + apply_native_tiles(map_obj, mid, w, h, cells, flags, data["edits"], spawn)


def apply_project_patches(maps: dict, tilesets: list, project: Path):
    """Use inside Johto builder AFTER map repairs/HGSS import, BEFORE serializing."""
    report = {}
    for mid in sorted(REGION_IDS.intersection(maps)):
        patch = read_patch(project, mid)
        if patch:
            report[mid] = apply_patch(maps[mid], tilesets, mid, patch)
    return report


def sync_installed(project: Path, game: Path):
    """Apply newly published patches to an existing Johto preview only.

    Back up the native maps and proof; preserve NPCs, all other regions and
    saves. Re-running is a no-op when all target tiles already match.
    """
    import os
    import shutil
    import uuid
    from server.ruby_marshal import loads
    from stage import serialize
    import johto_qa

    project, game = Path(project).resolve(), Path(game).resolve()
    proof = game / "Data/blue-johto-main-preview.json"
    if not proof.is_file() or proof.is_symlink():
        return {"changed": False, "reason": "Prévia Johto não instalada"}
    patches_by_id = {mid: read_patch(project, mid) for mid in sorted(REGION_IDS)
                     if patch_path(project, mid).is_file()}
    if not patches_by_id:
        return {"changed": False, "maps": [], "reason": "Nenhum patch Johto publicado"}
    manifest = json.loads(proof.read_text("utf-8"))
    if (manifest.get("region") != "JOHTO" or
            not isinstance(manifest.get("file_hashes"), dict)):
        raise PatchError("Manifesto Johto inválido; não atualizar mapas manualmente")
    tiles_path = game / "Data/Tilesets.rxdata"
    if not tiles_path.is_file() or tiles_path.is_symlink():
        raise PatchError("Tilesets de Johto não instalados")
    sets = loads(tiles_path.read_bytes())
    new_blobs = {}
    counts = {}
    for mid, data in patches_by_id.items():
        path = game / "Data" / f"Map{mid:03}.rxdata"
        if not path.is_file() or path.is_symlink():
            raise PatchError(f"Map{mid:03} não instalado; não criar mapa fictício")
        raw = path.read_bytes()
        patch_hash = digest(patch_path(project, mid).read_bytes())
        if (manifest.get("map_studio_local_events", {}).get(str(mid))
                and manifest.get("editor_map_patches", {}).get(str(mid)) == patch_hash
                and manifest["file_hashes"].get(f"Data/Map{mid:03}.rxdata") == digest(raw)):
            continue
        obj = loads(raw)
        written = apply_patch(obj, sets, mid, data)
        counts[mid] = written
        if written:
            new_blobs[path] = serialize(obj, johto_qa.EVENT_CLASSES)
            manifest["file_hashes"][f"Data/Map{mid:03}.rxdata"] = digest(new_blobs[path])
        manifest.setdefault("editor_map_patches", {})[str(mid)] = patch_hash
    old_proof = json.loads(proof.read_text("utf-8"))
    if not new_blobs and old_proof.get("editor_map_patches") == manifest.get("editor_map_patches"):
        return {"changed": False, "maps": [], "reason": "Mapas já atualizados"}
    new_blobs[proof] = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    backup = project / ".blue-backups" / ("johto-map-sync-" + uuid.uuid4().hex)
    backup.mkdir(parents=True, exist_ok=False)
    original = {}
    written = []
    temporary = []
    try:
        for path, blob in new_blobs.items():
            original[path] = path.read_bytes()
            (backup / path.name).write_bytes(original[path])
            dest = path.with_name(path.name + ".johto-patch-tmp")
            if dest.exists() or dest.is_symlink():
                raise PatchError("Temporário do patch Johto já existe")
            dest.write_bytes(blob)
            temporary.append(dest)
        for path, blob in new_blobs.items():
            staged = path.with_name(path.name + ".johto-patch-tmp")
            if digest(staged.read_bytes()) != digest(blob):
                raise PatchError("Falha de integridade ao salvar patch Johto")
            os.replace(staged, path)
            written.append(path)
        return {"changed": True, "maps": sorted(mid for mid, n in counts.items() if n),
                "backup": str(backup), "reason": "Tiles publicados aplicados ao Game.exe"}
    except BaseException:
        for path in reversed(written):
            shutil.copy2(backup / path.name, path)
        raise
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)
