import copy
import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from validate import CITY, HASHES, authenticated, pick_ids


class Ownership(unittest.TestCase):
    def setUp(self):
        self.ids={136:780,137:781,138:782}
        self.receipt={
          "new_mapids":{str(k):v for k,v in self.ids.items()},
          "source_preimages":{str(k):v for k,v in HASHES.items()},
          "new_west_connection":[CITY,"W",0,780,"E",0],
          "original_city_unchanged":True,"shared_tilesets_unchanged":True,
          "existing_region_maps_written":False,"installed":False,"native_gameplay_validated":False,
        }

    def test_exact_qa_fixture_ids_only(self):
        self.assertEqual(pick_ids(self.receipt,{CITY}),self.ids)

    def test_prohibit_occupied_ids_for_each_role(self):
        for i in self.ids.values():
            with self.subTest(mapid=i), self.assertRaises(ValueError):
                pick_ids(self.receipt,{i})

    def test_wrong_foreign_reserved_or_reused_ids(self):
        for mid in (9128,650,651,652,372,781,True):
            with self.subTest(mid=mid), self.assertRaises(ValueError):
                modified=copy.deepcopy(self.receipt)
                modified["new_mapids"]["136"]=mid
                modified["new_west_connection"][3]=mid
                pick_ids(modified,set())

    def test_reject_donor_drift_and_wrong_seam(self):
        for change in ({"source_preimages":{}},{"new_west_connection":[372,"E",0,780,"W",0]},
                       {"original_city_unchanged":False},{"native_gameplay_validated":True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                pick_ids(self.receipt|change,set())

    def test_reject_copied_or_replaced_audio(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p)
            audio=root/"audio.ogg"
            audio.write_bytes(b"OggS exact")
            pin=sha256(audio.read_bytes()).hexdigest()
            self.assertEqual(authenticated(root,"audio.ogg",pin),b"OggS exact")
            (root/"alias.ogg").symlink_to(audio)
            with self.assertRaises(ValueError):
                authenticated(root,"alias.ogg",pin)
            audio.write_bytes(b"OggS stale")
            with self.assertRaises(ValueError):
                authenticated(root,"audio.ogg",pin)


if __name__ == "__main__":
    unittest.main()
