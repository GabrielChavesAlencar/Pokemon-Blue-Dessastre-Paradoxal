"""Private Accumula QA raster + independent collision; do not execute an engine."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import zlib

from PIL import Image
from mount_unova_open_seven_static import run, CONFIG
from mount_unova_r01_v5 import need
from unova_accumula_graphics_source import scene_report, tiles_report
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MAP=4005
SCRIPT=Path(__file__).with_suffix(".rb")
STOCK_SCENE_SHA="395a69d941c88c5e3965f69ca5c5db8e11190687981a5f322559bfe6a66d139c"

def stage_script(stock, out, source=None):
    evidence=scene_report(stock)
    scene,=[s for s in evidence if s["script"]=="Spriteset_Map" and s["sha256"]==STOCK_SCENE_SHA]
    api="\n".join(x for _,x in scene["api_lines"])
    for token in ("def self.viewport","def initialize(map = nil)","def update","def dispose",
                  "(@map.display_x / Game_Map::X_SUBPIXELS).round",
                  "(@map.display_y / Game_Map::Y_SUBPIXELS).round"):
        need(token in api,"Pinned camera contract drifted")
    original=stock.read_bytes()
    reader=Marshal(original)
    rows=reader.read()
    need(reader.i==len(original),"Script archive trailing data")
    indexes=[i for i,r in enumerate(rows) if bytes(r[1])==b"Main"]
    need(len(indexes)==1,"Unexpected stock Main structure")
    idx=indexes[0]
    row=[max(r[0] for r in rows)+1,RubyString(b"Unova approved Accumula raster QA"),
         RubyString(zlib.compress(SCRIPT.read_bytes() if source is None else source))]
    compiled=b"\x04\x08"+dump(rows[:idx]+[row]+rows[idx:])
    check=Marshal(compiled)
    actual=check.read()
    need(check.i==len(compiled) and actual[idx]==row and actual[:idx]+actual[idx+1:]==rows,
         "QA script insertion changed unrelated scripts")
    out.write_bytes(compiled)

def build(stock, work, archive):
    chunks=[]
    def render_layers(raw,walk,w,h):
        need(w==36 and h==34 and sha256(raw).hexdigest()==CONFIG[MAP]["sha"],
             "Unexpected approved Accumula art")
        proof=tiles_report(raw)
        need(proof["tile_counts"]["single_with_collision"]==1161,"Approved atlas signature changed")
        with Image.open(BytesIO(raw)) as source:
            image=source.convert("RGBA")
        out_img=Image.new("RGBA",(256,32))
        out=BytesIO()
        out_img.save(out,format="PNG")
        rebuilt=Image.new("RGBA",image.size)
        for x,y,r,b in proof["pixel_exact_512px_chunks"]:
            buf=BytesIO()
            image.crop((x,y,r,b)).save(buf,format="PNG")
            data=buf.getvalue()
            with Image.open(BytesIO(data)) as px:
                rebuilt.paste(px,(x,y))
            chunks.append((data,[x,y,r,b]))
        need(rebuilt.tobytes()==image.tobytes() and len(chunks)==9,"Raster pages drifted")
        return [385 if (x,y) in walk else 384 for y in range(h) for x in range(w)],[15]*385+[0],out.getvalue()
    run(stock,work,archive,[4002,4005],renderers={MAP:render_layers})
    overlay=work/"opening-overlay"
    folder=overlay/"Graphics/Pictures/UnovaAccumulaQA"
    folder.mkdir(parents=True)
    for i,(p,_) in enumerate(chunks):
        (folder/f"{i:03d}.png").write_bytes(p)
    stage_script(stock/"Data/Scripts.rxdata",overlay/"Data/Scripts.rxdata")
    receipt=json.loads((work/"seven-receipt.json").read_bytes())
    receipt.update({"accumula_raster_candidate":True,
        "approved_png":CONFIG[MAP]["sha"],"chunks":[{"bounds":rect,"sha256":sha256(data).hexdigest()} for data,rect in chunks],
        "scene_source_sha256":STOCK_SCENE_SHA,"graphical_alignment_verified_in_game":False,
        "accumula_n_and_plasma_campaign_events_not_rebound":True})
    (work/"accumula-raster-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print("UNOVA_ACCUMULA_PIXEL_EXACT_RASTER_STATIC_OK",len(chunks),receipt["mounts"],len(receipt["links"]))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("stock","work","archive"):
        p.add_argument("--"+arg,required=True,type=Path)
    a=p.parse_args()
    build(a.stock,a.work,a.archive)
