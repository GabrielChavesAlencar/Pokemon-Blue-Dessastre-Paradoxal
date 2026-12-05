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


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("--run", required=True)
    p.add_argument("--build-sha256", required=True)
    a = p.parse_args()
    need(not a.receipt.is_symlink() and a.receipt.is_file() and
         a.receipt.stat().st_size <= 16384, "need a small plain receipt file")
    print(json.dumps(verify(json.loads(a.receipt.read_bytes()), a.run, a.build_sha256),
                     sort_keys=True))


if __name__ == "__main__":
    main()
