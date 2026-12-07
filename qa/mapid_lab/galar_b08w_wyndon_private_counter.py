"""B08w: private, unbound Wyndon counter clone. Never emits runtime files."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import unittest

from PIL import Image

import galar_b08v_wyndon_counter_raw as raw
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import RubyData, check, dry_cells, loads, map_bytes, table_values
from stage import serialize

TILESET_TABLES=("@passages","@priorities","@terrain_tags")
ORIGINAL_WALL=542
COUNTER=0x80
AUTOTILES_END=384
TILES_PER_ROW=8
QA_MAX_ATLAS_HEIGHT=4096
UNBOUND=0
PRIVATE_NAME=b"BLUE_GALAR_QA_UNBOUND_WYNDON_COUNTER"


def table1(vals):
    return RubyData("Table",struct.pack("<5I",1,len(vals),1,1,len(vals))+
                    struct.pack(f"<{len(vals)}H",*vals))


def picture_box(tile):
    check(AUTOTILES_END<=tile<=0xffff,"tile index outside ordinary RMXP sheet")
    row,col=divmod(tile-AUTOTILES_END,TILES_PER_ROW)
    x,y=32*col,32*row
    return x,y,x+32,y+32


def next_unclaimed_private_tile(lengths,height):
    check(height>0 and height%32==0 and len(lengths)==3 and min(lengths)>ORIGINAL_WALL,
          "unsupported original private palette shape")
    beyond_sheet=AUTOTILES_END+(height//32)*TILES_PER_ROW
    highest=max(beyond_sheet,*lengths)
    # Never reuse any original tile number, even one that appears blank,
    # merely absent from the current map, or exists in only one table.
    idx=AUTOTILES_END+((highest-AUTOTILES_END+7)//8)*8
    check(idx<=0xffff and picture_box(idx)[3]<=QA_MAX_ATLAS_HEIGHT,
          "no detached append within index and QA atlas bounds; do not reuse an existing slot")
    return idx


def make_clone(cache):
    src=loads(raw.exact(cache,raw.TILES))[3]
    flags,priorities,tags,image=raw.palette(cache)
    before=(flags,priorities,tags)
    check(src.name=="RPG::Tileset" and src.attrs["@id"]==3 and src.attrs["@tileset_name"]==b"Interior general"
          and flags[ORIGINAL_WALL]==15 and raw.counter_alias(flags,priorities,tags,image,ORIGINAL_WALL) is None,
          "same authenticated B08v palette not available")
    heights=[]
    for k,vals in zip(TILESET_TABLES,before,strict=True):
        shape,existing=table_values(src.attrs[k])
        check(shape==(1,len(vals),1,1) and existing==vals,"unsupported palette Table shape")
        heights.append(len(vals))
    tile=next_unclaimed_private_tile(heights,image.height)
    box=picture_box(tile)
    dup=image.crop(picture_box(ORIGINAL_WALL))
    check(dup.getchannel("A").getbbox() is not None and box[1]>=image.height and tile>=max(heights),
          "new tile would overlap an original palette cell")
    extended=Image.new("RGBA",(image.width,box[3]))
    extended.paste(image,(0,0))
    extended.paste(dup,box[:2])
    check(extended.crop((0,0,image.width,image.height)).tobytes()==image.tobytes() and
          extended.crop(box).tobytes()==dup.tobytes() and
          extended.crop((0,image.height,image.width,extended.height)).getbbox()==
            (dup.getbbox()[0],box[1]-image.height+dup.getbbox()[1],
             dup.getbbox()[2],box[1]-image.height+dup.getbbox()[3]),
          "original atlas pixel or second appended patch changed")
    clone=deepcopy(src)
    clone.attrs["@id"]=UNBOUND
    clone.attrs["@tileset_name"]=PRIVATE_NAME
    for k,vals,increment in zip(TILESET_TABLES,before,(COUNTER,0,0),strict=True):
        clone.attrs[k]=table1((*vals,*([0]*(tile-len(vals))),vals[ORIGINAL_WALL]|increment))
    # Prove object and PNG roundtrip independently while never writing bytes to disk.
    candidate=loads(serialize(clone))
    mem=BytesIO()
    extended.save(mem,format="PNG")
    png=mem.getvalue()
    with Image.open(BytesIO(png)) as checkpng:
        check(checkpng.mode=="RGBA" and checkpng.size==extended.size and checkpng.tobytes()==extended.tobytes(),
              "private PNG did not round-trip")
    aft=[table_values(candidate.attrs[k])[1] for k in TILESET_TABLES]
    check(candidate==clone and
          all(candidate.attrs[key]==src.attrs[key] for key in src.attrs
              if key not in {*TILESET_TABLES,"@id","@tileset_name"}) and
          all(start==end[:len(start)] and not any(end[len(start):tile]) for start,end in zip(before,aft,strict=True)) and
          tuple(a[tile] for a in aft)==(143,priorities[ORIGINAL_WALL],tags[ORIGINAL_WALL]) and
          tuple(a[ORIGINAL_WALL] for a in aft)==(15,priorities[ORIGINAL_WALL],tags[ORIGINAL_WALL]),
          "stock tile, terrain, priority or unrelated original palette metadata changed")
    check(src.attrs["@id"]==3 and table_values(src.attrs["@passages"])[1][ORIGINAL_WALL]==15,
          "private clone touched donor")
    return tile,before,aft,image.size,extended.size,sha256(png).hexdigest()


def study(cache):
    baseline=raw.audit(cache)
    check(baseline["review_result"]=="coordinate_only_flag_rehearsal_needs_owner_integration",
          "B08v authority is no longer the exact single coordinate candidate")
    tile,before,aft,old_size,new_size,png_sha=make_clone(cache)
    w,h=raw.lobby.SIZE
    fields,dry,digest=raw.render.render(raw.lobby.layout(),(w,h),raw.lobby.indoor.ROLE,3)
    src=tuple(raw.lobby.indoor.ROLE[ch][0] for ch in fields.values())+(0,)*(2*w*h)
    index=raw.DESK[0]+raw.DESK[1]*w
    old=map_bytes(w,h,src,3)
    check(src[index]==ORIGINAL_WALL and sha256(old).hexdigest()==digest==raw.prior.FOYER_SHA,
          "wrong staged foyer or desk cell")
    edited=src[:index]+(tile,)+src[index+1:]
    detached=loads(map_bytes(w,h,edited,UNBOUND))
    orig=loads(old)
    after=table_values(detached.attrs["@data"])[1]
    check([i for i,(x,y) in enumerate(zip(src,after,strict=True)) if x!=y]==[index]
          and set(detached.attrs)==set(orig.attrs) and detached.attrs["@tileset_id"]==UNBOUND
          and all(v==orig.attrs[k] for k,v in detached.attrs.items() if k not in ("@data","@tileset_id"))
          and not detached.attrs["@events"] and not detached.attrs["@encounter_list"],
          "one private desk retile must not mount an index or perturb other geometry")
    stock_flags,clone_flags=before[0],aft[0]
    check(all(stock_flags[k]&15==clone_flags[j]&15 for k,j in zip(src,after,strict=True)),
          "collision mask changed")
    old_dry=dry_cells(w,h,src,stock_flags)
    new_dry=dry_cells(w,h,after,clone_flags)
    check(old_dry==new_dry==dry and set(raw.lobby.CAP.values()).isdisjoint(dry), "closed gates or reachable ground changed")
    distances=walk(raw.lobby.MARK["forecourt"],old_dry)
    check(distances==walk(raw.lobby.MARK["forecourt"],new_dry) and distances[raw.A]==16,"foyer distances changed")
    pre={p:stock_flags[src[p[0]+p[1]*w]] for p in fields}
    post={p:clone_flags[after[p[0]+p[1]*w]] for p in fields}
    check([p for p in post if post[p]!=pre[p]]==[raw.DESK] and
          {p for p,flags in post.items() if flags&COUNTER}=={raw.DESK},
          "0x80 must only exist at the one private desk square")
    contacts={(p,f) for p in dry for f in raw.DELTA if raw.action(p,f,post)}
    check(contacts=={(raw.A,8)} and raw.action(raw.A,8,post)=="counter"
          and raw.action(raw.A,8,post,target=(30,18)) is None
          and not any(raw.action(raw.A,8,post,trigger=t) for t in ("arrival","touch","autorun"))
          and raw.action(raw.A,8,post,front_action=True)=="front","private contact escaped single manual use")
    return {
      "marker":"MAPID_GALAR_B08W_PRIVATE_COUNTER_TILE_IN_MEMORY",
      "qa_private_tile_index":tile,"runtime_palette_index":None,"raw_stock_tile542":stock_flags[542],
      "raw_private_clone_tile":clone_flags[tile],"original_atlas_dimensions":old_size,
      "detached_atlas_dimensions":new_size,"in_memory_png_sha256":png_sha,"foyer_cells_retiled":1,
      "stock_tile_occurrences_remaining":sum(x==542 for x in after),"original_foyer_sha256":digest,
      "verified_dry_cells_unchanged":len(new_dry),"walk_to_counter_steps":16,"manual_counter_locations":1,
      "actor_event_transfer_save":False,"native":False,"installed":False,"map_id":None,"files_written":0,
    }


class Cases(unittest.TestCase):
    def test_private_index_precedes_no_observed_storage(self):
        self.assertEqual(next_unclaimed_private_tile([761,790,820],1536),824)
        self.assertEqual(next_unclaimed_private_tile([761,790,820],2048),896)
    def test_fail_closed_no_slot_reuse_at_limit(self):
        for dims,h in (([761,790,820],4096),([761,790,66000],2048),([761,790,820],57)):
            with self.subTest(dims=dims,h=h), self.assertRaises(ValueError):
                next_unclaimed_private_tile(dims,h)


if __name__=="__main__":
    cache=Path(sys.argv[1])
    print(json.dumps({**raw.prior.engine(cache),**study(cache)},sort_keys=True),flush=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cases))
    raise SystemExit(not result.wasSuccessful())
