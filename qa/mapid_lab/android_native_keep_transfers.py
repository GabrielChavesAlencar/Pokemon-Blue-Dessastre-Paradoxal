"""Protect authored transfers in the isolated JoiPlay compiler.

The upstream editor normalization also changes the transfer's native fade parameter.
Never accept those rewritten files as a substitute for the assented source bytes.
"""
import hashlib
import json
import re

from qa.mapid_lab.android_integrated_compile_receipt import record, require

SECTION = b"Compiler_MapsAndEvents"
UPSTREAM_SECTION_SHA = "ec31fce14606d1fc4f0ace1ba9b34b0535020b85d87c23f7fceadd13c42e5e35"
LEDGER_SHA = "3042455b1c136e909c2e76343c58be3679a7afc1c5df6f4e7cc67349e56cad80"
MARKER = b"# BLUE_MAPID_KEEP_AUTHORED_TRANSFERS"
ANCHOR = (b"            if list.length == 2 || (list.length == 3 && "
          b"(list[0].code == 250 || list[1].code == 250))   # Play SE\r\n")


def checked_ledger(raw):
    require(type(raw) is bytes and len(raw) <= 65_536, "invalid transfer observation length")
    data = json.loads(raw)
    require(type(data) is dict and data.keys() ==
            {"schema", "compiled_maps", "transformed_event_pages", "entries"} and
            type(data["schema"]) is int and data["schema"] == 1 and
            data["compiled_maps"] == 164 and data["transformed_event_pages"] == 489 and
            type(data["entries"]) is dict and len(data["entries"]) == 164,
            "invalid transfer observation scope")
    entries = data["entries"]
    packed = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("ascii")
    require(hashlib.sha256(packed).hexdigest() == LEDGER_SHA, "transfer observation digest differs")
    for path, pair in entries.items():
        match = re.fullmatch(r"Data/Map([0-9]{3,5})\.rxdata", path)
        require(match is not None and 0 < int(match[1]) <= 10_000 and
                path == f"Data/Map{int(match[1]):03}.rxdata" and
                type(pair) is dict and pair.keys() == {"before", "after"} and
                pair["before"] != pair["after"], "noncanonical transfer observation: " + path)
        for meta in pair.values():
            require(type(meta) is dict and meta.keys() == {"sha256", "size"} and
                    type(meta["size"]) is int and 2 <= meta["size"] <= 2_000_000 and
                    type(meta["sha256"]) is str and re.fullmatch(r"[0-9a-f]{64}", meta["sha256"]),
                    "invalid transfer observation record: " + path)
    return entries


def patch_event_section(raw, observed_raw):
    """Suppress only expansion of an authored 201/0 page in the named maps."""
    entries = checked_ledger(observed_raw)
    require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == UPSTREAM_SECTION_SHA and
            raw.count(ANCHOR) == 1 and MARKER not in raw,
            "unknown upstream Compiler_MapsAndEvents section")
    ids = sorted(int(path[8:-7]) for path in entries)
    groups = [",".join(map(str, ids[i:i+16])).encode("ascii") for i in range(0, len(ids), 16)]
    wrapped = b",\r\n                ".join(groups)
    # Do not increment or skip the outer iterator, and keep all non-transfer
    # rules in fix_event_use, including SE-authored and common-event cases.
    prefix = (b"            " + MARKER + b"\r\n"
              b"            authored = list.length == 2 && i == 0 && list[1].code == 0 &&\r\n"
              b"              [\r\n                " + wrapped + b"\r\n"
              b"              ].include?(_mapID)\r\n")
    line = ANCHOR.replace(b"if list.length", b"if !authored && (list.length", 1)
    line = line.replace(b"))   # Play SE", b")))   # Play SE", 1)
    return raw.replace(ANCHOR, prefix + line, 1)


def verify_transfer_pair(path, pair, source_meta, before, after):
    """Require intact private source and the exact observed native rewrite."""
    require(type(before) is bytes and type(after) is bytes and
            len(before) == pair["before"]["size"] and len(after) == pair["after"]["size"] and
            record(before) == source_meta == pair["before"] and record(after) == pair["after"],
            "unknown authored transfer state: " + path)
