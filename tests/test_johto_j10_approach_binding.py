"""No native maps: compose the existing south and north builders using inert fixtures."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from johto_ecruteak_approach import CITY, PINNED as NORTH, build as approach
from johto_national_park import Endpoint
from johto_sudowoodo_corridor import PARK, ROUTE36, ROUTE37, PINNED as SOUTH, build as corridor
from server.ruby_marshal import RubyData, RubyObject


def table(d, w, h, z, data):
    n = len(data)
    return RubyData("Table", struct.pack("<5I", d, w, h, z, n) + struct.pack(f"<{n}H", *data))


def room():
    return RubyObject("RPG::Map", {"@width":10, "@height":10, "@events":{},
                                   "@tileset_id":1, "@data":table(3,10,10,3,[384]*100+[0]*200)})


def rows(pinned):
    return [{"symbol": key,"source_id":src,"destination_id":dst}
            for key,(src,dst) in pinned.items()]


def params(room, event, page=0):
    data = next(e for e in room.attrs["@events"].values() if e.attrs["@name"] == event.encode())
    return data.attrs["@pages"][page].attrs["@list"][0].attrs["@parameters"]


class JohtoJ10ApproachTests(unittest.TestCase):
    def test_both_actual_builders_preserve_gated_outgoing_and_reciprocal_returns(self):
        tiles = [None, RubyObject("RPG::Tileset", {"@passages":table(1,400,1,1,[0]*400),
                                                  "@priorities":table(1,400,1,1,[0]*400)})]
        source_maps = {n:room() for _, n in SOUTH.values()}
        opts = dict(stage_rows=rows(SOUTH), maps=source_maps, tilesets=tiles,
            endpoints={(PARK,ROUTE36):(Endpoint((1,1),(1,2),2),Endpoint((2,2),(2,3),2)),
                       (ROUTE36,ROUTE37):(Endpoint((5,4),(5,5),2),Endpoint((1,1),(1,2),8))},
            blocker_at=(5,3), sudowoodo_sprite="Tree", installed_character_names=frozenset({"Tree","Guide"}),
            registered_species=frozenset({"SUDOWOODO"}), assembled_connection_pbs={})
        south = corridor(**opts)
        self.assertEqual(params(south["maps"][637],"JH_S36_637_TO_638"),
                         [b"BlueJohtoRoute36.forward(637,638,1,2,8,true)"])
        self.assertEqual(params(south["maps"][638],"JH_S36_638_TO_637"), [0,637,5,5,2,0])
        north = approach(stage_rows=rows(NORTH), city=room(), southern_corridor=south, tilesets=tiles,
                         route_endpoint=Endpoint((7,7),(7,8),2),
                         city_endpoint=Endpoint((2,7),(2,8),8), guide_at=(9,9), guide_sprite="Guide",
                         installed_character_names=frozenset({"Guide"}), assembled_connection_pbs={})
        self.assertEqual(set(north["logical_ids"]), {ROUTE37,CITY})
        self.assertEqual(params(north["maps"][638],"JH_S36_638_TO_637"), [0,637,5,5,2,0])
        self.assertEqual(params(north["maps"][638],"JH_EC37_TO_ECRUTEAK"),
                         [b"BlueJohtoEcruteakArrival.forward(638,605,2,8,8)"])
        self.assertEqual(params(north["maps"][605],"JH_EC37_RETURN_SOUTH"), [0,638,7,8,2,0])
        self.assertTrue(all(not m.attrs["@events"] for m in source_maps.values()))
        opts["assembled_connection_pbs"] = {"PBS/map_connections_overlay.txt":b"637,North,0,638,South,0\n"}
        with self.assertRaisesRegex(ValueError, "contornar Sudowoodo"):
            corridor(**opts)
