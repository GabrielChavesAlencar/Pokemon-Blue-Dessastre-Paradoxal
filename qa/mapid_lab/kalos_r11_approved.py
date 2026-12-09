"""Validate approved R11 V1 terrain with Reflection Cave still sealed; do not mount events."""
from base64 import b64decode
from copy import deepcopy
from gzip import decompress
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image
from qa.mapid_lab.kalos_r06_approved import need, PIN, ATLAS
from qa.mapid_lab.kalos_r02_authored_kanto import encode, table, travel
from qa.mapid_lab.kalos_r03_approved import resize_table

W,H,MID=83,48,5118
CELLS="05256d549a76c47c18f009ca70f330adc79b45b0c3731b3be64777d02f17a17a"
KIT="0104507efe632b893f36369b4de4f8f92ca79ab0927b7f4bbc82f1ffeea2fd0f"
RGB="5b3cb527f2685b5c53f5d3e54d13aa6b53085008d531fb5a4dd1ce1b7f4d98f0"
PREVIEW="cd61aba3020f8197a1346cdc60bdbe8b69d29840bd7d3cde68d9cde77f4070a0"
GEOM="669d9b3cdc622fb4cd361748976929343fc1d815fbe539df640bf6f675497af8"
OLD=([0,14],[1,14])
FAR=(5055,[32,12],[31,12])
GATE,START=(0,25),(1,25)
CAVE,APRON,UPPER_RIM,LANDING=(37,16),(37,17),(69,9),(66,24)
ACTORS={(18,32),(29,39),(30,21)}
WALK={"grass","tall","road","plaza","stair","threshold","flowers"}

def sha(b):return sha256(b).hexdigest()

def exact(name,digest):
    p=Path(__file__)
    packed=(b"".join(p.with_name(f"r11-{name}.part{i}").read_bytes() for i in range(2))
            if name.endswith(".png") else p.with_name("r11-"+name+".b64").read_bytes())
    raw=decompress(b64decode(packed.strip(),validate=True))
    need(sha(raw)==digest,"wrong approved R11 bytes")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r11-approved-") and not out.exists(),"isolated disposable QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source checkout")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_geosenge as g
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,g)),"wrong source imports")
    layouts=b.opening_layouts(geosenge=True)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    entries={row["symbol"]:row for row in catalog["maps"]}
    ids={name:row["id"] for name,row in entries.items()}
    need(catalog["source"]==PIN and ids["R11"]==MID and entries["R11"]["geometry_sha256"]==GEOM,"R11 provenance differs")
    need(set(layouts["R11"]["links"])=={"GEOSENGE"} and
         g.GATES["GEOSENGE","R11"][0]=="r11","unexpected old graph")
    old,other=layouts["R11"]["links"]["GEOSENGE"],layouts["GEOSENGE"]["links"]["R11"]
    need((old["trigger"],old["standing"])==OLD and
         (ids["GEOSENGE"],other["trigger"],other["standing"])==FAR,"old reciprocal port differs")
    need([(i,pos,name) for i,pos,name,_ in g.NPCS["R11"]]==[
      (1301,(9,12),"KALOS_R11_EMANUEL"),(1302,(18,8),"KALOS_R11_GERARDINE"),
      (1303,(24,9),"KALOS_R11_CAVE_SIGN")],"actor provenance differs")
    gate=b.event_page(warp=(MID,*OLD[1],6),touch=True)
    g.gate(gate,"r11")
    need(gate.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosGeosenge.r11_open?"],"Korrina gate differs")

    plan=json.loads(exact("cells.json",CELLS))
    need((plan["map_id"],plan["dimensions"],plan["base_geometry_sha256"],plan["kit_entries"])==
         (MID,[W,H],GEOM,207) and plan["source_commit"]==PIN,"wrong approved cells")
    records=plan["cells"]
    need(len(records)==W*H,"wrong tile count")
    layers=[[0]*(W*H) for _ in range(3)]
    walk=set()
    for i,(x,y,kind,height,tile_ids) in enumerate(records):
        need((x,y)==(i%W,i//W) and type(height) is int and 1<=len(tile_ids)<=2,"invalid ordered cell")
        if kind in WALK:walk.add((x,y))
        for k,t in enumerate(tile_ids):layers[k][i]=t
    need({(x,y) for x,y in walk if x in (0,W-1) or y in (0,H-1)}=={GATE},"new edge exit")
    closed=walk-ACTORS-{GATE}
    need(not {CAVE,UPPER_RIM}&walk,"visually depicted frontier is walkable")
    reach=travel(closed,START)
    need(reach.get(APRON)==travel(closed,APRON).get(START)==44 and reach.get(LANDING)==80,
         "approved terrain distances differ")

    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    template,_=b.native_map(layouts["R11"],sheets[layouts["R11"]["kanto_map_role"]])
    slot0=template.attrs["@tileset_id"]
    orig=palette[slot0]
    raw=graphics["Graphics/Tilesets/"+orig.attrs["@tileset_name"].decode()+".png"]
    need(sha(raw)==ATLAS,"wrong Kanto role-5 outside palette")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    kit=Image.open(BytesIO(exact("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,832),"invalid derived palette")
    sheet=Image.new("RGBA",(256,atlas.height+kit.height+32))
    sheet.paste(atlas);sheet.paste(kit,(0,atlas.height))
    sealed=384+(atlas.height+kit.height)//4
    texture=Image.new("RGBA",(W*32,H*32))
    visible={t for row in layers for t in row if t}
    need(all(384<=t<=4606 for t in visible),"unowned terrain tile")
    cache={}
    for i,stack in enumerate(zip(*layers)):
        for t in stack:
            if not t:continue
            if t not in cache:
                row,col=divmod(t-384,8)
                cache[t]=sheet.crop((col*32,row*32,col*32+32,row*32+32))
                need(cache[t].getbbox(),"empty rendered ID")
            texture.alpha_composite(cache[t],(32*(i%W),32*(i//W)))
    need(sha(texture.convert("RGB").tobytes())==RGB,"map does not reproduce the approved V1")
    new=deepcopy(orig);slot=len(palette);graphic="QA_Kalos_R11_V1"
    new.attrs.update({"@id":slot,"@name":b"Kalos Rota 9 V1 QA","@tileset_name":graphic.encode()})
    masks=resize_table(new,"@passages",sealed+8,{t:15 if t==sealed else 0 for t in visible|{sealed}})
    resize_table(new,"@priorities",sealed+8,dict.fromkeys(visible|{sealed},0))
    resize_table(new,"@terrain_tags",sealed+8,dict.fromkeys(visible|{sealed},0))
    obj=deepcopy(template)
    obj.attrs.update({"@width":W,"@height":H,"@tileset_id":slot})
    need(not obj.attrs["@events"] and not obj.attrs["@encounter_list"],"detached terrain only")
    layers[2]=[0 if (i%W,i//W) in closed else sealed for i in range(W*H)]
    need({(i%W,i//W) for i,s in enumerate(zip(*layers)) if all(not (masks[t]&15) for t in s if t)}==closed,
         "texture admits a dry bypass")
    encode(obj.attrs["@data"],(3,W,H,3),(t for row in layers for t in row))
    map_blob=b.serialize(obj,b.EVENT_CLASSES)
    pal_blob=b.serialize([*palette,new])
    readback=b.loads(map_blob)
    need(readback==obj and table(readback.attrs["@data"])[0]==(3,W,H,3) and b.loads(pal_blob)==[*palette,new],"Marshal roundtrip failed")
    out.mkdir()
    (out/"Terrain5118.rxdata").write_bytes(map_blob)
    (out/"Tilesets.rxdata").write_bytes(pal_blob)
    sheet.save(out/f"{graphic}.png")
    print("KALOS_R11_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({"map":MID,"preview_sha256":PREVIEW,
      "owned_source_pairs":1,"dry_steps_to_apron":44,"dry_steps_to_stair_landing":80,
      "reflection_cave_sealed":True,"geosenge_korrina_guard_verified":True,"events_mounted":False,
      "native":False,"published":False},sort_keys=True))
