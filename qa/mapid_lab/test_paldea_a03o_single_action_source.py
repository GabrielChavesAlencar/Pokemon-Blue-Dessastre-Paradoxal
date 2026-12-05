import hashlib
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import zlib

import paldea_a03o_single_action_source as pins
from scripts.official_rules.prepare_restore import RubyString,dump


def archive(by_name):
    rows=[[i,RubyString(k),RubyString(zlib.compress(v))]
          for i,(k,v) in enumerate(by_name,1)]
    return b"\x04\x08"+dump(rows)


class SourcePinTest(unittest.TestCase):
    def test_exact_sections_fails_when_input_disagrees_with_official_pin(self):
        by_name=[(k,b"\n".join(v)) for k,v in pins.SIGNATURES.items()]
        with self.assertRaisesRegex(ValueError,"changed or unsigned"):
            pins.verify_sections(archive(by_name))
        with self.assertRaisesRegex(ValueError,"not the pinned"):
            pins.verify_sections(archive(by_name),require_stock=True)

    def test_offline_section_count_and_hash_guards_reject_ambiguity(self):
        fixtures={k:b"\n".join(v) for k,v in pins.SIGNATURES.items()}
        synthetic={k:hashlib.sha256(v).hexdigest() for k,v in fixtures.items()}
        with patch.object(pins,"PINS",synthetic):
            got=pins.verify_sections(archive(fixtures.items()))
            self.assertEqual((len(got["sections"]),got["direct_production_writes"]),(6,0))
            with self.assertRaisesRegex(ValueError,"changed or unsigned.*Game_Player"):
                pins.verify_sections(archive([*fixtures.items(),(b"Game_Player",fixtures[b"Game_Player"])]))
            wrong=dict(fixtures)
            wrong[b"Interpreter_Commands"]=b"changed"
            with self.assertRaisesRegex(ValueError,"changed or unsigned.*Interpreter_Commands"):
                pins.verify_sections(archive(wrong.items()))
        print("MAPID_PALDEA_A03O_ACTION_SOURCE_PINS_PREFLIGHT_OK")

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_STOCK_SCRIPTS"),"full stock archive not present on Linux light checkout")
    def test_optional_exact_stock_archive(self):
        got=pins.verify_sections(Path(os.environ["BLUE_PALDEA_STOCK_SCRIPTS"]).read_bytes(),require_stock=True)
        self.assertEqual(got["authorized_field_event_keys"],[451,452,453,454,455,456])
        print("MAPID_PALDEA_A03O_ACTUAL_PINNED_ACTION_SECTIONS_OK")


if __name__=="__main__":
    unittest.main()
