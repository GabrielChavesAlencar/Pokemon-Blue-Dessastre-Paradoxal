"""A typed dry-run plan for the existing *generated* K04 Route 9 fixture.

Not a save codec, importer, startup hook, device receipt, or general migration.
This module accepts bound asset bytes and the exact generated model only. It
never reads/writes a save or executes a game, and never emits a playable slot.
"""
from hashlib import sha1, sha256
import json
import re

from scripts.regions import k04_corridor
from server.ruby_marshal import RubyObject, loads, text
from qa.mapid_lab import android_integrated_hoenn_candidate as h
from qa.mapid_lab.android_integrated_compile_receipt import (
    CONNECTIONS, ENGINE_REQUEST, INDEX, REQUEST, SLOTS, canonical_json,
)

CORE = "3eff23e175cf2c3c3ce0223391536e33f116776e"
# This is the hosted K04 fixture's pinned origin, not any user's Android build.
LEGACY_REV = "1fc0449bfab86b855fddb0f15042e683b64bcacb"
PROFILE = "kanto_k04_fixture"
FIXTURE = "android-v2-route9-generated-model-v1"
PLAN = "android-v2-route9-typed-plan-qa-v1"
MAPID_REMAP_BLOB = "d1d13f0ffd4c52df1069988143606616910cb392"
LEGACY_CATALOG = "Kanto pilot.json"
TARGET_CATALOG = "Data/blue-kanto-install.json"
TILESETS = "Data/Tilesets.rxdata"
LEGACY_ROUTE = "Data/Map604.rxdata"
LEGACY_CENTER = "Data/Map606.rxdata"
TARGET_ROUTE = "Data/Map347.rxdata"
TARGET_CENTER = "Data/Map349.rxdata"
CFG = "mkxp.json"
TOKEN = re.compile(r"[a-f0-9]{32}\Z")
HEXDIGEST = re.compile(r"[a-f0-9]{64}\Z")
PNG = b"\x89PNG\r\n\x1a\n"
# Intentionally fixed QA-only opaque payload. The legacy Flash key remains
# intact in a bag alongside unrelated synthetic party, PC and story data.
PAYLOAD = b'{"qa_fixture":true,"party":["BULBASAUR"],"pc":["GEODUDE"],"bag":{"BLUE_KANTO_HM_FLASH":1,"POTION":2},"money":731,"badges":0,"story":["fixture_mom"]}'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def record(raw):
    return {"size": len(raw), "sha256": sha(raw)}


def exact_keys(value, names, label):
    need(type(value) is dict and set(value) == set(names.split()), "unexpected " + label)


def expect_match(value, pattern):
    return type(value) is str and pattern.fullmatch(value) is not None


def attrs(value, klass):
    need(type(value) is RubyObject and value.name == klass, "wrong " + klass)
    return value.attrs


def read_bound(pins, observed, path, max_size=32_000_000):
    raw = observed.get(path)
    need(type(raw) is bytes and 0 < len(raw) <= max_size and pins.get(path) == record(raw),
         "missing or changed independently pinned asset: " + path)
    return raw


def parse_json(raw):
    def reject_pairs(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "duplicate JSON key")
        return result
    doc = json.loads(raw, object_pairs_hook=reject_pairs)
    need(type(doc) is dict, "invalid JSON object")
    return doc


def authored_identities(raw):
    # Git blob pin prevents accepting a remade/remixed candidate mapping.
    expected = MAPID_REMAP_BLOB
    need(type(raw) is bytes and 0 < len(raw) <= 100_000 and
         sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() == expected,
         "unrecognized authored remap bytes")
    remap = parse_json(raw)["maps"]
    old = k04_corridor.published_destinations()
    keys = ("kanto:frlg:route_9", "kanto:frlg:rock_tunnel_center")
    route, center = [remap.get(key) for key in keys]
    need(route == {"source_id": 86, "candidate_id": 347, "preview_only": False} and
         center == {"source_id": 88, "candidate_id": 349, "preview_only": False} and
         (old.get("86"), old.get("88"), k04_corridor.TRAINERS[86][2]) ==
         (604, 606, "PICNICKER,Alicia"), "wrong authored K04 Route 9 identity")
    return {604: route["candidate_id"], 606: center["candidate_id"]}


def target_name(index, mid, expected):
    actual = text(attrs(index.get(mid), "RPG::MapInfo").get("@name"))
    need(expected.fullmatch(actual) is not None, f"altered authored map name {mid}")


def route_fields(raw, x, y, with_event):
    row = attrs(loads(raw), "RPG::Map")
    w, hgt = row.get("@width"), row.get("@height")
    need(type(w) is int and type(hgt) is int and x < w <= 1024 and y < hgt <= 1024,
         "reviewed synthetic point outside bound map")
    event_point = None
    if with_event:
        events = row.get("@events")
        need(type(events) is dict, "no bound Route 9 event table")
        event = attrs(events.get(2), "RPG::Event")
        event_point = (event.get("@x"), event.get("@y"))
        need(type(event.get("@id")) is int and event["@id"] == 2 and
             all(type(v) is int for v in event_point) and
             0 <= event_point[0] < w and 0 <= event_point[1] < hgt,
             "Route 9 fixture event 2 has no bound coordinates")
    return row, (w, hgt, event_point)


def source_mount(pinned, observed):
    exact_keys(pinned, "kind revision files", "private legacy context")
    need(pinned["kind"] == PROFILE and pinned["revision"] == LEGACY_REV and
         type(pinned["files"]) is dict and type(observed) is dict,
         "wrong hosted K04 fixture source")
    data = lambda path: read_bound(pinned["files"], observed, path)
    table = parse_json(data(LEGACY_CATALOG)).get("maps")
    index = loads(data(INDEX))
    need(type(index) is dict and len(index) == 372 and
         all(type(i) is int and 1 <= i < 1000 for i in index) and
         type(table) is dict and len(table) == 165 and
         all(type(k) is str and k.isascii() and k.isdecimal() and type(v) is int and v in index
             for k,v in table.items()) and len(set(table.values())) == 165 and
         {604, 606} <= index.keys() and [table.get("86"), table.get("88")] == [604, 606],
         "legacy fixture ownership, profile count, or registry do not match")
    target_name(index, 604, re.compile(r"Route 9", re.I))
    target_name(index, 606, re.compile(r"Rock Tunnel.*(?:Center|Centre)|(?:Center|Centre).*Rock Tunnel", re.I))
    _, route = route_fields(data(LEGACY_ROUTE), 12, 20, True)
    _, center = route_fields(data(LEGACY_CENTER), 7, 8, False)
    return (route, center)


def art_path(folder, raw):
    need(type(raw) is bytes, "unexpected tileset graphic")
    name = raw.decode("utf-8", "strict")
    need(name and name not in (".", "..") and len(name) <= 160 and
         name.strip() == name and all(ord(c) >= 32 and c not in '/\\:<>"|?*' for c in name),
         "unsafe graphics identifier")
    return f"Graphics/{folder}/{name}.png"


def bind_palette(palette, row, data):
    i = row.get("@tileset_id")
    need(type(i) is int and i > 0, "invalid target tileset id")
    if type(palette) is list:
        tab = palette[i] if i < len(palette) else None
    else:
        need(type(palette) is dict, "invalid target tileset table")
        tab = palette.get(i)
    attrs_ = attrs(tab, "RPG::Tileset")
    need(attrs_.get("@id") == i, "tileset owner differs")
    atlas = art_path("Tilesets", attrs_.get("@tileset_name"))
    slots = attrs_.get("@autotile_names")
    need(type(slots) is list and len(slots) == 7 and all(type(a) is bytes for a in slots),
         "tileset needs all seven known autotile slots")
    slots = [art_path("Autotiles", raw) if raw else None for raw in slots]
    assets = {}
    for path in set([atlas, *(p for p in slots if p)]):
        raw = data(path, 64_000_000)
        need(raw.startswith(PNG), "unrecognized scoped graphics file")
        assets[path] = sha(raw)
    return {"tileset_id": i, "atlas": atlas, "autotile_slots": slots, "asset_sha256": assets}


def target_mount(pinned, observed):
    exact_keys(pinned, "kind core nonce scope_digest output_digest files", "private Verify context")
    need(pinned["kind"] == "android-v2-disposable-verify" and pinned["core"] == CORE and
         expect_match(pinned["nonce"], TOKEN) and
         all(expect_match(pinned[k], HEXDIGEST) for k in ("scope_digest", "output_digest")) and
         type(pinned["files"]) is dict and type(observed) is dict and
         not ({REQUEST, ENGINE_REQUEST, LEGACY_ROUTE, LEGACY_CENTER} & observed.keys()),
         "wrong exact owned Verify mount or old compiler/map files supplied")
    data = lambda path, limit=32_000_000: read_bound(pinned["files"], observed, path, limit)
    nonce, scope, output = [pinned[k] for k in ("nonce", "scope_digest", "output_digest")]
    need(data(h.READY, 4096) == canonical_json({"schema":1, "nonce":nonce, "scope_digest":scope}),
         "stale or cross-nonce Verify READY")
    stamp = data(h.STAMP, 4096)
    info = parse_json(stamp)
    need(stamp == h.trusted_stamp(nonce, scope, output, info.get("files", {})),
         "stale native output seal or wrong V2 candidate scope")
    index_raw, cfg, conn = [data(k) for k in (INDEX, CFG, CONNECTIONS)]
    for rel, raw in ((INDEX, index_raw), (CFG, cfg), (CONNECTIONS, conn)):
        need(sha(raw) == info["files"].get(rel), "Verify seal digest does not bind " + rel)
    settings = parse_json(cfg)
    need(settings.get("dataPathOrg") == "Blue MapID" and
         settings.get("dataPathApp") == "Android Verificacao " + nonce and
         not any(k in settings for k in ("preloadScript","gameFolder","execName","savePath","dataPath")),
         "Verify config is not the separate profile")
    index = loads(index_raw)
    need(type(index) is dict and len(index) == 991 and all(type(i) is int for i in index) and
         all(sum(lo <= i <= hi for i in index) == n for lo, hi, n in SLOTS) and
         {347, 349, 1074, 9001} <= index.keys() and {604, 606}.isdisjoint(index),
         "wrong exact integrated map ownership or legacy IDs still present")
    target_name(index, 347, re.compile(r"Route 9", re.I))
    target_name(index, 349, re.compile(r"Rock Tunnel.*(?:Center|Centre)|(?:Center|Centre).*Rock Tunnel", re.I))
    table = parse_json(data(TARGET_CATALOG, 256_000))
    k = table.get("maps")
    need(type(k) is dict and len(k) == 182 and
         all(type(key) is str and key.isascii() and key.isdecimal() and type(v) is int
             for key,v in k.items()) and
         set(k.values()) == {i for i in index if 1 <= i <= 999} and
         [k.get(str(i)) for i in (39, 86, 88)] == [309, 347, 349] and
         table.get("lab_only") is True and table.get("source") == "Essentials FRLG 21.1" and
         table.get("mapid_runtime") == "BlueMapIDLabWindows-v1" and
         table.get("content_stage") == "K06_CELADON_SERVICES_CI",
         "wrong authored integrated Kanto ledger")
    # The compile graph is pinned; this does not claim the final Kanto runtime
    # factory uses only this table, nor that a native neighbor is passable.
    graph = loads(conn)
    need(type(graph) is list and len(graph) == 110 and
         all(type(g) is list and len(g) == 6 and
             type(g[0]) is int and type(g[3]) is int and g[0] in index and g[3] in index
             for g in graph), "unmatched integrated compiled connection table")
    route_raw, center_raw, tiles = [data(k) for k in (TARGET_ROUTE, TARGET_CENTER, TILESETS)]
    rm, route = route_fields(route_raw, 12, 20, True)
    cm, center = route_fields(center_raw, 7, 8, False)
    palette = loads(tiles)
    profiles = {347: {"map_sha256": sha(route_raw), **bind_palette(palette, rm, data)},
                349: {"map_sha256": sha(center_raw), **bind_palette(palette, cm, data)}}
    return (route, center), profiles, sha(conn), sha(tiles)


def generated_model():
    return {
        "schema": FIXTURE, "profile": PROFILE, "revision": LEGACY_REV,
        "current": [604, 12, 20, 2], "healing": [606, 7, 8, 2], "escape": [604, 12, 20, 2],
        "trail": [604, 606], "visited": [604, 606],
        "self_switches": [[604, 2, "A", True]], "serialized_cache_ids": [604],
        "nonempty_eventvars": False, "active_interpreter": False, "healing_spot_override": False,
        "moved_events": [], "erased_events": [], "private_object_state_sha256": sha(PAYLOAD),
    }


def migration_plan(model, opaque, trust, authored, older_bytes, verify_bytes):
    """A plan for one generated scenario only, consumed by no game."""
    exact_keys(trust, "model_sha256 legacy target", "QA trust bundle")
    # Canonical equality also distinguishes booleans from equal Python ints.
    expected = generated_model()
    need(type(model) is dict and model.keys() == expected.keys() and
         canonical_json(model) == canonical_json(expected) and
         trust["model_sha256"] == sha(canonical_json(expected)) and
         type(opaque) is bytes and opaque == PAYLOAD and sha(opaque) == model["private_object_state_sha256"],
         "unreviewed fixture state, coordinate, event, cache or protected payload")
    remap = authored_identities(authored)
    old = source_mount(trust["legacy"], older_bytes)
    new, art, graph, tiles = target_mount(trust["target"], verify_bytes)
    need(old == new, "target bounds or known event position differ from the reviewed fixture")

    # Only the fixed position proof from the existing hosted synthetic test.
    # Exact native passability and route rendering must still be re-proved in
    # the target Android runtime. No rule for any other tile is inferred.
    def point(key):
        i, x, y, d = model[key]
        return [remap[i], x, y, d]

    return {
        "schema": PLAN, "scope": "synthetic-generated-slot-only",
        "core": CORE, "nonce": trust["target"]["nonce"], "scope_digest": trust["target"]["scope_digest"],
        "coordinates": {key: point(key) for key in ("current", "healing", "escape")},
        "trail": [remap[i] for i in model["trail"]],
        "visited": [remap[i] for i in model["visited"]],
        "self_switches": [[remap[i], e, sw, value] for i,e,sw,value in model["self_switches"]],
        "factory": {"operation":"rebuild-from-exact-mounted-data", "current_map": remap[604],
                    "discard_all_serialized_maps": True, "compiled_table_sha256":graph,
                    "tilesets_sha256":tiles, "assets":art, "native_factory_must_be_verified": True},
        "protected_payload": opaque, "protected_payload_sha256": sha(opaque),
        "native_gameplay_verified": False, "native_passability_verified": False,
        "pixels_verified": False, "write_input": False, "save_exported": False,
    }
