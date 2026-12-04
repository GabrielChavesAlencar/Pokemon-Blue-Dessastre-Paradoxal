"""Verify the occupation writer's existing normal return contract with inert objects."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from johto_radio_occupation import _conditional, _transfer
from johto_authored_well import _warp
from johto_opening import add_event
from server.ruby_marshal import RubyObject


class JohtoJ15OccupationSourceTests(unittest.TestCase):
    def test_return_stays_native_and_only_occupation_dialogue_has_switch_a(self):
        lobby = RubyObject("RPG::Map", {"@events":{}})
        door = add_event(lobby, "EXISTING_RETURN", (8,10), _warp(604, (3,5),2))
        self.assertEqual(_transfer(lobby,"EXISTING_RETURN",604), ((8,10),(3,5,2)))
        actor = _conditional("talk", 990, "UPPER_GUARD", "Guard").attrs
        self.assertEqual(actor["@list"][0].attrs["@parameters"], [b"BlueJohtoRadioOccupation.talk(990,:UPPER_GUARD)"])
        self.assertEqual(actor["@condition"].attrs["@self_switch_ch"], b"A")
        door.attrs["@pages"][0].attrs["@condition"].attrs["@self_switch_valid"] = True
        with self.assertRaisesRegex(ValueError,"não pode depender"):
            _transfer(lobby,"EXISTING_RETURN",604)
