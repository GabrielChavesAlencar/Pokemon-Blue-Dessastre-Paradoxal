"""Run W06c only after the same hosted Windows job passes native W06b."""
import argparse
import json
import os
from pathlib import Path
import tempfile

from crash_recovery import MARKER, exercise, file_bytes, is_dir
from migration import NATIVE_SLOT, VERSION, digest, need


W06B_MARKER = "MAPID_W06_WINDOWS_ONE_SLOT_ROLLBACK_OK"


def verified_inputs(profile, w06b_receipt):
    saves = profile/"mapid-w06-model-native-saves"
    candidate = profile/"candidate"
    need(all(is_dir(d) and d == d.resolve(strict=True) for d in (profile, saves, candidate)),
         "W06b disposable paths are missing or redirected")
    need(file_bytes(saves/".mapid-lab-synthetic") == VERSION.encode("ascii"),
         "W06b slot provenance missing")
    result = json.loads(file_bytes(w06b_receipt))
    need(result["marker"] == W06B_MARKER and result["maps"] == [999, 1000, 1000, 999] and
         len(result["pids"]) == len(set(result["pids"])) == 4 and result["destination_disk_only_event"] == 44,
         "W06b native receipt rejected")
    need(not os.path.lexists(saves/"transaction.lock"), "W06b transaction still locked")
    slots = (saves/NATIVE_SLOT, candidate/NATIVE_SLOT)
    need(all(p.is_file() and 100 < p.stat().st_size <= 4_000_000 for p in slots),
         "unexpected native save size")
    old, new = (file_bytes(p) for p in slots)
    need(old != new and old.startswith(b"\x04\x08") and new.startswith(b"\x04\x08") and
         digest(old) == result["original_sha256"] == result["restored_sha256"] and
         digest(new) == result["migrated_sha256"] and file_bytes(saves/"synthetic.backup") == old,
         "W06b native save bytes do not match the verified receipt")
    return old, new


def run(receipt_path):
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_TEMP"),
         "W06c requires isolated hosted Windows after successful W06b")
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(is_dir(runner) and receipt_path.resolve(strict=False) == runner/"mapid-w06c.json" and
         not os.path.lexists(receipt_path), "unexpected W06c receipt location")
    profile = runner/"blue-mapid-w06-profile"
    w06b = runner/"mapid-w06b.json"
    old, new = verified_inputs(profile, w06b)
    # The original W06b folder is input-only. Every crash target is a distinct
    # case named by mkdtemp and receives its own fixture slot and backup.
    # Do not recursively clean the negative controls' intentionally retained
    # locks. The hosted runner is disposable and only the receipt is uploaded.
    disposable = Path(tempfile.mkdtemp(prefix="blue-mapid-w06c-", dir=runner))
    result = exercise(disposable, old, new)
    need(verified_inputs(profile, w06b) == (old, new), "W06b evidence changed during crash tests")
    result.update(marker=MARKER, original_sha256=digest(old), migrated_sha256=digest(new),
                  code_revision=os.environ["GITHUB_SHA"], input_marker=W06B_MARKER,
                  scope="native synthetic W06b bytes; owned Python child killed on hosted Windows",
                  recovery_scope="same live parent only; no arbitrary stale locks or personal saves")
    with receipt_path.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(MARKER)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    run(parser.parse_args().receipt)
