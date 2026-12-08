"""Detached registry review. Parse native sources without eval/compile or writes."""
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads

BRANCH = "refs/heads/qa/mapid-unova-route2-bw1-source"
DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
KEY = "XTRANSCEIVER"
CAPTURE = "https://static.guidestrats.com/images/05/21243/07-xtransceiver-in-game-details-pokemon-bw-screenshot.jpg"
CAPTURE_SHA256 = "e1bf355776e612a48d6558f2fa04e8682908ae70799f0bc824f328e25d97796d"
EXPECTED = {"Name": "Xtransceiver", "Pocket": "8", "Price": "0", "Flags": "KeyItem",
            "Consumable": "false",
            "Description": "A high-tech transceiver with a camera function. It allows up to four-way calls."}
REFERENCE = {"SOOTSACK", "SILPHSCOPE", "DEVONSCOPE"}
ITEM_TABLE = re.compile(r"(?:^|/)items[^/]*\.txt$", re.I)
HEADER = re.compile(r"\[(\w+)\]", re.ASCII)
DEFINITION = re.compile(r"(?im)^\s*\[XTRANSCEIVER\]\s*(?:[#;].*)?$|(?:\bid\s*:|:id\s*=>)\s*:XTRANSCEIVER\b")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args], timeout=50)


def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def headers(raw):
    for line in raw.decode("utf-8-sig").splitlines():
        m = HEADER.fullmatch(line.partition("#")[0].strip())
        if m:
            yield m[1].upper()


def namespace_open(tables, compiled, project_definitions):
    require(all(KEY not in set(headers(content)) for content in tables.values()), "occupied donor PBS symbol")
    require(all(str(sym).upper() != KEY for sym in compiled), "occupied compiled symbol")
    require(not project_definitions, "occupied project symbol")
    return KEY


def record(raw):
    lines = [l.strip() for l in raw.decode("utf-8-sig").splitlines() if l.strip()]
    require(lines and lines[0] == "[" + KEY + "]", "wrong symbolic record")
    result = {}
    for line in lines[1:]:
        k, sep, value = line.partition(" = ")
        require(sep and k not in result, "malformed or duplicate PBS field")
        result[k] = value
    require(result == EXPECTED, "unexpected presentation or unsafe runtime fields")
    return result


def compiled_scripts(raw):
    catalog = loads(raw)
    require(isinstance(catalog, list), "wrong Scripts.rxdata structure")
    for row in catalog:
        require(isinstance(row, list) and len(row) == 3 and isinstance(row[2], bytes), "wrong stock source row")
        if not row[2]:
            continue
        d = zlib.decompressobj()
        source = d.decompress(row[2], 2_000_000)
        require(d.eof and not d.unused_data, "unexpected native source size or stream")
        yield row[1].decode("utf-8", "replace"), source.decode("utf-8", "replace")


def audit(donor, raw):
    candidate = record(raw)
    def take(name):
        return git(donor, "cat-file", "blob", DONOR + ":" + name)
    paths = git(donor, "ls-tree", "-rz", "--name-only", DONOR, "PBS").decode().split("\0")
    tables = {p: take(p) for p in paths if ITEM_TABLE.search(p)}
    require(len(tables) == 34, "pinned PBS item table count changed")
    require(blob(tables["PBS/items.txt"]) == "60a775df6b53c673a63b01bf662e86c27c91504e",
            "stock item source changed")
    native = take("Data/items.dat")
    require(blob(native) == "a95f40c9ae7e7b6616d2b2de181946a4f46fa42c", "stock item binary changed")
    catalog = loads(native)
    require(type(catalog) is dict and len(catalog) == 1179 and REFERENCE <= set(catalog), "wrong native item catalog")
    project = git(ROOT, "ls-files", "-z", "scripts", "data").decode().split("\0")
    sources = {p: (ROOT / p).read_text(encoding="utf-8-sig", errors="replace") for p in project
               if p and Path(p).suffix.lower() in {".rb", ".py", ".txt", ".json", ".pbs", ".yml", ".yaml"}}
    project_defs = [p for p, src in sources.items() if DEFINITION.search(src)]
    require("exact_checkout(git,game,DECADES_REV)" in sources["scripts/mapid_windows/acquire_inputs.py"]
            and DONOR in sources["scripts/mapid_windows/acquire_inputs.py"], "MapID donor identity not authenticated")
    restore = sources["scripts/official_rules/prepare_restore.py"]
    loop = restore.split("for path in sorted((GAME/'PBS').glob('*.txt')):", 1)[1].split("def ", 1)[0]
    prefixes = set(re.findall(r"name\.startswith\('([^']+)'\)", loop.split("continue", 1)[0]))
    require({"pokemon", "moves", "abilities"} <= prefixes and not any(s.startswith("item") for s in prefixes),
            "Gen9 restore item scope no longer audited")
    sym = namespace_open(tables, catalog, project_defs)
    for name in REFERENCE:
        native_item = catalog[name]
        require(native_item.name == "GameData::Item" and native_item.attrs["@id"] == name and
                native_item.attrs["@pocket"] == 8 and native_item.attrs["@price"] == 0 and
                "KeyItem" in [v.decode() if isinstance(v, bytes) else v for v in native_item.attrs["@flags"]] and
                native_item.attrs.get("@field_use", 0) == native_item.attrs.get("@battle_use", 0) == 0,
                "stock passive key-item model differs: " + name)

    core_raw = take("Data/Scripts.rxdata")
    require(blob(core_raw) == "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35", "stock native scripts changed")
    code = list(compiled_scripts(core_raw))
    items = [(name, src) for name, src in code if
             "class Item" in src and '"NamePlural"' in src and '"BattleUse"' in src and '"Pocket"' in src]
    require(len(items) == 1, "could not isolate original GameData::Item source")
    item_name, item_src = items[0]
    schema = {key: (rb_field, fmt)
              for key, rb_field, fmt in re.findall(r'"([A-Z]\w*)"\s*=>\s*\[\s*:(\w+)\s*,\s*"([^"]+)"', item_src)}
    expected_fields = {"Name": "real_name", "Pocket": "pocket", "Price": "price",
                       "Flags": "flags", "Consumable": "consumable", "Description": "real_description"}
    require(all(schema.get(k, (None,))[0] == value for k, value in expected_fields.items()),
            "candidate fields differ from native schema")
    plural_fallback = next((line.strip() for line in item_src.splitlines()
                            if re.match(r"\s*@real_name_plural\s*=\s*hash\[", line)), None)
    require(plural_fallback is not None and '"Unnamed"' in plural_fallback,
            "Decades plural default differs or could not be authenticated")
    require(schema.get("SectionName") == ("id", "m") and
            {k: schema[k][1] for k in candidate} ==
            {"Name": "s", "Pocket": "v", "Price": "u", "Flags": "*s", "Consumable": "b", "Description": "q"},
            "native section key or PBS value type differs")
    require(any("Key Items" in src and ("BAG_POCKET_NAMES" in src or "bag_pocket_names" in src)
                for _, src in code), "native Key Items pocket menu not found")

    return {"symbol_available_in_exact_snapshot": sym, "donor": DONOR,
            "candidate_sha256": sha256(raw).hexdigest(), "donor_item_pbs_tables": len(tables),
            "donor_compiled_items": len(catalog), "project_item_defs": len(project_defs),
            "original_description_capture": CAPTURE, "original_description_sha256": CAPTURE_SHA256,
            "stock_passive_key_item_examples": sorted(REFERENCE), "candidate_pocket": int(candidate["Pocket"]),
            "runtime_class_source": item_name, "matched_native_field_types": {k: schema[k][1] for k in candidate},
            "native_plural_fallback": plural_fallback,
            "unresolved_fields": {"NamePlural": "The capture proves only the singular. Omitting NamePlural falls back to Unnamed in the exact donor, so this stays inert."},
            "release_gate": "Offline candidate only. Confirm presentation fallback, authorized icon and merged target PBS inventory before any install.",
            "native_compile": False, "native_id_allocated": False, "icon_copied": False,
            "runtime_grant": False, "installed": False}


class CandidateTests(unittest.TestCase):
    def test_donor_pbs_collision_is_not_case_or_whitespace_sensitive(self):
        for definition in (b"\xef\xbb\xbf  [XtRaNsCeIvEr]  # existing\r\n", b"\n\t[XTRANSCEIVER]\n"):
            with self.subTest(definition=definition), self.assertRaisesRegex(ValueError, "occupied donor PBS"):
                namespace_open({"other/items_extra.txt": definition}, {}, [])
        self.assertEqual(namespace_open({"items.txt": b"[XTRANSCEIVER_OTHER]"}, {}, []), KEY)

    def test_native_and_overlay_collisions(self):
        for compiled, project, reason in (({"xtransceiver": None}, [], "compiled"),
                                         ({}, ["scripts/new_item.rb"], "project")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, "occupied " + reason):
                namespace_open({}, compiled, project)

    def test_bad_fields_cannot_inherit_runtime_routes(self):
        for field in ("ID = 621", "NamePlural = Xtransceivers", "FieldUse = Direct",
                      "BattleUse = Direct", "Pocket = 9", "Price = 600",
                      "Icon = TOWNMAP", "Description = Invented text"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                record(RECORD.read_bytes() + field.encode() + b"\n")


RECORD = ROOT / "qa/mapid_lab/unova_bw1_xtransceiver.pbs-candidate.txt"
if __name__ == "__main__":
    require(os.name == "posix" and os.getenv("GITHUB_ACTIONS") == "true" and
            os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and os.getenv("GITHUB_REF") == BRANCH,
            "hosted Linux detached audit only")
    donor = Path(sys.argv[1]).resolve(strict=True)
    require(donor == Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / "blue-unova-xtr-registry.git" and
            git(donor, "rev-parse", "FETCH_HEAD").decode().strip() == DONOR, "wrong detached donor")
    require(unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CandidateTests)).wasSuccessful(),
            "detached collision mutation failed")
    print("UNOVA_BW1_XTRANSCEIVER_REGISTRY_CANDIDATE_ONLY", json.dumps(audit(donor, RECORD.read_bytes()), sort_keys=True))
