"""Policy-only mutation tests. The actual MapInfos is a later hosted input."""
import unittest
from unittest.mock import patch
from hashlib import sha256
from un01_ib02_index_audit import attest, OPENING, CONTROL

class Ib02IndexAuditTests(unittest.TestCase):
    def setUp(self):
        self.raw=b"synthetic"
        self.report={"marker":"MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK",
                     "maps_indexed":990,"staged_sha256":{CONTROL:sha256(self.raw).hexdigest()}}
        self.index={n:None for n in set(range(1,984))|OPENING}
        self.maps={f"Data/Map{n}.rxdata":b"example" for n in OPENING}

    def test_rejects_modified_index_bytes(self):
        with self.assertRaisesRegex(ValueError,"digest"):
            attest(b"changed",self.maps,self.report)

    def test_rejects_candidate_already_in_index(self):
        self.index[4047]=self.index.pop(1)
        with patch("un01_ib02_index_audit.loads",return_value=self.index):
            with self.assertRaisesRegex(ValueError,"collision"):
                attest(self.raw,self.maps,self.report)

    def test_rejects_physical_collision_ignoring_windows_case(self):
        with patch("un01_ib02_index_audit.loads",return_value=self.index):
            with self.assertRaisesRegex(ValueError,"physical"):
                attest(self.raw,self.maps,self.report,["DATA/mAP4078.RXDATA"])
