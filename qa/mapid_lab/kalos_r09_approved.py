"""Validate approved R09 V1 geometry with spikes sealed; do not mount events."""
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

W,H,MID=150,50,5116
CELLS="9f99e39bc7b1057d2d42a2783a5976546b49afa4ec2f2193771d5c1d82b163da"
KIT="e660394c9f25c7b61cc59f50955c15d4d8673ea3fe832ce76adb2bbbae311bcf"
RGB="9e3c230d677fdee84627ff0a36b8a34ad65e6e1abce6c9033ad8afdce91b4605"
PREVIEW="0a198a98291217df2b72178af94c6dc3c9793bd2334506019ca85452d9695d1f"
GEOM="5ad7bab355ddc79f3c41ddce73694f549599f781638e30a168e89f15be74e144"
OLD={"AMBRETTE":([0,20],[1,20]),"CINTILANTE_GALERIA":([17,0],[17,1])}
FAR={"AMBRETTE":(5011,[34,14],[33,14]),"CINTILANTE_GALERIA":(5036,[8,22],[8,21])}
GATE_W,START=(0,20),(1,20)
GATE_E,END=(130,5),(130,6)
RANGER=120,13
WALK={"path","plaza","bridge","spikes","stair","threshold"}

def sha(b):return sha256(b).hexdigest()

def exact(name,digest):
    p=Path(__file__)
    packed=(b"".join(p.with_name(f"r09-{name}.part{i}").read_bytes() for i in range(3))
            if name.endswith(".png") else p.with_name("r09-"+name+".b64").read_bytes())
    raw=decompress(b64decode(packed.strip(),validate=True))
    need(sha(raw)==digest,"wrong approved R09 bytes")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r09-approved-") and not out.exists(),"isolated disposable QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source checkout")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_glittering as g
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,g)),"wrong source imports")
    layouts=b.opening_layouts(glittering=True)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    entries={r["symbol"]:r for r in catalog["maps"]}
    ids={a:r["id"] for a,r in entries.items()}
    need(catalog["source"]==PIN and ids["R09"]==MID and entries["R09"]["geometry_sha256"]==GEOM,"R09 owned geometry/ID changed")
    need(set(layouts["R09"]["links"])==set(OLD) and g.GATE==("CINTILANTE_GALERIA","CINTILANTE_ESCAVACAO"),"unexpected source graph")
    need(g.NPCS["R09"]==((801,(16,3),"KALOS_R09_RANGER","ranger"),),"wrong Ranger identity")
    for k,old in OLD.items():
        left,right=layouts["R09"]["links"][k],layouts[k]["links"]["R09"]
        need((left["trigger"],left["standing"])==old and (ids[k],right["trigger"],right["standing"])==FAR[k],"source portal reciprocity changed")
    gate=b.event_page(warp=(ids[g.GATE[1]],1,1,8),touch=True)
    g.apply_gate(gate)
    need(gate.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosGlittering.deep_open?"],"source gallery guard changed")

    plan=json.loads(exact("cells.json",CELLS))
    need((plan["map_id"],plan["width"],plan["height"],plan["role"])==(MID,W,H,5),"wrong approved dimensions")
    layers,roles=plan["layers"],plan["roles"]
    need(len(layers)==3 and all(len(row)==W*H for row in layers) and not any(layers[2]) and
         len(roles)==H and all(len(row)==W for row in roles),"unexpected terrain structure")
    open_adaptation={(x,y) for y,row in enumerate(roles) for x,kind in enumerate(row) if kind in WALK}
    usable=open_adaptation-{RANGER,GATE_W,GATE_E}
    spike={(x,y) for y,row in enumerate(roles) for x,kind in enumerate(row) if kind=="spikes"}
    closed=usable-spike
    need({(x,y) for x,y in open_adaptation if x in (0,W-1) or y in (0,H-1)}=={GATE_W},"unowned rim passage")
    need(travel(usable,START).get(END)==travel(usable,END).get(START)==169,"geometry adaptation differs")
    need(END not in travel(closed,START) and START not in travel(closed,END),"route now bypasses blocked spikes")

    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    template,_=b.native_map(layouts["R09"],sheets[layouts["R09"]["kanto_map_role"]])
    slot0=template.attrs["@tileset_id"]
    orig=palette[slot0]
    raw=graphics["Graphics/Tilesets/"+orig.attrs["@tileset_name"].decode()+".png"]
    need(sha(raw)==ATLAS,"wrong Kanto role-5 outside palette")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    kit=Image.open(BytesIO(exact("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,2368) and
         plan["tile_kit_private_only"]=={"first":4400,"last":4985,"count":586},"invalid derived palette")
    sheet=Image.new("RGBA",(256,atlas.height+kit.height+32))
    sheet.paste(atlas);sheet.paste(kit,(0,atlas.height))
    sealed=384+(atlas.height+kit.height)//4
    texture=Image.new("RGBA",(W*32,H*32))
    visible={t for row in layers for t in row if t}
    need(all(384<=t<=4985 for t in visible),"unowned terrain tile")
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
    new=deepcopy(orig);slot=len(palette);graphic="QA_Kalos_R09_V1"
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
    (out/"Terrain5116.rxdata").write_bytes(map_blob)
    (out/"Tilesets.rxdata").write_bytes(pal_blob)
    sheet.save(out/f"{graphic}.png")
    print("KALOS_R09_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({"map":MID,"preview_sha256":PREVIEW,
      "owned_source_pairs":2,"adaptation_geometric_steps":169,"spikes_no_dry_bypass":True,
      "ranger_identity_verified":True,"gallery_guard_verified":True,"ride_implemented":False,
      "break_rocks_implemented":False,"events_mounted":False,"native":False,"published":False},sort_keys=True))
