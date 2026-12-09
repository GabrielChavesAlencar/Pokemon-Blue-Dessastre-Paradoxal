"""Exact R08 V2 palette and independent terrain/collision QA, no event mounting."""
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

W,H=60,82
APPROVED="f84147442b03b44fa474379950458623ecbfdbd5634605f469b78496ebac76c7"
BASE="060ef3a707038687950f4beb58eb822be6e4e9f9da8a5f2edc502867b3019dad"
KIT="4e25bc93bffdc963636d96158d12625cccd4269332d61489e2802c74d8b3b5b3"
RGB="d391fd945903fa1e5ef8e035207175daaa3fd876fb1289c2c752fc13aaa5befd"
PREVIEW="d16c7dae3dd4aa8d6849f3d740658055ef04ece5e3615df7ce3a05e80155277d"
IDS={"R08_ALTA":5114,"R08_BAIXA":5115}
FAR={"CAVERNA_CONEXAO":(5025,[0,12],[1,12]),"AMBRETTE":(5011,[26,0],[26,1]),
     "AQUARIO_AMBRETTE":(5016,[10,0],[10,1]),"CYLLAGE":(5045,[16,26],[16,25])}
OLD={"R08_ALTA":{"CAVERNA_CONEXAO":([24,9],[23,9]),"AMBRETTE":([11,18],[11,17])},
     "R08_BAIXA":{"AQUARIO_AMBRETTE":([12,24],[12,23]),"CYLLAGE":([10,0],[10,1])}}
PORTS={"R08_ALTA":{"CAVERNA_CONEXAO":[[59,8],[58,8]],"AMBRETTE":[[49,81],[49,80]]},
       "R08_BAIXA":{"AQUARIO_AMBRETTE":[[36,81],[36,80]],"CYLLAGE":[[31,0],[31,1]]}}
CHANGES={"ledge","cliff","terrace","skerry","beach","sand-islet"}
MARKS={"R08_ALTA":((45,19),95),"R08_BAIXA":((29,8),104)}

def sha(r):return sha256(r).hexdigest()

def data(name,digest):
    text=Path(__file__).with_name("r08-"+name+".b64").read_bytes().strip()
    r=decompress(b64decode(text,validate=True))
    need(sha(r)==digest,"wrong exact R08 review payload: "+name)
    return r

def stage(stock,source,frlg,out):
    need(out.parent.name.startswith("mapid-kalos-r08-approved-") and not out.exists(),"disposable QA only")
    need(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN,"wrong source checkout")
    sys.path[:0]=[str(source/"qa/kalos_fossil_windows"),str(source/"scripts/regions"),str(source)]
    import standalone
    import kalos_opening_bundle as b
    import kalos_cyllage as c
    need(all(Path(m.__file__).resolve().is_relative_to(source) for m in (standalone,b,c)),"wrong import source")
    layouts=b.opening_layouts(cyllage_mode=True)
    catalog=json.loads(Path(__file__).with_name("kalos_lab_candidate.json").read_bytes())
    ids={row["symbol"]:row["id"] for row in catalog["maps"]}
    need(catalog["source"]==PIN and {k:ids[k] for k in IDS}==IDS,"wrong regional authority")
    for area,links in OLD.items():
        need(set(layouts[area]["links"])==set(links),"unexpected source exits")
        for dst,old in links.items():
            port,other=layouts[area]["links"][dst],layouts[dst]["links"][area]
            need((port["trigger"],port["standing"])==old and
                 (ids[dst],other["trigger"],other["standing"])==FAR[dst],"reciprocal ownership differs")
    app=Path(c.__file__).with_name(c.RUNTIME).read_bytes()
    need(b"coast_contact?" in app and b"coast_open?" in app,"missing source gate")
    need(c.GATE==("R08_BAIXA","CYLLAGE"),"native fossil gate ownership differs")
    prereq=b.event_page(warp=(5045,16,25,8),touch=True)
    c.apply_gate(prereq)
    op=prereq.attrs["@list"]
    need(op[0].attrs["@parameters"]==[12,b"BlueKalosCyllage.coast_open?"],"fossil condition changed")
    need(b"[9, 5]" in app or b"[9,5]" in app,"Dowsing preimage unrecognized")

    source1=json.loads(data("cells.json",BASE)); review=json.loads(data("cells-v2.json",APPROVED))
    need(set(review)==set(source1)|{"virtual_tiles"} and
         all(source1[k]==review[k] for k in ("roles","sectors","size","role")) and
         review["size"]==[W,H],"different walks, roles or portals")
    base,v2=source1["layers"],review["layers"]
    need(len(v2)==3 and all(len(layer)==W*H for layer in v2) and not any(v2[2]),"unexpected layer dimensions")
    changed={(x,y) for y in range(H) for x in range(W)
             if any(o[x+y*W]!=n[x+y*W] for o,n in zip(base,v2))}
    needsrock={"ledge","cliff","terrace","skerry"}
    need(len(changed)==1003 and sum(review["roles"][y][x] in needsrock for x,y in changed)==873 and
         all(review["roles"][y][x] in CHANGES for x,y in changed),"not the approved cosmetic footprint")

    sheets,graphics,tiles=standalone.palettes(frlg,b.loads((stock/"Data/Tilesets.rxdata").read_bytes()))
    palette=b.loads(tiles)
    template,_=b.native_map(layouts["R08_ALTA"],sheets[layouts["R08_ALTA"]["kanto_map_role"]])
    source_pal=palette[template.attrs["@tileset_id"]]
    raw=graphics["Graphics/Tilesets/"+source_pal.attrs["@tileset_name"].decode()+".png"]
    need(sha(raw)==ATLAS,"wrong Kanto Outdoor atlas")
    atlas=Image.open(BytesIO(raw)).convert("RGBA")
    kit=Image.open(BytesIO(data("tiles-v2-kit.png",KIT))).convert("RGBA")
    vv=review["virtual_tiles"]
    need(atlas.size==(256,16064) and kit.size==(256,832) and vv==list(range(4500,4704)),"wrong palette bounds")
    sheet=Image.new("RGBA",(256,atlas.height+kit.height+32))
    sheet.paste(atlas);sheet.paste(kit,(0,atlas.height))
    start=384+atlas.height//4
    sentinel=384+(atlas.height+kit.height)//4
    colors={v:start+i for i,v in enumerate(vv)}
    visual=[[colors.get(t,t) for t in layer] for layer in v2]
    used={t for layer in visual for t in layer if t}
    need(all(384<=t<start+len(vv) for t in used),"unknown review tile")
    pic=Image.new("RGBA",(W*32,H*32),"#184464")
    cache={}
    for i,stack in enumerate(zip(*visual)):
        for t in stack:
            if not t:continue
            if t not in cache:
                row,col=divmod(t-384,8)
                cache[t]=sheet.crop((col*32,row*32,col*32+32,row*32+32))
                need(cache[t].getbbox(),"empty concrete tile")
            pic.alpha_composite(cache[t],(32*(i%W),32*(i//W)))
    need(sha(pic.convert("RGB").tobytes())==RGB,"ordered tile payload does not reproduce V2")
    p=deepcopy(source_pal);slot=len(palette)
    p.attrs.update({"@id":slot,"@name":b"Kalos Rota 8 V2 QA","@tileset_name":b"QA_Kalos_R08_V2"})
    size=sentinel+8
    masks=resize_table(p,"@passages",size,{t:15 if t==sentinel else 0 for t in used|{sentinel}})
    resize_table(p,"@priorities",size,dict.fromkeys(used|{sentinel},0))
    resize_table(p,"@terrain_tags",size,dict.fromkeys(used|{sentinel},0))
    out.mkdir()
    active=set()
    for area,mid in IDS.items():
        sector=review["sectors"][str(mid)]
        walk={tuple(q) for q in sector["walk_mask"]}
        need(not active&walk and sector["proposed_gates"]==PORTS[area] and sector["origin"]==[0,0],"route level crossover")
        active|=walk
        candidate=deepcopy(template)
        candidate.attrs.update({"@width":W,"@height":H,"@tileset_id":slot})
        need(not candidate.attrs["@events"] and not candidate.attrs["@encounter_list"],"detached terrain only")
        actual=[*visual[:2],[0 if (i%W,i//W) in walk else sentinel for i in range(W*H)]]
        encode(candidate.attrs["@data"],(3,W,H,3),(t for layer in actual for t in layer))
        raw=b.serialize(candidate,b.EVENT_CLASSES)
        read=b.loads(raw)
        need(read==candidate and table(read.attrs["@data"])[0]==(3,W,H,3),"terrain Marshal proof differs")
        computed={(i%W,i//W) for i,stack in enumerate(zip(*actual)) if all(not (masks[t]&15) for t in stack if t)}
        edge={(x,y) for x,y in computed if x in (0,W-1) or y in (0,H-1)}
        ap={tuple(g[0]) for g in PORTS[area].values()}
        need(computed==walk and edge==ap,"unexpected dry exits")
        sign,n=MARKS[area]
        x,y=(tuple(g[1]) for g in PORTS[area].values())
        allowed=computed-ap-{sign}
        need(travel(allowed,x).get(y)==travel(allowed,y).get(x)==n,"walk lengths differ")
        (out/f"Terrain{mid}.rxdata").write_bytes(raw)
    pal=b.serialize([*palette,p])
    need(b.loads(pal)==[*palette,p],"palette cannot roundtrip")
    (out/"Tilesets.rxdata").write_bytes(pal)
    sheet.save(out/"QA_Kalos_R08_V2.png")
    print("KALOS_R08_APPROVED_V2_TERRAIN_QA_OK "+json.dumps({
        "ids":[5114,5115],"approval_sha256":PREVIEW,"authored_cells":1003,
        "dry_steps":{"alta":95,"baixa":104},"four_owned_port_pairs":True,
        "no_between_level_shortcut":True,"dowsing_guard_native_unchanged":True,
        "events_mounted":False,"installed":False,"published":False},sort_keys=True))
