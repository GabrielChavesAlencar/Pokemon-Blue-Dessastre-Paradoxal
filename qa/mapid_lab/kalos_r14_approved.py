"""Validate approved R14 V1 terrain with the optional house still closed; do not mount events."""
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

W,H,MID=77,154,5123
CELLS="f2cb1163bd195d4fe5f66c722bd88c01be022b31beffe8a350a10a2e11666150"
KIT="f69c06766ac07791be2e2a968e14dc816a451acb1850088a298a2e925e618a85"
RGB="45265168508c4d2d349915c9d0f5235ff98d5128f084a9c4c1411f42cacc84e5"
PREVIEW="1ad4e41eb7e6a998a796f758eef9f6da255684fc992c0e20d2d1a1c3e643fb65"
GEOM="caf3f819abc40098050c0525069a9b2faa0c98ee305d81a09a9f687540e3af69"
OLD={"LUMIOSE_NORTE":([17,28],[17,27]),"LAVERRE_ENTRADA":([17,0],[17,1])}
FAR={"LUMIOSE_NORTE":(5097,[25,0],[25,1]),"LAVERRE_ENTRADA":(5076,[12,17],[12,16])}
GATE_S,START=(24,153),(24,152)
GATE_N,END=(24,0),(24,1)
APRON=(9,22)
ACTORS={(20,129),(36,66),(44,64),(34,29)}
WALK={"dirt","path","lawn","play","grass","tall","threshold","damp","woodland","house_apron"}

def sha(b):return sha256(b).hexdigest()

def exact(name,digest):
    p=Path(__file__)
    parts=sorted(p.parent.glob("r14-"+name+".part[0-9]"))
    need(parts,"missing exact fixture parts")
    packed=b"".join(f.read_bytes() for f in parts)
    raw=decompress(b64decode(packed.strip(),validate=True))
    need(sha(raw)==digest,"wrong approved R14 bytes")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r14-approved-") and not out.exists(),"isolated disposable QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source checkout")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_laverre_trail as g
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,g)),"wrong source imports")
    layouts=b.opening_layouts(laverre_trail_mode=True)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    entries={row["symbol"]:row for row in catalog["maps"]}
    ids={name:row["id"] for name,row in entries.items()}
    need(catalog["source"]==PIN and ids["R14"]==MID and entries["R14"]["geometry_sha256"]==GEOM,"R14 provenance differs")
    need(set(layouts["R14"]["links"])==set(OLD) and g.GATE==("LUMIOSE_NORTE","R14"),"unexpected old graph")
    for waypoint,shape in OLD.items():
        old,other=layouts["R14"]["links"][waypoint],layouts[waypoint]["links"]["R14"]
        need((old["trigger"],old["standing"])==shape and
             (ids[waypoint],other["trigger"],other["standing"])==FAR[waypoint],"old reciprocal port differs")
    need([(i,pos,name) for i,pos,name,_ in g.ACTIONS["R14"]]==[
      (3101,(16,22),"KALOS_R14_TRAIL_SIGN"),(3102,(15,16),"KALOS_R14_NASH"),
      (3103,(24,12),"KALOS_R14_ANINA"),(3104,(21,4),"KALOS_R14_HEX_GIFT")],"actor provenance differs")
    gate=b.event_page(warp=(MID,17,27,8),touch=True)
    g.gate(gate)
    need(gate.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosLaverreTrail.route_open?"],"Lumiose gate differs")

    plan=json.loads(exact("cells.json",CELLS))
    need((plan["map_geometry"],plan["draft"],plan["kit_entries"],plan["source"])==
         ([[MID,37,29],GEOM],[W,H],819,PIN),"wrong approved cells")
    records=plan["cells"]
    need(len(records)==W*H,"wrong tile count")
    layers=[[0]*(W*H) for _ in range(3)]
    walk=set(); house=set()
    for i,(x,y,kind,tile_ids) in enumerate(records):
        need((x,y)==(i%W,i//W) and 1<=len(tile_ids)<=2,"invalid ordered cell")
        if kind in WALK:walk.add((x,y))
        if kind=="house":house.add((x,y))
        for k,t in enumerate(tile_ids):layers[k][i]=t
    need({(x,y) for x,y in walk if x in (0,W-1) or y in (0,H-1)}=={GATE_S,GATE_N},"new boundary exit")
    closed=walk-ACTORS-{GATE_S,GATE_N}
    need(house and not house&walk and len(plan["draft_ponds"])==3 and len(plan["draft_grass"])==4,
         "optional house or pond/grass roles changed")
    need(travel(closed,START).get(END)==travel(closed,END).get(START)==189 and
         travel(closed,START).get(APRON)==183,"approved terrain distances differ")

    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    template,_=b.native_map(layouts["R14"],sheets[layouts["R14"]["kanto_map_role"]])
    slot0=template.attrs["@tileset_id"]
    orig=palette[slot0]
    raw=graphics["Graphics/Tilesets/"+orig.attrs["@tileset_name"].decode()+".png"]
    need(sha(raw)==ATLAS,"wrong Kanto role-5 outside palette")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    kit=Image.open(BytesIO(exact("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,3296),"invalid derived palette")
    sheet=Image.new("RGBA",(256,atlas.height+kit.height+32))
    sheet.paste(atlas);sheet.paste(kit,(0,atlas.height))
    sealed=384+(atlas.height+kit.height)//4
    texture=Image.new("RGBA",(W*32,H*32))
    visible={t for row in layers for t in row if t}
    need(all(384<=t<=5218 for t in visible),"unowned terrain tile")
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
    new=deepcopy(orig);slot=len(palette);graphic="QA_Kalos_R14_V1"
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
    (out/"Terrain5123.rxdata").write_bytes(map_blob)
    (out/"Tilesets.rxdata").write_bytes(pal_blob)
    sheet.save(out/f"{graphic}.png")
    print("KALOS_R14_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({"map":MID,"preview_sha256":PREVIEW,
      "owned_source_pairs":2,"dry_steps_each_way":189,"house_apron_steps":183,"house_sealed":True,
      "lumiose_guard_verified":True,"events_mounted":False,"native":False,"published":False},sort_keys=True))
