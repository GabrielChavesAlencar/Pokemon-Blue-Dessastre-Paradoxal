"""Detached Route 9 synthetic Android Continue evidence, not a save migrator.

Only the future owning runner may supply observed scene evidence and its
private mount/launch context. This module never reads a save, writes a file,
starts a game, attests an engine, or proves the screen is visible.
"""
from hashlib import sha256
import json
import re

from server.ruby_marshal import RubyObject, loads, text

CORE = "b92bf17afc4b988a3c7aa5486a11dd6f89f700e0"
MOUNT_KIND = "android-991-owned-verify"
FIXTURE = "kanto_k04_fixture"
RECEIPT = "android-route9-synthetic-continue-observation-v1"
ROUTE = "Data/Map347.rxdata"
CENTER = "Data/Map349.rxdata"
INDEX = "Data/MapInfos.rxdata"
TILESETS = "Data/Tilesets.rxdata"
INSTALL = "Data/blue-kanto-install.json"
HEX = re.compile(r"[a-f0-9]{64}\Z")
TOKEN = re.compile(r"[a-f0-9]{32}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def record(data):
    return {"size": len(data), "sha256": sha256(data).hexdigest()}


def check_keys(obj, names, label):
    require(type(obj) is dict and set(obj) == set(names.split()), "invalid " + label)


def check_hex(value, pattern=HEX):
    return type(value) is str and pattern.fullmatch(value) is not None


def object_attrs(value, name):
    require(type(value) is RubyObject and value.name == name, "unexpected " + name)
    return value.attrs


def safe_asset(folder, value):
    require(type(value) is bytes, "invalid asset name")
    try:
        name = value.decode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise ValueError("invalid asset name encoding") from exc
    require(name not in ("", ".", "..") and name.strip() == name and len(name) <= 160 and
            all(ch not in '/\\:<>"|?*' and ord(ch) >= 32 for ch in name),
            "unsafe asset name")
    return f"Graphics/{folder}/{name}.png"


def bind_destination(trusted, observed):
    """Bind an owned mount using bytes chosen by the caller, never phone/save paths.

    trusted['files'] comes from private preimages/readbacks of the *same* owned
    verified build, not from an envelope presented as scene evidence. Assets
    missing from old compile scope need separately owned readback records.
    """
    check_keys(trusted, "kind core nonce scope_digest files", "private mount context")
    require(trusted["kind"] == MOUNT_KIND and trusted["core"] == CORE and
            check_hex(trusted["nonce"], TOKEN) and check_hex(trusted["scope_digest"]) and
            type(trusted["files"]) is dict and type(observed) is dict, "wrong owned Android 991 mount")
    files = trusted["files"]

    def binary(path, ceiling=32_000_000):
        value = observed.get(path)
        require(type(value) is bytes and 0 < len(value) <= ceiling and record(value) == files.get(path),
                "missing or changed owned mount file: " + path)
        return value

    index = loads(binary(INDEX))
    require(type(index) is dict and len(index) == 991 and
            all(type(i) is int and 1 <= i <= 9999 for i in index) and
            {347, 349, 9001} <= index.keys() and 604 not in index,
            "wrong integrated map inventory or legacy map 604 still present")
    require(text(object_attrs(index[347], "RPG::MapInfo").get("@name")).casefold() == "route 9" and
            re.search(r"Rock Tunnel.*(?:Center|Centre)|(?:Center|Centre).*Rock Tunnel",
                      text(object_attrs(index[349], "RPG::MapInfo").get("@name")), re.I),
            "Route 9 or Rock Tunnel Center owner changed")

    def reject_duplicates(pairs):
        result = dict(pairs)
        require(len(pairs) == len(result), "duplicate installed Kanto key")
        return result

    installed = json.loads(binary(INSTALL, 256_000), object_pairs_hook=reject_duplicates)
    mapping = installed.get("maps") if type(installed) is dict else None
    require(type(mapping) is dict and len(mapping) == 182 and all(
        type(k) is str and k.isascii() and k.isdigit() and type(v) is int for k, v in mapping.items()
    ) and set(mapping.values()) == {mid for mid in index if 1 <= mid <= 999} and
            [mapping.get(str(i)) for i in (39, 86, 88)] == [309, 347, 349] and
            installed.get("lab_only") is True and installed.get("source") == "Essentials FRLG 21.1" and
            installed.get("mapid_runtime") == "BlueMapIDLabWindows-v1" and
            installed.get("content_stage") == "K06_CELADON_SERVICES_CI",
            "not the exact owned Kanto projection")

    route = object_attrs(loads(binary(ROUTE)), "RPG::Map")
    center = object_attrs(loads(binary(CENTER)), "RPG::Map")
    for attrs, x, y in ((route, 12, 20), (center, 7, 8)):
        w, h = attrs.get("@width"), attrs.get("@height")
        require(type(w) is int and type(h) is int and x < w <= 1024 and y < h <= 1024,
                "synthetic coordinates outside destination map")
    events = route.get("@events")
    require(type(events) is dict and 2 in events and
            object_attrs(events[2], "RPG::Event").get("@id") == 2, "Route 9 event 2 is missing")
    tileset_id = route.get("@tileset_id")
    tilesets = loads(binary(TILESETS))
    require(type(tileset_id) is int and tileset_id > 0 and
            type(tilesets) in (dict, list), "invalid active tileset")
    rows = tilesets if type(tilesets) is dict else dict(enumerate(tilesets))
    row = object_attrs(rows.get(tileset_id), "RPG::Tileset")
    require(row.get("@id") == tileset_id, "tileset owner changed")
    atlas = safe_asset("Tilesets", row.get("@tileset_name"))
    slots = row.get("@autotile_names")
    require(type(slots) is list and len(slots) == 7 and all(type(s) is bytes for s in slots),
            "autotile slots changed")
    autotiles = [safe_asset("Autotiles", value) if value else None for value in slots]
    assets = [atlas, *(p for p in autotiles if p)]
    for path in set(assets):
        require(binary(path, 64_000_000).startswith(b"\x89PNG\r\n\x1a\n"),
                "unrecognized mounted asset: " + path)
    return {
        "kind": MOUNT_KIND, "core": CORE, "nonce": trusted["nonce"],
        "scope_digest": trusted["scope_digest"], "ids": frozenset(index),
        "route_asset_identity": {
            "map_sha": files[ROUTE]["sha256"], "tilesets_sha": files[TILESETS]["sha256"],
            "dimensions": [route["@width"], route["@height"]], "tileset_id": tileset_id,
            "atlas": atlas, "assets": {p: files[p]["sha256"] for p in assets}, "autotile_slots": autotiles,
        }
    }


def verify_pair(mount, launch, evidence):
    """Compare two distinct launches captured *by* the future owning runner."""
    check_keys(launch, "lab_scope fixture profile renderer fresh_id continue_id source_sha payload_sha rollback_sha",
               "private launch context")
    check_keys(evidence, "schema core nonce scope_digest fresh continued synthetic_slot", "producer evidence")
    require(launch["lab_scope"] == "isolated-generated-slot" and launch["fixture"] == FIXTURE and
            launch["profile"] == "JoiPlay mkxp-z" and check_hex(launch["renderer"]) and
            all(check_hex(launch[k], TOKEN) for k in ("fresh_id", "continue_id")) and
            launch["fresh_id"] != launch["continue_id"] and
            all(check_hex(launch[k]) for k in ("source_sha", "payload_sha", "rollback_sha")),
            "not two private synthetic launches with a scoped renderer")
    require(evidence["schema"] == RECEIPT and mount["kind"] == MOUNT_KIND and
            evidence["core"] == mount["core"] == CORE and
            all(evidence[k] == mount[k] for k in ("nonce", "scope_digest")),
            "stale, replayed, or cross-mount observation")

    slot = evidence["synthetic_slot"]
    check_keys(slot, "source_before source_after payload_before payload_after rollback_before rollback_after",
               "synthetic slot consistency")
    for key, expected in (("source", launch["source_sha"]), ("payload", launch["payload_sha"]),
                          ("rollback", launch["rollback_sha"])):
        require(slot[f"{key}_before"] == slot[f"{key}_after"] == expected,
                "synthetic source, unrelated save state or rollback bytes changed")

    for phase, launch_id, loader in (("fresh", launch["fresh_id"], "new_game"),
                                     ("continued", launch["continue_id"], "stock_continue")):
        obs = evidence[phase]
        check_keys(obs, "launch_id loader renderer scene point home event passable active_factory_id "
                        "cached_factory_ids scene_map_is_factory_map route_asset_identity", phase + " observation")
        require(obs["launch_id"] == launch_id and obs["loader"] == loader and
                obs["renderer"] == launch["renderer"] and obs["scene"] == "Scene_Map",
                "wrong fresh/Continue route or renderer")
        require(obs["point"] == [347,12,20] and obs["home"] == [349,7,8] and
                type(obs["event"]) is int and obs["event"] == 2 and obs["passable"] is True and
                type(obs["active_factory_id"]) is int and obs["active_factory_id"] == 347 and
                obs["scene_map_is_factory_map"] is True,
                "current/respawn geometry did not come from the active mounted factory")
        ids = obs["cached_factory_ids"]
        require(type(ids) is list and 1 <= len(ids) <= len(mount["ids"]) and
                all(type(mid) is int and mid in mount["ids"] for mid in ids) and
                len(set(ids)) == len(ids) and 347 in ids, "legacy or foreign map cache survives Continue")
        require(obs["route_asset_identity"] == mount["route_asset_identity"],
                "loaded tileset, atlas or autotiles differ from the owned Route 9")
    return {"fixture": FIXTURE, "target": 347, "origin": 604, "healing": 349,
            "coherent_observations": 2, "source_and_rollback_unchanged": True,
            "verifies_pixels": False, "attests_device": False, "migrates_user_save": False}
