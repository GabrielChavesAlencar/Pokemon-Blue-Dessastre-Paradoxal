import tempfile
import unittest
from pathlib import Path
from alola_android_shared_preflight import audit

REG={"maps":{"alola:home":{"id":6027,"owner":"alola"}}}

def index(n):
    return b"\x04\x08{\x06i\x02"+int(n).to_bytes(2,"little")+b"0"

class TestSharedPreflight(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r=Path(tmp.name)
        self.d=self.r/"Data"
        self.d.mkdir()
        (self.d/"MapInfos.rxdata").write_bytes(index(7001))
        (self.d/"Scripts.rxdata").write_bytes(b"original")
        (self.d/"Tilesets.rxdata").write_bytes(b"original tiles")
        (self.d/"Map7001.rxdata").write_bytes(b"galar")
        (self.d/"File B.rxdata").write_bytes(b"not read")
    def test_base_changes_but_save_does_not(self):
        a=audit(self.r,[6027],REG)
        self.assertEqual(a["galar_existing"],[7001])
        self.assertNotIn("File B.rxdata",a["inventory_sha256"])
        (self.d/"File B.rxdata").write_bytes(b"changed personal save")
        self.assertEqual(audit(self.r,[6027],REG)["base_sha256"],a["base_sha256"])
        (self.d/"Scripts.rxdata").write_bytes(b"new game version")
        self.assertNotEqual(audit(self.r,[6027],REG)["base_sha256"],a["base_sha256"])
    def test_range_and_conflicting_registry(self):
        with self.assertRaisesRegex(ValueError,"fora de Alola"):
            audit(self.r,[7001],REG)
        with self.assertRaisesRegex(ValueError,"dono único"):
            audit(self.r,[6027],{"maps":{**REG["maps"],"other":{"id":6027,"owner":"galar"}}})
    def test_file_only_index_only_and_case_duplicates(self):
        p=self.d/"Map6027.rxdata"
        p.write_bytes(b"occupied in data")
        with self.assertRaisesRegex(ValueError,"índice=False, arquivo=True"):
            audit(self.r,[6027],REG)
        p.unlink()
        (self.d/"MapInfos.rxdata").write_bytes(index(6027))
        with self.assertRaisesRegex(ValueError,"índice=True, arquivo=False"):
            audit(self.r,[6027],REG)
        (self.d/"map07001.rxdata").write_bytes(b"duplicate id")
        with self.assertRaisesRegex(ValueError,"Dois arquivos"):
            audit(self.r,[6027],REG)
if __name__=="__main__":
    unittest.main()
