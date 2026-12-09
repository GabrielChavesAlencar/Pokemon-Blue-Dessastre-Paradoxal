"""Validate approved R15 V1 terrain with both phase-dependent frontiers sealed; do not mount events."""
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

W,H,MID=81,54,5124
CELLS="6d5966f71dd2eabee9e44f92f63c802ce2cf0ceafc47dcf0bb771207bdd66f8e"
KIT="363a6749bfa1bad7fbb32d0c94115be3494714d68e0dcfc2eddd4f95f0dc587f"
RGB="124bacfc10a1ff8acc5feffe03494b0f8e81f9d44b4903011056522955158ef9"
PREVIEW="029c5fed01ac4e57bc0234fdb16a4754c10eb9a9b85302e552189c6908d6ea1b"
GEOM="33137b6a08f4f70fd4b1320f4c519bde234dbb5168e84ed287b3d99d04617c04"
MID_IDS={"LAVERRE_CENTRO":5074,"R16":5125,"LOST_HOTEL_NORTE":5094,"DENDEMILLE":5046}
GATE_W,START=(0,9),(1,9)
GATE_E,END=(80,43),(79,43)
GATE_S,R16=(73,53),(73,52)
STAIR,APRON=(73,29),(73,30)
ACTORS={(8,10),(24,17),(77,41),(70,33)}
WALK={"grass","tall","dirt","path","leaf","court","bridge","threshold","damp"}

def sha(b):return sha256(b).hexdigest()

def exact(name,digest):
    p=Path(__file__)
    parts=sorted(p.parent.glob("r15-"+name+".part[0-9]"))
    need(parts,"missing exact fixture parts")
    packed=b"".join(f.read_bytes() for f in parts)
    raw=decompress(b64decode(packed.strip(),validate=True))
    need(sha(raw)==digest,"wrong approved R15 bytes")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r15-approved-") and not out.exists(),"isolated disposable QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source checkout")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_autumn_routes as a
    import kalos_lost_hotel as h
    import kalos_dendemille as d
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,a,h,d)),"wrong source imports")
    early=b.opening_layouts(autumn_routes_mode=True)
    hotel=b.opening_layouts(lost_hotel_mode=True)
    town=b.opening_layouts(dendemille_mode=True)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    entries={row["symbol"]:row for row in catalog["maps"]}
    ids={name:row["id"] for name,row in entries.items()}
    need(catalog["source"]==PIN and ids["R15"]==MID and entries["R15"]["geometry_sha256"]==GEOM and
         all(ids[name]==mid for name,mid in MID_IDS.items()),"R15 provenance differs")
    need(set(early["R15"]["links"])=={"LAVERRE_CENTRO","R16"} and "DENDEMILLE" not in hotel["R15"]["links"] and
         "LOST_HOTEL_SUL" not in town["R15"]["links"] and ids["LOST_HOTEL_SUL"]==5095,
         "older frontier, side or Hotel identity differs")

    plan=json.loads(exact("cells.json",CELLS))
    need((plan["map_geometry"],plan["draft"],plan["source"],plan["transfers_applied"])==
         ([MID,[37,27],GEOM],[W,H],PIN,False),"wrong approved cells")
    for waypoint,(before,_after,neighbor,_role) in plan["old_and_proposed_ports"].items():
        ld=early if waypoint in ("LAVERRE_CENTRO","R16") else hotel if waypoint=="LOST_HOTEL_NORTE" else town
        first,back=ld["R15"]["links"][waypoint],ld[waypoint]["links"]["R15"]
        need([first["trigger"],first["standing"]]==before[:2] and [ids[waypoint],back["trigger"],back["standing"]]==neighbor[:3],
             "reciprocal source shape differs: "+waypoint)
    for dst,fn,check in ((MID,a.gate,b"BlueKalosAutumnRoutes.open?"),
                         (5094,lambda page:h.gate(page,"hotel"),b"BlueKalosLostHotel.hotel_open?"),
                         (5046,d.gate,b"BlueKalosDendemille.open?")):
        page=b.event_page(warp=(dst,1,1,8),touch=True)
        fn(page)
        need(page.attrs["@list"][0].attrs["@parameters"]==[12,check],"source stage gate differs")
    records=plan["cells"]
    need(len(records)==W*H,"wrong tile count")
    layers=[[0]*(W*H) for _ in range(3)]
    walk=set()
    for i,(x,y,kind,tile_ids) in enumerate(records):
        need((x,y)==(i%W,i//W) and 1<=len(tile_ids)<=2,"invalid ordered cell")
        if kind in WALK:walk.add((x,y))
        for k,t in enumerate(tile_ids):layers[k][i]=t
    need({(x,y) for x,y in walk if x in (0,W-1) or y in (0,H-1)}=={GATE_W,GATE_E,GATE_S},"new boundary exit")
    closed=walk-ACTORS-{GATE_W,GATE_E,GATE_S}
    need(STAIR not in walk and len(plan["water_masks"])==2 and len(plan["tree_stamps"])==37,"hotel or rivers differ")
    reach=travel(closed,START)
    need(reach.get(END)==travel(closed,END).get(START)==112 and reach.get(R16)==115 and reach.get(APRON)==97,
         "approved terrain distances differ")
    for x0,y0,x1,y1 in plan["rail_free_bridge_mask"]:
        removed={(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)}
        need(END not in travel(closed-removed,START),"walkable river bypass")

    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    template,_=b.native_map(layouts["R15"],sheets[layouts["R15"]["kanto_map_role"]])
    slot0=template.attrs["@tileset_id"]
    orig=palette[slot0]
    raw=graphics["Graphics/Tilesets/"+orig.attrs["@tileset_name"].decode()+".png"]
    need(sha(raw)==ATLAS,"wrong Kanto role-5 outside palette")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    kit=Image.open(BytesIO(exact("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,1600),"invalid derived palette")
    sheet=Image.new("RGBA",(256,atlas.height+kit.height+32))
    sheet.paste(atlas);sheet.paste(kit,(0,atlas.height))
    sealed=384+(atlas.height+kit.height)//4
    texture=Image.new("RGBA",(W*32,H*32))
    visible={t for row in layers for t in row if t}
    need(all(384<=t<=4799 for t in visible),"unowned terrain tile")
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
    new=deepcopy(orig);slot=len(palette);graphic="QA_Kalos_R15_V1"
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
    (out/"Terrain5124.rxdata").write_bytes(map_blob)
    (out/"Tilesets.rxdata").write_bytes(pal_blob)
    sheet.save(out/f"{graphic}.png")
    print("KALOS_R15_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({"map":MID,"preview_sha256":PREVIEW,
      "owned_source_pairs":4,"dry_steps_to_dendemille":112,"dry_steps_to_r16":115,"hotel_apron_steps":97,
      "both_bridges_required":True,"hotel_north_visual_closed":True,
      "existing_return_5125_to_5124_unchanged":True,"events_mounted":False,"native":False,"published":False},sort_keys=True))
