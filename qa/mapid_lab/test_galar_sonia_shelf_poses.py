"""Read-only check for prop-facing static inspection positions in the rendered hall."""
from hashlib import sha256
import json
import unittest

import galar_postwick_pilot as p
import galar_sonia_lab as lab
from test_galar_sonia_threshold import PINS, walk_distance

MARKER = "MAPID_GALAR_B02A_SONIA_SHELF_POSES_OK"
AISLE = (16, 14)
VESTIBULE = (15, 20)
POSES = {"left_shelves": ((10, 7), (10, 6), (521, 1516, 0), 13),
         "right_shelves": ((24, 7), (24, 6), (521, 1515, 0), 15)}
NORTH = (0, -1)


def read_doc(name):
    return json.loads((p.HERE / name).read_bytes())


def inspect_static_pose(pose, prop, facing, dry, hard):
    """A dry stand square faces a solid prop; it does not trigger anything."""
    return (pose in dry and prop in hard and pose not in hard and prop not in dry and
            tuple(a + b for a, b in zip(pose, facing, strict=True)) == prop)


def audit(doc):
    layout, dry, solid = lab.shape(doc)
    w, h = lab.SIZE
    area = w*h
    props = {}
    for name, (pose, prop, stack, steps) in POSES.items():
        x, y = prop
        origin = x + y*w
        p.check(doc["rows"][y][x] == "B" and tuple(doc["landmarks"][name]) == pose and
                tuple(layout[origin + z*area] for z in range(3)) == stack and
                inspect_static_pose(pose, prop, NORTH, dry, solid),
                "wrong pose, stack or facing for the real modeled shelf")
        p.check(walk_distance(AISLE, pose, dry) == steps,
                "path around central furniture differs")
        props[name] = {"stand": list(pose), "look": "north", "shelf": list(prop),
                       "steps_from_aisle": steps}
    stands = {a[0] for a in POSES.values()}
    # Hypothetical occupied viewpoints may not obstruct the existing entrance-to-aisle
    # lane. No blocking entities are actually authored or reserved.
    p.check(walk_distance(VESTIBULE, AISLE, dry - stands) == 7 and
            walk_distance(POSES["left_shelves"][0], POSES["right_shelves"][0], dry) == 14,
            "viewpoint would obstruct established hall circulation")
    raw = p.map_bytes(w,h,layout,3)
    p.check(sha256(raw).hexdigest() == PINS[7024], "reviewed hall bytes differ")
    obj = p.loads(raw)
    p.check(obj.name == "RPG::Map" and obj.attrs["@events"] == {} and
            obj.attrs["@encounter_list"] == [], "this proof cannot contain an active object")
    return {"marker": MARKER, "id": 7024, "static_viewpoints": props,
            "aisle_clear_if_both_viewpoints_occupied": True, "terrain_sha256": PINS[7024],
            "events": 0, "warps": 0, "records_interactable": 0,
            "map_files_written": 0, "native": False, "installed": False}


class ShelfPoses(unittest.TestCase):
    def setUp(self):
        self.doc = read_doc("galar_sonia_lab_layout.json")

    def test_exact_asset_and_nonblocking_viewpoints(self):
        proof = audit(self.doc)
        self.assertEqual(proof["static_viewpoints"]["left_shelves"]["steps_from_aisle"], 13)
        self.assertEqual(proof["static_viewpoints"]["right_shelves"]["steps_from_aisle"], 15)
        self.assertEqual(sum(proof[k] for k in (
            "events", "warps", "records_interactable", "map_files_written")), 0)
        self.assertFalse(proof["native"] or proof["installed"])
        print(json.dumps(proof, sort_keys=True), flush=True)

    def test_reversed_view_and_fake_prop_refused(self):
        _, dry, hard = lab.shape(self.doc)
        stand, prop, _, _ = POSES["left_shelves"]
        self.assertFalse(inspect_static_pose(stand, prop, (0, 1), dry, hard))
        self.assertFalse(inspect_static_pose(stand, (10, 8), (0, 1), dry, hard))
        self.assertFalse(inspect_static_pose(stand, prop, NORTH, dry, hard - {prop}))

    def test_displaced_stand_rejected(self):
        self.doc["landmarks"]["right_shelves"] = [25, 7]
        with self.assertRaisesRegex(ValueError, "identity"):
            audit(self.doc)

    def test_shelf_cannot_turn_into_an_open_tile(self):
        row = self.doc["rows"][6]
        self.doc["rows"][6] = row[:10] + "." + row[11:]
        with self.assertRaisesRegex(ValueError, "shelf wings"):
            audit(self.doc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
