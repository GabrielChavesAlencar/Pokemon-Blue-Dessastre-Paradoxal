"""M03 QA: validate the shape and consistency of externally collected receipts.

A success is not an attestation of provenance. Synthetic input and evidence
with no separately verified Android runner must never be used for release.
"""
import json
import re
from pathlib import Path

MAP = 10000
TILE = [5, 6]
EVENT = [10000, 3, "A"]
HEX256 = re.compile(r"[0-9a-f]{64}")
NONCE = re.compile(r"[0-9a-f]{24}")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def keys(obj, expected):
    need(type(obj) is dict and set(obj) == set(expected.split()), "unexpected receipt fields")


def digest(value):
    return isinstance(value, str) and HEX256.fullmatch(value) is not None


def verify(record, expected_run, expected_build):
    keys(record, "run build session first second boundary")
    need(isinstance(expected_run, str) and NONCE.fullmatch(expected_run) and
         record["run"] == expected_run and digest(expected_build) and
         record["build"] == expected_build, "run or build mismatch")
    need(record["session"] == "m03-disposable", "unexpected profile")
    first, second, edge = (record[k] for k in ("first", "second", "boundary"))
    shape = "pid start_ticks boot_token stage source map position self_switch enabled save_sha256"
    for row in (first, second):
        keys(row, shape)
        need(type(row["pid"]) is int and row["pid"] > 0 and
             type(row["start_ticks"]) is int and row["start_ticks"] > 0, "invalid process witness")
        need(isinstance(row["boot_token"], str) and NONCE.fullmatch(row["boot_token"]), "invalid boot token")
        need(type(row["map"]) is int and row["map"] == MAP and row["position"] == TILE
             and all(type(x) is int for x in row["position"]), "not the original tile on map 10000")
        need(row["self_switch"] == EVENT and row["enabled"] is True, "event state did not survive")
        need(digest(row["save_sha256"]), "missing save fingerprint")
    need(first["stage"] == "saved" and first["source"] == "native-save-menu" and
         second["stage"] == "resumed" and second["source"] == "title-continue",
         "required in-game Save and title Continue were not observed")
    need(first["pid"] != second["pid"] and first["start_ticks"] < second["start_ticks"] and
         first["boot_token"] != second["boot_token"], "same process or unordered relaunch")
    keys(edge, "old_pid no_runtime_between new_pid old_start_ticks new_start_ticks saved_sha256 before_continue_sha256")
    need(edge["no_runtime_between"] is True and
         tuple(edge[k] for k in ("old_pid", "new_pid", "old_start_ticks", "new_start_ticks")) ==
         (first["pid"], second["pid"], first["start_ticks"], second["start_ticks"]) and
         all(type(edge[k]) is int for k in ("old_pid", "new_pid", "old_start_ticks", "new_start_ticks")),
         "external stop/relaunch witness mismatch")
    need(first["save_sha256"] == edge["saved_sha256"] == edge["before_continue_sha256"]
         == second["save_sha256"], "save changed before Continue")
    return {"marker": "MAPID_M03_COLD_RECEIPT_CONSISTENT", "native_attested": False,
            "map": MAP, "position": TILE, "self_switch": EVENT}


def verify_bound(record, expected_run, manifest_pair):
    """Check independently captured build identities around the stopped runtime."""
    keys(manifest_pair, "new continue")
    new, resume = manifest_pair["new"], manifest_pair["continue"]
    for entry in (new, resume):
        keys(entry, "shared scripts boot")
        need(digest(entry["shared"]) and digest(entry["scripts"]) and
             isinstance(entry["boot"], str) and NONCE.fullmatch(entry["boot"]),
             "invalid external build identity")
    need(new["shared"] == resume["shared"] and new["scripts"] != resume["scripts"]
         and new["boot"] != resume["boot"], "expected identical shared contents and distinct launches")
    keys(record, "run build session first second boundary builds")
    phases = record["builds"]
    keys(phases, "before_swap after_swap")
    for label, expected in (("before_swap", new), ("after_swap", resume)):
        keys(phases[label], "shared scripts")
        need(phases[label] == {k: expected[k] for k in ("shared", "scripts")},
             "observed shared files or script archive differ from pinned inputs")
    result = verify({k: item for k, item in record.items() if k != "builds"},
                    expected_run, new["shared"])
    need(record["first"]["boot_token"] == new["boot"] and
         record["second"]["boot_token"] == resume["boot"], "boots not bound to expected mode")
    return dict(result, marker="MAPID_M03_BOUND_COLD_RECEIPT_CONSISTENT")


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("--run", required=True)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build-sha256")
    mode.add_argument("--manifest-pair", type=Path)
    a = p.parse_args()
    def read_json(path):
        need(not path.is_symlink() and path.is_file() and
             0 < path.stat().st_size <= 16384, "need a small plain JSON file")
        return json.loads(path.read_bytes())

    record = read_json(a.receipt)
    result = (verify_bound(record, a.run, read_json(a.manifest_pair))
              if a.manifest_pair else verify(record, a.run, a.build_sha256))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
