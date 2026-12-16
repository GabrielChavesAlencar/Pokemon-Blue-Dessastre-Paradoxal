"""Offline, manifest-pinned ZIP installer for an isolated Windows runtime.

The packager accepts a separately prepared and verified runtime. This module
does not download, compile, launch, or distribute any game or personal files.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import zipfile

from scripts.mapid_windows import deployment as d

MAX_MANIFEST = 32 * 1024 * 1024
MAX_FILES = 200_000
CHUNK = 1024 * 1024


def archive_members(archive, revision, pin):
    """Validate the complete archive directory before any extraction."""
    d.version(revision)
    d.need(type(pin) is str and d.SHA.fullmatch(pin), "invalid manifest pin")
    entries = {}
    folded = set()
    d.need(len(archive.infolist()) <= MAX_FILES + 1, "too many archive members")
    for info in archive.infolist():
        name = info.filename
        d.safe_rel(name)
        d.need(info.orig_filename == name and not info.is_dir() and
               stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG) and
               not info.flag_bits & 1, "unsupported archive member: " + name)
        d.need(name.casefold() not in folded, "duplicate archive member: " + name)
        folded.add(name.casefold())
        entries[name] = info
    d.need("manifest.json" in entries and len(entries) <= MAX_FILES + 1,
           "missing manifest or too many entries")
    d.need(entries["manifest.json"].file_size <= MAX_MANIFEST, "manifest too large")
    raw = archive.read(entries["manifest.json"])
    d.need(sha256(raw).hexdigest() == pin, "recipe manifest pin differs")
    manifest = json.loads(raw)
    d.need(type(manifest) is dict and set(manifest) == {"schema", "revision", "files"}
           and manifest["schema"] == d.OWNER and manifest["revision"] == revision
           and type(manifest["files"]) is dict and d.wire(manifest) == raw,
           "invalid recipe manifest")
    files = manifest["files"]
    d.need(set(entries) == {"manifest.json"} | {"runtime/" + p for p in files},
           "archive does not match manifest file list")
    # Check directory aliases and file/directory collisions on Windows, too.
    names = {}
    for name, meta in files.items():
        parts = d.safe_rel(name).parts
        d.need(not d.is_save_data(parts) and ".git" not in {p.casefold() for p in parts},
               "save or repository metadata refused: " + name)
        for index in range(1, len(parts) + 1):
            prefix = "/".join(parts[:index])
            record = (prefix, index == len(parts))
            key = prefix.casefold()
            d.need(key not in names or names[key] == record,
                   "case alias or file/directory collision: " + prefix)
            names[key] = record
        d.need(type(meta) is dict and set(meta) == {"size", "sha256"}
               and type(meta["size"]) is int and meta["size"] >= 0
               and type(meta["sha256"]) is str and d.SHA.fullmatch(meta["sha256"])
               and entries["runtime/" + name].file_size == meta["size"],
               "invalid file metadata: " + name)
    return raw, files, entries


def unpack(archive_path, folder, revision, pin):
    """Extract only listed regular files to an empty installer-owned folder."""
    with zipfile.ZipFile(d.all_parents(Path(archive_path).absolute()), "r") as archive:
        raw, files, entries = archive_members(archive, revision, pin)
        need_bytes = sum(meta["size"] for meta in files.values()) + len(raw)
        d.need(shutil.disk_usage(folder.parent).free >= need_bytes,
               "insufficient free disk space")
        folder.mkdir()
        (folder / "runtime").mkdir()
        for name, meta in files.items():
            target = folder / "runtime" / d.safe_rel(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            h = sha256()
            written = 0
            with archive.open(entries["runtime/" + name]) as source, target.open("xb") as out:
                for chunk in iter(lambda: source.read(CHUNK), b""):
                    written += len(chunk)
                    d.need(written <= meta["size"], "archive exceeds declared size")
                    out.write(chunk)
                    h.update(chunk)
            d.need(written == meta["size"] and h.hexdigest() == meta["sha256"],
                   "archive file failed integrity check: " + name)
        (folder / "manifest.json").write_bytes(raw)
    d.verify(folder, revision, pin)


def pack(folder, output, revision, pin):
    """Create a ZIP from an already pinned recipe, never overwrite a package."""
    folder = d.all_parents(Path(folder).absolute())
    output = d.all_parents(Path(output).absolute())
    d.verify(folder, revision, pin)
    d.need(folder not in output.parents, "output must be outside prepared folder")
    d.need(output.parent.is_dir(), "output parent is missing")
    # Exclusive creation prevents overwriting an existing package.
    with output.open("xb") as stream:
        try:
            with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
                raw = (folder / "manifest.json").read_bytes()
                archive.writestr("manifest.json", raw)
                for name in sorted(json.loads(raw)["files"]):
                    archive.write(folder / "runtime" / d.safe_rel(name), "runtime/" + name)
        except BaseException:
            stream.close()
            output.unlink()
            raise
    # Verify the bytes produced independently of the source before reporting success.
    try:
        with tempfile.TemporaryDirectory(prefix="mapid-pack-", dir=output.parent) as tmp:
            unpack(output, Path(tmp) / "package", revision, pin)
    except BaseException:
        output.unlink()
        raise
    return {"archive_sha256": d.digest(output), "manifest_sha256": pin,
            "revision": revision, "bytes": output.stat().st_size}


def install_archive(root, archive_path, revision, pin):
    """Stage in a private temporary directory, then atomically select the version."""
    revision = d.version(revision)
    root = d.own(root)
    with d.lock(root):
        # Always validate the supplied ZIP, including repeat installs.
        with tempfile.TemporaryDirectory(prefix=".package-", dir=root / "incoming") as tmp:
            folder = Path(tmp) / "verified"
            unpack(archive_path, folder, revision, pin)
            return d.publish_locked(root, revision, pin, folder)


def current(root, verify=False):
    root = d.all_parents(Path(root).absolute())
    if not root.exists():
        return {"current": None, "previous": None}
    root = d.own(root)
    with d.lock(root):
        state = d.read_state(root)
        if state is None:
            return {"current": None, "previous": None}
        if verify:
            active = state["current"]
            d.verify(root / "versions" / active["revision"], active["revision"],
                     active["manifest_sha256"])
        return state


def default_root():
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        raise ValueError("LOCALAPPDATA unavailable; use --root for isolated QA")
    return Path(base) / "BlueMapIDLabDeployment"


def main(argv=None):
    parser = argparse.ArgumentParser(description="MapID Lab — instalador offline isolado (QA)")
    parser.add_argument("--root", type=Path, help="isolated BlueMapIDLabDeployment folder")
    sub = parser.add_subparsers(dest="command", required=True)
    for action in ("pack", "install"):
        command = sub.add_parser(action)
        command.add_argument("--revision", required=True)
        command.add_argument("--manifest-sha256", required=True)
        command.add_argument("--archive", type=Path, required=True)
        if action == "pack":
            command.add_argument("--prepared", type=Path, required=True)
    sub.add_parser("status")
    sub.add_parser("verify-current")
    sub.add_parser("rollback")
    args = parser.parse_args(argv)
    try:
        if args.command == "pack":
            result = pack(args.prepared, args.archive, args.revision, args.manifest_sha256)
        else:
            root = args.root or default_root()
            if args.command == "install":
                result = {"result": install_archive(root, args.archive, args.revision,
                                                    args.manifest_sha256)}
            elif args.command == "rollback":
                result = {"restored_revision": d.rollback(root)}
            else:
                result = current(root, verify=args.command == "verify-current")
                if args.command == "verify-current":
                    d.need(result["current"] is not None, "no installed revision")
        print(json.dumps(result, sort_keys=True))
        return 0
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
        print("MapID installer: " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
