from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from qa.kalos_r12_corridor import prepare as recipe, mapid_overlay as m
from test_kalos_r12_corridor import create_fixture
from server.ruby_marshal import loads

class ParentFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="kalos-r12-synthetic-")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / m.PARENT_REVISION
        self.root = self.folder / "runtime"
        (self.root / "Data").mkdir(parents=True)
        self.overlay = {f"Data/{path}": data for path, data in recipe.compose(
            self.root, *create_fixture(), lab_terrain=True)[0].items()}
        self.index = {}
        for symbol, number in {**recipe.IDS, "UNRELATED_REGION": 9001}.items():
            name = f"Data/Map{number:03d}.rxdata"
            self.index[number] = recipe.stock.ruby("RPG::MapInfo", name=symbol.encode("ascii"),
                                                  parent_id=0, order=number, expanded=False,
                                                  scroll_x=0, scroll_y=0)
            obj = loads(self.overlay.get(name) or next(iter(self.overlay.values())))
            obj.attrs["@events"] = {}
            (self.root / name).write_bytes(recipe.stock.serialize(obj, recipe.stock.EVENT_CLASSES))
        (self.root / "Game.exe").write_bytes(b"synthetic file only; never executable")
        self.write_manifest()

    def write_manifest(self):
        (self.root / "Data/MapInfos.rxdata").write_bytes(recipe.stock.serialize(self.index))
        self.data = {p.relative_to(self.root).as_posix():
                     {"size": p.stat().st_size, "sha256": sha256(p.read_bytes()).hexdigest()}
                     for p in self.root.rglob("*") if p.is_file()}
        raw = (json.dumps({"schema": m.DEPLOYMENT_SCHEMA, "revision": m.PARENT_REVISION, "files": self.data},
                          sort_keys=True, separators=(",", ":")) + "\n").encode()
        self.pin = sha256(raw).hexdigest()
        (self.folder / "manifest.json").write_bytes(raw)

    def verified_fixture(self):
        return m.Parent(self.folder, pin=self.pin, count=5)

    def test_stage_exact_event_changes_without_writing_any_input(self):
        parent = self.verified_fixture()
        original = m.selected_maps(parent)
        delta, report = m.event_only_delta(parent, self.overlay, original)
        self.assertEqual(set(delta), set(self.overlay))
        self.assertEqual(set(delta), set(original))
        self.assertEqual(report["status"], "DETACHED_EVENT_DELTA_NOT_INSTALLED")
        self.assertEqual(report["parent_manifest_sha256"], self.pin)
        self.assertIn("Data/MapInfos.rxdata", report["parent_verified_file_sha256"])
        self.assertNotIn("Data/Map9001.rxdata", report["parent_verified_file_sha256"])
        for name, staged in delta.items():
            self.assertEqual(report["delta"][name]["supersedes"], self.data[name]["sha256"])
            self.assertEqual(report["delta"][name]["sha256"], sha256(staged).hexdigest())
            self.assertNotEqual(staged, (self.root / name).read_bytes())
        for path, finger in self.data.items():
            self.assertEqual(sha256((self.root / path).read_bytes()).hexdigest(), finger["sha256"])

    def test_real_parent_pin_is_external_and_cannot_be_replaced_by_fixture(self):
        with self.assertRaisesRegex(ValueError, "Wrong external runtime manifest pin"):
            m.Parent(self.folder)
        (self.root / "Data/Map5120.rxdata").write_bytes(b"tampered geometry")
        parent = self.verified_fixture()
        with self.assertRaisesRegex(ValueError, "does not match external manifest"):
            m.selected_maps(parent)

    def test_same_id_is_not_enough_to_establish_map_ownership(self):
        self.index[5120].attrs["@name"] = b"OTHER_REGION"
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "does not own map"):
            m.selected_maps(self.verified_fixture())

    def test_keep_existing_events(self):
        (self.root / "Data/Map5120.rxdata").write_bytes(self.overlay["Data/Map5120.rxdata"])
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "Refuse to replace existing gameplay"):
            m.selected_maps(self.verified_fixture())

    def test_reject_any_terrain_or_palette_edit(self):
        parent = self.verified_fixture()
        original = m.selected_maps(parent)
        values = self.overlay.copy()
        path = "Data/Map5120.rxdata"
        changed = loads(values[path])
        changed.attrs["@tileset_id"] += 1
        values[path] = recipe.stock.serialize(changed, recipe.stock.EVENT_CLASSES)
        with self.assertRaisesRegex(ValueError, "alter parent terrain, palette or settings"):
            m.event_only_delta(parent, values, original)
        with self.assertRaisesRegex(ValueError, "scope changed"):
            m.event_only_delta(parent, values | {"Data/Map9001.rxdata": values[path]}, original)

    def test_paths_cannot_escape_through_dotdot_or_redirected_parent(self):
        hidden_inside_parent = self.folder / "runtime" / ".." / "runtime"
        with self.assertRaisesRegex(ValueError, "Noncanonical"):
            m.plain(hidden_inside_parent)
        link = self.folder.parent / "redirected"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Redirected"):
            m.plain(link / "Data")

    def test_unmanifested_physical_map_blocks_adapter(self):
        (self.root / "Data/Map9002.rxdata").write_bytes(b"unexpected map")
        with self.assertRaisesRegex(ValueError, "files inventory"):
            self.verified_fixture()

if __name__ == "__main__":
    unittest.main()
