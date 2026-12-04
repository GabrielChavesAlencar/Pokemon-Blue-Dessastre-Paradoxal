"""Verify the source builder binds three cure callbacks to the exact same patient."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from build_johto_events import event_page
from johto_amphy_cure import _clarify_cure_page
from johto_olivine_lighthouse import PREFIX
from johto_opening import add_event
from server.ruby_marshal import RubyObject


class JohtoJ13CureContractTests(unittest.TestCase):
    def test_cure_builder_preserves_actor_id_and_routes_three_references(self):
        room = RubyObject("RPG::Map", {"@events":{}})
        events = {}
        for name, call in (("AMPHAROS","ampharos"),("JASMINE","jasmine"),("LOG","log")):
            e = add_event(room,PREFIX+name,(1+len(events),4),
                          event_page(script=f"BlueJohtoOlivineLighthouse.{call}(990)"))
            events[name] = e.attrs
        eid = _clarify_cure_page(room, 990, "AwakeAmphy")
        self.assertEqual(eid, events["AMPHAROS"]["@id"])
        runtime = (ROOT/"scripts/regions/JohtoAmphyCure.rb").read_text("utf-8")
        self.assertIn(f'PATIENT = "{PREFIX}AMPHAROS"', runtime)
        for name, call in (("AMPHAROS","amphy"),("JASMINE","jasmine"),("LOG","log")):
            row = events[name]["@pages"][0].attrs["@list"][0].attrs["@parameters"]
            self.assertEqual(row, [f"BlueJohtoAmphyCure.{call}(990,{eid})".encode()])
        awake = events["AMPHAROS"]["@pages"][1].attrs
        gate = awake["@condition"].attrs
        self.assertTrue(gate["@self_switch_valid"])
        self.assertEqual(gate["@self_switch_ch"], b"A")
        self.assertEqual(awake["@graphic"].attrs["@character_name"], b"AwakeAmphy")
