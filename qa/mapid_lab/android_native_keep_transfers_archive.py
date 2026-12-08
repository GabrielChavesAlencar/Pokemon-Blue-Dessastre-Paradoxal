"""Combine the validated stable reader with the narrowly guarded editor section."""
import zlib

from qa.mapid_lab.android_integrated_compile_receipt import (
    MAX_RUBY, record, require, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_native_keep_transfers import SECTION, patch_event_section
from qa.mapid_lab.android_native_stable_output import patch_stable_output
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump


def patch_archive(source, owner, original, observed):
    """No change to the actual play archive, only the owned compiler preimage."""
    read_owner, stable = patch_stable_output(source, owner, original)
    previous = entries(stable)
    read = Marshal(stable)
    rows = read.read()
    require(read.i == len(stable), "trailing compiler archive bytes")
    matching = [i for i, (_, name, _) in enumerate(previous) if name == SECTION]
    require(len(matching) == 1, "expected one stock event compiler section")
    i = matching[0]
    old = previous[i][2]
    rows[i][2] = RubyString(zlib.compress(patch_event_section(old, observed)))
    guarded = b"\x04\x08" + dump(rows)
    after = entries(guarded)
    require(len(guarded) <= MAX_RUBY and len(previous) == len(after) and
            [a[1] for a,b in zip(previous, after) if a != b] == [SECTION],
            "authored transfer patch changed unrelated compiler sections")
    new_owner = dict(read_owner, compiler=record(guarded))
    validate_owner(source, new_owner)
    validate_compiler_archive(guarded, new_owner)
    return new_owner, guarded
