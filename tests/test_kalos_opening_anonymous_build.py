"""Synthetic donor shape; never reserves a map ID or tests an installed game."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]

from build_johto_events import ruby
from kalos_opening_bundle import build, opening_layouts
from server.ruby_marshal import RubyData, loads
from stage import serialize


# Expected source content, not an ID reservation. 5 and 7 are the two
# existing *donor role* fixture map IDs, never destinations for Kalos.
EXPECTED = {
    "QUARTO": (9,6), "TERREO": (11,7), "VANIVILLE": (19,14), "R01": (19,13),
    "AQUACORDE": (27,21), "R02": (23,25), "FLORESTA": (31,29), "R03": (25,20),
    "SANTALUNE": (33,24), "CENTRO": (15,11), "GINASIO": (23,20),
}
EDGES = {
    ("QUARTO","TERREO"), ("TERREO","VANIVILLE"), ("VANIVILLE","R01"),
    ("R01","AQUACORDE"), ("AQUACORDE","R02"), ("R02","FLORESTA"),
    ("FLORESTA","R03"), ("R03","SANTALUNE"), ("SANTALUNE","CENTRO"),
    ("SANTALUNE","GINASIO"),
}


def png(width, height):
    def chunk(name, payload):
        return (struct.pack(">I",len(payload))+name+payload+
                struct.pack(">I",zlib.crc32(name+payload)))
    header=struct.pack(">IIBBBBB",width,height,8,0,0,0,0)
    return (b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+
            chunk(b"IDAT",zlib.compress(bytes((width+1)*height)))+chunk(b"IEND",b""))


def table(words, dims=1, height=1, layers=1):
    w=len(words)//(height*layers)
    return RubyData("Table",struct.pack("<5I",dims,w,height,layers,len(words))+
                    struct.pack(f"<{len(words)}H",*words))


def donor(base, layouts):
    data=base/"Data"
    data.mkdir(parents=True)
    art=base/"Graphics/Tilesets"
    art.mkdir(parents=True)
    sheets=[None]
    info={}
    roles={"5":5,"7":7}
    for j,(r,name) in enumerate((("5","Outside"),("7","Interior general")),1):
        known={0}
        for spec in layouts.values():
            if spec["kanto_map_role"]!=r:
                continue
            for row in spec["local_tile_slots"]:
                for cell in row:
                    known.update([cell] if type(cell) is int else cell)
        max_tile=max(known)+1
        height=((max_tile-384+7)//8)*32
        (art/f"{name}.png").write_bytes(png(256,height))
        # The reference path/roof/door tiles are legal as in known donors.
        # Never treat this fixture as proof of actual art or native gameplay.
        walls=frozenset((808,809,542))
        masks=[15 if tile in walls else 0 for tile in range(max_tile)]
        sheets.append(ruby("RPG::Tileset",tileset_name=name.encode(),passages=table(masks)))
        key=roles[r]
        info[key]=ruby("RPG::MapInfo",name=f"Existing donor {r}".encode(),parent_id=0,order=j,
                       expanded=False,scroll_x=0,scroll_y=0)
        m=ruby("RPG::Map",tileset_id=j,data=table(sorted(known)*3,3,1,3))
        (data/f"Map{key:03d}.rxdata").write_bytes(serialize(m))
    (data/"blue-kanto-install.json").write_text(json.dumps({"maps":roles}),encoding="utf-8")
    (data/"Tilesets.rxdata").write_bytes(serialize(sheets))
    (data/"MapInfos.rxdata").write_bytes(serialize(info))


class AnonymousOpeningTest(unittest.TestCase):
    def test_full_opening_symbolic_build_preserves_base(self):
        raw=opening_layouts()
        self.assertEqual(set(raw),set(EXPECTED))
        self.assertEqual(raw["QUARTO"]["new_game_spawn"],[2,1])
        self.assertIsNone(raw["VANIVILLE"]["new_game_spawn"])
        self.assertNotIn("enabled",raw["VANIVILLE"]["links"]["R01"])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            game,output=root/"input",root/"anonymous"
            donor(game,raw)
            before={p:p.read_bytes() for p in game.rglob("*") if p.is_file()}
            build(game,output)
            manifest=json.loads((output/"kalos-opening.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"],"SYMBOLIC_GEOMETRY_ONLY")
            for guard in ("installable","runtime_auto_enabled","story_events_included","battles_included"):
                self.assertIs(manifest[guard],False)
            self.assertEqual(manifest["map_ids"],{})
            self.assertEqual(set(manifest["maps"]),set(EXPECTED))
            self.assertEqual({p.name for p in output.iterdir()},{"kalos-opening.json"}|
                             {f"{name}.rxdata" for name in EXPECTED})
            edges=set()
            for key,record in manifest["maps"].items():
                self.assertEqual(record["file"],f"{key}.rxdata")
                self.assertEqual(record["spawn"],[2,1] if key=="QUARTO" else None)
                raw_map=(output/record["file"]).read_bytes()
                self.assertEqual(record["sha256"],sha256(raw_map).hexdigest())
                obj=loads(raw_map)
                self.assertEqual(obj.name,"RPG::Map")
                self.assertEqual((obj.attrs["@width"],obj.attrs["@height"]),EXPECTED[key])
                self.assertEqual(obj.attrs["@events"],{})
                for port in record["ports"]:
                    edges.add((key,port["target"]))
            self.assertEqual(edges,EDGES|{(b,a) for a,b in EDGES})
            self.assertEqual(before,{p:p.read_bytes() for p in game.rglob("*") if p.is_file()})


if __name__=="__main__":
    unittest.main()
