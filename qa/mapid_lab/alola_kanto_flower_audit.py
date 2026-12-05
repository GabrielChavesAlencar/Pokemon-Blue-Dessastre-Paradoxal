"""Screen exact Kanto Outside tiles for Meadow; never approves visual identity."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

from PIL import Image

from alola_iki_stage import GRASS,HERE,PALETTE_HASHES,need,read
from registry import parse,validate
from server.ruby_marshal import loads,text

ID=6036
KEY="alola:usum:melemele_meadow"


def u16(raw,tile):
    at=20+2*tile
    need(0<=tile and at+2<=len(raw),"outside original Kanto Table")
    return struct.unpack_from("<H",raw,at)[0]


def footprint(colors):
    visible=sum(a>=192 for _,_,_,a in colors)
    yellow=sum(a>=192 and r>=150 and g>=110 and 0.65*r<=g<=1.15*r and
               b<=min(r,g)-55 for r,g,b,a in colors)
    return visible,yellow


def ownership():
    reg=parse((HERE/"extended_registry.json").read_bytes())
    rows=json.loads((HERE/"alola_lab_candidate.json").read_text(encoding="utf8"))["maps"]
    found=[r for r in rows if r["id"]==ID or r["key"]==KEY]
    need(validate(reg).get(ID)==KEY and reg["maps"][KEY]["state"]=="reserved" and
         len(found)==1 and (found[0]["id"],found[0]["key"],found[0]["state"])==
         (ID,KEY,"reference_only"),"prior Meadow reservation changed")


def usage(root,infos,slot,ids):
    """Only aggregate how many decor placements sit on neutral Kanto short grass."""
    observed,with_grass,map_counts=Counter(),Counter(),Counter()
    total=0
    for i in sorted(n for n in infos if type(n) is int and n>0):
        obj=loads(read(root,f"Data/Map{i:03}.rxdata")).attrs
        if obj["@tileset_id"]!=slot:
            continue
        total+=1
        raw=obj["@data"].data
        dims,w,h,z,n=struct.unpack_from("<5I",raw)
        need(dims==3 and z==3 and (w,h)==(obj["@width"],obj["@height"]) and n==w*h*z and
             len(raw)==20+2*n,"unexpected Kanto tile table")
        vals=struct.unpack_from(f"<{n}H",raw,20)
        plane=w*h
        used_on_map=set()
        for at in range(plane):
            ground,mid,top=vals[at],vals[at+plane],vals[at+2*plane]
            for tile in {t for t in (mid,top) if t in ids}:
                observed[tile]+=1
                if ground==GRASS and (mid==0 or top==0):
                    with_grass[tile]+=1
                    used_on_map.add(tile)
        map_counts.update(used_on_map)
    need(total>0,"no original Outside maps in authenticated source")
    return total,observed,with_grass,map_counts


def classify(root):
    ownership()
    original=loads(read(root,"Data/Map005.rxdata")).attrs
    infos=loads(read(root,"Data/MapInfos.rxdata"))
    slot=original["@tileset_id"]
    tilesets=loads(read(root,"Data/Tilesets.rxdata"))
    need(5 in infos and ID not in infos and type(slot) is int and 0<slot<len(tilesets),
         "missing original Kanto owner or Meadow already present")
    sheet=tilesets[slot].attrs
    need(text(sheet["@tileset_name"])=="Outside","unexpected original palette")
    art=read(root,"Graphics/Tilesets/Outside.png")
    for key,digest in PALETTE_HASHES.items():
        raw=art if key=="art" else sheet[key].data
        need(sha256(raw).hexdigest()==digest,"original source fingerprint mismatch")
    masks,priority,tags=(sheet[key].data for key in ("@passages","@priorities","@terrain_tags"))
    need(u16(tags,GRASS)==0 and u16(masks,GRASS)&15==0,"short grass not demonstrably neutral")
    with Image.open(BytesIO(art)) as png:
        img=png.convert("RGBA")
    w,h=img.size
    need(w==256 and h>0 and h%32==0,"unexpected Kanto sheet dimensions")
    neutral=0
    screen=[]
    for i in range(8*(h//32)):
        tile=384+i
        if u16(masks,tile)!=0 or u16(tags,tile)!=0:
            continue
        neutral+=1
        x,y=(i%8)*32,(i//8)*32
        visible,yellow=footprint(img.crop((x,y,x+32,y+32)).getdata())
        # Color heuristics only. Yellow wood, signs and masonry can pass this check.
        if 2<=yellow<=320 and 12<=visible<=960 and 3*yellow<=2*visible:
            screen.append({"tile":tile,"slot_col":i%8,"slot_row":i//8,"tag":0,"flags":0,
                           "priority":u16(priority,tile),"visible_pixels":visible,"yellow_pixels":yellow})
    total,n,grass,maps=usage(root,infos,slot,{r["tile"] for r in screen})
    for r in screen:
        tile=r["tile"]
        r.update(original_decor_uses=n[tile],single_decor_over_short_grass=grass[tile],
                 outside_maps_with_single_decor_over_grass=maps[tile])
    screen.sort(key=lambda r: (-r["outside_maps_with_single_decor_over_grass"],-r["single_decor_over_short_grass"],
                               -r["yellow_pixels"],r["tile"]))
    return {"reference_id":ID,"outside_slot":slot,"outside_tiles_examined":8*(h//32),
            "neutral_flags_and_terrain_tags":neutral,"outside_maps_examined":total,
            "color_candidates_total":len(screen),"numeric_candidates":screen[:12],
            "visual_identity_approved":False,"encounter_approved":False,"map_authored":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frlg",type=Path,required=True)
    arg=parser.parse_args()
    print("ALOLA_KANTO_FLOWER_NUMERIC_SCREEN_OK",json.dumps(classify(arg.frlg.resolve(strict=True)),sort_keys=True))


if __name__=="__main__":
    main()
