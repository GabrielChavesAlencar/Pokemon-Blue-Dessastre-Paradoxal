"""Exercise an exact native MapID graph without launching the game."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit_paldea_native_routes import audit
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import loads,pack,RubyObject,serialize,table
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_area_zero_stations import command

def with_route(folder,mid,floor,dst=None,guard=False):
    w,h=5,2
    m=loads(pack({"width":w,"height":h},1,[floor,[0]*(w*h),[0]*(w*h)]))
    if dst:
        target,x,y=dst
        page=event_page(warp=(target,x,y),touch=True)
        if guard:
            page.attrs["@list"]=[command(111,0,[12,b"OwnedRoute.open?"]),command(201,1,[0,target,x,y,2,0]),
                                 command(412,0,[]),command(0,0,[])]
        m.attrs["@events"]={1:ruby("RPG::Event",id=1,name=b"Paldea test gate",x=1,y=1,pages=[page])}
    body=serialize(m,EVENT_CLASSES)
    (folder/f"Data/Map{mid}.rxdata").write_bytes(body)
    return sha256(body).hexdigest()

class CandidateAudit(unittest.TestCase):
    def test_unconditional_gated_and_disconnected_land_are_distinct(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp)/"base"
            (base/"Data").mkdir(parents=True)
            tile=RubyObject("RPG::Tileset",{"@id":1,
                "@passages":table([15]*385+[0,0]),"@terrain_tags":table([0]*386+[7])})
            data=serialize([None,tile])
            (base/"Data/Tilesets.rxdata").write_bytes(data)
            dry=[385]*10
            pins={8000:with_route(base,8000,dry,(8001,0,1)),
                  8001:with_route(base,8001,dry,(8002,0,1),True),
                  8002:with_route(base,8002,[385,385,386,385,385]*2),
                  8003:with_route(base,8003,dry)}
            recipe=Path(tmp)/"recipe.json"
            recipe.write_text(json.dumps({"native_tilesets_sha256":sha256(data).hexdigest(),
                "native_map_pins":pins,"signed_land_tiles":{m:[385,386] for m in pins},
                "start":[8000,0,1],"waypoints":{"always":[8001,0,1],"conditional":[8002,0,1],
                    "far_side":[8002,4,1],"water":[8002,2,1],"unlinked":[8003,0,1]}}))
            result=audit(base,recipe)
            self.assertEqual(result["unconditional_mapids"],[8000,8001])
            self.assertEqual(result["potential_mapids"],[8000,8001,8002])
            self.assertEqual(result["conditional_events"],1)
            self.assertEqual({k:x["reach"] for k,x in result["waypoints"].items()},
                {"always":"unconditional","conditional":"conditional_only","far_side":"disconnected",
                 "water":"not_certified","unlinked":"disconnected"})
            self.assertFalse(result["runtime_validated"])

if __name__=="__main__":
    unittest.main()
