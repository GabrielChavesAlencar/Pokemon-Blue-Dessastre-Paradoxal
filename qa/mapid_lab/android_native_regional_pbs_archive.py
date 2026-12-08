"""Attach regional PBS proof only to a verified JoiPlay compile archive."""
import zlib
from qa.mapid_lab.android_integrated_compile_boundary import ERROR, STAGE
from qa.mapid_lab.android_integrated_compile_receipt import (
    MAX_RUBY, record, require, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_native_regional_pbs import render_regional_inputs
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = b"# BLUE_MAPID_ANDROID_EXACT_REGIONAL_PBS"
STAGE_LINE = f'    File.binwrite("{STAGE}", "compiler")\n'.encode("ascii")
ANCHORS = (b"    Compiler.main\n", b"    Compiler.main\r\n")
SOS_SEAL = b"# BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1"


def patch_regional_archive(source, owner, raw, regional_inputs):
    validate_owner(source,owner)
    require(type(raw) is bytes and len(raw) <= MAX_RUBY and owner["schema"] == 2 and
            record(raw) == owner["compiler"], "unowned regional compiler archive")
    validate_compiler_archive(raw,owner)
    original = entries(raw)
    main = next(row[2] for row in original if row[1] == b"Main")
    matches = [call for call in ANCHORS for _ in range(main.count(call))]
    require(len(matches) == 1, "native Compiler.main call is missing or ambiguous")
    anchor = matches[0]
    require(MARKER not in main and
            main.count(STAGE_LINE) == 1 and main.count(SOS_SEAL) == 1 and
            main.index(STAGE_LINE) < main.index(SOS_SEAL) < main.index(anchor) and
            b"make_sha256.call.update(" in main,
            "expected corrected SOS and Digest compiler boundary is absent")
    prefix, suffix = render_regional_inputs(regional_inputs)
    changes = (b"    begin\n" + prefix.encode("utf-8") + anchor +
               suffix.encode("utf-8") +
               f'    rescue Exception => e\n      File.binwrite("{ERROR}",e.full_message)\n      exit! 1\n    end\n'.encode("ascii"))
    read = Marshal(raw)
    rows = read.read()
    require(read.i == len(raw), "trailing archive bytes")
    main_row = next(row for row in rows if row[1] == b"Main")
    main_row[2] = RubyString(zlib.compress(main.replace(anchor,changes,1)))
    patched = b"\x04\x08" + dump(rows)
    out = entries(patched)
    require(len(original) == len(out) and [a[1] for a,b in zip(original,out) if a!=b] == [b"Main"],
            "regional guard changed unrelated scripts")
    new_owner = dict(owner,compiler=record(patched))
    validate_owner(source,new_owner)
    validate_compiler_archive(patched,new_owner)
    return new_owner,patched
