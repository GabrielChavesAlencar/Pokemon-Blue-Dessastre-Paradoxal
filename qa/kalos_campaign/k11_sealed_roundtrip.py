"""In-memory RMXP round trip of the sealed K11 chamber (no install, file, or MapID)."""
import json
import struct
import unittest

from k11_chamber_draft import (
    DESIGN, EXPECTED, ROLE, SHEET, candidate, distances, require, table,
)
from server.ruby_marshal import RubyData, RubyObject, loads
from stage import serialize

OBSERVATION = DESIGN.with_name("k11_chamber_role7_observation.json")
WIDTH, HEIGHT = 17, 14
THRESHOLD, ARRIVAL, APPROACH = (8, 13), (8, 12), (8, 5)


def compile_sealed(design, observation):
    matrix, walkable, _ = candidate(design)
    member_pins = {path: list(pin) for path, pin in EXPECTED.items()}
    require((observation["palette_role"], observation["donor_sheet"], observation["donor_tileset_index"]) ==
            (ROLE, SHEET, 3) and observation["verified_members"] == member_pins and
            observation["map_id"] is None and observation["portal"] is None and observation["installation"] is False,
            "role observation must be pinned and unmounted")
    observed = {"floor": (760, 0, 0), "wall": (542, 15, 0), "trim": (416, 15, 0)}
    require(observation["slots"] == {kind: dict(id=slot, directions_mask=mask, priority=priority)
                                      for kind, (slot, mask, priority) in observed.items()},
            "recorded Kanto tile slots no longer match")
    require(all(overlay == 0 and slot in {760, 542, 416}
                for row in matrix for slot, overlay in row), "unexpected tile")
    matrix[THRESHOLD[1]][THRESHOLD[0]][0] = 542
    layer_zero = [cell[0] for row in matrix for cell in row]
    layer_area = WIDTH * HEIGHT
    floor = {(pos % WIDTH, pos // WIDTH) for pos, slot in enumerate(layer_zero) if slot == 760}
    require(floor == walkable - {THRESHOLD} and len(floor) == 63, "sealed geometry changed dry floor")
    route = distances(ARRIVAL, floor)
    require(set(route) == floor and route[APPROACH] == 7 and not any(
        x in (0, WIDTH - 1) or y in (0, HEIGHT - 1) for x, y in floor), "route disconnected or unsealed")
    cells = layer_zero + [0] * (2 * layer_area)
    silent = RubyObject("RPG::AudioFile", {"@name": b"", "@volume": 100, "@pitch": 100})
    attrs = {"@tileset_id": 3, "@width": WIDTH, "@height": HEIGHT, "@events": {},
             "@autoplay_bgm": False, "@autoplay_bgs": False, "@bgm": silent, "@bgs": silent,
             "@encounter_list": [], "@encounter_step": 30,
             "@data": RubyData("Table", struct.pack("<5I", 3, WIDTH, HEIGHT, 3, len(cells)) +
                               struct.pack(f"<{len(cells)}H", *cells))}
    blob = serialize(RubyObject("RPG::Map", attrs))
    restored = loads(blob)
    require(restored.name == "RPG::Map" and restored.attrs == attrs and
            table(restored.attrs["@data"], 3) == tuple(cells), "RMXP round trip changed content")
    return blob, {"width": WIDTH, "height": HEIGHT, "floor": len(floor),
                  "approach_steps": route[APPROACH], "events": 0, "transfers": 0,
                  "map_id": None, "installed": False, "gameplay_tested": False}


class SealedTest(unittest.TestCase):
    def setUp(self):
        self.design = json.loads(DESIGN.read_text(encoding="utf-8"))
        self.observation = json.loads(OBSERVATION.read_text(encoding="utf-8"))

    def test_dimensions_and_all_three_layers(self):
        blob, report = compile_sealed(self.design, self.observation)
        cells = table(loads(blob).attrs["@data"], 3)
        self.assertEqual(len(cells), 714)
        self.assertEqual(cells[238:], (0,) * 476)
        self.assertEqual(cells[13 * 17 + 8], 542)
        self.assertEqual((report["floor"], report["approach_steps"]), (63, 7))

    def test_no_entrance_or_events(self):
        blob, report = compile_sealed(self.design, self.observation)
        attrs = loads(blob).attrs
        cells = table(attrs["@data"], 3)
        self.assertTrue(all(cells[y * 17 + x] != 760 for y in range(14) for x in range(17)
                            if x in (0, 16) or y in (0, 13)))
        self.assertEqual(attrs["@events"], {})
        self.assertEqual(attrs["@encounter_list"], [])
        self.assertFalse(attrs["@autoplay_bgm"] or attrs["@autoplay_bgs"])
        self.assertIsNone(report["map_id"])
        self.assertFalse(report["installed"])

    def test_reject_modified_palette(self):
        self.observation["slots"]["floor"]["directions_mask"] = 15
        with self.assertRaisesRegex(ValueError, "slot"):
            compile_sealed(self.design, self.observation)

    def test_reject_assigned_map_id(self):
        self.observation["map_id"] = 5190
        with self.assertRaisesRegex(ValueError, "unmounted"):
            compile_sealed(self.design, self.observation)

    def test_reject_extra_door(self):
        self.design["grid"][0] = "." + self.design["grid"][0][1:]
        with self.assertRaisesRegex(ValueError, "extra exit"):
            compile_sealed(self.design, self.observation)


if __name__ == "__main__":
    results = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SealedTest))
    if not results.wasSuccessful() or results.testsRun != 5:
        raise SystemExit(1)
    _, report = compile_sealed(json.loads(DESIGN.read_text(encoding="utf-8")),
                               json.loads(OBSERVATION.read_text(encoding="utf-8")))
    print("KALOS_K11_SEALED_RMXP_ROUNDTRIP_OK " + json.dumps(report, sort_keys=True))
