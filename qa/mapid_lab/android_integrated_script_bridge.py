"""Detached Android platform conversion of an already compiled MapID archive.

This step produces source/format proof only. It neither fetches campaigns nor
installs a game. It is intended to follow authenticated regional assembly.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib

from scripts.android.early_input import EARLY_BOOTSTRAP, install, verify
from scripts.official_rules.prepare_restore import Marshal

PHYSICAL_BOOT = b"# MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND"
MOBILE_CONTRACT = "requires_new_integrated_profile"


def entries(data):
    reader = Marshal(data)
    rows = reader.read()
    if reader.i != len(data) or not isinstance(rows, list) or len(rows) < 2:
        raise ValueError("invalid game script archive")
    output = []
    for row in rows:
        if type(row) is not list or len(row) != 3 or type(row[0]) is not int:
            raise ValueError("unexpected RGSS script row")
        output.append((row[0], bytes(row[1]), zlib.decompress(bytes(row[2]))))
    return output


def assert_integrated(rows):
    mains = [row[2] for row in rows if row[1] == b"Main"]
    if len(mains) != 1 or mains[0].count(PHYSICAL_BOOT) != 1:
        raise ValueError("the Android Lab/stock archive is not an integrated MapID input")
    if b'load "Data/blue-mapid-hoenn-physical-provider.rb"' not in mains[0]:
        raise ValueError("integrated Hoenn provider was not anchored")


def convert(scripts):
    """Keep the original order/sections, adding only the approved early input."""
    original = entries(scripts)
    assert_integrated(original)
    with TemporaryDirectory(prefix="mapid-android-integrated-") as tmp:
        root = Path(tmp)
        (root / "Data").mkdir()
        file = root / "Data" / "Scripts.rxdata"
        file.write_bytes(scripts)
        changed = install(root)
        result = file.read_bytes()
        verify(result)
    converted = entries(result)
    assert_integrated(converted)
    if len(converted) != len(original):
        raise ValueError("script row count changed")
    for a, b in zip(original, converted):
        expected = EARLY_BOOTSTRAP.encode() + a[2] if changed and a[1] == b"Input" else a[2]
        if a[:2] != b[:2] or expected != b[2]:
            raise ValueError("non-Android script code changed")
    return result
