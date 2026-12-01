from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_r29_gate as gate
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import RubyData, RubyObject, loads


def table(v, shape):
    w, h, z = (*shape, *([1] * (3-len(shape))))
    return RubyData("Table", struct.pack(f"<5I{len(v)}H", len(shape), w, h, z, len(v), *v))


def world(width, height, cells, *, events=None):
    return RubyObject("RPG::Map", {
        "@width":width, "@height":height, "@tileset_id":1,
        "@events":{} if events is None else events, "@data":table(cells,(width,height,3)),
    })


class GateTests(unittest.TestCase):
    def test_foot_mask_rejects_blocked_direction_and_water_or_empty(self):
        tiles = [None, RubyObject("RPG::Tileset", {
            "@passages":table([15,0,64,4,0],(5,)),
            "@priorities":table([0,0,0,0,0],(5,)),
            "@terrain_tags":table([0,0,2,0,7],(5,)),
        })]
        ground = gate.Ground(world(6,1,[1,2,3,1,4,0]+[0]*12),tiles)
        self.assertEqual([ground.plain((i,0)) for i in range(6)],
                         [True,True,False,True,False,False])
        self.assertEqual(ground.steps((0,0),(1,0)),1)
        self.assertIsNone(ground.steps((0,0),(3,0)))
        self.assertIsNone(ground.steps((0,0),(6,0)))

    def test_table_out_of_bounds_or_event_mutation_fails_closed(self):
        tables = [None, RubyObject("RPG::Tileset", {
            "@passages":table([15,0],(2,)),
            "@priorities":table([0,0],(2,)),
            "@terrain_tags":table([0,0],(2,)),
        })]
        with self.assertRaises(source.SourceError):
            gate.Ground(world(1,1,[100,0,0]),tables)
        with self.assertRaises(source.SourceError):
            gate.Ground(world(1,1,[1,0,0],events={1: None}),tables)
        valid = table([1],(1,))
        with self.assertRaises(source.SourceError):
            gate.unpack_table(RubyData("Table",valid.data+b"\0\0"),(1,))

    def test_transfer_commands_no_script_and_no_touched_inputs(self):
        mapping = {104:901,80:902}  # Synthetic fixture only; not production allocation.
        worlds = {104:world(84,38,[0]*(84*38*3)), 80:world(86,55,[0]*(86*55*3))}
        files, rows = gate.make_warps(worlds,mapping,gate.tools(gate.preview.PROJECT))
        self.assertEqual(len(rows),2)
        self.assertEqual({k:v.attrs["@events"] for k,v in worlds.items()},{104:{},80:{}})
        for name, pos, dest, arrival, facing in (
                ("Map901.rxdata",(13,12),902,(73,24),4),
                ("Map902.rxdata",(74,24),901,(14,12),6)):
            attrs = loads(files[name]).attrs
            event = attrs["@events"][1].attrs
            self.assertEqual((event["@x"],event["@y"]),pos)
            page = event["@pages"][0].attrs
            self.assertEqual(page["@trigger"],1)
            self.assertEqual(page["@graphic"].attrs["@character_name"],b"")
            self.assertIs(page["@through"],True)
            self.assertEqual([c.attrs["@code"] for c in page["@list"]],[201,0])
            self.assertEqual(page["@list"][0].attrs["@parameters"],[0,dest,*arrival,facing,0])
            self.assertIsNone(attrs.get("@autoplay_bgm"))
        with self.assertRaises(source.SourceError):
            gate.make_warps(worlds,{104:901,80:901},gate.tools(gate.preview.PROJECT))

    def test_saved_preview_is_isolated_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/".blue-work").mkdir()
            game = root/"game"
            game.mkdir()
            protected = game/"sentinel"
            protected.write_bytes(b"Don't touch installed game")
            expected = {"can_install":False, "tested_in_game":False}
            with patch.object(gate,"build",return_value=({"Map901.rxdata":b"demo"},expected)):
                out, report = gate.prepare(root)
                self.assertEqual(out.parent,root/".blue-work")
                self.assertEqual(report,expected)
                with self.assertRaises(source.SourceError):
                    gate.prepare(root)
            self.assertEqual(protected.read_bytes(),b"Don't touch installed game")
            self.assertEqual((out/"Data"/"Map901.rxdata").read_bytes(),b"demo")


if __name__ == "__main__":
    unittest.main()
