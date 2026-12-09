"""Validate approved R10 V1 geometry with the Strength pocket sealed; do not mount events."""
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

W,H,MID=62,106,5117
CELLS="6022116fdb3df71098d1fd11d3429ff707920653169876a60f8e98ff6173c40d"
KIT="0c298835b08432b1f63ee6e340da3f04e6c95aa48bb772f9ded603e1b4d659a4"
RGB="0151a98f652bdead62dbef123996a29034868361668fe8139ac34a1061d3ff17"
PREVIEW="46b6901a639ea0386b4c508bd35085aba9e8362ca6268251b4a93bf25f704082"
GEOM="e8565b4b4f9d810ffaaef31752f1dcf6db7297ec4c32328632e4447ec2ecfc0d"
OLD={"GEOSENGE":([17,0],[17,1]),"CYLLAGE":([16,26],[16,25])}
FAR={"GEOSENGE":(5055,[15,22],[15,21]),"CYLLAGE":(5045,[17,0],[17,1])}
GATE_N,END=(21,0),(21,1)
GATE_S,START=(49,105),(49,104)
ORIGIN,TARGET,REWARD=(43,68),(43,67),(52,68)
ACTORS={(19,79),(19,63),(22,38),(19,18),ORIGIN}
WALK={"grass","lane","sand","bridge","threshold","flower","annex"}

def sha(b):return sha256(b).hexdigest()

def exact(name,digest):
    raw=decompress(b64decode(Path(__file__).with_name("r10-"+name+".b64").read_bytes().strip(),validate=True))
    need(sha(raw)==digest,"wrong approved R10 bytes")
    return raw

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r10-approved-") and not out.exists(),"isolated disposable QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source checkout")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_cyllage_field as f
    import kalos_geosenge as g
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,f,g)),"wrong source imports")
    layouts=b.opening_layouts(geosenge=True)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    entries={row["symbol"]:row for row in catalog["maps"]}
    ids={name:row["id"] for name,row in entries.items()}
    need(catalog["source"]==PIN and ids["R10"]==MID and entries["R10"]["geometry_sha256"]==GEOM,"wrong R10 source ownership")
    need(set(layouts["R10"]["links"])==set(OLD) and f.GATE==("CYLLAGE","R10") and
         g.GATES["R10","GEOSENGE"][0]=="geo","unexpected guarded ports")
    for k,old in OLD.items():
        left,right=layouts["R10"]["links"][k],layouts[k]["links"]["R10"]
        need((left["trigger"],left["standing"])==old and (ids[k],right["trigger"],right["standing"])==FAR[k],"wrong reciprocal anchors")
    need([e[0] for e in f.NPCS["R10"]]==[1001,1002,1003] and
         [e[0] for e in g.NPCS["R10"]]==[1301,1302,1303],"unexpected source actors")
    raw_ruby=Path(f.__file__).with_name(f.RUNTIME).read_bytes()
    need(all(row in raw_ruby for row in (b"ORIGIN = [24, 12]",b"TARGET = [24, 11]",b"STAND = [24, 13]")),
         "unexpected native Strength coordinate lock")
    north=b.event_page(warp=(5055,15,21,8),touch=True)
    south=b.event_page(warp=(MID,*OLD["CYLLAGE"][1],8),touch=True)
    f.apply_gate(south);g.gate(north,"geo")
    need(north.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosGeosenge.geo_open?"] and
         south.attrs["@list"][0].attrs["@parameters"]==[12,b"BlueKalosCyllageField.route_open?"],"guard regression")

    plan=json.loads(exact("cells.json",CELLS))
    need((plan["map_id"],plan["size"],plan["role"])==(MID,[W,H],5),"wrong approved dimensions")
    layers,roles=plan["layers"],plan["roles"]
    need(len(layers)==3 and all(len(row)==W*H for row in layers) and
         len(roles)==H and all(len(row)==W for row in roles),"unexpected terrain structure")
    walk={(x,y) for y,row in enumerate(roles) for x,kind in enumerate(row) if kind in WALK}-ACTORS
    closed=walk-{GATE_N,GATE_S}
    need({(x,y) for x,y in walk if x in (0,W-1) or y in (0,H-1)}=={GATE_N,GATE_S},"unowned rim passage")
    reach=travel(closed,START)
    need(reach.get(END)==travel(closed,END).get(START)==131 and REWARD not in reach,
         "geometry or blocked optional reward differs")
    need(REWARD in travel((closed|{ORIGIN})-{TARGET},START),"counterfactual push contract differs")

    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    template,_=b.native_map(layouts["R10"],sheets[layouts["R10"]["kanto_map_role"]])
    slot0=template.attrs["@tileset_id"]
    orig=palette[slot0]
    raw=graphics["Graphics/Tilesets/"+orig.attrs["@tileset_name"].decode()+".png"]
    need(sha(raw)==ATLAS,"wrong Kanto role-5 outside palette")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    kit=Image.open(BytesIO(exact("kit-derivado-kanto.png",KIT))).convert("RGBA")
    need(atlas.size==(256,16064) and kit.size==(256,352) and
         plan["private_kit"]=={"first":4400,"last":4487,"count":88},"invalid derived palette")
    sheet=Image.new("RGBA",(256,atlas.height+kit.height+32))
    sheet.paste(atlas);sheet.paste(kit,(0,atlas.height))
    sealed=384+(atlas.height+kit.height)//4
    texture=Image.new("RGBA",(W*32,H*32))
    visible={t for row in layers for t in row if t}
    need(all(384<=t<=4487 for t in visible),"unowned terrain tile")
    cache={}
    transparency=set()
    expected_transparency={4449,4450,4453,4454,4463,4464,4465,4466,4481,4482,4483,4484}
    for i,stack in enumerate(zip(*layers)):
        for z,t in enumerate(stack):
            if not t:continue
            if t not in cache:
                row,col=divmod(t-384,8)
                cache[t]=sheet.crop((col*32,row*32,col*32+32,row*32+32))
                if not cache[t].getchannel("A").getbbox(): transparency.add(t)
            if t in transparency:need(z==1 and t in expected_transparency,"foreign transparent graphic")
            texture.alpha_composite(cache[t],(32*(i%W),32*(i//W)))
    need(transparency==expected_transparency,"transparent menhir-padding contract differs")
    need(sha(texture.convert("RGB").tobytes())==RGB,"map does not reproduce the approved V1")
    new=deepcopy(orig);slot=len(palette);graphic="QA_Kalos_R10_V1"
    new.attrs.update({"@id":slot,"@name":b"Kalos Rota 9 V1 QA","@tileset_name":graphic.encode()})
    masks=resize_table(new,"@passages",sealed+8,{t:15 if t==sealed else 0 for t in visible|{sealed}})
    resize_table(new,"@priorities",sealed+8,dict.fromkeys(visible|{sealed},0))
    resize_table(new,"@terrain_tags",sealed+8,dict.fromkeys(visible|{sealed},0))
    obj=deepcopy(template)
    obj.attrs.update({"@width":W,"@height":H,"@tileset_id":slot})
    need(not obj.attrs["@events"] and not obj.attrs["@encounter_list"],"detached terrain only")
    need(all((i%W,i//W) in closed for i,t in enumerate(layers[2]) if t),"arch overlay would collide with a blocker")
    layers[2]=[t if (i%W,i//W) in closed else sealed for i,t in enumerate(layers[2])]
    need({(i%W,i//W) for i,s in enumerate(zip(*layers)) if all(not (masks[t]&15) for t in s if t)}==closed,
         "texture admits a dry bypass")
    encode(obj.attrs["@data"],(3,W,H,3),(t for row in layers for t in row))
    map_blob=b.serialize(obj,b.EVENT_CLASSES)
    pal_blob=b.serialize([*palette,new])
    readback=b.loads(map_blob)
    need(readback==obj and table(readback.attrs["@data"])[0]==(3,W,H,3) and b.loads(pal_blob)==[*palette,new],"Marshal roundtrip failed")
    out.mkdir()
    (out/"Terrain5117.rxdata").write_bytes(map_blob)
    (out/"Tilesets.rxdata").write_bytes(pal_blob)
    sheet.save(out/f"{graphic}.png")
    print("KALOS_R10_APPROVED_V1_TERRAIN_QA_OK "+json.dumps({"map":MID,"preview_sha256":PREVIEW,
      "owned_source_pairs":2,"geometric_steps":131,"optional_annex_closed":True,
      "strength_geometry_counterfactual_only":True,"cyllage_and_geosenge_guards_verified":True,
      "events_mounted":False,"native":False,"published":False},sort_keys=True))
