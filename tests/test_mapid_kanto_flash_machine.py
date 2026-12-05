"""MapID recipe tests for Flash, without game assets or personal saves."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.mapid_windows import kanto_flash_machine as machine
from server.ruby_marshal import RubyObject

BASE_ITEMS = b"""[HM01]
Pocket = 9#4
FieldUse = HM
Move = CUT
[HM05]
Pocket = 9#4
FieldUse = HM
Move = WATERFALL
[TM70]
Pocket = 9#4
FieldUse = TR
Move = FLASH
"""
NATIVE_VOLTORB = b"[VOLTORB]\r\nTutorMoves = TAUNT,VOLTSWITCH,FLASH\r\n[ELECTRODE]\r\nTutorMoves = FLASH\r\n"


class FlashMachineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name)
        self.pbs = self.game / "PBS"
        self.pbs.mkdir()
        (self.pbs / "items.txt").write_bytes(BASE_ITEMS)
        self.voltorb = self.pbs / "pokemon.txt"
        self.voltorb.write_bytes(NATIVE_VOLTORB)
        self.new = self.pbs / machine.OUTPUT

    def test_new_hm_same_pocket_nonconsumable_and_never_replaces_waterfall(self):
        self.assertEqual(machine.stage(self.game), 9)
        self.assertEqual(machine.stage(self.game), 9)
        fields = dict((k.strip(), v.strip()) for r in self.new.read_text(encoding="utf8").splitlines()
                      if "=" in r for k, v in [r.split("=", 1)])
        self.assertEqual({k: fields[k] for k in ("Pocket", "FieldUse", "Consumable", "Move")},
                         {"Pocket": "9", "FieldUse": "HM", "Consumable": "false", "Move": "FLASH"})
        self.assertEqual((self.pbs / "items.txt").read_bytes(), BASE_ITEMS)
        self.assertEqual(self.voltorb.read_bytes(), NATIVE_VOLTORB)

    def test_a_single_missing_tutor_move_is_restored_byte_locally(self):
        original = (b"[BULBASAUR]\r\nTutorMoves = CUT\r\n[VOLTORB]\r\nTutorMoves = TAUNT # comment\r\n"
                    b"[VOLTORB,1]\r\nTutorMoves = PROTECT\r\n")
        self.voltorb.write_bytes(original)
        machine.stage(self.game)
        self.assertEqual(self.voltorb.read_bytes(), original.replace(b"TAUNT # comment", b"TAUNT,FLASH # comment"))

    def test_compatible_via_native_egg_or_level_data_requires_no_write(self):
        for k, v in (("EggMoves","TAUNT, FLASH"),("Moves","1,FLASH,2,SWIFT")):
            raw = f"[VOLTORB]\n{k} = {v}\n".encode()
            self.assertEqual(machine.voltorb_plan(raw), raw)

    def test_bad_pocket_or_alias_fails_before_writing(self):
        (self.pbs / "items.txt").write_bytes(BASE_ITEMS.replace(b"Pocket = 9#4\nFieldUse = TR",
                                                               b"Pocket = 4\nFieldUse = TR"))
        with self.assertRaisesRegex(ValueError,"machine identities"):
            machine.stage(self.game)
        self.assertFalse(self.new.exists())
        (self.pbs / "items.txt").write_bytes(BASE_ITEMS)
        (self.pbs / "items_conflict.txt").write_bytes(b"[HMFLASH]\nFieldUse = TM\nPocket = 9\nMove = FLASH\n")
        with self.assertRaisesRegex(ValueError,"existing HMFLASH conflicts"):
            machine.stage(self.game)
        self.assertFalse(self.new.exists())

    def test_compiled_shape_rejects_wrong_pocket_move_or_consumable(self):
        data = self.game / "Data"
        data.mkdir()
        for name in ("items.dat","species.dat"):
            (data / name).touch()
        def item(pocket, kind, move, consumable):
            return RubyObject("GameData::Item", {"@pocket":pocket,"@field_use":kind,
                                                "@move":move,"@consumable":consumable})
        rows = {"HMFLASH":item(9,4,"FLASH",False),"HM05":item(9,4,"WATERFALL",False),
                "TM70":item(9,5,"FLASH",True)}
        species = {"VOLTORB":RubyObject("GameData::Species", {"@tutor_moves":["FLASH"]})}
        with patch.object(machine, "loads", side_effect=[rows,species]):
            machine.verify_compiled(self.game,9)
        for wrong in (item(9,4,"FLASH",True),item(4,4,"FLASH",False),item(9,4,"WATERFALL",False)):
            with patch.object(machine, "loads", side_effect=[dict(rows,HMFLASH=wrong)]):
                with self.assertRaisesRegex(ValueError,"compiled HMFLASH"):
                    machine.verify_compiled(self.game,9)
        with patch.object(machine,"loads",side_effect=[rows,{"VOLTORB":RubyObject("GameData::Species")}]):
            with self.assertRaisesRegex(ValueError,"Voltorb cannot learn"):
                machine.verify_compiled(self.game,9)
