"""Stage a small native wilderness expansion of the approved South One map."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
from zipfile import ZipFile
import argparse

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_cabo_poco_path import loads, serialize, ROOT, table
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData
from build_johto_events import EVENT_CLASSES
from paldea_open_world_encounters import assemble_map, native_table_bytes
from stage_approved_coastal_habitats import unpack_table
from stage_approved_opening_art import require

MID = 8012
VIOLET_ZIP = "58c708df549cac75b13603e25b14fb090158cf0425d7c52fdffe59abe0ea373e"
VIOLET_MAP = "364b49bb68a227edd382f64ec1904127822e56e3d5d0945d444da9435f5d6673"
MAP, TILES = "Data/Map8012.rxdata", "Data/Tilesets.rxdata"
GRAPHIC = "Graphics/Tilesets/PaldeaApprovedGeometry8012.png"
# Reviewed homogeneous approved plain, entirely outside tall-grass artwork.
EXTEND = {(30,36),(31,36),(30,37),(31,35),(32,35),(33,35),(34,35),(34,36),(34,37),(34,38)}
# Ordinary dry trail between settlement/transition buffers.
TRAIL = {(28,35),(28,36),(28,37),(29,37),(29,38),(29,39),(30,39),(30,40)}
ARRIVALS = {(31,1),(31,8),(32,13),(36,24),(35,28),(32,48)}
SOURCE = "https://bulbapedia.bulbagarden.net/wiki/South_Province_(Area_One)#Pok%C3%A9mon"
POOLS = ((6,"HOPPIP",2,8),(8,"LECHONK",2,8),(5,"TAROUNTULA",2,8))

def safe_plain(rgba):
    return all(a==255 and ((g-r==38 and g-b==85) or (g-r==16 and g-b==76)) for r,g,b,a in rgba)

def components(points):
    remain=set(points)
    groups=[]
    while remain:
        group=connected(remain, next(iter(remain)))
        groups.append(set(group))
        remain-=group
    return groups

def stage(archive, terrain_tag, out):
    require(archive.is_file() and archive.stat().st_size<=4_194_304 and
            sha256(archive.read_bytes()).hexdigest()==VIOLET_ZIP, "Unrecognized source package")
    require(not out.exists(),"Expected a fresh output")
    require(type(terrain_tag) is int and 1<=terrain_tag<=255,"Invalid terrain")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==MID]==["paldea:sv:province_01"] and
            owners["paldea:sv:province_01"]["owner"]=="paldea","South One owner changed")
    with ZipFile(archive) as z:
        manifest=json.loads(z.read("manifest.json"))["files"]
        def locked(path):
            content=z.read(path)
            require(sha256(content).hexdigest()==manifest[path],"Asset signature changed: "+path)
            return content
        raw=locked(MAP)
        require(sha256(raw).hexdigest()==VIOLET_MAP,"Native South One map changed")
        obj,(w,h),cells=read_cells(raw)
        require((w,h)==(81,52),"Unexpected South One map shape")
        raster=locked("raster.rb").decode("utf-8")
        row,=re.findall(r"(?m)^8012=>(\[.*\])(?=,?$)",raster)
        rw,rh,boxes=json.loads(row)
        require((rw,rh)==(w,h),"South One art shape changed")
        art=Image.new("RGBA",(w*32,h*32))
        for i,(x,y,rx,ry) in enumerate(boxes):
            with Image.open(BytesIO(locked(f"Graphics/Pictures/PaldeaApproved8012/{i:03}.png"))) as im:
                require(im.size==(rx-x,ry-y),"South One art piece changed")
                art.paste(im,(x,y))
        require(all(safe_plain(art.crop((32*x,32*y,32*x+32,32*y+32)).getdata()) for x,y in EXTEND),
                "New wilderness would open non-plain artwork")
        old_floor={(i%w,i//w) for i,tile_id in enumerate(cells[:w*h]) if tile_id==385}
        require(EXTEND.isdisjoint(old_floor) and TRAIL<=old_floor,"Unexpected old walkable terrain")
        live_events={(e.attrs["@x"],e.attrs["@y"]) for e in obj.attrs["@events"].values()}
        require(len(live_events)==7,"Story event count changed")
        safe={(x,y) for y in range(h) for x in range(w) if
              x in (0,w-1) or y in (0,h-1) or any(abs(x-u)+abs(y-v)<=3 for u,v in live_events|ARRIVALS)}
        points=EXTEND|TRAIL
        require(points.isdisjoint(safe),"New wilderness touches a settlement transition")
        before=components(old_floor)
        after=components(old_floor|EXTEND)
        require(len(before)==len(after) and
                all(sum(bool(orig & group) for orig in before)==1 for group in after),
                "Wilderness expansion bridged a story gate")
        floor=list(cells)
        for x,y in EXTEND:
            i=x+y*w
            require(floor[i]==384 and floor[i+w*h]==floor[i+2*w*h]==0,"Dry plain has extra native layers")
            floor[i]=385
        track=obj.attrs["@tileset_id"]
        old_tiles=loads(locked(TILES))
        require(all(not t or terrain_tag not in unpack_table(t.attrs["@terrain_tags"]) for t in old_tiles),
                "Habitat tag already used in existing tiles")
        tiles=deepcopy(old_tiles)
        slot=tiles[track].attrs
        require(slot["@id"]==track and slot["@tileset_name"]==b"PaldeaApprovedGeometry8012",
                "South One assigned tileset changed")
        ks=("@passages","@priorities","@terrain_tags")
        p,q,t=(unpack_table(slot[k]) for k in ks)
        require(len(p)==len(q)==len(t)==386,"South One palette changed")
        p.append(0);q.append(0);t.append(terrain_tag)
        for k,v in zip(ks,(p,q,t)): slot[k]=table(v)
        obj.attrs["@data"]=RubyData("Table",native_table_bytes(w,h,floor))
        interim=serialize(obj,EVENT_CLASSES)
        interim_hash=sha256(interim).hexdigest()
        output, tagged=assemble_map(interim,map_id=MID,expected_sha256=interim_hash,
            mask=["".join("W" if (x,y) in points else "." for x in range(w)) for y in range(h)],
            reserved=safe,dry_floor=385,wilderness=386,passages=p,priorities=q,terrain_tags=t,
            land_tag=terrain_tag,tileset_png=locked(GRAPHIC))
    new=read_cells(output)[0]
    old=read_cells(raw)[0]
    require({k:v for k,v in new.attrs.items() if k!="@data"}==
            {k:v for k,v in old.attrs.items() if k!="@data"},"Non-terrain map metadata changed")
    require(all(v==old_tiles[i] for i,v in enumerate(tiles) if i!=track),"Another map palette was altered")
    pools={version:{period:POOLS for period in ("morning","day","evening","night")}
           for version in ("scarlet","violet")}
    plan={"format":1,"maps":[{"map_id":MID,"shape":[w,h],"map_sha256":sha256(output).hexdigest(),
          "reserved":sorted(safe),"habitats":[{"method":"land","step_chance":14,"cells":tagged,"pools":pools}]}]}
    files={MAP:output,TILES:serialize(tiles),"Data/blue-paldea-habitat/SouthOne8012.json":(
           json.dumps(plan,indent=2)+"\n").encode()}
    require(loads(files[TILES])==tiles,"South One tilesets did not round-trip")
    for rel,b in files.items():
        at=out/rel
        at.parent.mkdir(parents=True,exist_ok=True)
        at.write_bytes(b)
    receipt={"qa_only":True,"map_id":MID,"artwork_changed":False,"saves_written":0,
             "new_plain_cells":len(EXTEND),"native_dry_trail_cells":len(TRAIL),"source":SOURCE,
             "tileset_slot":track,"terrain_tag":terrain_tag,"original_map_sha256":VIOLET_MAP,
             "files":{rel:sha256(blob).hexdigest() for rel,blob in files.items()}}
    (out/"south-one-habitat-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_SOUTH_ONE_PRAIRIE_STATIC_OK", len(EXTEND), len(TRAIL))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("terrain_tag",type=int)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    stage(a.archive,a.terrain_tag,a.out)
