"""Publishable map deltas. Installed maps and untouched event commands stay local."""
from __future__ import annotations

from difflib import SequenceMatcher
import hashlib
import json
import re
from pathlib import Path

from map_studio_events import event_details
from server.ruby_marshal import text

MAX_HISTORY = 900_000
RELATIVE = Path("data/regions/map-studio-edits")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def history_path(project, game, mid):
    identity = digest(str(game.resolve()).casefold().encode("utf-8"))[:24]
    return project / ".blue-work" / "map-studio" / identity / f"Map{mid:03}.history.json"


def scope(project, game):
    if game == project / "game":
        return "campanha"
    profiles = project / ".blue-work/region-profiles"
    if game.parent.parent == profiles and re.fullmatch(r"[a-z]+", game.parent.name):
        return "perfil-" + game.parent.name
    return "externo"


def read(path):
    if path.is_symlink() or path.stat().st_size > MAX_HISTORY:
        raise ValueError("Histórico do editor inválido ou grande demais.")
    return decode(path.read_bytes())


def decode(raw):
    if len(raw) > MAX_HISTORY:
        raise ValueError("Histórico do editor grande demais.")
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {
            "schema", "region", "scope", "map_id", "base_hash", "transactions"}:
        raise ValueError("Formato de patch do Map Studio inválido.")
    mid, rows = data["map_id"], data["transactions"]
    if (data["schema"] != 1 or type(mid) is not int or not 1 <= mid <= 999
            or not re.fullmatch(r"[A-Z_]+", str(data["region"]))
            or not re.fullmatch(r"[a-z-]+", str(data["scope"]))
            or not isinstance(rows, list) or not rows):
        raise ValueError("Identidade do patch do Map Studio inválida.")
    expected = data["base_hash"]
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {
                "before", "after", "legacy", "changes", "event_changes", "event_operations"}
                or row["before"] != expected or type(row["legacy"]) is not bool
                or not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected)
                or not all(isinstance(row[key], list) for key in ("changes", "event_changes", "event_operations"))):
            raise ValueError("Sequência de alterações do Map Studio inválida.")
        expected = row["after"]
    if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError("Checksum final do Map Studio inválido.")
    return data


def remote_path(data):
    mid, base = data["map_id"], data["base_hash"]
    return (RELATIVE / data["region"].lower() / data["scope"] / f"Map{mid:03}-{base}.json").as_posix()


def live_history(path, map_hash):
    if not path.exists() and not path.is_symlink():
        return None
    data = read(path)
    return data if data["transactions"][-1]["after"] == map_hash else None


def _pack_commands(original, updated):
    before = [encode(row) for row in original]
    after = [encode(row) for row in updated]
    compact = list(updated)
    for tag, a, b, c, d in SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if tag == "equal":
            compact[c:d] = [{"keep": i} for i in range(a, b)]
        elif tag == "replace":
            for i, j in zip(range(a, b), range(c, d)):
                old, new = original[i], updated[j]
                if old["code"] == new["code"]:
                    params = new["parameters"]
                    prior = old["parameters"]
                    if len(params) == len(prior):
                        compact[j] = {**new, "parameters": [
                            {"original": [i, k]} if encode(value) == encode(prior[k]) else value
                            for k, value in enumerate(params)
                        ]}
    return compact


def transaction(payload, obj, before, after, legacy):
    events = obj.attrs["@events"]
    updates = []
    for item in payload.get("event_operations", []):
        source = events.get(item.get("source", item["id"]))
        original = event_details(source) if source else []
        row = dict(item)
        if source:
            name = text(source.attrs["@name"])
            if row["name"] == name:
                del row["name"]
            elif "source" in row and row["name"] == name[:118] + " (cópia)":
                del row["name"]
                row["copy_name"] = True
        pages = {}
        for key, fields in row.get("pages", {}).items():
            fields = dict(fields)
            if "commands" in fields:
                index = int(key)
                commands = original[index]["commands"] if 0 <= index < len(original) else []
                fields["commands"] = _pack_commands(commands, fields["commands"])
            pages[key] = fields
        row["pages"] = pages
        updates.append(row)
    return {"before": before, "after": after, "legacy": legacy,
            "changes": payload["changes"], "event_operations": updates,
            "event_changes": [{key: value for key, value in row.items() if key != "name"}
                              for row in payload.get("event_changes", [])]}


def expand(row, obj):
    events = obj.attrs["@events"]
    operations = []
    for item in row["event_operations"]:
        source = events.get(item.get("source", item["id"]))
        original = event_details(source) if source else []
        operation = dict(item)
        copy_name = operation.pop("copy_name", False)
        if "name" not in operation and source:
            name = text(source.attrs["@name"])
            operation["name"] = name[:118] + " (cópia)" if copy_name else name
        pages = {}
        for key, fields in operation["pages"].items():
            fields = dict(fields)
            if "commands" in fields:
                index = int(key)
                original_steps = original[index]["commands"] if 0 <= index < len(original) else []
                def original_step(command):
                    i = command["keep"]
                    if type(i) is not int or not 0 <= i < len(original_steps):
                        raise ValueError("Referência a comando fora do mapa de origem.")
                    return original_steps[i]
                fields["commands"] = [
                    original_step(command) if set(command) == {"keep"} else command
                    for command in fields["commands"]
                ]
            pages[key] = fields
        operation["pages"] = pages
        operations.append(operation)
    return {"changes": row["changes"], "event_operations": operations, "event_changes": [
        {**move, "name": text(events[move["id"]].attrs["@name"])} for move in row["event_changes"]
    ]}


def next_history(project, game, mid, region, step):
    path = history_path(project, game, mid)
    history = live_history(path, step["before"])
    if not history:
        history = {"schema": 1, "region": region, "scope": scope(project, game),
                   "map_id": mid, "base_hash": step["before"], "transactions": []}
    history["transactions"].append(step)
    raw = encode(history)
    decode(raw)
    return path, raw, history


def check_remote_prefix(local, remote):
    prefix = remote["transactions"]
    if (any(remote[key] != local[key] for key in local if key != "transactions")
            or local["transactions"][:len(prefix)] != prefix):
        raise ValueError("A main tem alterações diferentes nesse mapa. O jogo local foi salvo. O commit exige conciliar os patches.")
    return len(prefix) == len(local["transactions"])
