import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from qa.mapid_lab.android_joiplay_probe_publish import FILES, write_probe

class TestProbe(unittest.TestCase):
    def test_independent_location_and_refusal(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/"Download"
            d.mkdir()
            nonce="a"*32
            old=d/("BlueMapID-Android-Compile-"+nonce)
            (old/"Data").mkdir(parents=True)
            (old/"Save.rxdata").write_bytes(b"do not touch")
            old_data=old/"Data/Scripts.rxdata"
            old_data.write_bytes(b"game archive")
            files={p:(nonce.encode()+b",b" if "request" in p else p.encode()) for p in FILES}
            with patch("qa.mapid_lab.android_joiplay_probe_publish.secrets.token_hex", return_value="1"*16):
                exe=write_probe(d,nonce,files)
                with self.assertRaises(FileExistsError):
                    write_probe(d,nonce,files)
            self.assertEqual(exe.parent.name,old.name)
            for p in FILES:
                self.assertEqual((exe.parent/p).read_bytes(),files[p])
            self.assertEqual(old_data.read_bytes(),b"game archive")
            self.assertEqual((old/"Save.rxdata").read_bytes(),b"do not touch")
            with self.assertRaises(ValueError):
                write_probe(d,nonce,files|{"Save.rxdata":b"no"})
if __name__=="__main__":
    unittest.main()
