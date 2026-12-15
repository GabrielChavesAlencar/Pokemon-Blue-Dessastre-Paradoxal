"""Render the approved Dusty–Giant's Cap ramp shoulders; no crossing is mounted."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
from galar_g05_giants_mirror_dry_stage import blob
from galar_g05_axewell_riverbank_pair import plane

SETTINGS=(
 (7051,"dusty_bowl","39-dusty-bowl-v2",(49,42),
  ("0d0e156919cf8a38aaeb51de767c6c9fe92a663b","8a486b36c5206ba97e0ed70021e82f8a562da30c"),
  ("W","Giant’s Cap",0,54,"rampa"),("S","Stony Wilderness",48,100,"rampa"),
  ((0,22),(1,22),4),((23,41),(23,40),2),(range(1,8),range(21,25)),(range(21,26),range(37,41))),
 (7053,"giants_cap","41-giants-cap-v2",(38,42),
  ("ccb602a40f0aab0d0e502b33c5c049a0bdfd11dc","935c419de962aae77410003c5d783095112b648f"),
  ("E","Dusty Bowl",100,50,"rampa"),("S","Stony Wilderness",61,100,"encosta"),
  ((37,21),(36,21),6),((23,41),(23,40),2),(range(31,37),range(21,25)),(range(20,25),range(37,41))),
)
ROWS={
 "dusty_to_giants_cap":{"map":7051,"id":7580,"cap":[0,22],"stand":[1,22],"face":4,"destination":[7053,36,21,2]},
 "giants_cap_to_dusty":{"map":7053,"id":7581,"cap":[37,21],"stand":[36,21],"face":6,"destination":[7051,1,22,2]}
}
def sha(v):return sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and seed.resolve().parent==tmp and
       not out.exists() and not out.is_symlink(),"sealed stage only")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    _,tpl,tables=lab.donor_interior(seed)
    out.mkdir();maps={}
    for mid,key,slug,(w,h),pins,side_hint,south_hint,side,south,roi,lower in SETTINGS:
        j,png=((art/(slug+ext)).read_bytes() for ext in (".json",".png"))
        board=json.loads(j);geo=board["geometria"]
        ck(tuple(map(blob,(j,png)))==pins and board["sha256_imagem"]==sha(png) and board["tile_px"]==32 and
           board["dimensoes_grade"]==[w,h] and board["apenas_geometria_visual"] and
           not board["integrado"] and list(side_hint) in geo["walk_intent"] and
           list(south_hint) in geo["walk_intent"],"wrong exact approved shoulder")
        if mid==7053:
            ck(["W","Lake of Outrage",11,61,"margem aquática visual"] in geo["walk_intent"],
               "the water edge must remain dormant")
        claim=reg["galar:swsh:"+key]
        ck((claim["owner"],claim["id"],claim["state"])==("galar",mid,"reserved"),"registry mismatch")
        im=Image.open(io.BytesIO(png)).convert("RGBA");p=im.load()
        ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"image format drift")
        def count(point,kind):
            x,y=point; colors=[p[32*x+i,32*y+j][:3] for j in range(32) for i in range(32)]
            if kind=="bright":
                return colors.count((219,182,122))
            return sum(all(abs(a-b)<=9 for a,b in zip(c,(197,165,113))) for c in colors)
        def good(point):
            return count(point,"dark")>=350 or (mid==7051 and count(point,"bright")>=350)
        cap,stand,face=side
        ck(good(cap) and good(stand) and good(south[0]) and good(south[1]),"paired caps did not stay on authored dirt")
        if mid==7051:
            ck([count(q,"bright") for q in (cap,stand,(1,23),(2,23),(3,23),(4,23))]==[832,540,632,920,948,660],
               "specific Dusty bright-sand turn changed")
        else:
            ck([count(q,"dark") for q in (cap,stand,(36,22),(35,22))]==[972,424,936,564],
               "specific Giant's Cap inward turn changed")
        limbs=[]
        for start,box in ((stand,roi),(south[1],lower)):
            dry={(x,y) for x in box[0] for y in box[1] if good((x,y))}
            limbs.append(set(lab.distances(start,dry)))
        ck(not limbs[0]&limbs[1] and cap not in limbs[0] and south[0] not in limbs[1] and
           (stand[0],stand[1]+1) in limbs[0],"suspicious contact or no southward turn")
        reach=limbs[0]|limbs[1]
        masks=[[15]*w for _ in range(h)]
        for x,y in reach:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in reach)
        ck(set(lab.distances(stand,reach))==limbs[0] and
           not any(masks[y][0]!=15 or masks[y][w-1]!=15 for y in range(h)),
           "disconnected limbs or water flanks became joined")
        label="QA_Galar_DustyCap_Closed_"+str(mid)
        raw,role,atlas=lab.layer.materialize(visual.render_layers(im,reach,set(),w,h),masks,set(),tpl,tables,1,label)
        before=lab.gon.loads(raw).attrs
        dims,tiles=lab.gon.table_values(before["@data"])
        flags=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        ck(dims==(3,w,h,3) and not before["@events"] and not before["@encounter_list"] and all(
           (flags[t]&15)==masks[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(tiles) if t),
           "inconsistent directional state or prematurely activated encounters")
        check_cell(raw,role,*side);check_cell(raw,role,*south)
        row_key,row=next((k,d) for k,d in ROWS.items() if d["map"]==mid)
        other=next(d for d in ROWS.values() if d["map"]!=mid)
        ck(row["cap"]==list(cap) and row["stand"]==list(stand) and row["face"]==face and
           row["destination"]==[other["map"],*other["stand"],2],"unsigned reciprocal direction")
        here=plane(raw,role,stand)
        there=plane(raw,role,(stand[0],stand[1]+1))
        ck(here and there and all(not f[0]&1 for f in here) and all(not f[0]&8 for f in there),
           "player would arrive facing an obstruction")
        eid=row["id"]
        guard=f"defined?(BlueGalarDustyCapGate) && BlueGalarDustyCapGate.authorize!(:{row_key},self)".encode("ascii")
        event=pages.action(eid,*cap,"GALAR_DUSTY_CAP_"+row_key.upper(),[
           pages.cmd(111,0,12,guard),pages.cmd(201,1,0,*row["destination"],0),
           pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        candidate=pages.mount_only_pages(raw,{eid:event})
        after=lab.gon.loads(candidate).attrs
        ck(after["@events"]=={eid:event} and all(v==after[k] for k,v in before.items() if k!="@events"),
           "held page changed other logic")
        folder=out/str(mid);folder.mkdir()
        buf=io.BytesIO();atlas.save(buf,format="PNG",optimize=False)
        parts={f"Map{mid}.candidate.rxdata":candidate,"role.rxdata":lab.gon.serialize([None,role]),label+".png":buf.getvalue()}
        for p,v in parts.items():(folder/p).write_bytes(v)
        maps[mid]={"files":{p:sha(v) for p,v in parts.items()},"paint":sha(png),
                   "dry_components":list(map(len,limbs)),"south_cap":south,
                   "south_to_stony_held":True,"no_water_opened":True}
        print(f"GALAR_DUSTY_CAP_SHOULDERS map={mid} side={len(limbs[0])} south={len(limbs[1])}")
    (out/"receipt.json").write_bytes(enc({"maps":maps,"rows":ROWS,"gates_armed":False,"native":False,"installer":False}))
    print("MAPID_GALAR_G05_DUSTY_CAP_PAIR_SOURCE_OK maps=2 paired=2 dry_components=4 gates_armed=false native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
