#!/usr/bin/env python3
"""Build a non-installing, seven-file QA overlay from the pinned Android mirror."""
from argparse import ArgumentParser
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import tarfile

ARCHIVE_BLOB = "a60f4cdeaf8b74a69ecbda46dbb3254f949a60e5"
MAPS = (5112, 5113)
PBS = "Data/blue-mapid-kalos-xy-stage/encounters_{}.txt"
NATIVE_SEAL = "Data/kalos-local-seal.rb"
NATIVE_MANIFEST = "Data/blue-kalos-win-r04-native-boot.txt"
NATIVE_ANCHOR = "Data/kalos-local-seal-sha256.txt"
PORT_MANIFEST = "Data/blue-kalos-android-port/verified-inputs.txt"
BOOT = "Data/kalos-android-boot.rb"
PORT_LOADER = "Data/blue-kalos-android-port/KalosAndroidPort.rb"
SECTIONS = {"walk": "Land", "yellow-flowers": "KalosYellowFlowers",
            "purple-flowers": "KalosPurpleFlowers"}
OUTPUTS = [PBS.format(e) for e in "xy"] + [NATIVE_SEAL, NATIVE_MANIFEST, NATIVE_ANCHOR, PORT_MANIFEST, BOOT]


def digest(blob):
    return sha256(blob).hexdigest().encode("ascii")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def replace_once(content, before, after):
    require(content.count(before) == 1, f"Missing or ambiguous anchor: {before!r}")
    return content.replace(before, after, 1)


def rebase_boot(boot, old_port, new_port):
    # Do not replace a complete boot file or change any other loader.
    def pin(value):
        return b'    BlueKalosAndroidPort.install!("' + value + b'")'
    return replace_once(boot, pin(old_port), pin(new_port))


def rows_for(edition, fixture):
    version = {"x": "23", "y": "24"}[edition]
    exclusive = {"x": "SWIRLIX", "y": "SPRITZEE"}[edition]
    wrong = {"x": "SPRITZEE", "y": "SWIRLIX"}[edition]
    lines = []
    for map_id in MAPS:
        lines.append(f"[{map_id}]")
        for method, native in SECTIONS.items():
            rows = fixture[f"{version}/{method}"]
            names = [row[1].upper() for row in rows]
            require(len(rows) == 12 and sum(row[0] for row in rows) == 100,
                    f"Invalid X/Y weights for {edition}/{method}")
            require(names.count(exclusive) == 1 and wrong not in names and "SNORLAX" not in names,
                    f"Invalid X/Y story or edition roster in {method}")
            require(all(re.fullmatch(r"[A-Z0-9_]+", name) for name in names), "Invalid species symbol")
            require(all(1 <= weight <= 100 and 12 <= low <= high <= 14
                        for weight, _, low, high in rows), "Invalid levels or chance")
            lines.append(f"{native},25")
            for (weight, _, low, high), name in zip(rows, names):
                lines.append(f"    {weight},{name},{low},{high}")
        lines.append("")
    return ("\n".join(lines) + "\n").encode("ascii")


def make_patch(base, fixture, extra_boot=None):
    out = {k: base[k] for k in OUTPUTS}
    old_native = digest(base[NATIVE_MANIFEST])
    old_port = digest(base[PORT_MANIFEST])
    require(base[NATIVE_ANCHOR] == old_native, "Native manifest digest mismatch")
    require(b"load port_loader" in base[BOOT] and digest(base[PORT_LOADER]) in base[BOOT],
            "Android port loader digest mismatch")
    require(rebase_boot(base[BOOT], old_port, old_port) == base[BOOT], "Invalid port pin")
    for edition in "xy":
        key = PBS.format(edition)
        old = base[key]
        for m in MAPS:
            require(f"[{m}]".encode("ascii") not in old, f"R7 already has {edition} rows")
        rows = rows_for(edition, fixture)
        out[key] = replace_once(old, b"[5114]", rows + b"[5114]")
        require(replace_once(out[key], rows + b"[5114]", b"[5114]") == old, "Other PBS data changed")
        old_hash, new_hash = digest(old), digest(out[key])
        stem = key.encode("ascii")
        lhs = b'"' + stem + b'"=>"'
        out[NATIVE_SEAL] = replace_once(out[NATIVE_SEAL], lhs + old_hash + b'"', lhs + new_hash + b'"')
        for manifest in (NATIVE_MANIFEST, PORT_MANIFEST):
            row = stem + b"="
            out[manifest] = replace_once(out[manifest], row + old_hash, row + new_hash)
    out[NATIVE_ANCHOR] = digest(out[NATIVE_MANIFEST])
    new_port = digest(out[PORT_MANIFEST])
    starting_boot = base[BOOT] if extra_boot is None else extra_boot
    out[BOOT] = rebase_boot(starting_boot, old_port, new_port)
    require(rebase_boot(out[BOOT], new_port, old_port) == starting_boot, "Other boot bytes changed")
    # Regression: a sibling loader inserted before title is preserved byte-for-byte.
    marker = b'    load "Data/kalos-android-title.rb"'
    synthetic = replace_once(base[BOOT], marker, b'    load "Data/qa-sibling.rb"\n' + marker)
    require(rebase_boot(rebase_boot(synthetic, old_port, new_port), new_port, old_port) == synthetic,
            "Sibling boot patch was not preserved")
    require(all(out[key] != base[key] for key in OUTPUTS), "Unexpected no-op output")
    return out


def main():
    ap = ArgumentParser()
    ap.add_argument("archive", type=Path)
    ap.add_argument("--output", type=Path, help="write to a new empty staging directory only")
    ap.add_argument("--prepared-boot", type=Path, help="rebase only the port digest onto another prepared boot file")
    args = ap.parse_args()
    archive = args.archive.read_bytes()
    require(sha1(f"blob {len(archive)}\0".encode("ascii") + archive).hexdigest() == ARCHIVE_BLOB,
            "Not the exact reviewed Android mirror; rebuild/rebase, do not force")
    with tarfile.open(args.archive, "r:gz") as tf:
        required = OUTPUTS + [PORT_LOADER]
        members = tf.getmembers()
        require(all(sum(m.name == path and m.isfile() for m in members) == 1
                    for path in required), "Missing or ambiguous overlay inputs")
        base = {path: tf.extractfile(path).read() for path in required}
    fixture = json.loads(Path(__file__).with_name("route7_xy_rows.json").read_text(encoding="utf-8"))
    extra_boot = args.prepared_boot.read_bytes() if args.prepared_boot else None
    overlay = make_patch(base, fixture, extra_boot)
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        for name, value in overlay.items():
            path = args.output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)
    for name, value in overlay.items():
        print(digest(value).decode("ascii"), name)
    print("R07_SOURCE_QA_PASS; PHONE_TEST_NOT_RUN")


if __name__ == "__main__":
    main()
