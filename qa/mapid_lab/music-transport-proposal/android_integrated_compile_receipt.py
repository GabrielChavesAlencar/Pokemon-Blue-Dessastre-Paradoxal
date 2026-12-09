"""Read-only proof boundary for a future owned JoiPlay compile/finalize command.

Expected manifests must come from the caller's owned preparation and guarded
compiler, not from a retrospective scan of arbitrary selected files. This
verifies protocol and data, not engine origin, gameplay or installability.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import unicodedata
import zlib

from qa.mapid_lab.android_kanto_overworld_music import (
    LIMIT as KANTO_MUSIC_LIMIT, MANIFEST as KANTO_MUSIC, active_relative_paths,
)
from qa.mapid_lab.android_integrated_compile_boundary import (
    ERROR, PREFIX, RECEIPT, REQUEST, STAGE,
)
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_integrated_compile_receipt_doors import HOENN_SIMPLE_DOORS, verify_hoenn_map_change
from scripts.android.early_input import verify as verify_early_input
from scripts.mapid_windows.physical_prologue_package import verify_compiled_prologue_controls
from server.ruby_marshal import RubyObject, loads

CHANNEL = "android-mapid-integrated-compile"
SOURCE = "Data/blue-mapid-android-integrated-source-manifest.json"
OWNER = "Data/blue-mapid-android-integrated-compile-owner.json"
OUTPUT = "Data/blue-mapid-android-integrated-compile-outputs.json"
ENGINE_REQUEST = "Data/blue-compile-request.txt"
CACHE = "Data/PluginScripts.rxdata"
METADATA = "Data/map_metadata.dat"
CONNECTIONS = "Data/map_connections.dat"
COMPILED_OUTPUTS = frozenset((CACHE, METADATA, CONNECTIONS))
COUNTS = (42, 2, 2, 1, 20)
INDEX = "Data/MapInfos.rxdata"
ARCHIVE = "Data/Scripts.rxdata"
OVERLAY = "Data/blue-mapid-ib04k-overlay/"
KALOS_OPENING = frozenset(range(5000, 5011))
SLOTS = [(1, 999, 182), (1000, 1999, 75), (2000, 2999, 211),
         (3000, 3999, 144), (4000, 4999, 7), (5000, 5999, 165),
         (9000, 9999, 207)]
PRIMARY = frozenset((
    "Game.exe", "Game.ini", "mkxp.json", INDEX, "Data/Tilesets.rxdata",
    "Data/blue-mobile.txt", "Data/blue-mapid-setup-compile.rb",
    "Data/blue-mapid-ia02-johto-connections.txt", "Data/blue-mapid-elm-metadata.txt",
    "Data/blue-mapid-ib04-hoenn-metadata.txt", "Data/blue-mapid-hoenn-start-metadata.txt",
    "Data/blue-mapid-ib04-unova-encounters.txt", OVERLAY + "config.dat",
))
# These already-produced files survive handoff only when explicitly pinned.
# Keep the old source grammar readable for diagnostics, not bootable exports.
RUNTIME_SOURCE_SCHEMA = 2
KANTO_START = "Data/blue-kanto-start.txt"
KANTO_READY = "Data/blue-kanto-ready.txt"
KANTO_INSTALL = "Data/blue-kanto-install.json"
KANTO_PILOT = "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"
KANTO_RUNTIME = frozenset((
    KANTO_START, KANTO_READY, KANTO_INSTALL, KANTO_PILOT,
    "Data/blue-kanto-locale.dat", "Data/blue-kanto-npc-dialogues.dat",
    "Data/blue-kanto-pewter-route3-gate.txt", "Data/blue-kanto-pewter-mom-sprite.txt",
    "Data/blue-kanto-viridian-route2-line.txt", "Data/blue-kanto-silph-floors.txt",
    "PBS/encounters_kanto.txt", "PBS/trainers_kanto.txt", "PBS/trainer_types_kanto.txt",
    "PBS/map_metadata_kanto.txt", "PBS/map_connections_kanto.txt",
))
KANTO_MARKERS = frozenset((KANTO_START, KANTO_READY, KANTO_INSTALL))

BINDINGS = {"mobile": "Mobile.rb", "region_start": "RegionStart.rb",
            "region_travel": "RegionTravel.rb", "title": "TitleKanto.rb"}
RESERVED = COMPILED_OUTPUTS | {
    SOURCE, OWNER, OUTPUT, ENGINE_REQUEST, ARCHIVE, REQUEST, RECEIPT, STAGE, ERROR,
}
HEX = re.compile(r"[0-9a-f]{64}\Z")
TOKEN = re.compile(r"[0-9a-f]{32}\Z")
REV = re.compile(r"[0-9a-f]{40}\Z")
MAP = re.compile(r"Map([0-9]+)\.rxdata\Z", re.I)
_DIR = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY | os.O_CLOEXEC
_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC
MAX_RUBY = 32_000_000
MAX_FILE = 256_000_000
MAX_SOURCE = 12_000_000
MAX_PLUGIN_SOURCE = 4_000_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical_json(doc):
    """Interoperable ASCII receipt format used for scope hashing."""
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                       allow_nan=False) + "\n").encode("ascii")


def record(raw):
    return {"size": len(raw), "sha256": sha256(raw).hexdigest()}


def schema(obj, fields, label, *, versions=(1,)):
    require(type(obj) is dict and obj.keys() == set(fields.split()) and
            type(obj["schema"]) is int and obj["schema"] in versions, "invalid " + label + " schema")


def valid_record(obj, minimum=1, maximum=MAX_FILE):
    require(type(obj) is dict and obj.keys() == {"size", "sha256"} and
            type(obj["size"]) is int and minimum <= obj["size"] <= maximum and
            type(obj["sha256"]) is str and HEX.fullmatch(obj["sha256"]), "invalid file attestation")


def asset_path(path):
    require(type(path) is str and path == unicodedata.normalize("NFC", path) and
            not any(ord(c) < 32 or c in '\\:*?"<>|' for c in path), "unsafe asset path")
    parts = path.split("/")
    require(all(part and part not in {".", ".."} and not part.endswith((" ", ".")) and
                not part.startswith(".")
                for part in parts) and not path.casefold().endswith(".sav") and
            not any(re.fullmatch(r"(?:game(?:[0-9_ -].*)?|save(?:[0-9_ -].*)?|savedata)\.(?:rxdata|dat)", part, re.I) for part in parts) and
            not any(re.fullmatch(r"(?:save|saves|savedata|.*[-_]saves?)",part,re.I) for part in parts) and
            (path in {"Game.exe", "Game.ini", "mkxp.json", "preload.rb"} or
             (len(parts) >= 2 and parts[0] in {"Data", "PBS", "Plugins", "Graphics", "Audio", "Fonts"})),
            "unsafe or protected asset path")
    return path


def map_file(mid):
    return f"Map{mid:03d}.rxdata"


def validate_source(source):
    schema(source, "schema channel revision baseline_ids files plugin_bindings", "source",
           versions=(1, RUNTIME_SOURCE_SCHEMA))
    require(source["channel"] == CHANNEL and type(source["revision"]) is str and
            REV.fullmatch(source["revision"]), "unexpected compile source edition")
    baseline = source["baseline_ids"]
    require(type(baseline) is list and len(baseline) == 990 and all(type(i) is int for i in baseline) and
            baseline == sorted(set(baseline)) and 1074 not in baseline, "invalid baseline map IDs")
    ids = set(baseline) | {1074}
    require(all(sum(low <= i <= high for i in ids) == count for low, high, count in SLOTS) and
            {1002, 2000, 2004, 3000, 3002, 3004, 3009, 4002, 9001, 9032, *KALOS_OPENING} <= ids,
            "unexpected regional map ID ownership")
    files = source["files"]
    require(type(files) is dict and len(files) <= 65_536, "invalid source asset inventory")
    if source["schema"] == RUNTIME_SOURCE_SCHEMA:
        require(KANTO_RUNTIME <= files.keys(), "source inventory lacks Kanto runtime proofs")
    if KANTO_MUSIC in files:
        require(source["schema"] == RUNTIME_SOURCE_SCHEMA,
                "Kanto audio needs the owned runtime manifest")
        valid_record(files[KANTO_MUSIC], maximum=KANTO_MUSIC_LIMIT)
    folds = set()
    from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED
    reserved = {path.casefold() for path in RESERVED | STATIC_AUDITED}
    for path, meta in files.items():
        key = asset_path(path).casefold()
        valid_record(meta)
        if path == "preload.rb":
            from qa.mapid_lab.android_joiplay_decades_preload import RECORD
            require(meta==RECORD,"unverified source Decades preload")
        require(key not in folds and key not in reserved, "duplicate or reserved source asset")
        folds.add(key)
    expected_maps = {"Data/" + map_file(mid) for mid in ids}
    named_maps = {p for p in files if p.rsplit("/", 1)[0] == "Data" and MAP.fullmatch(p.split("/")[-1])}
    require(named_maps == expected_maps and
            PRIMARY | {OVERLAY + map_file(i) for i in KALOS_OPENING} <= files.keys(),
            "source inventory lacks exact compile inputs")
    for path in folds:
        parts = path.split("/")
        require(not any("/".join(parts[:i]) in folds for i in range(1, len(parts))),
                "file used as directory")
    bindings = source["plugin_bindings"]
    require(type(bindings) is dict and bindings.keys() == BINDINGS.keys(), "missing required plugin bindings")
    found = set()
    for key, info in bindings.items():
        require(type(info) is dict and info.keys() == {"plugin", "source"}, "invalid plugin source binding")
        name, rel = info["plugin"], info["source"]
        require(type(name) is str and 1 <= len(name) <= 160 and not any(ord(c) < 32 for c in name) and
                type(rel) is str and rel.startswith("Plugins/") and rel.rsplit("/", 1)[-1] == BINDINGS[key] and
                rel in files and (name, BINDINGS[key]) not in found, "invalid required plugin source")
        found.add((name, BINDINGS[key]))
    return ids


def verify_kanto_runtime(source, sources):
    """Bind original generated readiness data to the exact rendered 182 registry."""
    if source["schema"] != RUNTIME_SOURCE_SCHEMA:
        return
    region = sources[source["plugin_bindings"]["region_start"]["source"]]
    rendered = re.findall(rb"^ +return nil unless pairs\.to_h\.transform_values\(&:to_i\) == (\{[^\r\n]+\})\r?$",
                          region, flags=re.M)
    require(len(rendered) == 1 and b'"BlueMapIDLabWindows-v1"/)' in region,
            "missing rendered reindexed Kanto runtime guard")

    def unique(pairs):
        out = dict(pairs)
        require(len(out) == len(pairs), "duplicated Kanto runtime manifest key")
        return out

    def decode(raw):
        try:
            return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("invalid Kanto runtime manifest encoding") from exc

    marker = decode(sources[KANTO_INSTALL])
    ids = {n for n in source["baseline_ids"] if 1 <= n <= 999}
    maps = marker.get("maps") if type(marker) is dict else None
    require(type(maps) is dict and len(maps) == 182 and
            all(re.fullmatch(r"[1-9][0-9]{0,3}", key) and type(value) is int for key, value in maps.items()) and
            set(maps.values()) == ids and "7" in maps and "5" in maps and
            type(marker.get("schema")) is int and marker["schema"] == 1 and
            marker.get("source") == "Essentials FRLG 21.1" and marker.get("lab_only") is True and
            marker.get("mapid_runtime") == "BlueMapIDLabWindows-v1" and
            marker.get("content_stage") == "K06_CELADON_SERVICES_CI" and
            decode(rendered[0].replace(b"=>", b":")) == maps,
            "Kanto runtime marker does not match the rendered owned registry")
    start = re.fullmatch(rb"BLUE_KANTO_START_V1,KANTO,([0-9]{1,3}),([0-9]{1,5}),([0-9]{1,5})\r?\n?",
                         sources[KANTO_START])
    ready = re.fullmatch(rb"BLUE_KANTO_READY_V1,182,([0-9]{1,3})\r?\n?", sources[KANTO_READY])
    require(start and ready and int(start[1]) == int(ready[1]) == maps["7"] and
            (int(start[2]), int(start[3])) == (25, 7),
            "Kanto runtime start or ready marker does not match the canonical spawn")
    if KANTO_MUSIC in source["files"]:
        audio = active_relative_paths(sources[KANTO_MUSIC], maps)
        require(audio <= source["files"].keys(), "missing attested Kanto overworld tracks")


def output_paths(owner):
    if owner["schema"] == 2:
        from qa.mapid_lab.android_compiler_output_types import STATIC_AUDITED
        return frozenset(STATIC_AUDITED)
    return COMPILED_OUTPUTS


def validate_owner(source, owner):
    schema(owner, "schema channel nonce scope_digest compiler before_outputs", "owner", versions=(1,2))
    require(owner["channel"] == CHANNEL and type(owner["nonce"]) is str and
            TOKEN.fullmatch(owner["nonce"]) and owner["scope_digest"] == record(canonical_json(source))["sha256"],
            "wrong owner nonce or source scope")
    valid_record(owner["compiler"], maximum=MAX_RUBY)
    previous = owner["before_outputs"]
    if owner["schema"] == 2:
        from qa.mapid_lab.android_compiler_output_receipt import validate_before
        validate_before(previous)
        return
    require(type(previous) is dict and previous.keys() == COMPILED_OUTPUTS, "invalid prior output manifest")
    for meta in previous.values():
        if meta is not None:
            valid_record(meta, maximum=MAX_RUBY)


def validate_output(owner, output):
    if owner["schema"] == 2:
        from qa.mapid_lab.android_compiler_output_receipt import validate_contract
        return validate_contract(owner, output)
    schema(output, "schema nonce scope_digest counts files", "output")
    require(output["nonce"] == owner["nonce"] and output["scope_digest"] == owner["scope_digest"] and
            type(output["counts"]) is list and all(type(x) is int for x in output["counts"]) and
            tuple(output["counts"]) == COUNTS, "wrong output nonce, scope or compiler counts")
    files = output["files"]
    require(type(files) is dict and files.keys() == COMPILED_OUTPUTS, "missing exact compiled output inventory")
    for path, meta in files.items():
        valid_record(meta, maximum=MAX_RUBY)
        require(meta != owner["before_outputs"][path], "compiler output is only its source preimage")


# Both the receipt verifier and handoff use the same safe platform anchors.
from qa.mapid_lab.android_integrated_path_anchors import open_owned_directory as directory


@contextmanager
def parent(root, relative):
    parts = asset_path(relative).split("/")
    here = os.dup(root)
    try:
        for part in parts[:-1]:
            following = os.open(part, _DIR, dir_fd=here)
            os.close(here)
            here = following
        yield here, parts[-1]
    finally:
        os.close(here)


def observe(root, path, expected, *, keep=False, android_receipt=False):
    if android_receipt:
        require(path == RECEIPT and expected is not None and not keep,
                "timestamp retry is only for the attested public compiler receipt")
        valid_record(expected, maximum=4096)
    with parent(root, path) as (directory_fd, leaf):
        file_fd = os.open(leaf, _FILE, dir_fd=directory_fd)
        with os.fdopen(file_fd, "rb") as source:
            st = os.fstat(source.fileno())
            require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1, "nonregular or linked file: " + path)
            if expected is None:
                require(keep and 0 < st.st_size <= MAX_RUBY, "unbounded compiled file: " + path)
                minimum = st.st_size
            else:
                minimum = expected["size"]
                require(st.st_size == minimum, "attested file size differs: " + path)
            digest = sha256()
            size = 0
            chunks = []
            while block := source.read(1024 * 1024):
                size += len(block)
                require(size <= minimum, "attested file changed while reading: " + path)
                digest.update(block)
                if keep:
                    chunks.append(block)
            require(size == minimum and (expected is None or digest.hexdigest() == expected["sha256"]),
                    "attested file digest differs: " + path)
            end = os.fstat(source.fileno())
            now = os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False)
            identity = lambda s: (s.st_dev, s.st_ino, s.st_nlink, s.st_size, stat.S_IFMT(s.st_mode))
            fingerprint = lambda s: (*identity(s), s.st_mtime_ns, s.st_ctime_ns)
            if fingerprint(st) != fingerprint(end) or fingerprint(end) != fingerprint(now):
                require(android_receipt and identity(st) == identity(end) == identity(now),
                        "attested file was replaced while reading: " + path)
                # FUSE can change timestamps for the same bytes on the same inode.
                # Check an independent descriptor against the original inode and pin.
                with os.fdopen(os.open(leaf, _FILE, dir_fd=directory_fd), "rb") as retry:
                    require(identity(os.fstat(retry.fileno())) == identity(st),
                            "Android receipt inode changed before retry")
                    second = retry.read(minimum + 1)
                    named = os.stat(leaf, dir_fd=directory_fd, follow_symlinks=False)
                    require(identity(os.fstat(retry.fileno())) == identity(named) == identity(st),
                            "Android receipt inode changed during retry")
                    require(len(second) == minimum and sha256(second).hexdigest() == expected["sha256"],
                            "Android receipt digest changed during retry")
            return b"".join(chunks) if keep else None


def absent(root, path):
    with parent(root, path) as (fd, leaf):
        try:
            os.stat(leaf, dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            return
    raise ValueError("unexpected or unfinished compile marker: " + path)


def physical_inventory(root, ids):
    with parent(root, INDEX) as (fd, _):
        found = {n for n in os.listdir(fd) if MAP.fullmatch(n)}
    require(found == {map_file(i) for i in ids}, "actual map archives differ from the physical inventory")


def validate_compiler_archive(archive, owner):
    verify_early_input(archive)
    main = [r[2] for r in entries(archive) if r[1] == b"Main"]
    scope = owner["nonce"] + "," + owner["scope_digest"]
    guard = f'File.file?("{REQUEST}") && File.binread("{REQUEST}") == "{scope}" && File.basename(Dir.pwd) == "{PREFIX}{owner["nonce"]}"'.encode("ascii")
    exact = len(main) == 1 and main[0].count(guard) == 2
    if not exact and owner["schema"] == 2 and len(main) == 1:
        from qa.mapid_lab.android_joiplay_anchored_directory import ruby_identity
        basename = f'File.basename(Dir.pwd) == "{PREFIX}{owner["nonce"]}"'.encode("ascii")
        rebound = guard.replace(basename, ruby_identity(owner["nonce"]).encode("ascii"))
        exact = main[0].count(rebound) == 2 and basename not in main[0]
    require(exact and b"# MOBILE_MAPID_ISOLATED_COMPILE" in main[0],
            "compiler archive lacks the exact owned Android boundary")
    v2_marker = b"Android output preimages differ from owned SHA"
    if owner["schema"] == 2:
        before = record(canonical_json(owner["before_outputs"]))["sha256"].encode("ascii")
        require(main[0].count(v2_marker) == 1 and main[0].count(before) == 2,
                "compiler archive lacks the exact owned v2 inventory")
    else:
        require(v2_marker not in main[0], "v2 compiler cannot use a v1 receipt owner")


def validate_cache(raw, bindings, sources, *, extra=None):
    rows = loads(raw)
    require(type(rows) is list and 1 <= len(rows) <= 2_000, "compiled plugin cache is empty or malformed")
    names, matched = set(), set()
    expected = {(row["plugin"].encode("utf8"), BINDINGS[key].encode("ascii")): key
                for key, row in bindings.items()}
    # Extra identity pairs are selected from the exact owned Flash source scope,
    # not from filenames discovered in a compiled cache.
    extra = extra or {}
    require(not (expected.keys() & extra.keys()), "duplicate requested cache identity")
    budget = 128_000_000
    for row in rows:
        require(type(row) is list and len(row) == 3 and type(row[0]) is bytes and
                row[0] and row[0] not in names and type(row[2]) is list and len(row[2]) <= 8_000,
                "malformed or duplicate compiled plugin row")
        names.add(row[0])
        scripts = set()
        for pair in row[2]:
            require(type(pair) is list and len(pair) == 2 and type(pair[0]) is bytes and
                    pair[0] and pair[0] not in scripts and type(pair[1]) is bytes and pair[1],
                    "malformed or duplicate compiled script")
            scripts.add(pair[0])
            inflate = zlib.decompressobj()
            try:
                script = inflate.decompress(pair[1], MAX_PLUGIN_SOURCE + 1)
            except zlib.error as exc:
                raise ValueError("invalid compiled plugin zlib payload") from exc
            budget -= len(script)
            require(len(script) <= MAX_PLUGIN_SOURCE and budget >= 0 and inflate.eof and
                    not inflate.unconsumed_tail and not inflate.unused_data,
                    "invalid compiled plugin zlib boundary")
            identity = (row[0], pair[0])
            if identity in extra:
                require(script.replace(b"\r\n", b"\n") == extra[identity].replace(b"\r\n", b"\n"),
                        "compiled plugin differs from its owned Flash source")
                matched.add(identity)
            key = expected.get(identity)
            if key is not None:
                require(script.replace(b"\r\n", b"\n") == sources[key].replace(b"\r\n", b"\n"),
                        "compiled plugin differs from the attested source: " + key)
                matched.add(key)
    require(matched == bindings.keys() | extra.keys(), "compiled plugin cache lacks required Android and regional scripts")


def verify_compile_receipt(root, expected_source, expected_owner, expected_output, *, hoenn_preimages=None):
    """Read-only. Hoenn preimages must be retained from the owning private workshop."""
    if hoenn_preimages is None:
        hoenn_preimages = {}
    require(type(hoenn_preimages) is dict and hoenn_preimages.keys() <= HOENN_SIMPLE_DOORS.keys(),
            "unreviewed Hoenn preimage path")
    ids = validate_source(expected_source)
    validate_owner(expected_source, expected_owner)
    validate_output(expected_owner, expected_output)
    for path, planned in hoenn_preimages.items():
        require(type(planned) is bytes and 0 < len(planned) <= MAX_RUBY and
                record(planned) == expected_source["files"].get(path), "Hoenn preimage needs its exact Source digest: " + path)
    normalized_hoenn = {}
    root = Path(root)
    nonce = expected_owner["nonce"]
    scope = expected_owner["scope_digest"]
    require(root.name == PREFIX + nonce, "selected directory is not the owned Android compiler")
    with directory(root) as fd:
        for path, attest in ((SOURCE, expected_source), (OWNER, expected_owner), (OUTPUT, expected_output)):
            raw = canonical_json(attest)
            require(len(raw) <= MAX_SOURCE, "receipt exceeds size limit")
            observe(fd, path, record(raw))
        absent(fd, ENGINE_REQUEST)
        absent(fd, ERROR)
        observe(fd, REQUEST, record((nonce + "," + scope).encode("ascii")))
        observe(fd, STAGE, record(b"geography"))
        public_phone_workshop = (root.parent == Path("/storage/emulated/0/Download") and
                                 root.resolve(strict=True) == root)
        expected_receipt = record((nonce + "," + scope + "," + ",".join(map(str, COUNTS))).encode("ascii"))
        if public_phone_workshop:
            observe(fd, RECEIPT, expected_receipt, android_receipt=True)
        else:
            observe(fd, RECEIPT, expected_receipt)
        physical_inventory(fd, ids)

        files = expected_source["files"]
        bindings = expected_source["plugin_bindings"]
        retained = {INDEX, *(record["source"] for record in bindings.values())}
        from qa.mapid_lab import android_d99_flash as flash
        flash_owned = flash.PBS in files
        if flash_owned:
            require(expected_owner["schema"] == 2 and {flash.POLICY, flash.PILOT} <= files.keys(),
                    "incomplete owned Flash source scope")
            retained.update((flash.PBS, flash.POLICY, flash.PILOT))
        if expected_source["schema"] == RUNTIME_SOURCE_SCHEMA:
            retained.update(KANTO_MARKERS)
            if KANTO_MUSIC in files:
                retained.add(KANTO_MUSIC)
        mutable = {"Data/" + map_file(mid): OVERLAY + map_file(mid) for mid in KALOS_OPENING}
        sources = {}
        for path, meta in files.items():
            actual = files[mutable[path]] if path in mutable else meta
            if path in mutable:
                require(actual != meta, "Kalos overlay must not equal its unmounted terrain")
            if path in retained:
                limit = 128 if path in (KANTO_START, KANTO_READY) else MAX_PLUGIN_SOURCE
                valid_record(actual, maximum=MAX_RUBY if path == INDEX else limit)
            if path in hoenn_preimages:
                mounted = observe(fd, path, None, keep=True)
                if mounted != hoenn_preimages[path]:
                    verify_hoenn_map_change(path, hoenn_preimages[path], mounted)
                    normalized_hoenn[path] = record(mounted)
                continue
            raw = observe(fd, path, actual, keep=path in retained)
            if raw is not None:
                sources[path] = raw
        verify_kanto_runtime(expected_source, sources)
        if flash_owned:
            require(sources[flash.PBS] == flash.ITEM_SOURCE and "Data/items.dat" in expected_output["files"],
                    "missing or altered owned Flash input/output")
        validate_compiler_archive(observe(fd, ARCHIVE, expected_owner["compiler"], keep=True), expected_owner)
        out = {}
        for path, meta in expected_output["files"].items():
            raw = observe(fd, path, meta, keep=True)
            if expected_owner["schema"] == 2:
                from qa.mapid_lab.android_compiler_output_types import verify_output_family
                verify_output_family(path, raw)
                if flash_owned and path == "Data/items.dat":
                    flash.verify_catalogue(raw)
            if path in COMPILED_OUTPUTS:
                out[path] = raw
        if expected_owner["schema"] == 2:
            from qa.mapid_lab.android_compiler_output_receipt import PAIR
            for path in PAIR - expected_output["files"].keys():
                observe(fd, path, expected_owner["before_outputs"][path])
        geometry = verify_compiled_prologue_controls(
            before_ids=expected_source["baseline_ids"], game_index=sources[INDEX],
            physical_ids=sorted(ids), metadata_bytes=out[METADATA], connection_bytes=out[CONNECTIONS],
        )
        metadata = loads(out[METADATA])
        require(all(type(mid) is int and mid in ids and isinstance(row, RubyObject) and
                    row.name == "GameData::MapMetadata" and row.attrs.get("@id") == mid
                    for mid, row in metadata.items()), "compiled metadata contains an unowned or incompatible entry")
        extra_cache = ({(b"Blue Battle Presentation and Story", b"RegionalPolicy.rb"): sources[flash.POLICY],
                        (b"Blue Kanto Pilot", b"KantoPilot.rb"): sources[flash.PILOT]} if flash_owned else {})
        validate_cache(out[CACHE], bindings, {key: sources[row["source"]] for key, row in bindings.items()},
                       extra=extra_cache)
    return {**geometry, "source_scope": scope, "compiler_receipt_structure_valid": True,
            "verified_compiled_files": sorted(expected_output["files"]), "verified_hoenn_normalizations": normalized_hoenn,
            "verifies_native_play": False,
            "verifies_engine_provenance": False, "installable": False}
