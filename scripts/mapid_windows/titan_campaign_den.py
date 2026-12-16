"""Bind the drawn Stony Cliff Titan chamber and its edition-specific meal.

Use the two original mapa.png files under docs/mapas-aprovados/paldea/cavernas
at e0634cace8f5f201a2d0552fda00ac2b610820cf. Supply their enclosing directory
or copies called <sector>.png. Nothing is downloaded by this module.
"""
from io import BytesIO
from pathlib import Path
import json
import struct
from zipfile import ZipFile

from PIL import Image
from scripts.mapid_windows.titan_campaign import MAP, HABITAT, EVENT_CLASSES, THREE_ZIP
from scripts.mapid_windows.celadon_windows import check, verified, sha, loads, serialize

DEN = "5c71c9c0dab9686f31d80d9992d0e8ac2ed685549eabebbab5ab75b2c1099d00"
# Offsets and grid from 16919072549 / provincial-caves-and-eatery-receipt.json.
SECTORS = (
    ("a05-herba-doce-klawf",74,22,"5f11c1fc9a879aaf2b8f5ede27113a473a1d6a4f272d7c805d5168c52c4d8b3a"),
    ("b02-sul3-tunel-de-campo",108,23,"37cbd6e8a6b882c3828fbb88a3f59cf2c201d10e73cc7e56854a99d48682512d"),
)


def pages(art, base, files):
    bounds = []
    for key,x,height,pin in SECTORS:
        source = art/key/"mapa.png"
        if not source.exists():
            source = art/(key+".png")
        with Image.open(BytesIO(verified(source,pin))) as im:
            check(im.size==(28*32,height*32),"Klawf raster dimensions")
            for top in range(0,im.height,512):
                for left in range(0,im.width,512):
                    right = min(im.width,left+512)
                    bottom = min(im.height,top+512)
                    name = f"Graphics/Pictures/PaldeaApproved8014/{15+len(bounds):03d}.png"
                    check(name not in files and not (base/name).exists(),"Raster page occupied")
                    out = BytesIO()
                    im.crop((left,top,right,bottom)).save(out,format="PNG")
                    files[name] = out.getvalue()
                    bounds.append([x*32+left,top,x*32+right,bottom])
    return bounds


def attach(base,files,canyon,campaign,art):
    verified(canyon,THREE_ZIP)
    current = loads(files[MAP])
    old = current.attrs
    with ZipFile(canyon) as z:
        donor = loads(z.read(MAP)).attrs
        meta, = json.loads(z.read("Data/blue-paldea-habitat/SouthThree8014.json"))["maps"]
    check(meta["map_id"]==8014 and meta["shape"]==[136,48] and old["@width"]==68 and
          old["@height"]==48 and old["@tileset_id"]==224, "Unexpected canyon")
    check(set(old["@events"]) in ({1,2,3},{1,2,3,7}) and
          all(v==donor["@events"][k] for k,v in old["@events"].items()),"Klawf actors changed")
    data = donor["@data"].data
    check(all(data[20+i*272:20+i*272+136]==old["@data"].data[20+i*136:20+i*136+136]
              for i in range(48*3)),"Terrain collision in west sector")
    walk = {(i%136,i//136) for i,(n,) in enumerate(struct.iter_unpack("<H",data[20:20+136*48*2]))
            if n in (385,386)}
    check(all((x,y) in walk for x,y in ((42,13),(86,18),(88,12))) and
          all((x,y) not in walk for x in (68,102) for y in range(48)), "Invalid den entrance")
    visited = {(86,18)}
    todo = list(visited)
    while todo:
        x,y = todo.pop()
        for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if p in walk and p not in visited:
                visited.add(p)
                todo.append(p)
    check((88,12) in visited and (42,13) not in visited,"Invalid den path")
    old["@width"] = 136
    old["@data"] = donor["@data"]
    for i in (4,5,6):
        old["@events"][i] = donor["@events"][i]
    before = sha(files[MAP])
    raw = serialize(current,EVENT_CLASSES)
    check(loads(raw)==current,"Invalid den serialization")
    prefix,plan = files[HABITAT].decode().split("\nMAPID_HABITATS = ")
    plan = json.loads(plan.replace('"=>','": '))
    prior, = [m for m in plan["maps"] if m["map_id"]==8014]
    check(prior["map_sha256"]==before and prior["habitats"]==meta["habitats"],"Habitat collision")
    meta["map_sha256"] = sha(raw)
    prior.update(meta)
    files[MAP] = raw
    files[HABITAT] = (prefix+"\nMAPID_HABITATS = "+json.dumps(plan).replace('": ', '"=>')+"\n").encode()
    bounds = pages(Path(art),base,files)
    script = verified(Path(campaign)/"paldea_klawf_den.rb",DEN)
    raster = f"""
if defined?(BLUE_PALDEA_RASTER_PLAN)
  west = BLUE_PALDEA_RASTER_PLAN.fetch(8014)
  raise "Area Three raster changed" unless west[0,2]==[68,48] && west[2].length==15
  west.replace([136,48,west[2]+{json.dumps(bounds)}])
end
"""
    files["Data/MapIDKlawf.rb"] += b"\n"+script+raster.encode()
