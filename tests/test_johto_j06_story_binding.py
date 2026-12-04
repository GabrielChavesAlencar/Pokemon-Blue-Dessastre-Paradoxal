"""Scoped Johto source behavior: two gate callbacks and the event that starts the quest."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_opening import GATES, NPCS, connect_gate
from server.ruby_marshal import RubyObject


class JohtoJ06StoryBindingTests(unittest.TestCase):
    def test_source_authored_mr_pokemon_and_directional_violet_gates(self):
        self.assertEqual([row for row in NPCS if row[-1] == "mr_pokemon"],
                         [(626, 20, 19, "MR_POKEMON", "NPC_HGSS_Gentleman", "mr_pokemon")])
        room = RubyObject("RPG::Map", {"@events": {}})
        for index, pair in enumerate(GATES[602]):
            connect_gate(room, 602, pair, index)
        events = {event.attrs["@name"]: event for event in room.attrs["@events"].values()}
        self.assertEqual(len(events), 4)
        for name, point, script in (
            (b"JH_GATE_0_1", (63, 37), b"BlueJohtoPilot.violet_gate(602, 57, 37, 4)"),
            (b"JH_GATE_1_1", (12, 21), b"BlueJohtoPilot.violet_south_gate(602, 6, 21, 4)"),
        ):
            event = events[name].attrs
            page = event["@pages"][0].attrs
            self.assertEqual((event["@x"], event["@y"], page["@trigger"]), (*point, 1))
            self.assertEqual([(command.attrs["@code"], command.attrs["@parameters"])
                              for command in page["@list"]], [(355, [script]), (0, [])])
        self.assertEqual([events[name].attrs["@pages"][0].attrs["@list"][0].attrs["@code"]
                          for name in (b"JH_GATE_0_0", b"JH_GATE_1_0")], [201, 201])
