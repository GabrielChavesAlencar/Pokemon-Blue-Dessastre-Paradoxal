"""Precompile approved artwork to candidate 32px atlases, never gameplay."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image
from unova_batch_assembly_inputs import ART, build

TILE = 32
COLS = 8
MAX_ROWS = 128
GROUPS = {
    "routes": "lotes-iniciais", "exteriors": "lotes-iniciais",
    "interiors-initial-27": "lotes-iniciais", "interiors_later": "interiores-lote-47-v1",
}

def compile_art(source, expected, target):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Source changed after visual inventory")
    with Image.open(source) as f:
        art = f.convert("RGBA")
    w,h = art.size
    if w%TILE or h%TILE:
        return {"status":"requires_grid_review","size_px":[w,h]}
    by_tile = {}
    tiles = []
    layer = []
    for y in range(0,h,TILE):
        for x in range(0,w,TILE):
            tile = art.crop((x,y,x+TILE,y+TILE))
            key = tile.tobytes()
            if key not in by_tile:
                by_tile[key] = len(tiles)
                tiles.append(tile)
            layer.append(by_tile[key])
    rows = (len(tiles)+COLS-1)//COLS
    if rows>MAX_ROWS:
        return {"status":"requires_atlas_plan","tiles":len(tiles),"atlas_height_px":rows*TILE}
    board = Image.new("RGBA",(COLS*TILE,rows*TILE))
    for i,t in enumerate(tiles):
        board.paste(t,(i%COLS*TILE,i//COLS*TILE))
    target.mkdir(parents=True, exist_ok=False)
    path = target/"atlas.png"
    board.save(path)
    reconstructed = Image.new("RGBA",art.size)
    with Image.open(path) as atlas:
        for i,t in enumerate(layer):
            sx,sy = t%COLS*TILE,t//COLS*TILE
            reconstructed.paste(atlas.crop((sx,sy,sx+TILE,sy+TILE)),
                                (i%(w//TILE)*TILE,i//(w//TILE)*TILE))
    if reconstructed.tobytes() != art.tobytes():
        raise ValueError("Atlas round trip is not pixel-identical")
    info = {"status":"art_atlas_ready_not_mounted","atlas_sha256":sha256(path.read_bytes()).hexdigest(),
            "approved_png_sha256":expected,"tile_grid":[w//TILE,h//TILE],"visual_tile_count":len(tiles),
            "contains_no_collision_events_or_mapid":True}
    (target/"visual-layer.json").write_text(json.dumps({**info,"tile_indices":layer},separators=(",",":"))+"\n")
    return info

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive-checkout",type=Path,required=True)
    p.add_argument("--group",choices=GROUPS,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    left = a.archive_checkout/ART/GROUPS[a.group]
    units = [u for u in build(a.archive_checkout)["units"] if u["group"]==a.group]
    a.out.mkdir()
    rows=[]
    for u in units:
        results=[compile_art(left/f["file"],f["sha256"],a.out/u["slug"]/str(i))
                 for i,f in enumerate(u["files"],1)]
        status="art_atlas_ready_not_mounted" if all(f["status"]=="art_atlas_ready_not_mounted" for f in results) else "review_required"
        rows.append({"slug":u["slug"],"name":u["name"],"status":status,"sectors":results})
    counts=dict(Counter(u["status"] for u in rows))
    (a.out/"receipt.json").write_text(json.dumps({"group":a.group,"counts":counts,
            "assembled_game_maps":0,"tested_in_engine":0,"units":rows},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("UNOVA_BATCH_AUTHENTIC_ATLAS_STATIC_OK",a.group,counts)

if __name__=="__main__":
    main()
