"""Hosted native QA; used only in a disposable runner installation."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from scripts.android import source_update as journal, world_source_fast as fast
from scripts.android import world_source_flash as flash, world_source_update as world
from server import ruby_marshal as marshal


def digest_tree(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def read_marker(root):
    return json.loads((root/flash.MARKER).read_bytes())


def main():
    revision = os.environ["GITHUB_SHA"]
    baseline = Path(os.environ["BLUE_ANDROID_113"]).resolve(strict=True)
    fresh = Path(os.environ["BLUE_ANDROID_FLASH"]).resolve(strict=True)
    assert world.ROOT.parent != baseline and baseline.parent == fresh.parent
    assert read_marker(baseline)["revision"] == flash.BASES[113]
    flash.verify_current_flash(fresh, read_marker(fresh))
    fresh_items = marshal.loads((fresh/flash.ITEMS).read_bytes())
    assert fresh_items[flash.KEY] == marshal.RubyObject("GameData::Item", flash.attrs())
    assert flash.normalized_sha((fresh/flash.REGIONAL).read_bytes()) == flash.OLD_POLICY_SHA
    assert flash.normalized_sha((baseline/flash.REGIONAL).read_bytes()) == flash.OLD_POLICY_SHA
    save = baseline/"Data/File Flash QA.rxdata"
    save.write_bytes(b"Synthetic save witness, not used by the engine")
    marker = baseline/flash.MARKER
    stock_marker = marker.read_bytes()
    active = json.loads(stock_marker)
    active["kanto_test_preview"] = {"id":flash.INDEPENDENT_PREVIEW_JOURNAL}
    marker.write_text(json.dumps(active), encoding="utf8")
    active_snapshot = digest_tree(baseline)
    try:
        world.workflow(baseline, flash.FIRST, revision)
    except ValueError as error:
        assert "--undo" in str(error) and "Nenhum arquivo" in str(error), str(error)
    else:
        raise AssertionError("An active independent preview was not refused")
    assert digest_tree(baseline) == active_snapshot
    marker.write_bytes(stock_marker)  # Restore only the disposable fixture.
    original = digest_tree(baseline)
    old_catalogue = marshal.loads((baseline/flash.ITEMS).read_bytes())
    old_cache = fast.cache_table((baseline/fast.CACHE).read_bytes())[1]
    world.workflow(baseline, flash.FIRST, revision)
    after = digest_tree(baseline)
    changes = {k for k in original.keys() | after.keys() if original.get(k) != after.get(k)}
    assert changes <= flash.WRITABLE | {journal.UPDATE_LOCK}, sorted(changes)
    after_marker = read_marker(baseline)
    assert after_marker["revision"] == revision
    assert "kanto_test_preview" not in after_marker
    migrated = marshal.loads((baseline/flash.ITEMS).read_bytes())
    assert migrated.pop(flash.KEY) == fresh_items[flash.KEY]
    assert migrated == old_catalogue
    new_cache = fast.cache_table((baseline/fast.CACHE).read_bytes())[1]
    unchanged = lambda table: [x for x in table if x[1] != b"KantoPilot.rb"]
    assert unchanged(old_cache) == unchanged(new_cache)
    assert not baseline.with_name(baseline.name + "-Compilar-Fontes").exists()
    world.workflow(baseline, flash.FIRST, revision)
    assert digest_tree(baseline) == after
    assert save.read_bytes() == b"Synthetic save witness, not used by the engine"
    print("KANTO_ANDROID_FLASH_OFFICIAL_FORWARD_NATIVE_PASS")


if __name__ == "__main__":
    main()

