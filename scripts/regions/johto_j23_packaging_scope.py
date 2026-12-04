"""Read-only J23 audit of three detached Johto packaging scopes, never an installer."""
from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OFFLINE = "data/regions/johto-stage12-package-contract.json"
SCHEMA = "data/regions/johto-release-proof.schema.json"
PREVIEW = "scripts/regions/johto_main_preview.py"
EXPECTED_CHECKS = {
    "source_rights", "maps_and_warps", "sprites_and_tilesets", "story_events",
    "trainers_pbs", "battles_and_encounters", "native_save_reload", "hms_and_badges",
    "region_travel_and_box", "audio_rights_and_playback", "kanto_decades_regression",
    "windows_gameplay", "joiplay_gameplay",
}


def literal_map(node):
    if not isinstance(node, ast.Dict):
        return {}
    return {key.value: value for key, value in zip(node.keys, node.values) if isinstance(key, ast.Constant)}


def literal(assignments, key):
    value = assignments.get(key)
    return value.value if isinstance(value, ast.Constant) else None


def preview_contract(source):
    tree = ast.parse(source)
    constants = {target.id: node.value for node in tree.body if isinstance(node, ast.Assign)
                 for target in node.targets if isinstance(target, ast.Name)}
    ids_expr = constants.get("PREVIEW_IDS")
    range_expr = ids_expr.args[0] if isinstance(ids_expr, ast.Call) and len(ids_expr.args) == 1 else None
    if (not isinstance(ids_expr, ast.Call) or not isinstance(ids_expr.func, ast.Name)
            or ids_expr.func.id != "frozenset" or not isinstance(range_expr, ast.Call)
            or not isinstance(range_expr.func, ast.Name) or range_expr.func.id != "range"
            or [node.value for node in range_expr.args if isinstance(node, ast.Constant)] != [600, 700]
            or len(range_expr.args) != 2 or ids_expr.keywords or range_expr.keywords):
        raise ValueError("protected preview range changed; review packaging scopes explicitly")
    hook = next((node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name == "build_overlay"), None)
    reports = [] if hook is None else [
        literal_map(n.value) for n in hook.body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "report" for t in n.targets)]
    required_false = ("source_release_approved", "native_gameplay_verified", "android_verified", "fully_playable")
    if (len(reports) != 1 or literal(constants, "STATUS") != "EXPERIMENTAL_PRIVATE_UNVERIFIED"
            or any(literal(reports[0], key) is not False for key in required_false)
            or literal(reports[0], "pbs_compilation_pending") is not True):
        raise ValueError("experimental preview is not formal final-release evidence")
    return {"ids": [600, 699], "map_count": 100, "android_attested": False,
            "native_gameplay_attested": False, "legacy_marker_is_release": False}


def audit(offline, schema, preview_source, preflight):
    scope = offline.get("maps", {})
    if (offline.get("region") != "JOHTO" or offline.get("milestone") != "OFFLINE_12_OF_12"
            or not (scope.get("min_id"), scope.get("max_id"), scope.get("total")) == (600, 681, 82)
            or offline.get("pbs", {}).get("files") != 6
            or offline.get("pbs", {}).get("compiled_in_engine") is not False
            or any(offline.get("safety", {}).get(key) is not False for key in
                   ("can_install", "gameplay_playable", "tested_in_game", "ready_marker_created", "write_saves"))):
        raise ValueError("offline bundle scope no longer matches the non-release contract")
    checks = schema["properties"]["checks"]
    map_position = schema["$defs"]["position"]["prefixItems"][0]
    if (set(checks["required"]) != EXPECTED_CHECKS or set(checks["properties"]) != EXPECTED_CHECKS
            or any(value != {"const": True} for value in checks["properties"].values())
            or (map_position["minimum"], map_position["maximum"]) != (600, 999)):
        raise ValueError("legacy final proof schema changed; do not conflate with MapID")
    if (preflight.get("status") != "BLOCKED_AWAITING_ASSETS"
            or preflight.get("apply_supported") is not False or preflight.get("game_files_modified") != 0
            or preflight.get("technical_full_acceptance") != 0 or preflight.get("gameplay_full_acceptance") != 0):
        raise ValueError("old preflight has unexpected install/acceptance status")
    return {"offline": {"source_maps":82,"pbs_files":6,"installable":False},
            "private_preview":preview_contract(preview_source),
            "formal_legacy_release": {"proof_count":len(EXPECTED_CHECKS),"namespace":[600,999],"ready":False},
            "mapid": "distinct layout (1000–1999); not checked against legacy proof",
            "android_release": "unattested in this branch/source audit", "package_written":False}


def repo_audit():
    from install_johto import audit as legacy_readonly
    return audit(json.loads((ROOT/OFFLINE).read_text("utf-8")),
                 json.loads((ROOT/SCHEMA).read_text("utf-8")),
                 (ROOT/PREVIEW).read_text("utf-8"), legacy_readonly(ROOT))


if __name__ == "__main__":
    print("JOHTO_J23_SCOPE_ONLY_NO_RELEASE " + json.dumps(repo_audit(), sort_keys=True))
