"""Sparse registry for the isolated extended MapID profile. No game or save writes."""
import argparse
import hashlib
import json
import os
import re
import tempfile
from copy import deepcopy
from pathlib import Path

REGIONAL_1000_BLOCKS = ("kanto", "johto", "hoenn", "sinnoh", "unova", "kalos", "alola", "galar", "paldea")
BLOCKS = {name: (max(1, slot * 1000), slot * 1000 + 999)
          for slot, name in enumerate(REGIONAL_1000_BLOCKS)}
# Decades retains the established `base` owner key. No existing ID is renamed.
BLOCKS.update({"base": (9000, 9499), "hisui": (9500, 9999)})
OWNERS = tuple(BLOCKS)
KEY = re.compile(r"(?:[a-z][a-z0-9_]*:){1,4}[a-z][a-z0-9_]*\Z")
EVIDENCE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._:#/\-]{2,159}\Z")
STATES = {"reserved", "occupied", "retired"}
SCHEMA = "blue-mapid-lab-extended-v1"


class RegistryError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise RegistryError(message)


def empty():
    return {"schema": SCHEMA, "maps": {}, "quarantine": {}}


def validate(data):
    need(isinstance(data, dict) and set(data) == {"schema", "maps", "quarantine"}
         and data["schema"] == SCHEMA, "unrecognized registry schema")
    maps, blocked = data["maps"], data["quarantine"]
    need(isinstance(maps, dict) and isinstance(blocked, dict), "not a sparse registry")
    taken = {}
    for key, r in maps.items():
        need(isinstance(key, str) and KEY.fullmatch(key) and isinstance(r, dict), "invalid stable map key")
        need(set(r) == {"owner", "id", "state", "evidence", "history"}, "invalid record fields")
        owner = key.split(":")[0]
        need(owner in BLOCKS and r["owner"] == owner, "owner disagrees with stable key")
        lo, hi = BLOCKS[owner]
        number = r["id"]
        need(type(number) is int and lo <= number <= hi, "MapID is outside owner's allocatable block")
        need(number not in taken, f"duplicate MapID {number}: {taken.get(number)} and {key}")
        taken[number] = key
        need(isinstance(r["state"], str) and r["state"] in STATES and isinstance(r["evidence"], str)
             and EVIDENCE.fullmatch(r["evidence"]), "missing evidence or invalid state")
        past = r["history"]
        need(isinstance(past, list) and len(past) > 0 and all(isinstance(h, list) and len(h) == 2 and
             isinstance(h[1], str) and EVIDENCE.fullmatch(h[1]) for h in past), "invalid review history")
        chain = [h[0] for h in past]
        need(chain in (["reserved"], ["reserved", "occupied"], ["reserved", "retired"],
                       ["reserved", "occupied", "retired"]) and past[-1] == [r["state"], r["evidence"]],
             "illegal allocation history")
    for key, reason in blocked.items():
        need(isinstance(key, str) and re.fullmatch(r"[1-9][0-9]{0,3}", key)
             and int(key) not in taken and isinstance(reason, str) and EVIDENCE.fullmatch(reason),
             "invalid quarantine or occupied ID")
    return taken


def reserve(data, key, evidence):
    taken = validate(data)
    need(isinstance(key, str) and KEY.fullmatch(key) and key.split(":")[0] in BLOCKS, "invalid map key")
    need(isinstance(evidence, str) and EVIDENCE.fullmatch(evidence), "evidence is required")
    if key in data["maps"]:
        row = data["maps"][key]
        need(row["state"] != "retired", "retired map key cannot be allocated again")
        return row["id"]
    owner = key.split(":")[0]
    lo, hi = BLOCKS[owner]
    number = next((n for n in range(lo, hi + 1) if n not in taken and str(n) not in data["quarantine"]), None)
    need(number is not None, f"MapID block full: {owner}")
    data["maps"][key] = {"owner": owner, "id": number, "state": "reserved", "evidence": evidence,
                         "history": [["reserved", evidence]]}
    validate(data)
    return number


def transition(data, key, next_state, evidence):
    validate(data)
    need(key in data["maps"] and isinstance(evidence, str) and EVIDENCE.fullmatch(evidence),
         "entry and evidence are required")
    row = data["maps"][key]
    need((row["state"], next_state) in (("reserved", "occupied"), ("reserved", "retired"),
         ("occupied", "retired")), "invalid transition")
    row.update(state=next_state, evidence=evidence)
    row["history"].append([next_state, evidence])
    validate(data)
    return row["id"]


def audit_transition(base, candidate):
    """Enforce history and reserved IDs even if JSON was edited manually."""
    validate(base)
    validate(candidate)
    for key, before in base["maps"].items():
        after = candidate["maps"].get(key)
        need(after is not None and before["id"] == after["id"] and before["owner"] == after["owner"],
             f"existing map was deleted or renumbered: {key}")
        history = before["history"]
        need(after["history"][:len(history)] == history, f"evidence history rewritten: {key}")
    for number, reason in base["quarantine"].items():
        need(candidate["quarantine"].get(number) == reason, f"quarantined ID removed or changed: {number}")


def parse(raw):
    def no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, f"duplicate JSON key: {key}")
            result[key] = value
        return result
    decoded = json.loads(raw, object_pairs_hook=no_duplicates)
    validate(decoded)
    return decoded


def etag(raw):
    return hashlib.sha256(raw).hexdigest()


def edit(path, expected, change):
    """Serialize local writers and refuse stale snapshots rather than overwrite."""
    path = path.resolve(strict=True)
    lock = path.with_name(path.name + ".lock")
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise RegistryError("registry lock already held; no write made") from error
    temporary = None
    try:
        raw = path.read_bytes()
        need(etag(raw) == expected, "registry changed; rebase and retry")
        old = parse(raw)
        new = deepcopy(old)
        result = change(new)
        audit_transition(old, new)
        if old != new:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
                temporary = Path(f.name)
                f.write((json.dumps(new, indent=2, sort_keys=True) + "\n").encode())
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, path)
        return result
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        lock.rmdir()


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    a = sub.add_parser("audit")
    a.add_argument("registry", type=Path)
    a.add_argument("--against", type=Path)
    a = sub.add_parser("edit")
    a.add_argument("registry", type=Path)
    a.add_argument("action_type", choices=("reserve", "occupy", "retire"))
    a.add_argument("key")
    a.add_argument("evidence")
    a.add_argument("--expected-sha256", required=True)
    args = p.parse_args()
    if args.action == "audit":
        raw = args.registry.read_bytes()
        state = parse(raw)
        if args.against:
            audit_transition(parse(args.against.read_bytes()), state)
        print(json.dumps({"schema": SCHEMA, "sha256": etag(raw), "counts": {
              o: sum(row["owner"] == o for row in state["maps"].values()) for o in OWNERS}}))
        return
    def apply(state):
        if args.action_type == "reserve":
            return reserve(state, args.key, args.evidence)
        return transition(state, args.key, {"occupy": "occupied", "retire": "retired"}[args.action_type], args.evidence)
    print(edit(args.registry, args.expected_sha256, apply))


if __name__ == "__main__":
    try:
        cli()
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
