import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qa.kalos_r12_corridor import compare_witnessed_manifests as audit


def manifest(extra=None):
    files = {f"Data/Map{n:03d}.rxdata": {"size": 1, "sha256": "a"*64}
             for group in (range(1,183), range(1000,1074), range(2000,2211), range(3000,3144),
                           range(4000,4007), range(5000,5165), range(9000,9207)) for n in group}
    files.update({k: {"size": 1, "sha256": "b"*64}
                  for k in ("Game.exe","Data/MapInfos.rxdata","Data/Tilesets.rxdata")})
    files.update(extra or {})
    return {"schema": audit.SCHEMA, "revision": audit.REVISION, "files": files}


def raw(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n").encode()


def checked(doc):
    data = raw(doc)
    return audit.load_rows(data, sha256(data).hexdigest())


class Audit(unittest.TestCase):
    def test_same_manifest_has_no_delta(self):
        data = checked(manifest())
        got = audit.compare(data, data)
        self.assertEqual(got["rows"], {"removed": {}, "added": {}, "changed": {}})
        self.assertFalse(got["runtime_verified"])
        self.assertFalse(got["overlay_performed"])

    def test_named_controls_and_map_ids_only(self):
        old = manifest({"Data/PluginScripts.rxdata": {"size": 7, "sha256": "b"*64},
                        "Graphics/UnrelatedCustomAsset.png": {"size": 1, "sha256": "a"*64}})
        rebuilt = manifest({"Data/PluginScripts.rxdata": {"size": 8, "sha256": "a"*64},
                            "Audio/BGM/UnrelatedCustomTrack.ogg": {"size": 1, "sha256": "a"*64}})
        rebuilt["files"]["Data/Map5140.rxdata"]["sha256"] = "c"*64
        got = audit.compare(checked(old), checked(rebuilt))
        self.assertEqual(got["rows"], {"removed": {"graphics": 1}, "added": {"audio": 1},
                                      "changed": {"map_bytes": 1, "other_data": 1}})
        self.assertEqual(got["changed_map_ids"], [5140])
        self.assertEqual(list(got["allowlisted_controls"]), ["Data/PluginScripts.rxdata"])
        self.assertNotIn("UnrelatedCustom", json.dumps(got))

    def test_external_pin_and_canonical_schema_cannot_be_bypassed(self):
        data = raw(manifest())
        with self.assertRaisesRegex(ValueError, "independent witness"):
            audit.load_rows(data, "c"*64)
        noncanonical = data[:-1]
        with self.assertRaisesRegex(ValueError, "canonical"):
            audit.load_rows(noncanonical, sha256(noncanonical).hexdigest())
        duplicate = data.replace(b'"schema":', b'"schema":"second","schema":')
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            audit.load_rows(duplicate, sha256(duplicate).hexdigest())

    def test_invalid_names_and_revision(self):
        row = {"size": 0, "sha256": "0"*64}
        for bad in ("../runtime", "/Audio", "data/map5140.rxdata", "Data/bad\\separator.dat"):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "row path"):
                checked(manifest({bad: row}))
        wrong = manifest()
        wrong["revision"] = "d"*40
        with self.assertRaisesRegex(ValueError, "schema or recipe"):
            checked(wrong)

    def test_reads_existing_bounds_no_follow_or_output(self):
        # The unit fixture is not an installed runtime. Comparator must not write.
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp).resolve()
            path = parent/"manifest.json"
            data = raw(manifest())
            path.write_bytes(data)
            self.assertEqual(audit.manifest_bytes(path), data)
            with patch.object(audit, "MAX_MANIFEST", 20), self.assertRaisesRegex(ValueError, "Invalid manifest"):
                audit.manifest_bytes(path)
            alias = parent/"alias"
            alias.mkdir()
            (alias/"manifest.json").symlink_to(path)
            with self.assertRaisesRegex(ValueError, "Redirected manifest"):
                audit.manifest_bytes(alias/"manifest.json")
            self.assertEqual(path.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
