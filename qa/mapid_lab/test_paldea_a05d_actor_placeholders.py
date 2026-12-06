"""All three candidates verified directly from the pinned base; no assets vendored."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from urllib.request import urlopen

import paldea_a05d_actor_placeholders as qa


class KantoPlaceholderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.school = json.loads(Path(__file__).with_name("paldea_a05a_school_prerequisites.json").read_text())
        cls.png = {}
        for role, (_, file, _, size) in qa.CANDIDATES.items():
            with urlopen(f"{qa.RAW}/{file}", timeout=15) as src:
                content = src.read(size + 1)
            if len(content) != size:
                raise RuntimeError(f"unexpected pinned asset length for {role}")
            cls.png[file] = content

    def test_all_three_bound_to_existing_full_motion_grids(self):
        before = deepcopy(self.school)
        proofs = [qa.inspect(self.school, k, self.png.__getitem__) for k in qa.CANDIDATES]
        self.assertEqual(dict((p["role"], p["frames"]) for p in proofs),
                         {"clavell": 16, "jacq": 16, "arven": 16})
        self.assertEqual(dict((p["role"], p["file"]) for p in proofs),
                         {"clavell": "NPC_FRLG_Gentleman.png", "jacq": "NPC_LGPE_Scientist.png",
                          "arven": "NPC_LGPE_Camer_Boy.png"})
        self.assertTrue(all(p["field_motion_qa_only"] and p["provisional"] and p["frame_size"] == 64
                            and not p["authentic_actor"] and not p["activation"] and p["storage_key"] is None
                            for p in proofs))
        self.assertEqual(self.school, before)
        print(qa.MARKER, proofs)

    def test_fails_closed_in_other_contexts_and_for_other_actors(self):
        attempts = [
            {"role": "jacq", "room": "homeroom_1a", "mode": "production"},
            {"role": "jacq", "room": "entrance_hall", "mode": qa.MODE},
            {"role": "arven", "room": "poco_path", "mode": qa.MODE},
            {"role": "clavell", "room": "start_cabo_poco", "mode": qa.MODE},
            {"role": "nemona", "room": "entrance_hall", "mode": qa.MODE},
            {"role": "cassiopeia", "room": "cafeteria", "mode": qa.MODE},
        ]
        for args in attempts:
            with self.subTest(args=args):
                self.assertIsNone(qa.candidate(self.school, **args))

    def test_refuses_when_exact_actor_or_physical_binding_is_available(self):
        for section, field, value in (
            ("roles", "status", "verified_true_actor"),
            ("rooms", "physical_school_binding", True),
        ):
            wrong = deepcopy(self.school)
            wrong[section]["jacq" if section == "roles" else "homeroom_1a"][field] = value
            self.assertIsNone(qa.candidate(wrong, role="jacq", room="homeroom_1a", mode=qa.MODE))

    def test_rejects_swap_and_tampered_pinned_asset(self):
        _, name, pin, size = qa.CANDIDATES["arven"]
        with self.assertRaisesRegex(ValueError, "pinned Git blob"):
            qa.prepare_rgba(self.png["NPC_FRLG_Gentleman.png"], pin, size)
        raw = bytearray(self.png[name])
        raw[100] ^= 1
        with self.assertRaisesRegex(ValueError, "pinned Git blob"):
            qa.prepare_rgba(raw, pin, size)


if __name__ == "__main__":
    unittest.main()
