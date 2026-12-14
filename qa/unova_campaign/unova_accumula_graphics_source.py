"""Static, read-only source inputs for fitting approved Accumula graphics in QA."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import zlib

from PIL import Image
from mount_unova_open_seven_static import CONFIG
from mount_nuvema_interiors_static import cells
from mount_unova_r01_v5 import need
from scripts.official_rules.prepare_restore import Marshal, RubyString

MAX_CONTEXT = 9000
MAP=4005

def scene_report(path):
    decoder=Marshal(path.read_bytes())
    rows=decoder.read()
    need(decoder.i==path.stat().st_size and isinstance(rows,list),"Scripts archive framing changed")
    results=[]
    for _, name, payload in rows:
        if not isinstance(payload,RubyString):
            continue
        compressed=bytes(payload)
        with_code=zlib.decompress(compressed).decode("utf-8-sig",errors="replace")
        if not re.search(r"^class (Spriteset_Map|TilemapRenderer|CustomTilemap|Game_Map)\b",with_code,re.M):
            continue
        # Record the actual camera, lifecycle and drawing API. Never run any script.
        lines=[(i,l.strip()) for i,l in enumerate(with_code.splitlines(),1)
               if re.search(r"^\s*(class |def |include |attr_)|viewport|display_[xy]|tilemap\.(ox|oy)|subpixel|@map\b",l,re.I)]
        sname=name
        if isinstance(sname,bytes):
            sname=sname.decode("utf-8",errors="replace")
        results.append({"script":sname,"sha256":sha256(compressed).hexdigest(),
                        "api_lines":lines[:350]})
    need(any("class Spriteset_Map" in l for r in results for _,l in r["api_lines"]),
         "Could not establish stock Spriteset_Map ownership")
    return results

def tiles_report(raw):
    cfg=CONFIG[MAP]
    need(sha256(raw).hexdigest()==cfg["sha"],"Approved town PNG changed")
    w,h=cfg["size"]
    with Image.open(BytesIO(raw)) as f:
        world=f.convert("RGBA")
    need(world.size==(32*w,32*h),"Non-native town grid")
    blocks=[]
    flags=[]
    walk=set.union(set(),*(cells(rect) for rect in cfg["open_floor"]))
    for y in range(h):
        for x in range(w):
            blocks.append(world.crop((32*x,32*y,32*x+32,32*y+32)))
            flags.append((x,y) in walk)
    full=[t.tobytes() for t in blocks]
    named={"single_with_collision":len(set(zip(full,flags))),
           "single_visual_plus_masks":len(set(full))+2}
    bands={"vertical":[(0,0,16,32),(16,0,32,32)],
           "horizontal":[(0,0,32,16),(0,16,32,32)]}
    for name, boxes in bands.items():
        counts=[]
        for l,t,r,b in boxes:
            # Each crop is re-padded to its absolute position on a 32px tile;
            # no resizing and no altered artistic pixels.
            padded=set()
            for img in blocks:
                stamp=Image.new("RGBA",(32,32))
                stamp.paste(img.crop((l,t,r,b)),(l,t))
                padded.add(stamp.tobytes())
            counts.append(len(padded))
        named[name+"_two_layers_plus_masks"]=sum(counts)+2
    offsets=[(x,y,min(x+512,world.width),min(y+512,world.height))
             for y in range(0,world.height,512) for x in range(0,world.width,512)]
    frame=Image.new("RGBA",world.size)
    for x,y,r,b in offsets:
        chunk=BytesIO()
        world.crop((x,y,r,b)).save(chunk,format="PNG")
        chunk.seek(0)
        with Image.open(chunk) as px:
            frame.paste(px,(x,y))
    need(frame.tobytes()==world.tobytes(),"Texture chunks lost pixels")
    return {"tile_counts":named,"limit":1024,"pixel_exact_512px_chunks":offsets,
            "transparent_pixels":world.getchannel("A").getextrema()[0]<255}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("archive","stock","report"):
        p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args()
    raw=(a.archive/CONFIG[MAP]["art"]).read_bytes()
    pixels=tiles_report(raw)
    sections=scene_report(a.stock/"Data/Scripts.rxdata")
    report={"map":MAP,**pixels,"stock_scene_evidence":sections,"mounted":False,"engine_run":False}
    a.report.write_text(json.dumps(report,ensure_ascii=True,indent=2)+"\n")
    print("UNOVA_ACCUMULA_GRAPHICS_FEASIBILITY_STATIC_OK",json.dumps(pixels))
    # Limit the log; the JSON receipt retains the reviewed source evidence.
    for row in sections:
        excerpt="\n".join(f"{i}: {line}" for i,line in row["api_lines"])
        print(row["script"], row["sha256"],excerpt[:MAX_CONTEXT])
