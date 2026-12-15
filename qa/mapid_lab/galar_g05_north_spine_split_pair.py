"""Materialize only proved approaches; the visual viaduct planes stay blocked."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
from galar_g05_north_spine_source import BOARDS,ROAD
from galar_g05_giants_mirror_dry_stage import blob,ck

BOUNDS={7048:(6,19,17,17),7049:(5,28,25,22)}
WOOD={(150,107,76),(144,105,70),(172,125,84),(168,120,79),
      (176,128,83),(179,134,84),(189,147,94)}
ROWS={
 "riverbank_to_bridge":{"map":7048,"event":7574,"cap":[17,0],"stand":[17,1],"face":8,"arrival":[7049,22,29,8]},
 "bridge_to_riverbank":{"map":7049,"event":7575,"cap":[22,30],"stand":[22,29],"face":2,"arrival":[7048,17,1,2]}
}
def sha(b):return sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def stage(art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and seed.resolve().parent==tmp and
       not out.is_symlink() and not out.exists(),"fresh isolated scratch only")
    _,tpl,tables=lab.donor_interior(seed)
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    out.mkdir();proof={}
    for key,slug,mid,(w,h),pins,sc,nc,peers in BOARDS:
        reg=registry["galar:swsh:"+key]
        ck((reg["owner"],reg["id"],reg["state"])==("galar",mid,"reserved"),"shape ID not owned")
        meta,png=((art/(slug+ext)).read_bytes() for ext in (".json",".png"))
        m=json.loads(meta);g=m["geometria"]
        ck((blob(meta),blob(png))==pins and m["sha256_imagem"]==sha(png) and m["tile_px"]==32 and
           m["dimensoes_grade"]==[w,h] and m["apenas_geometria_visual"] and not m["integrado"],"unapproved art")
        ck(["N",nc[0],nc[1],0,nc[2]] in g["walk_intent"] and
           ["S",sc[0],sc[1],100,sc[2]] in g["walk_intent"] and
           sum(str(x[0]).startswith("viaduto elevado, não atravessável neste plano") for x in g["rendered_props"])==2,
           "the authored elevated spans must remain unwalkable")
        ck(mid!=7048 or ["ponte de madeira",47,88] in g["rendered_props"],"unverified pedestrian bridge")
        im=Image.open(io.BytesIO(png)).convert("RGBA");p=im.load()
        ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"wrong board shape")
        a,b,n,s=BOUNDS[mid]
        north=((n,0),(n,1),8);south=((s,h-1),(s,h-2),2)
        def count(x,y):
            rgb=[p[x*32+i,y*32+j][:3] for i in range(32) for j in range(32)]
            road=sum(all(abs(v-z)<=9 for v,z in zip(c,ROAD)) for c in rgb)
            wood=sum(c in WOOD for c in rgb)
            return road,wood
        def good(x,y):
            road,wood=count(x,y)
            return road>=350 or (mid==7048 and x in (16,17,18) and 20<=y<=26 and
                                 (wood>=600 or y==20 and road>=350 and wood>=350))
        north_tiles={(x,y) for x in range(n-2,n+3) for y in range(1,a) if good(x,y)}
        south_tiles={(x,y) for x in range(s-2,s+3) for y in range(b,h-1) if good(x,y)}
        nproof=lab.distances(north[1],north_tiles)
        sproof=lab.distances(south[1],south_tiles)
        ck(good(*north[0]) and good(*south[0]) and (n,2) in nproof and (s,h-3) in sproof and
           len(set(nproof)&set(sproof))==0,"unsafe exact caps or disconnected inland approach")
        if mid==7048:
            ck(all((17,y) in sproof for y in range(19,26)) and count(17,20)==(500,388) and
               count(17,25)[1]==832 and count(17,26)[1]==772,"pedestrian deck pixels changed")
        ck(any(y==a-1 for x,y in nproof) and any(y==b for x,y in sproof),
           "withdraw the surveyed split; missing a shoulder terminus")
        active=set(nproof)|set(sproof)
        masks=[[15]*w for _ in range(h)]
        for x,y in active:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in active)
        ck(all(all(v==15 for v in masks[y]) for y in range(a,b)),
           "must not make the viaduct or underpass traversable")
        label="QA_Galar_WildNorthShoulders_"+str(mid)
        raw,role,atlas=lab.layer.materialize(visual.render_layers(im,active,set(),w,h),masks,set(),tpl,tables,1,label)
        before=lab.gon.loads(raw).attrs
        dims,tiles=lab.gon.table_values(before["@data"])
        flags=lab.gon.table_values(role.attrs["@passages"])[1]
        tag=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        ck(dims==(3,w,h,3) and not before["@events"] and not before["@encounter_list"] and
           all((flags[t]&15)==masks[(i//w)%h][i%w] and tag[t]!=10 for i,t in enumerate(tiles) if t),
           "wrong terrain or event state")
        check_cell(raw,role,*north);check_cell(raw,role,*south)
        for k,record in ROWS.items():
            if record["map"]!=mid:continue
            cap,stand,face=(north if mid==7048 else south)
            ck(record["cap"]==list(cap) and record["stand"]==list(stand) and face==record["face"],
               "exact map contact differs")
            other=next(r for r in ROWS.values() if r["map"]!=mid)
            ck(record["arrival"]==[other["map"],*other["stand"],10-other["face"]],
               "nonreciprocal source")
            eid=record["event"]
            guard=f"defined?(BlueGalarRiverbankBridgeGate) && BlueGalarRiverbankBridgeGate.authorize!(:{k},self)".encode("ascii")
            event=pages.action(eid,*cap,"GALAR_WILD_SHOULDER_"+k.upper(),[
              pages.cmd(111,0,12,guard),pages.cmd(201,1,0,*record["arrival"],0),
              pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
            body=pages.mount_only_pages(raw,{eid:event})
            m2=lab.gon.loads(body).attrs
            ck(m2["@events"]=={eid:event} and all(v==m2[f] for f,v in before.items() if f!="@events"),
               "pair altered anything except the guarded page")
        folder=out/str(mid);folder.mkdir()
        image=io.BytesIO();atlas.save(image,format="PNG",optimize=False)
        files={f"Map{mid}.candidate.rxdata":body,"role.rxdata":lab.gon.serialize([None,role]),label+".png":image.getvalue()}
        for k,v in files.items():(folder/k).write_bytes(v)
        proof[mid]={"art":sha(png),"files":{k:sha(v) for k,v in files.items()},
                    "south":south,"north":north,"duplex_dry_components":[len(nproof),len(sproof)],
                    "blocked_bands":[a,b-1],"native":False}
        print(f"NORTH_SPINE_SHOULDERS map={mid} north={len(nproof)} south={len(sproof)} interspan_closed=true")
    receipt={"maps":proof,"rows":ROWS,"paired":2,"gates_armed":False,"native":False,"installer":False}
    (out/"receipt.json").write_bytes(enc(receipt))
    print("MAPID_GALAR_G05_NORTH_SPINE_SPLIT_PAIR_SOURCE_OK maps=2 paired=2 interspan_closed=true gates_armed=false native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
