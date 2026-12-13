"""Synthetic QA fixture; never labels this generated art as approved V5."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image

import mount_unova_r01_v5 as r
from server.ruby_marshal import RubyObject, loads
from stage import serialize

def obj(k,**items):
    return RubyObject("RPG::"+k,{"@"+key:value for key,value in items.items()})

def command(n,*params):
    return obj("EventCommand",code=n,parameters=list(params),indent=0)

def event(i,at,cmd):
    return obj("Event",id=i,x=at[0],y=at[1],
        pages=[obj("Event::Page",list=[cmd,command(0)])])

def world(*events):
    return obj("Map",width=30,height=24,events={i:e for i,e in events},tileset_id=1)

def maps(g):
    a,b=g["ports"].values()
    route=world(
        (a["event"],event(a["event"],a["native"][0],command(201,0,a["map"],*a["peer_native"][1],2,0))),
        (b["event"],event(b["event"],b["native"][0],command(201,0,b["map"],*b["peer_native"][1],4,0))),
        (3,event(3,g["gauge"]["native"],command(355,g["gauge"]["callback"].encode()))))
    return route,{x["map"]:world((x["peer_event"],event(x["peer_event"],x["peer_native"][0],
        command(201,0,4004,*x["native"][1],2,0)))) for x in [a,b]}

class V5(unittest.TestCase):
    def test_doors_can_change_only_from_pinned_coordinates(self):
        g=r.geo()
        route,peers=maps(g)
        original=deepcopy(route)
        a,b,p=r.wire(g,route,peers)
        self.assertEqual(route,original)
        self.assertEqual(r.pos(a.attrs["@events"][3]),g["gauge"]["draft"])
        for name,row in g["ports"].items():
            self.assertEqual(r.pos(a.attrs["@events"][row["event"]]),row["draft"][0])
            self.assertEqual(r.warp(b[row["map"]],row["peer_event"],4004,row["draft"][1])[2:4],
                             row["draft"][1])
            self.assertEqual(p[name]["arrival"],row["draft"][1])
        bad=deepcopy(peers)
        bad[4002].attrs["@events"][3].attrs["@x"]=12
        with self.assertRaisesRegex(ValueError,"door cells"):
            r.wire(g,route,bad)

    def test_exact_atlas_and_overlay_never_replace_source_files(self):
        g=r.geo();buf=BytesIO()
        Image.new("RGBA",(2048,3072),(81,120,49,255)).save(buf,format="PNG")
        raw=buf.getvalue()
        with self.assertRaisesRegex(ValueError,"original approved"):
            r.png_layers(raw,g)
        g["map_png_sha256"]=sha256(raw).hexdigest()
        layer,flags,_,tags,bitmap=r.png_layers(raw,g)
        self.assertEqual(len(layer),6144)
        self.assertEqual(sum(flags[id]==0 for id in layer),608)
        self.assertEqual(len(set(layer)),3)
        self.assertEqual(Image.open(BytesIO(bitmap)).getpixel((0,0)),(81,120,49,255))
        self.assertIn(2,tags)
        route,peers=maps(g)
        with tempfile.TemporaryDirectory() as home:
            home=Path(home);game=home/"fixture";data=game/"Data";data.mkdir(parents=True)
            assets={4004:route,**peers}
            for k,v in assets.items():
                (data/f"Map{k}.rxdata").write_bytes(serialize(v,r.GAME_CLASSES))
            (data/"MapInfos.rxdata").write_bytes(serialize({i:obj("MapInfo",name=b"fixture") for i in assets}))
            (data/"CommonEvents.rxdata").write_bytes(serialize([]))
            (data/"Tilesets.rxdata").write_bytes(serialize([None,obj("Tileset",id=1,tileset_name=b"original")]))
            (data/"File B.rxdata").write_bytes(b"unrelated personal save")
            old={p.name:sha256(p.read_bytes()).hexdigest() for p in data.iterdir()}
            art=home/"synthetic.png";art.write_bytes(raw)
            with patch.object(r,"geo",return_value=g):
                info=r.compile_overlay(game,home/"out",art)
            self.assertEqual(info["existing_map_ids"],[4002,4004,4005])
            self.assertFalse(info["played_in_engine"])
            self.assertEqual(old,{p.name:sha256(p.read_bytes()).hexdigest() for p in data.iterdir()})
            self.assertFalse((home/"out/Data/File B.rxdata").exists())
            self.assertFalse((home/"out/Data/MapInfos.rxdata").exists())
            loaded=loads((home/"out/Data/Map4004.rxdata").read_bytes())
            self.assertEqual([loaded.attrs["@width"],loaded.attrs["@height"]],[64,96])
            self.assertEqual(len(loads((home/"out/Data/Tilesets.rxdata").read_bytes())),3)

if __name__=="__main__":
    unittest.main()
