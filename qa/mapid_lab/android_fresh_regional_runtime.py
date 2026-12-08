"""Wire only reviewed native Android compiler stages into a fresh private build."""
from pathlib import Path
import os
import stat

from qa.mapid_lab.android_integrated_compile_receipt import (
    MAX_RUBY, RUNTIME_SOURCE_SCHEMA, directory, observe, record, require,
    validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_joiplay_anchored_directory import rebind_exact_archive
from qa.mapid_lab.android_joiplay_decades_preload import PATH as PRELOAD, RECORD as PRELOAD_RECORD
from qa.mapid_lab.android_joiplay_sos_native_merge import OBSERVED, plan_merged
from qa.mapid_lab.android_joiplay_sos_native_merge_archive import seal_merged_archive
from qa.mapid_lab.android_native_keep_transfers import MARKER as TRANSFER_MARKER, SECTION, checked_ledger
from qa.mapid_lab.android_native_keep_transfers_archive import patch_archive
from qa.mapid_lab.android_native_regional_pbs import PATHS
from qa.mapid_lab.android_native_regional_pbs_archive import MARKER as REGIONAL_MARKER, SOS_SEAL, patch_regional_archive
from qa.mapid_lab.android_native_stable_output import MARKER as STABLE_READ_MARKER

REFERENCES = {
    rel: "PBS/Plugins/[DBK] SOS Battles/" + Path(rel).name
    for rel in OBSERVED if rel.startswith("PBS/pokemon")
}
FRESH_RUNTIME_PATHS = PATHS | OBSERVED.keys() | set(REFERENCES.values()) | {PRELOAD}
MAX_MERGED_FILE = 8_000_000
MAX_MERGED_TOTAL = 24_000_000
LEDGER = Path(__file__).with_name("android_poco_native_transfer_observation.json")


def contains_exact_compiler_outputs(assets):
    """Only six bounded native rewrites, not a prior compiler or receipt."""
    require(type(assets) is dict and assets.keys() == OBSERVED.keys(),
            "native merge snapshot must contain exactly the six observed PBS outputs")
    require(all(type(raw) is bytes and 0 < len(raw) <= MAX_MERGED_FILE for raw in assets.values())
            and sum(map(len, assets.values())) <= MAX_MERGED_TOTAL,
            "native merge snapshot exceeds the reviewed scope")
    for rel, raw in assets.items():
        require(record(raw)["sha256"] == OBSERVED[rel][1],
                "native merge output hash differs: " + rel)


def read_native_merge_snapshot(path, home):
    """Open only the explicit owned private candidate snapshot; never an old journal."""
    require(path.is_absolute() and path.is_relative_to(home) and path != home and
            path.resolve(strict=True) == path,
            "native merge snapshot needs its own private Termux directory")
    with directory(path) as fd:
        owner = os.fstat(fd)
        require(owner.st_uid == os.getuid() and not owner.st_mode & 0o077,
                "native merge snapshot directory is not private")
        require(set(os.listdir(fd)) == {"PBS"}, "native merge snapshot must contain only its PBS directory")
        nested = os.open("PBS", os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
        try:
            info = os.fstat(nested)
            require(info.st_uid == os.getuid() and not info.st_mode & 0o077,
                    "native merge snapshot PBS is not private")
            names = {Path(rel).name: rel for rel in OBSERVED}
            require(set(os.listdir(nested)) == names.keys(), "native merge snapshot must name only its six PBS outputs")
            result = {}
            size = 0
            for name, rel in sorted(names.items()):
                info = os.stat(name, dir_fd=nested, follow_symlinks=False)
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and
                        info.st_uid == os.getuid() and not info.st_mode & 0o077 and
                        0 < info.st_size <= MAX_MERGED_FILE,
                        "native merge output is not a private bounded file: " + rel)
                size += info.st_size
                require(size <= MAX_MERGED_TOTAL, "native merge snapshot exceeds the reviewed budget")
                result[rel] = observe(fd, rel, {"size": info.st_size, "sha256": OBSERVED[rel][1]}, keep=True)
        finally:
            os.close(nested)
    contains_exact_compiler_outputs(result)
    return result


def derive_merged_pbs(read_owned, observed):
    """Apply historical DBK merge plus reference repair before any new source digest."""
    contains_exact_compiler_outputs(observed)
    inputs = {rel: read_owned(rel) for rel in OBSERVED.keys() | set(REFERENCES.values())}
    rows = {rel: (inputs[rel], raw, inputs[REFERENCES[rel]] if rel in REFERENCES else None)
            for rel, raw in observed.items()}
    return plan_merged({"files": {}}, {p: record(b) for p, b in inputs.items()}, rows,
                       pairs=OBSERVED)


def validate_fresh_compiler(source, owner, archive):
    """The state selected from a fresh active file must already own native input proofs."""
    require(source.get("schema") == RUNTIME_SOURCE_SCHEMA and owner.get("schema") == 2 and
            FRESH_RUNTIME_PATHS <= source["files"].keys() and source["files"][PRELOAD] == PRELOAD_RECORD,
            "oficina não contém a nova prova regional Android")
    validate_owner(source, owner)
    require(type(archive) is bytes and len(archive) <= MAX_RUBY and
            record(archive) == owner["compiler"], "compilador regional não é o original desta oficina")
    validate_compiler_archive(archive, owner)
    by_name = {}
    for _, name, raw in entries(archive):
        if name in (b"Main", SECTION):
            require(name not in by_name, "duplicate native compiler section")
            by_name[name] = raw
    main = by_name.get(b"Main", b"")
    require(all(main.count(mark) == 1 for mark in (SOS_SEAL, REGIONAL_MARKER, STABLE_READ_MARKER)) and
            by_name.get(SECTION, b"").count(TRANSFER_MARKER) == 1,
            "fresh Android compiler lacks the reviewed PBS/readback/transfer stages")


def attach_fresh_compiler(source, owner, archive, merged, ledger):
    """Reuse original archive transformations after their genuine prerequisites."""
    require(type(merged) is dict and merged.keys() == OBSERVED.keys() and
            all(source["files"].get(p) == record(raw) for p, raw in merged.items()),
            "fresh source scope does not own the repaired DBK outputs")
    for rel, pair in checked_ledger(ledger).items():
        require(source["files"].get(rel) == pair["before"],
                "fresh map differs from the measured transfer preimage: " + rel)
    anchored = rebind_exact_archive(archive, owner["nonce"])
    sealed = seal_merged_archive(anchored, owner["nonce"])
    current = dict(owner, compiler=record(sealed))
    current, regional = patch_regional_archive(source, current, sealed,
                                               {rel: source["files"][rel] for rel in PATHS})
    current, ready = patch_archive(source, current, regional, ledger)
    validate_fresh_compiler(source, current, ready)
    return current, ready
