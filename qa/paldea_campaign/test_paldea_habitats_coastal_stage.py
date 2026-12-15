"""Exact RGSS bytes fixture for the Coastal stage; no gameplay or device I/O."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from stage_approved_coastal_habitats import GRAPHIC, MAP, TILES, PRAIRIE, stage
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import ROOT, pack, RubyObject, serialize, loads, table
from build_johto_events import EVENT_CLASSES, event_page, ruby

class CoastalStageTest(unittest.TestCase):
    def test_signed_geometry_and_events(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            base=root/"base"
            (base/"Data").mkdir(parents=True)
            (base/"Graphics/Tilesets").mkdir(parents=True)
            w,h=40,60
            slot=1
            original_floor=[385 if (x,y) in PRAIRIE else 384 for y in range(h) for x in range(w)]
            blank=[0]*(w*h)
            original=loads(pack({"width":w,"height":h},slot,[original_floor,blank,blank]))
            original.attrs["@events"]={
                1:ruby("RPG::Event",id=1,name=b"Teacher",x=23,y=43,pages=[event_page(script="nil")]),
                2:ruby("RPG::Event",id=2,name=b"Return",x=22,y=39,pages=[event_page(warp=(8086,31,23))])
            }
            (base/MAP).write_bytes(serialize(original,EVENT_CLASSES))
            (base/TILES).write_bytes(serialize([None,RubyObject("RPG::Tileset",{
                "@id":slot,"@tileset_name":b"PaldeaApprovedGeometry8083",
                "@passages":table([15]*385+[0]),"@priorities":table([0]*386),
                "@terrain_tags":table([0]*386)})]))
            Image.new("RGBA",(256,32)).save(base/GRAPHIC)
            lock={rel:sha256((base/rel).read_bytes()).hexdigest() for rel in (MAP,TILES,GRAPHIC)}
            pins=root/"pins.json"
            pins.write_text(json.dumps(lock))
            out=root/"out"
            stage(base,pins,44,out)
            result,shape,layers=read_cells((out/MAP).read_bytes())
            self.assertEqual(shape,(w,h))
            self.assertEqual(result.attrs["@events"],original.attrs["@events"])
            self.assertEqual(layers[w*h:],blank+blank)
            for i,tile in enumerate(layers[:w*h]):
                if tile==386:
                    self.assertIn((i%w,i//w),PRAIRIE)
                else:
                    self.assertEqual(tile,original_floor[i])
            plan=json.loads((out/"Data/blue-paldea-habitat/Coastal8083.json").read_bytes())
            cohort=plan["maps"][0]
            self.assertEqual(cohort["map_sha256"],sha256((out/MAP).read_bytes()).hexdigest())
            habitat=cohort["habitats"][0]
            self.assertGreaterEqual(len(habitat["cells"]),12)
            self.assertFalse({tuple(xy) for xy in habitat["cells"]}&{tuple(xy) for xy in cohort["reserved"]})
            self.assertEqual(habitat["pools"]["scarlet"]["day"][0],[6,"GRIMER_1",58,68])
            self.assertEqual({rel:sha256((base/rel).read_bytes()).hexdigest() for rel in lock},lock)
            (base/GRAPHIC).write_bytes(b"drift")
            with self.assertRaisesRegex(ValueError,"Unexpected input SHA-256"):
                stage(base,pins,44,root/"invalid")
            self.assertFalse((root/"invalid").exists())

if __name__=="__main__":
    unittest.main()
