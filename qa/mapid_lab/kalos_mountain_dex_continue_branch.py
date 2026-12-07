"""Generate reversible, QA-only Auto Multi Save Continue branch splice."""
import argparse
import difflib
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import tempfile

from qa.mapid_lab.kalos_mountain_dex_loader_fixture import verify as exact_loader
from qa.mapid_lab.kalos_mountain_dex_order import check

STOCK_BLOB = "a4ef19231e504157ce39ab3161a416bcb840d719"
PLUGIN = "Plugins/Auto Multi Save/Auto Multi Save.rb"
STOCK = b"""        when cmd_continue
          @scene.pbEndScene
          Game.load(@save_data)
          return
"""
REPLACEMENT = b"""        when cmd_continue
          prepared_save = begin
            MountainDexContinueQA.prepare_selected(@save_data)
          rescue MountainDexMigrationQA::Refused
            pbPlayBuzzerSE
            next
          end
          @scene.pbEndScene
          Game.load(prepared_save)
          return
"""


def verify(input_root, output):
    raw = (input_root / "auto-multisave.rb").read_bytes()
    check(sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == STOCK_BLOB,
          "exact Auto Multi Save source required")
    check(raw.count(STOCK) == 1 and raw.count(REPLACEMENT) == 0 and
          raw[raw.index(STOCK) + len(STOCK):].startswith(b"        when cmd_new_game\n"),
          "Continue body does not have its exact adjacent case")
    left, right = raw.split(STOCK)
    patched = left + REPLACEMENT + right
    check(patched.count(REPLACEMENT) == 1 and patched.replace(REPLACEMENT, STOCK) == raw,
          "patch is not strictly one reversible splice")
    with tempfile.TemporaryDirectory(prefix="kalos-continue-patch-qa-") as work:
        temp = Path(work)
        detached = temp / "plugin-patched.rb"
        detached.write_bytes(patched)
        subprocess.run(["ruby", "--disable-gems", "-c", str(detached)], check=True, timeout=10)
        branch = temp / "continue-only.rb.txt"
        branch.write_bytes(REPLACEMENT)
        exact_loader(input_root, branch_fixture=branch)
    check(not output.exists() and not output.is_symlink(), "fresh QA output directory required")
    output.mkdir()
    diff = "".join(difflib.unified_diff(raw.decode().splitlines(keepends=True),
                                      patched.decode().splitlines(keepends=True),
                                      fromfile=f"a/{PLUGIN}\t", tofile=f"b/{PLUGIN}\t"))
    (output / "AutoMultiSave-continue.QA-only.diff").write_text(diff, encoding="utf-8")
    (output / "continue-patch-receipt.json").write_text(json.dumps({
        "stock_blob": STOCK_BLOB, "stock_sha256": sha256(raw).hexdigest(),
        "detached_post_patch_sha256": sha256(patched).hexdigest(), "branch_replacements": 1,
        "reverse_matches_original": True, "installed": False,
        "service_contract": "prepare_selected(already_selected_memory_hash) => prepared_hash or typed Refused",
    }, indent=2) + "\n", encoding="utf-8")
    print("KALOS_MOUNTAIN_CONTINUE_SPLICE_OK exact_source=true reversible=true other_branches_untouched=true installed=false")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify(args.input, args.output)
