"""Bind a portable SHA-256 retry to the exact stopped JoiPlay compiler.

This module only plans archive replacement. It never writes to shared storage
or certifies the earlier failed attempt as a successful compile.
"""
import json
import re
import zlib

from qa.mapid_lab.android_compiler_output_receipt import (
    PORTABLE_SHA256_RUBY, render_output_attestation,
)
from qa.mapid_lab.android_integrated_compile_receipt import (
    MAX_RUBY, canonical_json, record, require, validate_compiler_archive, validate_owner,
)
from qa.mapid_lab.android_integrated_script_bridge import entries
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

ERROR_LINE = re.compile(
    rb"Section404:[1-9][0-9]{0,3}:in [\x60']mainFunctionDebug': "
    rb"uninitialized constant Digest \(NameError\)"
)


def stopped_after_geography(stage, error, receipt, output, engine_request):
    """Only accept the specific digest failure, without any success artifacts."""
    require(stage == b"geography" and receipt is None and output is None and engine_request is None,
            "JoiPlay was not stopped at the owned post-geography digest boundary")
    require(type(error) is bytes and 0 < len(error) <= 8192,
            "JoiPlay digest failure evidence is absent or oversized")
    lines = error.splitlines()
    require(bool(ERROR_LINE.fullmatch(lines[0])) and 2 <= len(lines) <= 21 and
            all(line.startswith(b"\tfrom ") for line in lines[1:]),
            "JoiPlay did not record the exact missing Digest failure")


def upgrade_archive(source, owner, raw):
    """Replace only the historical receipt writer and preserve the SOS seal."""
    validate_owner(source, owner)
    require(owner["schema"] == 2 and type(raw) is bytes and len(raw) <= MAX_RUBY and
            record(raw) == owner["compiler"], "unowned compiler archive")
    validate_compiler_archive(raw, owner)
    rows_before = entries(raw)
    main_rows = [row[2] for row in rows_before if row[1] == b"Main"]
    require(len(main_rows) == 1 and main_rows[0].count(b"# BLUE_MAPID_VERIFIED_PRECOMPILE_MERGE_V1") == 1,
            "prior DBK merge must already be sealed")
    new = render_output_attestation(owner["nonce"], owner["scope_digest"], owner["before_outputs"])
    require(new.startswith(PORTABLE_SHA256_RUBY), "portable receipt boundary is absent")
    before = json.dumps(canonical_json(owner["before_outputs"]).decode("ascii"), ensure_ascii=True)
    historical = ('      require "digest"\n' + new[len(PORTABLE_SHA256_RUBY):].removeprefix("\n")
                  .replace(f"make_sha256.call.update({before}).hexdigest", f"Digest::SHA256.hexdigest({before})")
                  .replace("sha = make_sha256.call", "sha = Digest::SHA256.new"))
    old = historical.encode("utf-8")
    require(main_rows[0].count(old) == 1, "historical receipt block differs")
    reader = Marshal(raw)
    rows = reader.read()
    require(reader.i == len(raw), "extra archive bytes")
    main = next(row for row in rows if row[1] == b"Main")
    main[2] = RubyString(zlib.compress(main_rows[0].replace(old, new.encode("utf-8"), 1)))
    result = b"\x04\x08" + dump(rows)
    after = entries(result)
    require(len(rows_before) == len(after) and
            [a[1] for a, b in zip(rows_before, after) if a != b] == [b"Main"],
            "digest repair modified unrelated Ruby scripts")
    new_owner = dict(owner, compiler=record(result))
    validate_owner(source, new_owner)
    validate_compiler_archive(result, new_owner)
    return new_owner, result
