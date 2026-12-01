import struct
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from qa.unified_campaign import johto_native_ci as ci
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_gatehouse as h
from qa.unified_campaign import johto_route32_south_audit as a
from qa.unified_campaign import johto_route32_gate as g
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import RubyData, RubyObject, loads

TOKEN="d"*24
MAIN="""def main
    PluginManager.runPlugins
    Compiler.main
    Game.set_up_system
    $scene = pbCallTitle
end
"""


class GatehouseContract(unittest.TestCase):
    def test_switch_uses_only_one_harness_per_run(self):
        normal=ci.patch_main(MAIN,compile_only=False,token=TOKEN)
        gate=ci.patch_main(MAIN,compile_only=False,token=TOKEN,gatehouse_only=True)
        compile_it=ci.patch_main(MAIN,compile_only=True,token=TOKEN,gatehouse_only=True)
        self.assertIn("JohtoOpeningNativeCheck.run",normal)
        self.assertNotIn(h.HARNESS,normal)
        self.assertIn(h.HARNESS,gate)
        self.assertIn("JohtoRoute32GatehouseNativeCheck.run",gate)
        self.assertNotIn("JohtoOpeningNativeCheck.run",gate)
        self.assertNotIn(h.HARNESS,compile_it)
        self.assertIn("isolate_save_directory",gate)

    def test_receipt_location_directions_steps_and_total(self):
        cfg={"map":829,"spawn":[829,7,3],"waypoint":[829,24,23],
             "new_doors":[2,3],"steps":[6,40,42,5]}
        self.assertEqual(h.config(TOKEN,cfg).splitlines()[-1],b"829,2,3")
        raw=("JOHTO_R32_GATEHOUSE_RESULT_V1\n"+TOKEN+
             "\n829,7,3\n829,20,3,6,6\n829,24,23,40\n829,12,3,4,42\n829,7,3,5,93\n").encode()
        self.assertEqual(h.proof(raw,TOKEN,cfg)["total_native_step_callbacks"],93)
        for old,new in ((b"20,3,6",b"20,3,4"),(b"24,23",b"23,24"),(b",5,93",b",5,94"),
                        (b"12,3,4",b"13,3,4"),(b"829,20,3",b"830,20,3"),
                        (b"829,12,3",b"829,12,4"),(b",40\n",b",39\n"),
                        (b"RESULT_V1",b"RESULT_V0")):
            with self.subTest(old=old),self.assertRaises(source.SourceError):
                h.proof(raw.replace(old,new),TOKEN,cfg)

    def test_zero_overlap_authored_r33_offset(self):
        class Route: width=60;height=62
        class Route32: width=54;height=75
        edge={"from_id":109,"from_edge":"North","from_offset":60,
              "to_id":108,"to_edge":"South","to_offset":0}
        self.assertEqual(a.edge_pairs({109:Route(),108:Route32()},edge),[])
        self.assertEqual(a.edge_pairs({109:Route(),108:Route32()},{**edge,"from_offset":59}),
                         [((59,0),(0,74))])

    def test_only_reviewed_map_layer_and_event_map_touched(self):
        def table(shape, nums):
            dims=(*shape,*(1,)*(3-len(shape)))
            return RubyData("Table",struct.pack("<5I",len(shape),*dims,len(nums))+
                            struct.pack("<"+"H"*len(nums),*nums))
        mid=829
        tools=opening.gate.tools(ci.ROOT)
        classes,page,_,ruby,marshal,_=tools
        w,hgt=54,75
        data = [96]*(w*hgt)+[0]*(w*hgt*2)
        for (x,y),value in {(13,3):1977,(18,3):1982,(19,3):1009}.items():
            data[w*hgt+x+w*y]=value
        flags=[0]*2000;flags[1009]=15
        ts=ruby("RPG::Tileset",passages=table((2000,),flags),
                priorities=table((2000,),[0]*2000),terrain_tags=table((2000,),[0]*2000))
        old_ev=ruby("RPG::Event",id=1,name=b"JH_ROUTE32_VIOLET",x=6,y=3,pages=[page(warp=(824,42,43),touch=True)])
        original=ruby("RPG::Map",width=w,height=hgt,tileset_id=1,data=table((w,hgt,3),data),
                      events={1:old_ev},autoplay_bgm=False)
        system=ruby("RPG::System",start_map_id=800,start_x=6,start_y=7)
        cfg={"route32":{"gate":{"destination":mid,"arrival":[7,3]},"return":{"threshold":[6,3]}},
             "runtime_ids_only":True,"map_ids":{g.ROUTE:mid}}
        fname=f"Data/Map{mid}.rxdata"
        payload={o.TILES:marshal([None,ts],classes),o.SYSTEM:marshal(system,o.NATIVE_SYSTEM_CLASSES),
                 fname:marshal(original,classes),"PBS/map_connections.txt":b"keep"}
        snapshot=deepcopy(payload)
        legs=({a.WEST_DOOR:6},{h.WAYPOINT:40},{a.EAST_DOOR:42},{g.ARRIVAL:5},{})
        with patch.object(a,"walk",side_effect=legs):
            replacement,t=h.mount(payload,cfg,tools)
        self.assertEqual(payload,snapshot)
        self.assertEqual(replacement.keys(),{fname,o.SYSTEM})
        self.assertEqual(t["steps"],[6,40,42,5])
        m=loads(replacement[fname]);old=loads(payload[fname])
        self.assertEqual(m.attrs["@events"][1],old.attrs["@events"][1])
        for n,xy,dest,face in [(2,(13,3),(20,3),6),(3,(18,3),(12,3),4)]:
            ev=m.attrs["@events"][n].attrs
            pg=ev["@pages"][0].attrs
            self.assertEqual((ev["@x"],ev["@y"],pg["@trigger"]),(*xy,1))
            self.assertEqual([op.attrs["@code"] for op in pg["@list"]],[201,0])
            self.assertEqual(pg["@list"][0].attrs["@parameters"],[0,mid,*dest,face,0])
        one=20+2*(w*hgt+19+w*3)
        its_old,its_new=old.attrs["@data"].data,m.attrs["@data"].data
        self.assertEqual(its_new,its_old[:one]+b"\0\0"+its_old[one+2:])
        new_system=loads(replacement[o.SYSTEM])
        self.assertEqual(new_system.attrs,{"@start_map_id":mid,"@start_x":7,"@start_y":3})
        with self.assertRaises(source.SourceError):
            h.mount({**payload,**replacement},cfg,tools)
        with self.assertRaises(source.SourceError):
            h.mount(payload,{**cfg,"runtime_ids_only":False},tools)

    def test_gatehouse_label_reuses_ci_without_deploy(self):
        workflow=(ci.ROOT/".github/workflows/johto-opening-windows-smoke.yml").read_text()
        self.assertIn("github.event.label.name == 'johto-route32-gatehouse-smoke'",workflow)
        self.assertIn("github.event.label.name != 'johto-route32-gatehouse-smoke'",workflow)
        self.assertIn("johto_native_ci --route32-gatehouse",workflow)
        self.assertIn("/"+h.RECEIPT,workflow)
        self.assertIn("contents: read",workflow)
        self.assertNotIn("contents: write",workflow)


if __name__=="__main__":
    unittest.main()
