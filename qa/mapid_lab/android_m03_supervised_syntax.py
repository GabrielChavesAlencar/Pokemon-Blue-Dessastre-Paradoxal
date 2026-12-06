"""Verify that per-device script fragments differ from hosted checks only by hex tokens.

Run the default CLI in the controlled Linux QA workflow. It prints only
SHA-256 digests of Ruby fragments and never exports a script archive.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from unittest.mock import patch

import android_m03_inert_observer_assembly as inert
import android_m03_supervised_archive as supervised
from windows_boot import SCRIPT_SHA

NONCE = "01" * 12
BOOT = "02" * 12
DIGEST = "03" * 32
LABEL = "MAPID_M03_SUPERVISED_SYNTAX_REFERENCE"


def tokens(nonce, boot, slot):
    values = [(nonce, NONCE, 24), (boot, BOOT, 24)]
    if slot is not None:
        values.append((slot, DIGEST, 64))
    actual = [a for a, _, _ in values]
    if len(set(actual)) != len(actual):
        raise ValueError("ambiguous boot token")
    for a, b, length in values:
        if not re.fullmatch("[0-9a-f]{" + str(length) + "}", a):
            raise ValueError("unreviewed token format")
        if a != b and a in (NONCE, BOOT, DIGEST):
            raise ValueError("token collides with syntax reference")
    return values


def fingerprint(code, values):
    # Replace a token only when it is the entire trailing portion of an
    # authored Ruby string literal: never normalize identifiers or code.
    for actual, reference, _ in values:
        old, new = actual.encode(), reference.encode()
        if old != new and new + b'"' in code:
            raise ValueError("reference token already present")
        code = re.sub(rb'("(?:/storage/emulated/0/Download/BlueMapIDM03-)?)'
                      + re.escape(old) + rb'(")', lambda m: m[1] + new + m[2], code)
    return hashlib.sha256(code).hexdigest()


def collect(stock, helper, observer, mode, nonce, boot, digest=None, *, reference=None):
    if hashlib.sha256(stock).hexdigest() != SCRIPT_SHA:
        raise ValueError("wrong original Scripts archive")
    if (mode == "new" and digest is not None) or (mode == "continue" and digest is None):
        raise ValueError("inconsistent mode")
    values = tokens(nonce, boot, digest)
    if reference is not None:
        if reference.get("stock_sha256") != SCRIPT_SHA or reference.get("marker") != LABEL:
            raise ValueError("unverified reference")
        expected = reference["modes"][mode]
        if len(expected) != 6 or not all(re.fullmatch("[0-9a-f]{64}", h) for h in expected):
            raise ValueError("bad reference fingerprints")
    checked = []
    compile_ruby = inert.compile_check

    def check(code):
        checksum = fingerprint(code, values)
        if reference is None:
            compile_ruby(code)
        elif len(checked) >= len(expected) or checksum != expected[len(checked)]:
            raise ValueError("Ruby fragment differs from hosted proof")
        checked.append(checksum)

    with patch.object(inert, "compile_check", check), patch.object(supervised, "compile_check", check):
        result = supervised.prepare(stock, helper, observer, nonce, boot, mode, digest)
    if len(checked) != 6:
        raise ValueError("changed fragment coverage")
    return result, checked


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock", type=Path)
    a = p.parse_args()
    stock = a.stock.read_bytes()
    here = Path(__file__).parent
    helper = (here / "android_m03_explicit_save_root.rb").read_bytes()
    observer = (here / "android_m03_explicit_observer.rb").read_bytes()
    rows = {}
    for mode, slot in (("new", None), ("continue", DIGEST)):
        _, rows[mode] = collect(stock, helper, observer, mode, NONCE, BOOT, slot)
    print(json.dumps({"marker": LABEL, "stock_sha256": SCRIPT_SHA, "modes": rows},
                     sort_keys=True))


if __name__ == "__main__":
    main()
