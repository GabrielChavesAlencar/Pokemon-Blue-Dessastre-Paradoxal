"""Read-only checks for the existing sealed Sonia laboratory approaches."""
from collections import deque
from hashlib import sha256
import json
import unittest

import galar_postwick_pilot as p
import galar_sonia_lab as sonia
import galar_wedgehurst as wedge

MARKER = "MAPID_GALAR_B02A_SONIA_APPROACH_SEALED_OK"
PINS = {
    7001: "9f21df04aa6cc9e6f35d8b74655bc90e2cfac33a5ef08f5d6fcbf0c7a1b4092a",
    7024: "428194e6fa9e4d6d5b38bece169f837c1f0adca7b2ee9c29a8a1e00845c42cde",
}
# Facing indicates position of the observed cap, not an executable transfer.
ENDS = {7001: ((31, 17), (31, 16), (0, -1), (385, 1994, 0)),
        7024: ((15, 20), (15, 21), (0, 1), (542, 0, 0))}
DISTANCES = {7001: ((16, 19), (31, 17), 17), 7024: ((15, 20), (16, 14), 7)}


def read_doc(name):
    return json.loads((p.HERE / name).read_bytes())


def walk_distance(start, finish, allowed):
    if start not in allowed or finish not in allowed:
        return None
    seen = {start}
    pending = deque([(start, 0)])
    while pending:
        (x, y), n = pending.popleft()
        if (x, y) == finish:
            return n
        for point in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if point in allowed and point not in seen:
                seen.add(point)
                pending.append((point, n + 1))
    return None


def check_one(mid, width, height, cells, floor, solid, *, slots):
    approach, cap, facing, stack = ENDS[mid]
    x, y = cap
    area = width * height
    row = y * width + x
    p.check(approach in floor and cap in solid and cap not in floor and
            tuple(a + b for a, b in zip(approach, facing, strict=True)) == cap and
            tuple(cells[row + z * area] for z in range(3)) == stack,
            "existing threshold, facing or clear approach changed")
    orig, goal, n = DISTANCES[mid]
    p.check(walk_distance(orig, goal, floor - {cap}) == n,
            "authored approach changed or requires crossing the closed cap")
    matching = []
    for slot in slots:
        raw = p.map_bytes(width, height, cells, slot)
        if sha256(raw).hexdigest() == PINS[mid]:
            matching.append(raw)
    p.check(len(matching) == 1, "does not reconstruct the exact already reviewed terrain")
    item = p.loads(matching[0])
    p.check(item.name == "RPG::Map" and item.attrs["@events"] == {} and
            item.attrs["@encounter_list"] == [], "a gameplay object escaped into the audit")
    return {"cap": list(cap), "approach": list(approach), "walking_steps": n,
            "terrain_sha256": PINS[mid], "palette_slot_at_review": item.attrs["@tileset_id"]}


def audit(town, hall, registry, catalog):
    wedge.validate_ids(registry, catalog)
    sonia.validate_ids(registry, catalog)
    p.check(tuple(town["marks"]["sonia_lab"]) == ENDS[7001][0] and
            tuple(hall["landmarks"]["vestibule"]) == ENDS[7024][0] and
            tuple(hall["sealed"]["future_street"]) == ENDS[7024][1],
            "entrance does not belong to the reviewed street or vestibule")
    width, height, cells, floor, bridge, _, solid = wedge.geometry(town)
    p.check(DISTANCES[7001][0] in bridge and ENDS[7001][1] not in {
        tuple(cap) for cap in town["caps"].values()
    }, "the lab must not use either external route cap")
    # Recover the exact exterior slot from the historical mounted-asset map SHA.
    # The short range is only a fixture search, and never reserves a new tileset.
    outside = check_one(7001, width, height, cells, floor, solid, slots=range(1, 257))
    cells, floor, solid = sonia.shape(hall)
    inside = check_one(7024, *sonia.SIZE, cells, floor, solid, slots=(3,))
    return {"marker": MARKER, "exterior": outside, "interior": inside, "native": False,
            "events": 0, "warps": 0, "map_files_written": 0, "installed": False}


class Threshold(unittest.TestCase):
    def setUp(self):
        self.inputs = [read_doc(name) for name in (
            "galar_wedgehurst_layout.json", "galar_sonia_lab_layout.json",
            "extended_registry.json", "galar_lab_candidate.json")]

    def test_pair_is_inert_and_prior_bytes_match(self):
        result = audit(*self.inputs)
        self.assertEqual(result["exterior"]["walking_steps"], 17)
        self.assertEqual(result["interior"]["walking_steps"], 7)
        self.assertEqual(result["events"] + result["warps"] + result["map_files_written"], 0)
        self.assertFalse(result["native"] or result["installed"])
        print(json.dumps(result, sort_keys=True), flush=True)

    def test_original_front_facade_cannot_be_opened(self):
        rows = self.inputs[0]["rows"]
        rows[16] = rows[16][:31] + "P" + rows[16][32:]
        with self.assertRaisesRegex(ValueError, "facade"):
            audit(*self.inputs)

    def test_original_hall_cap_cannot_be_opened(self):
        rows = self.inputs[1]["rows"]
        rows[21] = rows[21][:15] + "." + rows[21][16:]
        with self.assertRaisesRegex(ValueError, "shell"):
            audit(*self.inputs)

    def test_hidden_hall_terrain_change_cannot_claim_same_bytes(self):
        rows = self.inputs[1]["rows"]
        rows[16] = rows[16][:2] + "F" + rows[16][3:]
        with self.assertRaisesRegex(ValueError, "exact already reviewed terrain"):
            audit(*self.inputs)

    def test_wrong_owner_refused(self):
        self.inputs[2]["maps"][sonia.KEY]["owner"] = "kanto"
        with self.assertRaisesRegex(ValueError, "7024"):
            audit(*self.inputs)


if __name__ == "__main__":
    unittest.main(verbosity=2)
