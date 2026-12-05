"""Local RPG Maker XP editor with backup and GitHub map patches."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))

from server.ruby_marshal import RubyObject, loads, text
from stage import serialize
import johto_qa
import johto_map_patches as patches
import map_studio_catalog as library
import map_studio_events as event_editor
import map_studio_history as history

REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
UI = ROOT / "web/johto-map-editor.html"
MAX_REQUEST = 1_500_000
MAX_MAP_BYTES = 20_000_000
LOCK = threading.RLock()


class EditorError(Exception):
    def __init__(self, message: str, code: int = 400):
        super().__init__(message)
        self.code = code


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _file(path):
    if path.is_symlink() or not path.is_file():
        raise EditorError("Arquivo esperado não encontrado na instalação: " + path.name, 404)
    return path


def _game_map(game: Path, mid: int):
    if type(mid) is not int or not 1 <= mid <= 9999:
        raise EditorError("Selecione um MapID válido.")
    if not library.has_local_data(game):
        raise EditorError("A pasta Data do perfil está redirecionada.")
    target = game / "Data" / f"Map{mid:03}.rxdata"
    _file(target)
    if target.stat().st_size > MAX_MAP_BYTES:
        raise EditorError("Mapa maior que o limite do editor")
    raw = target.read_bytes()
    obj = loads(raw)
    if not isinstance(obj, RubyObject) or obj.name != "RPG::Map":
        raise EditorError("Arquivo não é um mapa RPG Maker XP")
    return target, raw, obj


def _tilesets(game: Path):
    path = _file(game / "Data/Tilesets.rxdata")
    if path.stat().st_size > 20_000_000:
        raise EditorError("Tilesets.rxdata maior que o limite")
    sets = loads(path.read_bytes())
    if not isinstance(sets, list):
        raise EditorError("Lista de tilesets RMXP inválida")
    return sets


def catalog(game: Path):
    return library.catalog(game.resolve())


def details(project: Path, game: Path, mid: int, *, legacy=True):
    _, raw, obj = _game_map(game, mid)
    tilesets = _tilesets(game)
    name, width, height, cells, flags = patches.inspect_native_map(obj, tilesets)
    graphics = patches.native_tileset(obj, tilesets)
    local_events = _johto_local_events(game, mid) if legacy else set()
    events = []
    for key, event in sorted(obj.attrs["@events"].items()):
        if not isinstance(event, RubyObject):
            continue
        warps = []
        for page in event.attrs.get("@pages", []):
            for command in page.attrs.get("@list", []):
                if command.attrs.get("@code") == 201:
                    args = command.attrs.get("@parameters", [])
                    if len(args) >= 4 and args[0] == 0:
                        warps.append({"map": args[1], "x": args[2], "y": args[3]})
        events.append({"id": key,
                       "name": text(event.attrs.get("@name")),
                       "x": event.attrs["@x"], "y": event.attrs["@y"],
                       "pages": len(event.attrs.get("@pages", [])),
                       "local_only": key in local_events,
                       "warp": warps[0] if len(warps) == 1 else None,
                       "transfer_count": len(warps)})
    patch = patches.read_patch(project, mid) if legacy else None
    saved = history.live_history(history.history_path(project, game, mid), sha(raw))
    return {"id": mid, "width": width, "height": height, "depth": 3,
            "cells": cells, "tileset": name, "flags": list(flags),
            "events": events, "map_hash": sha(raw),
            "autotiles": [text(item) for item in graphics.get("@autotile_names", [])],
            "publishable": legacy,
            "history_saved": saved is not None,
            "patch_hash": sha(patches.patch_path(project, mid).read_bytes()) if patch else None,
            "saved_edits": len(patch["edits"]) if patch else 0,
            "source_path": str(game / "Data" / f"Map{mid:03}.rxdata")}


def _check_warp(game, mid, x, y):
    _, _, destination = _game_map(game, mid)
    if not 0 <= x < destination.attrs["@width"] or not 0 <= y < destination.attrs["@height"]:
        raise EditorError(f"Destino ({x}, {y}) fora do Map{mid:03}.")


def _spawn(game, mid):
    path = game / "Data/System.rxdata"
    if not path.is_file() or path.is_symlink():
        return set()
    attrs = loads(path.read_bytes()).attrs
    if attrs.get("@start_map_id") == mid:
        return {(attrs.get("@start_x"), attrs.get("@start_y"))}
    return set()


def _running_game():
    if os.name != "nt":
        return False
    try:
        process = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Game.exe", "/FO", "CSV", "/NH"],
                                 capture_output=True, text=True, timeout=8)
        return process.returncode == 0 and '"Game.exe"' in process.stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def _atomic_changes(blobs: dict[Path, bytes], backups: Path):
    """All files backed up; restore originals if any filesystem swap fails."""
    backups.mkdir(parents=True, exist_ok=False)
    originals = {}
    pending = []
    changed = []
    try:
        for path, raw in blobs.items():
            if path.is_symlink() or path.parent.is_symlink():
                raise EditorError("Não sobrescrever arquivo ou pasta symlink")
            path.parent.mkdir(parents=True, exist_ok=True)
            original = path.read_bytes() if path.is_file() else None
            originals[path] = original
            if original is not None:
                backup = backups / path.name
                # All files have distinct names: Map674.rxdata, Map674.json,
                # blue-johto-main-preview.json.
                backup.write_bytes(original)
            temp = path.with_name(path.name + ".johto-editor-tmp")
            if temp.exists() or temp.is_symlink():
                raise EditorError("Arquivo temporário do editor já existe")
            temp.write_bytes(raw)
            pending.append(temp)
        for path, raw in blobs.items():
            temp = path.with_name(path.name + ".johto-editor-tmp")
            if sha(temp.read_bytes()) != sha(raw):
                raise EditorError("Checksum divergente antes de salvar")
            os.replace(temp, path)
            changed.append(path)
    except BaseException:
        for path in reversed(changed):
            original = originals[path]
            if original is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(original)
        raise
    finally:
        for path in pending:
            path.unlink(missing_ok=True)


def save_changes(project: Path, game: Path, payload: dict, *, legacy=True,
                 journal_region=None, map_bytes=None, replay_legacy=False):
    mid = payload.get("map_id")
    if legacy:
        patches.map_id(mid)
    if map_bytes is None and _running_game():
        raise EditorError("Feche o Game.exe antes de salvar. O jogo pode carregar o mapa antigo.", 409)
    operations = payload.get("changes")
    event_ops = payload.get("event_changes", [])
    advanced = payload.get("event_operations", [])
    if not isinstance(operations, list) or len(operations) > patches.MAX_EDITS:
        raise EditorError("Lista de desenhos inválida ou grande demais")
    patches.validate_event_moves(event_ops)
    with LOCK:
        map_path, old_bytes, obj = _game_map(game, mid)
        if map_bytes is not None:
            old_bytes, obj = map_bytes, loads(map_bytes)
        before = sha(old_bytes)
        if payload.get("map_hash") != before:
            raise EditorError("Mapa alterado desde a abertura. Recarregue antes de salvar.", 409)
        sets = _tilesets(game)
        name, width, height, cells, flags = patches.inspect_native_map(obj, sets)
        existing = patches.read_patch(project, mid) if legacy else None
        patch_path = patches.patch_path(project, mid) if legacy else None
        prior = sha(patch_path.read_bytes()) if existing else None
        if prior != payload.get("patch_hash"):
            raise EditorError("Patch mudou desde a abertura. Recarregue antes de salvar.", 409)
        if existing and existing["tileset"] != name:
            raise EditorError("Tileset mudou; não juntar patches de versões diferentes.", 409)
        edits = []
        edited_cells = set()
        for row in operations:
            if (not isinstance(row, dict) or set(row) != {"x", "y", "z", "from", "to"}
                    or any(type(value) is not int for value in row.values())):
                raise EditorError("Cada alteração deve conter x,y,z,from,to inteiros")
            x, y, z, old, new = (row[key] for key in ("x", "y", "z", "from", "to"))
            if not 0 <= x < width or not 0 <= y < height or not 0 <= z < 3:
                raise EditorError("Coordenadas fora do mapa")
            position = x, y, z
            if position in edited_cells or old != cells[x + width * (y + height * z)]:
                raise EditorError("Tile atual diverge do editor ou aparece duas vezes.", 409)
            edited_cells.add(position)
            if new != old:
                edits.append({"x": x, "y": y, "z": z, "before": old, "after": new})
        blobs = {}
        local_events = _johto_local_events(game, mid) if legacy and event_ops else set()
        patch_moves = [row for row in event_ops if row["id"] not in local_events]
        if legacy and (edits or patch_moves):
            new_patch = _merge_patch(existing, mid, name, edits, patch_moves)
            blobs[patch_path] = patches.encode_patch(new_patch)
        def validate_warp(destination, x, y):
            _check_warp(game, destination, x, y)
        event_count = patches.apply_event_moves(obj, mid, width, height, event_ops,
                                                None if legacy or replay_legacy else validate_warp)
        changed_events, assigned = event_editor.apply_events(obj, advanced, width, height,
                                                             validate_warp)
        spawn = _spawn(game, mid)
        if (legacy or replay_legacy) and mid == 674:
            spawn.add((6, 7))
        tile_count = patches.apply_native_tiles(obj, mid, width, height, cells, flags, edits, spawn)
        updated = tile_count + event_count + changed_events
        if not updated:
            raise EditorError("Nenhuma alteração nova")
        native = serialize(obj, johto_qa.EVENT_CLASSES)
        if not event_ops and not advanced and loads(native).attrs["@events"] != loads(old_bytes).attrs["@events"]:
            raise EditorError("Validação falhou: eventos nativos foram alterados")
        blobs[map_path] = native
        event_ids = [assigned.get(row["id"], row["id"]) for row in advanced]
        if map_bytes is not None:
            return native, event_ids
        if journal_region:
            step = history.transaction(payload, loads(old_bytes), before, sha(native), legacy)
            journal, record, _ = history.next_history(project, game, mid, journal_region, step)
            blobs[journal] = record
        proof = _updated_johto_proof(game, map_path, before, native,
                                     blobs.get(patch_path), legacy, event_ids)
        if proof:
            blobs.update(proof)
        backup = project / ".blue-backups" / ("map-studio-" + uuid.uuid4().hex)
        _atomic_changes(blobs, backup)
        return {"saved": True, "map_id": mid, "count": updated, "tiles": tile_count,
                "events": event_count + changed_events, "assigned": assigned,
                "patch": str(patch_path.relative_to(project)) if legacy else None,
                "map_hash": sha(native),
                "history_saved": bool(journal_region),
                "patch_hash": sha(blobs[patch_path]) if patch_path in blobs else prior,
                "backup": str(backup)}


def apply_history(project, game, path):
    if library.mapid_runtime_path(game):
        raise EditorError("O Blue MapID Lab é uma instalação verificada de consulta.", 403)
    data = history.read(path)
    mid = data["map_id"]
    if _running_game():
        raise EditorError("Feche o Game.exe antes de aplicar o patch.", 409)
    with LOCK:
        map_path, raw, _ = _game_map(game, mid)
        original_hash = sha(raw)
        steps = data["transactions"]
        installed = [data["base_hash"], *(row["after"] for row in steps)]
        if original_hash not in installed:
            raise EditorError("O mapa instalado diverge da base deste patch.", 409)
        first = len(installed) - 1 - installed[::-1].index(original_hash)
        if first == len(steps):
            return {"map_id": mid, "applied": False}
        event_ids = set()
        for step in steps[first:]:
            payload = history.expand(step, loads(raw))
            payload.update({"map_id": mid, "map_hash": step["before"]})
            raw, affected = save_changes(project, game, payload, legacy=False, map_bytes=raw,
                                         replay_legacy=step["legacy"])
            if sha(raw) != step["after"]:
                raise EditorError("Resultado do patch não confere com a versão publicada.", 409)
            event_ids.update(affected)
        blobs = {map_path: raw, history.history_path(project, game, mid): history.encode(data)}
        blobs.update(_updated_johto_proof(game, map_path, original_hash, raw,
                                         None, False, event_ids))
        backup = project / ".blue-backups" / ("map-studio-replay-" + uuid.uuid4().hex)
        _atomic_changes(blobs, backup)
        return {"map_id": mid, "applied": True, "backup": str(backup)}


def _merge_patch(existing, mid, name, edits, moves):
    previous = existing or {"edits": [], "events": []}
    merged = {(row["x"], row["y"], row["z"]): row for row in previous["edits"]}
    for row in edits:
        key = row["x"], row["y"], row["z"]
        initial = merged.get(key, row)["before"]
        if row["after"] == initial:
            merged.pop(key, None)
        else:
            merged[key] = {**row, "before": initial}
    merged_events = {row["id"]: row for row in previous.get("events", [])}
    for row in moves:
        first = merged_events.get(row["id"], row)
        initial = first["before"]
        initial_warp = first["warp_before"]
        if row["after"] == initial and row["warp_after"] == initial_warp:
            merged_events.pop(row["id"], None)
        else:
            merged_events[row["id"]] = {**row, "before": initial, "warp_before": initial_warp}
    return {"schema": patches.SCHEMA, "map_id": mid, "tileset": name,
            "edits": sorted(merged.values(), key=lambda row: (row["z"], row["y"], row["x"])),
            "events": sorted(merged_events.values(), key=lambda row: row["id"])}


def _johto_local_events(game, mid):
    proof = game / "Data/blue-johto-main-preview.json"
    if not proof.is_file() or proof.is_symlink():
        return set()
    data = json.loads(proof.read_text("utf-8"))
    return set(data.get("map_studio_local_events", {}).get(str(mid), []))


def _updated_johto_proof(game, map_path, before, native, patch_bytes, legacy, event_ids):
    proof = game / "Data/blue-johto-main-preview.json"
    if not proof.is_file() or proof.is_symlink():
        return {}
    data = json.loads(proof.read_text("utf-8"))
    hashes = data.get("file_hashes")
    relative = "Data/" + map_path.name
    if data.get("region") != "JOHTO" or not isinstance(hashes, dict):
        if legacy:
            raise EditorError("Manifesto de Johto inesperado; não alterar")
        return {}
    if not legacy and hashes.get(relative) != before:
        return {}
    hashes[relative] = sha(native)
    mid = str(int(map_path.stem[3:]))
    if patch_bytes is not None:
        data.setdefault("editor_map_patches", {})[mid] = sha(patch_bytes)
    if event_ids:
        edited = data.setdefault("map_studio_local_events", {})
        edited[mid] = sorted(set(edited.get(mid, [])) | set(event_ids))
    return {proof: (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")}


def gh_binary(project: Path):
    # O Blue-Story instala a CLI oficial (com SHA-256) sem abrir um terminal.
    try:
        from scripts.windows.github_cli import ensure_cli
        return ensure_cli(project)
    except (OSError, ValueError, RuntimeError) as error:
        raise EditorError("Não foi possível preparar o GitHub automaticamente: " + str(error), 503) from error


def github_authenticated(project: Path) -> bool:
    try:
        gh = gh_binary(project)
        result = subprocess.run([gh, "auth", "status", "--hostname", "github.com"],
                                capture_output=True, text=True, timeout=15,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return result.returncode == 0
    except (EditorError, OSError, subprocess.TimeoutExpired):
        return False


def auth_status(session):
    if github_authenticated(session.project):
        return {"authenticated": True, "pending": False}
    with session.auth_lock:
        process = session.auth_process
        if process and process.poll() is None:
            return {"authenticated": False, "pending": True,
                    "device_code": session.auth_code,
                    "url": "https://github.com/login/device"}
        return {"authenticated": False, "pending": False,
                "error": session.auth_error or "A conta GitHub ainda não foi autorizada."}


def _auth_reader(session, process):
    """Lê o código de dispositivo da CLI e abre a autorização no navegador."""
    output = ""
    opened = False
    sent_enter = False
    try:
        while True:
            char = process.stdout.read(1)
            if not char:
                break
            output = (output + char)[-1400:]
            match = re.search(r"\b[A-Z0-9]{4}-[A-Z0-9]{4}\b", output)
            if match and not opened:
                with session.auth_lock:
                    session.auth_code = match.group(0)
                opened = True
                webbrowser.open("https://github.com/login/device")
            if not sent_enter and ("press enter" in output.lower() or "hit enter" in output.lower()):
                try:
                    process.stdin.write("\n")
                    process.stdin.flush()
                    sent_enter = True
                except (OSError, ValueError):
                    pass
        process.wait(timeout=15)
        with session.auth_lock:
            if process.returncode != 0:
                session.auth_error = "A autorização do GitHub não foi concluída. Tente publicar novamente."
    except (OSError, subprocess.TimeoutExpired) as error:
        with session.auth_lock:
            session.auth_error = "Falha na autorização do GitHub: " + type(error).__name__


def start_auth(session):
    if github_authenticated(session.project):
        return {"authenticated": True, "pending": False}
    with session.auth_lock:
        if session.auth_process and session.auth_process.poll() is None:
            return {"authenticated": False, "pending": True,
                    "device_code": session.auth_code,
                    "url": "https://github.com/login/device"}
        gh = gh_binary(session.project)
        try:
            process = subprocess.Popen(
                [gh, "auth", "login", "--hostname", "github.com",
                 "--git-protocol", "https", "--web"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as error:
            raise EditorError("Não foi possível iniciar autorização oficial do GitHub", 503) from error
        session.auth_process = process
        session.auth_code = None
        session.auth_error = None
    threading.Thread(target=_auth_reader, args=(session, process), daemon=True).start()
    return {"authenticated": False, "pending": True,
            "device_code": None, "url": "https://github.com/login/device"}


def _gh(project, args, body=None, allow_404=False):
    gh = gh_binary(project)
    try:
        result = subprocess.run([gh,"api",*args],input=body,capture_output=True,
                                text=True,timeout=30,check=False)
    except (OSError,subprocess.TimeoutExpired) as error:
        raise EditorError("Falha ao consultar GitHub: " + type(error).__name__, 502) from error
    if result.returncode != 0:
        if allow_404 and ("HTTP 404" in result.stderr or "Not Found" in result.stderr):
            return None
        raise EditorError("Falha no GitHub. Confira 'gh auth status', acesso de escrita ao repositório e conexão.", 502)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise EditorError("Resposta inesperada da API do GitHub", 502) from error


def remote(project: Path, mid: int):
    mid = patches.map_id(mid)
    relative = f"data/regions/johto-map-edits/Map{mid:03}.json"
    remote = _gh(project, [f"repos/{REPO}/contents/{relative}?ref=main"],allow_404=True)
    local = patches.patch_path(project, mid)
    local_bytes = local.read_bytes() if local.is_file() and not local.is_symlink() else None
    if remote is None:
        # Primeira publicação: sem arquivo remoto não há conflito, mesmo com patch local já salvo.
        return {"exists":False,"sha":None,"in_sync":True}
    if not isinstance(remote,dict) or remote.get("type") != "file":
        raise EditorError("Caminho remoto não é um arquivo comum")
    blob = base64.b64decode(remote.get("content",""),validate=False)
    return {"exists":True,"sha":remote["sha"],"in_sync":blob == local_bytes}


class Session:
    def __init__(self, project:Path, game:Path, extra=(), region=None):
        project, game = project.resolve(), game.resolve()
        self.project,self.game=project,game
        self.profiles=library.profiles(project,game,extra)
        if region:
            self.profiles["principal"]=(game, library.REGIONS[region], region)
        self.deployment = library.deployment_runtime(os.environ.get("LOCALAPPDATA"))
        if self.deployment:
            runtime = self.deployment[0]
            profile = next((key for key, item in self.profiles.items() if item[0] == runtime), "mapid-lab")
            self.profiles[profile] = (runtime, "Blue MapID Lab", library.UNKNOWN)
        self.maps={}
        self.token=secrets.token_hex(24)
        self.publish_baseline={}
        self.auth_lock=threading.Lock()
        self.auth_process=None
        self.auth_code=None
        self.auth_error=None

    def list_maps(self):
        with LOCK:
            if not self.maps:
                for profile, (game, label, region) in self.profiles.items():
                    files = self.deployment[1] if self.deployment and game == self.deployment[0] else None
                    for row in library.catalog(game, region, project=ROOT, deployment_files=files):
                        self.maps[(profile, row["id"])] = {
                            **row, "profile": profile, "profile_name": label,
                        }
            return list(self.maps.values())

    def select(self, profile, mid):
        if not isinstance(profile, str) or type(mid) is not int:
            raise EditorError("Selecione um mapa válido.")
        self.list_maps()
        row = self.maps.get((profile, mid))
        if row is None:
            raise EditorError("Mapa não encontrado nesse perfil.", 404)
        game = self.profiles[profile][0]
        legacy = (not row["read_only"] and row["johto_patch"]
                  and profile == "principal" and game == self.project / "game")
        if legacy:
            proof = game / "Data/blue-johto-main-preview.json"
            legacy = proof.is_file() and not proof.is_symlink()
            if legacy:
                data = json.loads(proof.read_text("utf-8"))
                path = _file(game / "Data" / f"Map{mid:03}.rxdata")
                legacy = data.get("file_hashes", {}).get("Data/" + path.name) == sha(path.read_bytes())
        return game, legacy

    def writable(self, profile, mid):
        game, legacy = self.select(profile, mid)
        if self.maps[profile, mid]["read_only"]:
            raise EditorError("Este perfil está disponível para consulta.", 403)
        return game, legacy


def publish(session: Session, mid:int, expected_sha, expected_patch_hash):
    mid=patches.map_id(mid)
    local=patches.patch_path(session.project,mid)
    with LOCK:
        if not local.is_file() or local.is_symlink():
            raise EditorError("Salve alterações no editor antes de publicar",409)
        raw=local.read_bytes()
        if sha(raw)!=expected_patch_hash:
            raise EditorError("O patch mudou desde o último salvamento",409)
        patches.read_patch(session.project,mid)
        if not github_authenticated(session.project):
            raise EditorError("GITHUB_AUTH_REQUIRED: autorize sua conta no navegador.", 401)
        baseline=session.publish_baseline.get(mid)
        current=remote(session.project,mid)
        if baseline is None:
            if current["in_sync"]:
                # Mapa aberto antes de conectar: estabelecer a versão segura na hora.
                baseline=current
                session.publish_baseline[mid]=baseline
            else:
                raise EditorError("Conflito real: a main já contém um patch diferente. Preserve ambos e compare antes de publicar.",409)
        if not baseline["in_sync"]:
            raise EditorError("Conflito real: seu patch local difere do existente na main. Nenhum mapa foi sobrescrito.",409)
        if current["sha"]!=expected_sha or current["sha"]!=baseline["sha"]:
            raise EditorError("Outro commit atualizou este mapa na main. Atualize o projeto e compare as edições.",409)
        body={"message":f"feat(johto-map): editar Map{mid:03} pelo editor visual",
              "content":base64.b64encode(raw).decode("ascii"),"branch":"main"}
        if current["sha"]:
            body["sha"]=current["sha"]
        output=_gh(session.project,["--method","PUT",
                       f"repos/{REPO}/contents/data/regions/johto-map-edits/Map{mid:03}.json",
                       "--input","-"],body=json.dumps(body))
        if not isinstance(output,dict) or "commit" not in output:
            raise EditorError("GitHub não confirmou o commit de Johto",502)
        next_sha=output.get("content",{}).get("sha")
        session.publish_baseline[mid]={"sha":next_sha,"in_sync":True}
        return {"published":True,"map_id":mid,
                "branch":"main","url":output["commit"].get("html_url",""),
                "file":f"data/regions/johto-map-edits/Map{mid:03}.json",
                "sha":next_sha}


def publish_history(session, game, mid, expected_map_hash):
    with LOCK:
        raw = _file(game / "Data" / f"Map{mid:03}.rxdata").read_bytes()
        map_hash = sha(raw)
        if map_hash != expected_map_hash:
            raise EditorError("Mapa alterado desde a abertura. Reabra antes de publicar.", 409)
        data = history.live_history(history.history_path(session.project, game, mid), map_hash)
        if data is None:
            raise EditorError("Salve uma edição neste mapa antes de publicar.", 409)
        if not github_authenticated(session.project):
            raise EditorError("GITHUB_AUTH_REQUIRED: autorize sua conta no navegador.", 401)
        relative = history.remote_path(data)
        resource = f"repos/{REPO}/contents/{relative}"
        current = _gh(session.project, [resource + "?ref=main"], allow_404=True)
        body = {"message": f"feat(mapas): editar {data['region']} Map{mid:03}",
                "content": base64.b64encode(history.encode(data)).decode("ascii"), "branch": "main"}
        if current is not None:
            if not isinstance(current, dict) or current.get("type") != "file":
                raise EditorError("Caminho remoto não é um arquivo de patch.", 409)
            remote_data = history.decode(base64.b64decode(current.get("content", "")))
            if history.check_remote_prefix(data, remote_data):
                return {"published": True, "already": True, "branch": "main",
                        "file": relative, "url": f"https://github.com/{REPO}/blob/main/{relative}"}
            body["sha"] = current["sha"]
        result = _gh(session.project, ["--method", "PUT", resource, "--input", "-"],
                     body=json.dumps(body))
        if not isinstance(result, dict) or not result.get("commit", {}).get("html_url"):
            raise EditorError("GitHub não confirmou o commit do mapa.", 502)
        return {"published": True, "branch": "main", "file": relative,
                "url": result["commit"]["html_url"]}


def make_handler(session: Session):
    class Handler(BaseHTTPRequestHandler):
        server_version="BlueMapStudio/2.0"

        def log_message(self, format, *args):
            sys.stderr.write("[MAP STUDIO] "+format%args+"\n")

        def json_response(self,status,data):
            raw=json.dumps(data,ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type","application/json; charset=utf-8")
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Length",str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def binary(self,body,typ):
            self.send_response(200)
            self.send_header("Content-Type",typ)
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Cache-Control","no-store")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def query(self):
            return parse_qs(urlsplit(self.path).query)

        def query_map(self):
            args = self.query()
            try:
                mid = int(args["id"][0])
            except (ValueError, KeyError) as exc:
                raise EditorError("Selecione um mapa válido.") from exc
            game, legacy = session.select(args.get("profile", ["principal"])[0], mid)
            return game, mid, legacy

        def check_host(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                raise EditorError("Endereço do editor local inválido.", 403)

        def do_GET(self):
            try:
                self.check_host()
                path=urlsplit(self.path).path
                if path in ("/","/index.html"):
                    self.binary(_file(UI).read_bytes(),"text/html; charset=utf-8")
                elif path=="/api/maps":
                    self.json_response(200,{"maps":session.list_maps(),
                                            "regions":library.region_labels(ROOT),
                                            "installed_path":str(session.game)})
                elif path=="/api/map":
                    game, mid, legacy = self.query_map()
                    profile = self.query().get("profile", ["principal"])[0]
                    data = details(session.project,game,mid,legacy=legacy)
                    data["read_only"] = session.maps[profile, mid]["read_only"]
                    self.json_response(200, data)
                elif path=="/api/event":
                    game, mid, _ = self.query_map()
                    _, raw, obj = _game_map(game, mid)
                    args = self.query()
                    if args.get("hash", [""])[0] != sha(raw):
                        raise EditorError("Mapa alterado. Recarregue antes de editar.", 409)
                    chosen = obj.attrs["@events"].get(int(args["event"][0]))
                    if chosen is None:
                        raise EditorError("Evento não encontrado.", 404)
                    self.json_response(200, {"pages":event_editor.event_details(chosen)})
                elif path=="/api/tileset":
                    game, mid, _ = self.query_map()
                    _,_,obj=_game_map(game,mid)
                    tile = patches.native_tileset(obj, _tilesets(game))
                    slot = self.query().get("slot")
                    directory = "Tilesets"
                    name = text(tile.get("@tileset_name"))
                    if slot:
                        autos = tile.get("@autotile_names", [])
                        index = int(slot[0])
                        if not 0 <= index < len(autos):
                            raise EditorError("Slot de autotile inválido.")
                        directory = "Autotiles"
                        name = text(autos[index])
                    if not name or len(name) > 180 or name in (".", "..") or any(
                            c in name for c in ('/', '\\', ':', '\x00')):
                        raise EditorError("Nome gráfico de tileset inválido")
                    folder=(game/"Graphics"/directory).resolve()
                    if not folder.is_relative_to(game):
                        raise EditorError("Pasta gráfica fora da instalação")
                    png=(folder/(name+".png")).resolve()
                    if png.parent!=folder:
                        raise EditorError("Arquivo gráfico fora da instalação")
                    _file(png)
                    if png.stat().st_size > 32_000_000:
                        raise EditorError("PNG de tileset muito grande")
                    raw=png.read_bytes()
                    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
                        raise EditorError("PNG de tileset inválido")
                    self.binary(raw,"image/png")
                elif path=="/api/remote":
                    _, mid, legacy = self.query_map()
                    if not legacy:
                        raise EditorError("Este mapa usa salvamento local.", 403)
                    status=remote(session.project,mid)
                    # Não perder uma baseline íntegra após salvar novas edições locais.
                    baseline=session.publish_baseline.get(mid)
                    if baseline is None or baseline["sha"] != status["sha"]:
                        session.publish_baseline[mid]=status
                    self.json_response(200,status)
                elif path=="/api/auth/status":
                    self.json_response(200,auth_status(session))
                else:
                    self.json_response(404,{"error":"Rota não encontrada"})
            except (EditorError,patches.PatchError,ValueError,OSError,KeyError,TypeError) as err:
                self.json_response(getattr(err,"code",400),{"error":str(err)})

        def do_POST(self):
            try:
                self.check_host()
                parsed=urlsplit(self.path).path
                origin=self.headers.get("Origin","")
                expected=f"http://127.0.0.1:{self.server.server_port}"
                if origin!=expected:
                    raise EditorError("Origem não autorizada para editar arquivos locais",403)
                if self.headers.get("X-Johto-Editor-Token") != session.token:
                    raise EditorError("Token local de edição inválido",403)
                count=int(self.headers.get("Content-Length","0"))
                if not 0<count<=MAX_REQUEST:
                    raise EditorError("Requisição de edição excede limite",413)
                body=json.loads(self.rfile.read(count))
                if not isinstance(body,dict):
                    raise EditorError("JSON de edição inválido")
                if parsed=="/api/auth/start":
                    self.json_response(200,start_auth(session))
                elif parsed=="/api/save":
                    profile, mid = body.get("profile", "principal"), body.get("map_id")
                    game, legacy = session.writable(profile, mid)
                    region = session.maps[profile, mid]["region"]
                    result=save_changes(session.project,game,body,legacy=legacy,journal_region=region)
                    self.json_response(200,result)
                elif parsed=="/api/publish":
                    mid = body.get("map_id")
                    game, legacy = session.writable(body.get("profile", "principal"), mid)
                    if body.get("mode") == "johto":
                        if not legacy:
                            raise EditorError("O mapa não aceita o patch anterior de Johto.", 403)
                        result=publish(session,mid,body.get("remote_sha"),body.get("patch_hash"))
                    else:
                        result=publish_history(session,game,mid,body.get("map_hash"))
                    self.json_response(200,result)
                else:
                    self.json_response(404,{"error":"Rota não encontrada"})
            except (EditorError,patches.PatchError,ValueError,OSError,KeyError,TypeError) as err:
                self.json_response(getattr(err,"code",400),{"error":str(err)})

    # Insert the random session-only anti-CSRF secret as a response header on
    # HTML, never on a network-accessible server. Script loads it from a meta.
    old_binary=Handler.binary
    def serve_binary(self,body,typ):
        if typ.startswith("text/html"):
            body=body.replace(b"__JOHTO_CSRF__",session.token.encode("ascii"))
        return old_binary(self,body,typ)
    Handler.binary=serve_binary
    return Handler


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir",type=Path,
                        help="Raiz da instalação Blue-Story com game, tools e perfis.")
    parser.add_argument("--game-dir",type=Path)
    parser.add_argument("--apply-map-edit",type=Path,metavar="PATCH",
                        help="Reaplica um patch JSON publicado sobre o mapa compatível.")
    parser.add_argument("--region", choices=library.REGIONS,
                        help="Região dos mapas sem identificação no diretório principal.")
    parser.add_argument("--profile", action="append", default=[], metavar="REGIAO=PASTA",
                        help="Adiciona outro projeto RPG Maker XP com Data e Graphics.")
    parser.add_argument("--port",type=int,default=8771)
    parser.add_argument("--no-browser",action="store_true")
    args=parser.parse_args(argv)
    if not 1024<=args.port<=65535:
        parser.error("Porta inválida")
    project = args.project_dir
    if project is None:
        project = ROOT
        local = os.environ.get("LOCALAPPDATA")
        if local and args.game_dir is None:
            managed = (Path(local) / "PokemonBlueDessastreParadoxal").resolve()
            if library.installed_game(managed / "game"):
                project = managed
    project = project.resolve()
    game = (args.game_dir or project / "game").resolve()
    if not library.installed_game(game):
        parser.error("Instale o Blue-Story ou informe uma pasta com Data/Tilesets.rxdata.")
    if args.apply_map_edit:
        try:
            print(json.dumps(apply_history(project, game, args.apply_map_edit), ensure_ascii=False))
        except (EditorError, ValueError, OSError, KeyError, TypeError) as error:
            parser.error(str(error))
        return 0
    extra = []
    for value in args.profile:
        region, _, path = value.partition("=")
        if region.upper() not in library.REGIONS or not path or not library.installed_game(Path(path).resolve()):
            parser.error("Use --profile REGIAO=PASTA com Data/Tilesets.rxdata na pasta indicada")
        extra.append((region.upper(), Path(path)))
    server=ThreadingHTTPServer(("127.0.0.1",args.port),
                               make_handler(Session(project,game,extra,args.region)))
    url=f"http://127.0.0.1:{args.port}/"
    print("Blue Map Studio:",url,flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__=="__main__":
    raise SystemExit(main())
