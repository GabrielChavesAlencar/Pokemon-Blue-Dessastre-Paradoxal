"""Exercise the pinned MapID delta with the generated M03 maps, offline in QA."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from android_delta_candidate import candidate
from verify_android_pilot_overlay import IDS, verify

MARKER = "Data/blue-update.json"
SAVE = "Data/File A.rxdata"
LAB_SHA = "dd63b48e1dca65d0c571b7f5d1ebbcd3284e40d9bae7781eab96d3019d0e533e"
INDEX_SHA = "e2d53858282a6177e4d7ac7819a0f29a71aef35e815746eb3abe711927c4a2e6"

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def encode(obj):
    return json.dumps(obj, sort_keys=True).encode("ascii")

def write(root, name, data):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path

def snapshot(root, names):
    return {name: sha((root / name).read_bytes()) for name in names}

def main(donor, overlay):
    info = "Data/MapInfos.rxdata"
    proof = verify(donor, overlay, sha((donor / info).read_bytes()))
    assert proof["map_sha256"]["10000"] == LAB_SHA, "Lab 10000 differs from native test"
    assert sha((overlay / info).read_bytes()) == INDEX_SHA, "MapInfos differs from native test"
    assert proof["stock_count"] == 207 and proof["transfer_count"] == 12
    ns = candidate(Path(__file__).resolve().parents[2])
    revisions = ("m03-qa-before", "m03-qa-after")
    stock = {
        p.relative_to(donor).as_posix(): p.read_bytes()
        for p in (donor / "Data").glob("Map*.rxdata")
    }
    targets = {f"Data/Map{i:03d}.rxdata" for i in IDS}
    overlay_names = targets | {info}
    assert not targets.intersection(stock)
    placeholders = {name: b"QA only; not a compiled game" for name in ns["K05_RUNTIME"] | ns["K05_COMPILED"]}
    assert not set(placeholders).intersection(stock)
    with TemporaryDirectory(prefix="m03-package-txn-") as temp:
        root = Path(temp).resolve() / "isolated-install"
        stage = root.with_name("isolated-stage")
        backup = root.with_name("isolated-backup")
        old_files = {}
        for name, data in (stock | placeholders).items():
            old_files[name] = ns["manifest_row"](write(root, name, data))
            write(stage, name, data)
        for name in overlay_names:
            write(stage, name, (overlay / name).read_bytes())
        old = {"revision": revisions[0], "files": old_files}
        old_raw = encode(old)
        write(root, MARKER, old_raw)
        write(root, SAVE, b"synthetic QA-only save sentinel")
        protected = (set(stock) - {info}) | {SAVE}
        before = snapshot(root, protected | {info, MARKER})
        owner = {"maps": {str(i): i for i in IDS}, "installed_sha256": snapshot(stage, overlay_names)}
        delta = ns["local_delta"](root, stage, old, owner)
        assert set(delta) == overlay_names
        prior = {name: old_files.get(name) for name in delta}
        new = {"revision": revisions[1], "files": {**old_files, **delta}}
        def fail(_):
            raise RuntimeError("intentional QA rollback")
        try:
            ns["commit_local"](root, stage, delta, encode(new), backup, verify=fail,
                               before_marker=old_raw, before_files=prior)
        except RuntimeError as exc:
            assert str(exc) == "intentional QA rollback"
        else:
            raise AssertionError("injected failure did not roll back")
        assert snapshot(root, protected | {info, MARKER}) == before
        assert not any((root / path).exists() for path in targets)
        assert ns["recovery_plan"](root) is None
        assert ns["commit_local"](root, stage, delta, encode(new), backup,
                                  before_marker=old_raw, before_files=prior) == len(overlay_names)
        assert snapshot(root, protected) == {name: before[name] for name in protected}
        assert snapshot(root, overlay_names) == owner["installed_sha256"]
        assert ns["local_delta"](root, stage, new, owner) == {}
        assert ns["recovery_plan"](root) is None
    print("M03_PACKAGE_TRANSACTION_OK official_base_maps=207 overlay_maps=7 files_changed=8 rollback=ok retry_writes=0 qa_only=true")

if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
