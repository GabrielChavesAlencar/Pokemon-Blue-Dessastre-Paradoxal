"""Source-only proof for authored Goldenrod Gym and radio, no folder writes."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_whitney_gym import CITY_KEY, SYMBOL, build, radio_quiz_page
from johto_authored_well import TownLanding
from server.ruby_marshal import RubyData, RubyObject


def table(data):
    n = len(data)
    return RubyData("Table", struct.pack("<5I", 1, n, 1, 1, n) + struct.pack(f"<{n}H", *data))


class JohtoGoldenrodBindingsTests(unittest.TestCase):
    def test_current_authored_pad_order_gate_rosters_and_unplaced_radio(self):
        city = RubyObject("RPG::Map", {"@tileset_id": 1, "@width": 20, "@height": 20, "@events": {}})
        passage = [0]*400
        passage[385] = 15
        tiles = RubyObject("RPG::Tileset", {"@id": 1, "@passages": table(passage), "@priorities": table([0]*400)})
        names = frozenset({"Whitney", "GymGate", "QuizHost"})
        result = build(template=city, tileset=tiles, floor=384, wall=385, pad_tile=386,
                       city_row={"symbol": CITY_KEY, "source_id": 83, "destination_id": 604}, city=city,
                       reserved_binding={SYMBOL: 991}, occupied_ids=frozenset({604}),
                       city_return=TownLanding(604, 5, 6, 2), whitney_sprite="Whitney", gate_sprite="GymGate",
                       installed_character_names=names, native_pbs={}, overlay_pbs={})
        room = result["maps"][991]
        events = {ev.attrs["@name"]: ev.attrs for ev in room.attrs["@events"].values()}
        gate = events[b"JH_GOLDENROD_GYM_GATE"]
        self.assertEqual((gate["@x"], gate["@y"], gate["@id"]), (8, 4, 1))
        self.assertEqual(gate["@pages"][1].attrs["@condition"].attrs["@self_switch_ch"], b"A")
        for index, xy in enumerate(((8, 6), (4, 6), (12, 6))):
            event = events[f"JH_GOLDENROD_GYM_PAD_{index}".encode()]
            page = event["@pages"][0].attrs
            self.assertEqual((event["@x"], event["@y"], page["@trigger"]), (*xy, 1))
            self.assertEqual(page["@list"][0].attrs["@parameters"],
                             [f"BlueJohtoWhitneyAuthored.pad(991,1,{index})".encode()])
        self.assertEqual(result["required_trainer_keys"],
                         (("BLUE_JOHTO_WHITNEY_AUTHORED", "Whitney", 0),
                          ("BLUE_JOHTO_WHITNEY_AUTHORED", "Whitney", 1)))
        attendant = radio_quiz_page(approved_radio_map_binding=992, sprite="QuizHost",
                                    installed_character_names=names)
        self.assertEqual(attendant.attrs["@list"][0].attrs["@parameters"],
                         [b"BlueJohtoWhitneyAuthored.radio(992)"])
        self.assertEqual(city.attrs["@events"], {})
