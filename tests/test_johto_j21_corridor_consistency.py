"""J21 exact source/output validation for the Johto-only corridor fallback."""
from pathlib import Path
import json
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/regions"))
import johto_corridor_encounters as corridor
from johto_qa import pbs_headers


def rows():
    return [{"destination_id": mid, "source_id": src, "symbol": role}
            for mid, (src, role) in corridor.SOURCE_MAPS.items()]


def parse(blob):
    observed = {}
    current_map = current_method = None
    for line in blob.decode("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"\[(\d+)\]", line)
        if match:
            current_map = int(match[1])
            observed[current_map] = {}
            continue
        if not line.startswith(" "):
            method, chance = line.split(",")
            observed[current_map][method] = (int(chance), [])
            current_method = method
        else:
            weight, species, low, high = line.strip().split(",")
            observed[current_map][current_method][1].append((int(weight), species, int(low), int(high)))
    return observed


class JohtoJ21CorridorDataTests(unittest.TestCase):
    def test_existing_four_map_five_method_output_matches_j21_inventory(self):
        stage = rows() + [{"destination_id": 600, "source_id": 79, "symbol": "JOHTO_NEW_BARK_TOWN"}]
        blob = corridor.build(stage, {}, {}, pbs_headers)
        self.assertEqual(pbs_headers(blob, "encounters", strict=True), {629, 631, 632, 633})
        self.assertEqual(blob, corridor.build(stage, {}, {}, pbs_headers))
        emitted = parse(blob)
        inventory = json.loads((ROOT / "data/regions/johto-j21-preview-encounter-inventory.json").read_text("utf-8"))
        declared = {
            row["legacy_preview_map_id"]: {d["method"]: d["pbs_step_chance"] for d in row["declared_methods"]}
            for row in inventory["map_records"] if row["group"] == "PREVIEW_AUTHORED_CORRIDOR_FALLBACK"
        }
        self.assertEqual({mid: {m: f for m, (f, _) in ms.items()} for mid, ms in emitted.items()}, declared)
        self.assertEqual(sum(len(ms) for ms in emitted.values()), 5)
        self.assertEqual(sum(len(slots) for ms in emitted.values() for _, slots in ms.values()), 18)
        self.assertEqual({(mid, m): tuple(slots) for mid, ms in emitted.items() for m, (_, slots) in ms.items()},
                         {(mid, m): slots for mid, ms in corridor.TABLES.items() for m, _, slots in ms})
        self.assertTrue(all(sum(slot[0] for slot in slots) == 100 for ms in emitted.values() for _, slots in ms.values()))

    def test_duplicate_and_crossed_source_rows_refuse_overlay(self):
        first = rows()[0]
        invalid = [rows() + [first], rows() + [{**first, "destination_id": 800}],
                   rows() + [{**first, "source_id": 79, "symbol": "JOHTO_NEW_BARK_TOWN"}],
                   rows()[1:], rows() + [{**first, "source_id": True}]]
        for stage in invalid:
            with self.subTest(len_rows=len(stage)):
                with self.assertRaises(ValueError):
                    corridor.build(stage, {}, {}, pbs_headers)

    def test_unknown_duplicate_and_noninteger_method_fields_refused(self):
        land, night = corridor.TABLES[629]
        altered = [(("UndefinedMethod", land[1], land[2]), night),
                   ((land[0], True, land[2]), night), (land, land), (land,), (night, land)]
        for value in altered:
            with self.subTest(value=value):
                with patch.dict(corridor.TABLES, {629: value}):
                    with self.assertRaises(ValueError):
                        corridor.build(rows(), {}, {}, pbs_headers)

    def test_invalid_species_weight_or_levels_refuse_text(self):
        method, chance, good = corridor.TABLES[631][0]
        weight, key, lo, hi = good[0]
        bad = [(weight, "ZUBAT,1", lo, hi), (weight, "GEODUDE", lo, hi),
               (True, key, lo, hi), (weight, key, True, hi),
               (weight, key, hi, lo), (weight - 1, key, lo, hi)]
        for row in bad:
            with self.subTest(row=row):
                with patch.dict(corridor.TABLES, {631: ((method, chance, (row, *good[1:])),)}):
                    with self.assertRaises(ValueError):
                        corridor.build(rows(), {}, {}, pbs_headers)

    def test_existing_pbs_owner_retains_priority(self):
        holding = {"PBS/encounters_external.txt": b"[631,1]\nCave,7\n"}
        for overlay, native in ((holding, {}), ({}, holding)):
            with self.assertRaisesRegex(ValueError, "já registrados"):
                corridor.build(rows(), overlay, native, pbs_headers)


if __name__ == "__main__":
    unittest.main()
