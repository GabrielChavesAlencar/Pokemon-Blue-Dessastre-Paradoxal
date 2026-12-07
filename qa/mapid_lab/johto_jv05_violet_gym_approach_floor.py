"""Large visible floor approach in the existing project-authored Violet Gym preview."""
from __future__ import annotations
from hashlib import sha1, sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/regions")]
from build_johto_violet_stage11 import read_json, validate_contract, room_grid, table_values, passage_grid
from server.ruby_marshal import RubyData, RubyObject, loads, text
from qa.unified_campaign import johto_violet_gym as native_qa

W, H, D = 20, 16, 3
N = W*H
FRAME, INSET = 1066, 1104  # already in the independently reviewed exact Inside sheet
DEC = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
INSIDE_SHA = "cee6ae0ac8a852a0092a6f4107c92e406ff9a2001679739c7fe2210d1906c333"
PAL_BLOB = "15ecd8990c28b95835d3dbb9a0e62eb25a0dd8cc"
PATCH = {(x,y): (FRAME if x in (7,12) or y in (7,11) else INSET)
         for y in range(7,12) for x in range(7,13)}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def checksum(data):
    return sha256(data).hexdigest()


def native_grid(proposal, slot, tables):
    # This is a traversal probe of the actual stage11 grid, not a generated
    # stand-in for a missing map or an assertion about packaged events.
    map_ = RubyObject("RPG::Map", {"@width":W, "@height":H, "@tileset_id":slot,
                                  "@data":RubyData("Table",proposal)})
    grid, connected = passage_grid(map_, tables)
    return tuple(grid(x, y) for y in range(H) for x in range(W)), connected((native_qa.ENTRY,native_qa.EXIT,native_qa.LEADER,native_qa.WAYPOINT))


def proof(native):
    spec_path = ROOT / "data/regions/johto-stage11-violet.json"
    spec_raw = spec_path.read_bytes()
    plan = read_json(spec_path)
    validate_contract(plan)
    gym = [r for r in plan["interiors"] if r.get("symbol") == native_qa.SYMBOL]
    require(len(gym) == 1 and (gym[0]["kind"], gym[0]["width"], gym[0]["height"]) == ("gym",W,H),
            "not the existing authored Violet stage11 design")
    native_qa.stage11(ROOT)
    protected = {native_qa.ENTRY,native_qa.EXIT,native_qa.LEADER,native_qa.WAYPOINT}
    protected.update((r["x"],r["y"]) for r in plan["warps"] if r["source"] == native_qa.SYMBOL)
    protected.update(tuple(r["arrival"]) for r in plan["warps"] if r["target"] == native_qa.SYMBOL)
    protected.update((r["x"],r["y"]) for r in plan["npcs"] if r["source"] == native_qa.SYMBOL)
    require(not protected & PATCH.keys(), "floor approach overlaps an original door, arrival or Falkner")
    atlas = (native/"Graphics/Tilesets/Inside.png").read_bytes()
    p = (native/"Data/Tilesets.rxdata").read_bytes()
    require(checksum(atlas)==INSIDE_SHA and sha1(b"blob "+str(len(p)).encode()+b"\0"+p).hexdigest()==PAL_BLOB,
            "exact official Decades Inside atlas/behavior table bytes do not match existing pins")
    palette = loads(p)
    matches = [i for i, p in enumerate(palette) if isinstance(p,RubyObject) and
               p.name=="RPG::Tileset" and text(p.attrs["@tileset_name"])=="Inside"]
    require(len(matches)==1 and palette[matches[0]].attrs["@id"]==matches[0], "ambiguous native Inside")
    slot = matches[0]
    sig = tuple(zip(*(table_values(palette[slot].attrs[k].data, dimension=1)[1] for k in
                      ("@passages", "@priorities", "@terrain_tags")), strict=True))
    original = room_grid("gym", tuple(v[0] for v in sig), W,H)  # actual existing Stage11 producer
    size, ids = table_values(original, dimension=3)
    require(size==(W,H,D), "original Violet shape differs")
    edited=list(ids)
    for (x,y),new in PATCH.items():
        i=y*W+x
        require(ids[i] in (1088,1089) and ids[i+N]==ids[i+2*N]==0 and
                sig[ids[i]]==sig[new]==(0,0,0),"not the authored dry checker floor or equivalent behavior")
        edited[i]=new
    data=struct.pack("<5I",3,W,H,D,len(edited))+struct.pack(f"<{len(edited)}H",*edited)
    native_shape, after = table_values(data,dimension=3)
    require(native_shape==size and all(sig[a]==sig[b] for a,b in zip(ids,after,strict=True)) and
            {i for i,(a,b) in enumerate(zip(ids,after,strict=True)) if a!=b} ==
            {y*W+x for x,y in PATCH}, "the candidate changed a behavior or an out-of-plan tile")
    before_walk, before_reach=native_grid(original,slot,palette)
    after_walk, after_reach=native_grid(data,slot,palette)
    require(before_walk==after_walk and before_reach==after_reach and before_reach>=100 and
            spec_path.read_bytes()==spec_raw,"reachable cells or authored event/transfer specification changed")
    with Image.open(BytesIO(atlas)) as asset:
        require(asset.format=="PNG" and asset.size==(256,618*32),"not the exact RGSS Inside geometry")
        art=asset.convert("RGBA")
    # The crop covers the entire flooring proposal, its original border and
    # the wall-free corridor, and is decoded directly from the real atlas.
    x0,y0,x1,y1=6,6,14,13
    def chip(t):
        row,col=divmod(t-384,8)
        return art.crop((col*32,row*32,(col+1)*32,(row+1)*32))
    def render(tiles):
        frame=Image.new("RGBA",((x1-x0)*32,(y1-y0)*32))
        for y in range(y0,y1):
            for x in range(x0,x1):
                for z in range(D):
                    t=tiles[y*W+x+z*N]
                    if t:
                        require(t>=384,"crop contains an autotile, not a transparent standard tile")
                        frame.alpha_composite(chip(t),((x-x0)*32,(y-y0)*32))
        return frame
    before,after_img=render(ids),render(after)
    counts={}
    for py in range(before.height):
        for px in range(before.width):
            if before.getpixel((px,py))!=after_img.getpixel((px,py)):
                pt=(x0+px//32,y0+py//32)
                counts[pt]=counts.get(pt,0)+1
    require(counts.keys()==PATCH.keys() and min(counts.values())>=96
            and before.getchannel("A").tobytes()==after_img.getchannel("A").tobytes()
            and chip(INSET).tobytes()!=chip(FRAME).tobytes(),
            "rendered difference is not an opaque two-material approach")
    side=Image.new("RGBA",(before.width*2,before.height))
    side.paste(before,(0,0));side.paste(after_img,(before.width,0))
    out=BytesIO();side.save(out,format="PNG")
    return {"place":"Violet Gym","design":"original Blue Stage11 preview; not official HGSS layout",
            "room_reference_without_mapid_claim":gym[0]["id"],"approach_shape":[6,5],
            "ground_tiles_changed":len(PATCH),"protected_positions":len(protected),
            "reachable_tiles_before":before_reach,"reachable_tiles_after":after_reach,
            "tile_behavior":[0,0,0],"from_tiles":sorted({ids[y*W+x] for x,y in PATCH}),
            "frame_tile":FRAME,"inset_tile":INSET,"visible_pixels_changed":sum(counts.values()),
            "before_traversal_source_sha256":checksum(original),"candidate_tile_grid_sha256":checksum(data),
            "side_by_side_render_size":list(side.size),"side_by_side_render_sha256":checksum(out.getvalue()),
            "input_atlas_sha256":INSIDE_SHA,"input_palette_git_blob":PAL_BLOB,
            "installed_maps_changed":0,"events_authored_or_changed":0,"engine_run":False,
            "renderer_artifact_uploaded":False}


if __name__=="__main__":
    path=Path(sys.argv[1]).resolve(strict=True)
    run=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv05-violet-gym-approach-floor" and
            path.is_relative_to(run) and path!=run,"exact hosted QA input directory required")
    print("JOHTO_JV05_VIOLET_GYM_APPROACH_VISUAL_SOURCE_OK "+json.dumps(proof(path),sort_keys=True),flush=True)
