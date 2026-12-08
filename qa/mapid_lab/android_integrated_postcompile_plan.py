"""Read-only post-compile plan. No copies, deletes, launch or authorization.

Only an approved private preparation and its guarded compiler can supply the
expected objects. Copying a digest from an arbitrary public directory does not
make it independently trusted. This plan intentionally cannot publish while
the Android Hoenn provider and the full native file-difference gate are pending.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import zlib

from qa.mapid_lab.android_integrated_compile_boundary import ERROR, PREFIX, RECEIPT, REQUEST, STAGE
from qa.mapid_lab.android_integrated_compile_receipt import (
    ARCHIVE, ENGINE_REQUEST, KALOS_OPENING, MAX_RUBY, OWNER, OUTPUT, OVERLAY,
    SOURCE, absent, asset_path, canonical_json, directory, map_file, observe, record,
    output_paths, require, valid_record, validate_owner, validate_output, validate_source, verify_compile_receipt,
)
from scripts.android.early_input import EARLY_BOOTSTRAP, MARKER, verify as verify_early_input
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump


HANDOFF = "Data/blue-mapid-android-integrated-handoff.json"
STABLE = "BlueMapID-Android-Integrado"
COMPILE_ONLY = frozenset((
    SOURCE, OWNER, OUTPUT, REQUEST, ENGINE_REQUEST, ERROR, RECEIPT, STAGE, HANDOFF,
    "Data/blue-mapid-setup-compile.rb",
    "Data/blue-mapid-ia02-johto-connections.txt",
    "Data/blue-mapid-ib03-index.txt",
    "Data/blue-mapid-elm-metadata.txt",
    "Data/blue-mapid-ib04-hoenn-metadata.txt",
    "Data/blue-mapid-hoenn-start-metadata.txt",
    "Data/blue-mapid-ib04-unova-encounters.txt",
    "Data/blue-mapid-johto-elm-prologue.rb",
))
HOENN_PROVIDER = frozenset(("Data/blue-mapid-hoenn-physical-provider.rb", "Data/blue-mapid-hoenn-physical-release.txt"))
HOENN_NEXT = {
    "block": "ANDROID_HOENN_PROVIDER_NATIVE_PROOF_REQUIRED",
    "reason": "Windows native_boot and seal_hoenn cannot attest Android or bind on RUBY_PLATFORM=android",
    "required": [
        "Android-only guarded native boot after Game.set_up_system and before title/Continue",
        "Exact compiled Map2000/2001/2004 and Mom/ball digests tied to the owned JoiPlay workshop",
        "Disposable Birch clock, Mom dialogue, gate, rescue and starter grant, save and cold Continue",
        "Independent proof verification before an Android-specific bind_verified_release! receipt is pinned",
    ],
}
_DIR = os.O_RDONLY | os.O_CLOEXEC | os.O_DIRECTORY | os.O_NOFOLLOW
SAVE_NAME = re.compile(r"(?:save|saves|savedata|savefiles?|backup|backups|(?:.*[-_])saves?)(?:[._ -].*)?\Z", re.I)
SAVE_DATA = re.compile(r"(?:game|save|autosave|quicksave|savedata)(?:[ _-]*(?:slot|save|auto|quick|backup))?(?:[ _-]*\d+)?\.(?:rxdata|rvdata2?|dat)\Z", re.I)
WORKSHOP_PUBLIC_ONLY = {HANDOFF, OUTPUT, STAGE, RECEIPT}
NEVER_PUBLIC = {ENGINE_REQUEST, ERROR} | HOENN_PROVIDER
FILE_LIMIT = 65_536
# Exact game sprites observed in the anchored donor transport, not save payloads.
SAVE_SPRITES = frozenset(
    ["Graphics/Characters/" + actor + "_save.png" for actor in (
        "BW1_boy", "BW1_girl", "BW2_boy", "BW2_girl", "HGSS_boy", "HGSS_girl",
        "GSC_girl", "PL_boy", "PL_girl",
    )] + ["Graphics/UI/VPM/menu_save.png"]
)
# Direct, local JoiPlay sidecars. Never export them or adopt unknown additions.
JOIPLAY_SIDECARS = {
    "": frozenset((".nomedia", ".nosearch", "gamepad.json", "keymap.json", "logs.txt")),
    "Data": frozenset(("blue-android-runtime.txt",)),
}
SIDECAR_LIMIT = 16_000_000
PNG_HEADER = b"\x89PNG\r\n\x1a\n"



def skip_save_name(name):
    # Decision uses names only. Don't lstat, open, or descend into these names.
    return (name.lower().endswith((".sav", ".rvdata", ".rvdata2")) or
            name.casefold() == "userdata" or
            bool(SAVE_NAME.fullmatch(name) or SAVE_DATA.fullmatch(name)))


def safe_plan_path(rel):
    require(asset_path(rel) == rel and
            (rel in SAVE_SPRITES or not any(skip_save_name(p) for p in rel.split("/"))),
            "protected file is not an owned runtime input: " + rel)


def approved_normal(original, ordinary):
    """Allow only exact, early Android compatibility hooks over stock Input."""
    for raw in (original, ordinary):
        require(type(raw) is bytes and 0 < len(raw) <= MAX_RUBY, "missing private archive provenance")
    stream = Marshal(original)
    rows = stream.read()
    require(stream.i == len(original) and type(rows) is list and 2 <= len(rows) <= 4_096,
            "invalid private original archive")
    require(all(type(r) is list and len(r) == 3 and type(r[0]) is int and
                isinstance(r[1], bytes) and isinstance(r[2], bytes) for r in rows),
            "unexpected RGSS original rows")
    inputs = [r for r in rows if r[1] == b"Input"]
    mains = [r for r in rows if r[1] == b"Main"]
    require(len(inputs) == len(mains) == 1, "original archive needs unique Input and Main")
    budget = 100_000_000
    scripts = []
    for row in rows:
        try:
            decoder = zlib.decompressobj()
            decoded = decoder.decompress(row[2], 8_000_000)
        except zlib.error as exc:
            raise ValueError("invalid archived script compression") from exc
        budget -= len(decoded)
        require(budget >= 0 and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,
                "archived script exceeds its exact bounded stream")
        scripts.append(decoded)
        require(b"MOBILE_MAPID_ISOLATED_COMPILE" not in decoded and
                b"MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND" not in decoded and
                REQUEST.encode() not in decoded and
                b"blue-mapid-hoenn-physical-provider.rb" not in decoded,
                "ordinary archive contains a compile-only or Windows release boot hook")
    bootstrap = EARLY_BOOTSTRAP.encode()
    code = scripts[next(i for i, row in enumerate(rows) if row is inputs[0])]
    require(code.count(MARKER.encode()) == (1 if code.startswith(bootstrap) else 0),
            "unexpected early Input marker in original")
    main = scripts[next(i for i, row in enumerate(rows) if row is mains[0])]
    require(main.count(b"    Game.set_up_system") == 1, "ordinary startup anchor changed")
    expected = original
    if not code.startswith(bootstrap):
        # Same row replacement/serialization as scripts.android.early_input.install,
        # but performed entirely in memory against the private stock-derived bytes.
        code.decode("utf8")
        inputs[0][2] = RubyString(zlib.compress(bootstrap + code))
        expected = b"\x04\x08" + dump(rows)
    if expected != ordinary:
        from qa.mapid_lab.android_joiplay_controller_compat import patch_archive
        require(patch_archive(expected) == ordinary,
                "private ordinary archive has edits beyond the exact approved Input fixes")
    verify_early_input(ordinary)
    return record(ordinary)


def attested_public_inventory(source, owner, transport, output, receipt):
    files = source["files"]
    require(type(transport) is dict and 0 < len(transport) <= FILE_LIMIT, "invalid trusted transport inventory")
    pinned = dict(files)
    pinned.update({
        SOURCE: record(canonical_json(source)), OWNER: record(canonical_json(owner)),
        ARCHIVE: owner["compiler"], REQUEST: record((owner["nonce"]+","+owner["scope_digest"]).encode("ascii")),
        **{path: meta for path, meta in owner["before_outputs"].items() if meta is not None},
    })
    require(pinned.keys() | {ENGINE_REQUEST} <= transport.keys(), "trusted transport lacks required workshop inputs")
    require(not transport.keys() & (WORKSHOP_PUBLIC_ONLY | {ERROR} | HOENN_PROVIDER),
            "trusted transport included an output, compiler error or Windows provider")
    for rel, meta in transport.items():
        safe_plan_path(rel)
        valid_record(meta, minimum=0)
        require(rel not in pinned or meta == pinned[rel], "trusted transport differs from private inputs: " + rel)
        require(rel not in output_paths(owner) or rel in pinned, "transport claims an absent compiled preimage")
    marker = canonical_json({
        "schema": 1, "nonce": owner["nonce"], "scope_digest": owner["scope_digest"],
        "transport_sha256": sha256(canonical_json(transport)).hexdigest(), "file_count": len(transport),
    })
    live = {rel: meta for rel, meta in transport.items() if rel != ENGINE_REQUEST}
    overlay = {}
    for mid in KALOS_OPENING:
        rel = "Data/" + map_file(mid)
        overlay[rel] = files[OVERLAY + map_file(mid)]
    live.update(overlay)
    live.update(receipt["verified_hoenn_normalizations"])
    live.update(output["files"])
    scope = (owner["nonce"] + "," + owner["scope_digest"]).encode()
    live.update({OUTPUT: record(canonical_json(output)), STAGE: record(b"geography"), HANDOFF: record(marker),
                 RECEIPT: record(scope + b"," + ",".join(map(str, output["counts"])).encode())})
    return live


def inventory_dirs(expected):
    dirs = {}
    folded = {}
    for rel in expected:
        safe_plan_path(rel)
        parts = rel.split("/")
        for i, leaf in enumerate(parts):
            head = "/".join(parts[:i])
            full = "/".join(parts[:i+1])
            kind = i+1 < len(parts)
            prior = folded.setdefault(full.casefold(), (full, kind))
            require(prior == (full,kind), "case or type collision in workspace plan")
            dirs.setdefault(head,{})[leaf] = kind
    return dirs


def reject_unknown(root, expected, *, compiler_workshop=False):
    dirs = inventory_dirs(expected)
    def visit(fd, head):
        allowed = dirs[head]
        names = set(os.listdir(fd))
        # Check known/expected leaves, but never inspect excluded saves.
        sidecars = JOIPLAY_SIDECARS.get(head, frozenset()) if compiler_workshop else frozenset()
        require(not sidecars.intersection(allowed), "JoiPlay sidecar cannot enter the export inventory")
        for name in sorted(names & sidecars):
            st = os.stat(name, dir_fd=fd, follow_symlinks=False)
            require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= SIDECAR_LIMIT,
                    "JoiPlay sidecar is not a small direct file: " + (head + "/" if head else "") + name)
        unknown = {name for name in names - allowed.keys() - sidecars
                   if not skip_save_name(name)}
        require(not unknown, "unknown files from compiler: " + ", ".join(sorted(head+"/"+n for n in unknown)[:8]))
        require(allowed.keys() <= names, "compiled workshop lost expected files: " + head)
        for leaf, is_dir in allowed.items():
            if is_dir:
                nested = os.open(leaf, _DIR, dir_fd=fd)
                try:
                    visit(nested, head + "/" + leaf if head else leaf)
                finally:
                    os.close(nested)
    visit(root, "")


def plan_postcompile(workshop, stable_target, *, expected_source, expected_owner, expected_transport,
                     expected_output, hoenn_preimages, original_archive, ordinary_archive):
    """Generate immutable path/record instructions, never write or inspect target."""
    validate_source(expected_source)
    validate_owner(expected_source, expected_owner)
    validate_output(expected_owner, expected_output)
    root, target = map(Path, (workshop, stable_target))
    require(root.is_absolute() and target.is_absolute() and ".." not in target.parts and
            root.name == PREFIX+expected_owner["nonce"] and target.name == STABLE and
            not root.is_relative_to(target) and not target.is_relative_to(root),
            "unsafe workshop or stable Android path")
    ordinary = approved_normal(original_archive, ordinary_archive)
    receipt = verify_compile_receipt(root, expected_source, expected_owner, expected_output,
                                     hoenn_preimages=hoenn_preimages)
    expected = attested_public_inventory(expected_source, expected_owner, expected_transport, expected_output, receipt)
    selected = {}
    omitted = set()
    with directory(root) as fd:
        for rel in NEVER_PUBLIC:
            absent(fd, rel)
        reject_unknown(fd, expected, compiler_workshop=True)
        for rel, meta in sorted(expected.items()):
            config_path = rel == "mkxp.json"
            sprite = rel in SAVE_SPRITES
            if config_path:
                require(meta["size"] <= 512_000, "oversized Android launch config")
            if sprite:
                require(24 <= meta["size"] <= 2_000_000, "invalid character graphic size: " + rel)
            if (rel == RECEIPT and root.parent == Path("/storage/emulated/0/Download")
                    and root.resolve(strict=True) == root):
                # The transport inventory rechecks this compile-only receipt
                # after verify_compile_receipt. Reuse its scoped, independent
                # digest read-back rather than reinstating strict timestamps.
                raw = observe(fd, rel, meta, android_receipt=True)
            else:
                raw = observe(fd, rel, meta, keep=(config_path or sprite))
            if sprite:
                require(raw.startswith(PNG_HEADER) and raw[12:16] == b"IHDR",
                        "attested character graphic is not PNG: " + rel)
            if config_path:
                config = json.loads(raw)
                require(type(config) is dict and config.get("dataPathOrg") == "Blue MapID" and
                        config.get("dataPathApp") == "Android Integrado" and
                        not any(k in config for k in ("preloadScript","gameFolder","execName","savePath","dataPath")),
                        "workshop profile is not the isolated Android runtime")
            if rel in COMPILE_ONLY or rel.startswith(OVERLAY):
                omitted.add(rel)
            elif rel != ARCHIVE:
                selected[rel] = {"origin": "owned-workshop", **meta}
    selected[ARCHIVE] = {"origin": "private-ordinary-archive", **ordinary}
    return {
        "schema": 1, "target": str(target), "source_scope": receipt["source_scope"],
        "plan_only": True, "publishable": False, "hoenn_start_authorized": False,
        "native_gameplay_verified": False,
        "maps_indexed": receipt["map_count"], "files": dict(sorted(selected.items())),
        "excluded_compiler_files": sorted(omitted), "blockers": [HOENN_NEXT],
    }
