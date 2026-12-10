"""Verify a private school atlas from authenticated Kanto sources, in memory only."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct

from PIL import Image

import alola_trainers_school as yard
from alola_home_compile import FRLG_SLOT, SHA, SHEET, attr_table
from alola_school_building_composition import ATLAS_COLS, SIZE, TILE_ORIGIN, TILE_SIZE, compose
from alola_school_interior_plan import TILES, need
from server.ruby_marshal import RubyData, RubyObject, loads, text
from stage import serialize

FIELDS={"@passages":15,"@priorities":0,"@terrain_tags":0}
NAME=b"Alola_QA_6030_Outside_Interior"


def rgba(raw):
    with Image.open(BytesIO(raw)) as picture:
        need(picture.format=="PNG" and picture.width==ATLAS_COLS*TILE_SIZE and
             picture.height%TILE_SIZE==0,"unexpected authenticated PNG grid")
        return picture.convert("RGBA")


def box(tile):
    row,col=divmod(tile-TILE_ORIGIN,ATLAS_COLS)
    x,y=col*TILE_SIZE,row*TILE_SIZE
    return x,y,x+TILE_SIZE,y+TILE_SIZE


def extend_table(outside, inside, key, remap):
    original=attr_table(outside,key)
    stock=attr_table(inside,key)
    first=min(remap.values())
    limit=first+ATLAS_COLS
    need(len(original)<=first and max(remap)<len(stock),
        f"original tile index or interior table overlaps the private suffix: {key}")
    values=list(original)+[FIELDS[key]]*(limit-len(original))
    for old,new in remap.items():
        values[new]=stock[old]
    raw=struct.pack("<5I",1,limit,1,1,limit)+struct.pack(f"<{limit}H",*values)
    return RubyData("Table",raw)


def build(frlg,registry,reference,game=None,game_slot=None):
    origin_table=yard.read(frlg,"Data/Tilesets.rxdata")
    origin=loads(origin_table)
    inside=origin[FRLG_SLOT].attrs
    need(text(inside["@tileset_name"])==SHEET,"unexpected Kanto interior source slot")
    if game is None:
        game=frlg
        role=loads(yard.read(frlg,"Data/Map005.rxdata"))
        outside_id=role.attrs["@tileset_id"]
    else:
        outside_id=game_slot
    source_table=yard.read(game,"Data/Tilesets.rxdata")
    slots=loads(source_table)
    need(type(outside_id) is int and 0<outside_id<len(slots),"outside slot invalid")
    outside=slots[outside_id].attrs
    out_name=text(outside["@tileset_name"])
    old_pixels=yard.read(game,f"Graphics/Tilesets/{out_name}.png")
    room_pixels=yard.read(frlg,f"Graphics/Tilesets/{SHEET}.png")
    need(sha256(room_pixels).hexdigest()==SHA,"wrong Interior general image")
    ext=json.loads((reference/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    ext_layers,ext_walls=yard.geometry(ext)
    yard.audit_palette(game,slots,outside_id,ext,ext_layers,ext_walls)
    original,rooms=rgba(old_pixels),rgba(room_pixels)
    layers,manifest=compose(registry,reference,original.height)
    remap=manifest["atlas_suffix"]
    sheet=Image.new("RGBA",(original.width,original.height+TILE_SIZE))
    sheet.paste(original,(0,0))
    for src,dst in remap.items():
        area=box(src)
        need(area[3]<=rooms.height and box(dst)[1]==original.height,"tile not in declared image row")
        sheet.paste(rooms.crop(area),box(dst)[:2])
    serialized_png=BytesIO()
    sheet.save(serialized_png,format="PNG")
    decoded=rgba(serialized_png.getvalue())
    need(decoded.crop((0,0,original.width,original.height)).tobytes()==original.tobytes(),
        "Outside pixel prefix changed")
    for src,dst in remap.items():
        need(decoded.crop(box(dst)).tobytes()==rooms.crop(box(src)).tobytes(),
            "an interior tile changed during composition or serialization")
    for dst in range(min(remap.values())+len(remap),min(remap.values())+ATLAS_COLS):
        need(not any(decoded.crop(box(dst)).tobytes()),"unused suffix tile is not transparent")
    new_id=len(slots)
    entry=dict(outside)
    entry.update({"@id":new_id,"@name":NAME,"@tileset_name":NAME})
    for key in FIELDS:
        entry[key]=extend_table(outside,inside,key,remap)
    appended=RubyObject(slots[outside_id].name,entry)
    table_blob=serialize(list(slots)+[appended])
    checked=loads(table_blob)
    need(checked[:-1]==slots and checked[-1]==appended,"stock slots changed in private atlas serialization")
    for field in FIELDS:
        old=attr_table(outside,field)
        src=attr_table(inside,field)
        dst=attr_table(checked[-1].attrs,field)
        need(dst[:len(old)]==old and all(dst[t]==src[o] for o,t in remap.items()),
             f"collision metadata changed in {field}")
        for role,tile in TILES.items():
            expected=(0 if role=="." else 15) if field=="@passages" else 0
            actual=dst[remap[tile]] & 15 if field=="@passages" else dst[remap[tile]]
            need(actual==expected,f"wrong physical role for {role} / {field}")
    campus_blob=yard.map_bytes({"size":list(SIZE)},layers,new_id)
    campus=loads(campus_blob)
    need(campus.attrs["@tileset_id"]==new_id and campus.attrs["@events"]=={} and
        source_table==yard.read(game,"Data/Tilesets.rxdata") and
        origin_table==yard.read(frlg,"Data/Tilesets.rxdata"),
        "the original palette was modified or a school port opened")
    report={"marker":"ALOLA_PRIMARY_SCHOOL_PRIVATE_ATLAS_OK","width":decoded.width,
        "outside_px_height":original.height,"private_px_height":decoded.height,
        "interior_pixels_checked":len(remap)*TILE_SIZE*TILE_SIZE,
        "stock_slots_preserved":len(slots),"private_slot":new_id,
        "map_owner":6030,"new_map_ids":0,"runtime_ports":0,
        "native":False,"installed":False,"private_png_sha256":sha256(serialized_png.getvalue()).hexdigest()}
    return campus_blob, table_blob, serialized_png.getvalue(), layers, report


def render(layers, png):
    """Render the full sealed study from the exact atlas and verified matrix."""
    sheet=rgba(png)
    w,h=SIZE
    output=Image.new("RGBA",(w*TILE_SIZE,h*TILE_SIZE))
    pixels={}
    for layer in layers:
        for i,tile in enumerate(layer):
            if not tile:
                continue
            need(tile>=TILE_ORIGIN and box(tile)[3]<=sheet.height,"invalid render cell")
            if tile not in pixels:
                pixels[tile]=sheet.crop(box(tile))
            output.alpha_composite(pixels[tile],((i%w)*TILE_SIZE,(i//w)*TILE_SIZE))
    data=BytesIO()
    output.save(data,format="PNG")
    return data.getvalue()


def prove(frlg,registry,reference):
    return build(frlg,registry,reference)[-1]


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--registry",type=Path,required=True)
    ap.add_argument("--reference",type=Path,required=True)
    ap.add_argument("--frlg",type=Path,required=True)
    ns=ap.parse_args()
    print(json.dumps(prove(ns.frlg.resolve(strict=True),json.loads(ns.registry.read_text(encoding="utf8")),
         ns.reference),sort_keys=True))
