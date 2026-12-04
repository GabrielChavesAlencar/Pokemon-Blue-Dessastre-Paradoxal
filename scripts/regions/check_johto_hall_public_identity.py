"""Read only pinned public source. The counterexample consists of inert dictionaries."""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path


SOURCES = {
    "auto.rb": "a4ef19231e504157ce39ab3161a416bcb840d719",
    "boot.rb": "983349abcd8e66180ab173e949a738d0530d12d5",
    "system.rb": "95c749329ff95b417f38e96c42ea0a1feb29dbe5",
}


def check_source(source_root):
    data = {}
    for name, expected in SOURCES.items():
        path = source_root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024:
            raise ValueError("unexpected public source fixture")
        raw = path.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest()
        if blob != expected:
            raise ValueError("wrong pinned source blob: " + name)
        data[name] = raw.decode("utf-8-sig")
    plugin, boot, system = (data[n] for n in SOURCES)
    if not (re.search(r"@save_data = load_save_file\(SaveData\.get_full_path\(@selected_file\)\)", plugin)
            and re.search(r"when cmd_continue\s+@scene\.pbEndScene\s+Game\.load\(@save_data\)", plugin)
            and "def self.load(save_data)" in boot and "SaveData.load_all_values(save_data)" in boot
            and "$player.save_slot = slot unless auto" in plugin
            and "self.save(oldest_slot, true)" in plugin
            and "$game_system.magic_number = $data_system.magic_number" in plugin
            and re.search(r"^\s*attr_accessor :magic_number\b", system, re.M)):
        raise ValueError("pinned loader/API contract changed")
    # Distinct selected filenames; exactly the same data received by Game.load.
    # No actual slot is listed, opened, decoded, written or inferred.
    payload = {"player": {"id": 91, "save_slot": "File A"}, "system": {"magic_number": 12345}}
    view = [(physical, copy.deepcopy(payload)) for physical in ("File A", "Auto 1")]
    observed = {json.dumps(data, sort_keys=True) for _, data in view}
    assert len({name for name, _ in view}) == 2 and len(observed) == 1
    return {"pinned_sources": len(SOURCES), "synthetic_selected_slots": len(view),
            "distinguishable_runtime_payloads": len(observed), "hall_durable_identity": False,
            "slot_reads": 0, "slot_writes": 0}


if __name__ == "__main__":
    print("JOHTO_J20_HALL_AMBIGUOUS_AUTO_AND_MANUAL_SOURCE_ONLY " +
          json.dumps(check_source(Path(sys.argv[1])), sort_keys=True))
