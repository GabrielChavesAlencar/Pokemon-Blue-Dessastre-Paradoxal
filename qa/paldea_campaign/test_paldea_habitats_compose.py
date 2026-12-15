"""The composer must not overwrite unrelated slots or shared story data."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from compose_paldea_habitats import compose, MAP_INFOS, TILES
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import loads, pack, RubyObject, serialize, table

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def put(root,path,data):
    target=root/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
    return digest(target)

def fixture_tile(slot,mid,patched=False):
    label=f"PaldeaApprovedGeometry{mid}".encode()
    return RubyObject("RPG::Tileset",{"@id":slot,"@name":label,"@tileset_name":label,
        "@passages":table([15]*385+[0]+([0] if patched else [])),
        "@priorities":table([0]*386+([0] if patched else [])),
        "@terrain_tags":table([0]*386+([241] if patched else []))})

def fixture_map(slot,tile):
    return pack({"width":4,"height":2},slot,[[tile]*8,[0]*8,[0]*8])

class Union(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name)
        self.base=root/"base"
        self.inputs=root/"inputs"
        self.out=root/"out"
        self.recipe=root/"recipe.json"
        self.data={"qa_only":True,"terrain_tag":241,"items":[]}
        self.data["base_index_sha256"]=put(self.base,MAP_INFOS,serialize({101:b"other",8012:b"one",8083:b"coastal"}))
        self.stock=[None,fixture_tile(1,101),fixture_tile(2,8012),fixture_tile(3,8083)]
        self.data["base_tiles_sha256"]=put(self.base,TILES,serialize(self.stock))
        put(self.base,"Data/Map101.rxdata",fixture_map(1,385))
        for slot,mid in ((2,8012),(3,8083)):
            map_path=f"Data/Map{mid}.rxdata"
            rel=f"Graphics/Tilesets/PaldeaApprovedGeometry{mid}.png"
            png=self.base/rel
            png.parent.mkdir(parents=True,exist_ok=True)
            Image.new("RGBA",(256,32)).save(png)
            orig,after=f"{mid}/original.rxdata",f"{mid}/edited.rxdata"
            old_tiles,new_tiles=f"{mid}/old_tiles.rxdata",f"{mid}/new_tiles.rxdata"
            opts=f"{mid}/plan.json"
            patch_sha=put(self.inputs,after,fixture_map(1,386))
            plan={"format":1,"maps":[{"map_id":mid,"shape":[4,2],"map_sha256":patch_sha,"reserved":[],
                   "habitats":[{"cells":[[x,y] for y in range(2) for x in range(4)]}]}]}
            self.data["items"].append({"map_id":mid,"base_map_sha256":put(self.base,map_path,fixture_map(slot,385)),
                "original_map_file":orig,"original_map_sha256":put(self.inputs,orig,fixture_map(1,385)),
                "edited_map_file":after,"edited_map_sha256":patch_sha,"original_tiles_file":old_tiles,
                "original_tiles_sha256":put(self.inputs,old_tiles,serialize([None,fixture_tile(1,mid)])),
                "edited_tiles_file":new_tiles,
                "edited_tiles_sha256":put(self.inputs,new_tiles,serialize([None,fixture_tile(1,mid,True)])),
                "art_png_sha256":digest(png),"habitat_plan_file":opts,
                "habitat_plan_sha256":put(self.inputs,opts,json.dumps(plan).encode())})
        self.recipe.write_text(json.dumps(self.data))

    def test_keeps_common_slots_and_updates_both_owned_signatures(self):
        compose(self.base,self.inputs,self.recipe,self.out)
        tiles=loads((self.out/TILES).read_bytes())
        self.assertEqual(tiles[1],self.stock[1])
        self.assertFalse((self.out/MAP_INFOS).exists())
        plan=json.loads((self.out/"Data/blue-paldea-habitat/Plan.json").read_bytes())
        for entry,slot in zip(plan["maps"],(2,3)):
            path=self.out/f"Data/Map{entry['map_id']}.rxdata"
            m,_,cells=read_cells(path.read_bytes())
            self.assertEqual(m.attrs["@tileset_id"],slot)
            self.assertEqual(cells[:8],[386]*8)
            self.assertEqual(digest(path),entry["map_sha256"])
        self.assertEqual(loads((self.base/TILES).read_bytes()),self.stock)

    def test_refuses_shared_slot_in_another_region(self):
        put(self.base,"Data/Map101.rxdata",fixture_map(2,385))
        with self.assertRaisesRegex(ValueError,"Another native map uses"):
            compose(self.base,self.inputs,self.recipe,self.out)
        self.assertFalse(self.out.exists())

if __name__=="__main__":
    unittest.main()
