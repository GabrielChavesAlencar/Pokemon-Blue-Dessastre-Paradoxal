"""Extend both reviewed ramp drafts through their signed dry-center trails."""
from hashlib import sha256
from pathlib import Path
import io,json,math,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_post_ceremony_sealed_layouts as visual
import galar_g05_dusty_cap_source as old
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell

CENTRAL={7051:(18,246,7580),7053:(14,124,7581)}
def sha(v):return sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def close_to(x,y,p,q,w,h):
    a,b=p[0]*w/100,p[1]*h/100
    u,v=(q[0]-p[0])*w/100,(q[1]-p[1])*h/100
    dx,dy=x+.5-a,y+.5-b
    scale=max(0,min(1,(dx*u+dy*v)/(u*u+v*v)))
    return math.hypot(dx-scale*u,dy-scale*v)<=2.6

def stage(art,seed,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==t and seed.resolve().parent==t and
       not out.is_symlink() and not out.exists(),"isolated native-format candidate only")
    oldroot=t/"g05-dusty-cap-central-upstream"
    old.stage(art,seed,oldroot)
    receipt=json.loads((oldroot/"receipt.json").read_bytes())
    ck(not receipt["gates_armed"] and not receipt["native"] and not receipt["installer"],"unexpected active scope")
    _,tpl,tables=lab.donor_interior(seed)
    out.mkdir()
    report={}
    for mid,key,slug,(w,h),pins,side_hint,south_hint,side,south,roi,lower in old.SETTINGS:
        before_p=receipt["maps"][str(mid)];oldmap=oldroot/str(mid)
        previous=load_checked(oldmap,f"Map{mid}.candidate.rxdata",before_p["files"][f"Map{mid}.candidate.rxdata"])
        oldrole=lab.gon.loads(load_checked(oldmap,"role.rxdata",before_p["files"]["role.rxdata"]))[1]
        before=lab.gon.loads(previous).attrs
        nx,size,eid=CENTRAL[mid]
        ck(set(before["@events"])=={eid} and not before["@encounter_list"],"old guarded ramp event changed")
        p=(art/(slug+".png")).read_bytes(); m=(art/(slug+".json")).read_bytes()
        j=json.loads(m);geo=j["geometria"]
        ck((old.blob(m),old.blob(p))==pins and sha(p)==j["sha256_imagem"]==before_p["paint"],"changed pinned art")
        ck(any(v[0]=="N" and v[1]=="Hammerlocke Hills" for v in geo["walk_intent"]),
           "north boundary not named as candidate")
        trail=geo["terrain"]["paths"][:2]
        ck(len(trail)==2 and all(len(path)>=6 for path in trail),"unexpected signed dry sketch")
        seg=[(a,b) for path in trail for a,b in zip(path,path[1:])]
        im=Image.open(io.BytesIO(p)).convert("RGBA")
        pix=im.load();chalk=(219,182,122);dirt=(197,165,113)
        north=((nx,0),(nx,1),8)
        def count(x,y):
            colors=[pix[x*32+i,y*32+j][:3] for i in range(32) for j in range(32)]
            return sum(all(abs(a-b)<=9 for a,b in zip(c,dirt)) or (mid==7051 and c==chalk) for c in colors)
        candidates={(x,y) for y in range(1,h-1) for x in range(1,w-1) if
              any(close_to(x,y,a,b,w,h) for a,b in seg) and count(x,y)>=350}
        active=set(lab.distances(south[1],candidates))
        ck(len(active)==size and all(p in active for p in (north[1],side[1],south[1])) and count(*north[0])>=900,
           "painted main trail no longer connects all reviewed stances")
        dims,data=lab.gon.table_values(before["@data"])
        _,passage=lab.gon.table_values(oldrole.attrs["@passages"])
        ck(dims==(3,w,h,3),"prior board dimensions differ")
        old_bits={}
        for y in range(h):
          for x in range(w):
            masks={passage[v]&15 for z in range(3) if (v:=data[z*w*h+y*w+x])}
            ck(len(masks)==1,"prior board directional masks differ across layers")
            old_bits[x,y]=next(iter(masks))
        retained={p for p,f in old_bits.items() if f!=15}
        joined=active|retained
        ck(set(lab.distances(south[1],joined))==joined and
           not any(x in (0,w-1) or y in (0,h-1) for x,y in joined),
           "one prior shoulder failed to join or opened an edge")
        masks=[[15]*w for _ in range(h)]
        for x,y in joined:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in joined)
        for x,y in retained:
            old_f=old_bits[x,y];added=masks[y][x]^old_f
            allowed=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) in active-retained)
            ck(not (added&~allowed) and not (masks[y][x]&added),"prior permission changed outside new dirt")
        label="QA_Galar_CentralRamps_"+str(mid)
        raw,role,atlas=lab.layer.materialize(visual.render_layers(im,joined,set(),w,h),masks,set(),tpl,tables,1,label)
        stitched=pages.mount_only_pages(raw,before["@events"])
        post=lab.gon.loads(stitched).attrs
        ck(all(v==post[k] for k,v in before.items() if k!="@data"),"nongeometry or prior Action changed")
        _,tileids=lab.gon.table_values(post["@data"])
        _,passbits=lab.gon.table_values(role.attrs["@passages"])
        _,tags=lab.gon.table_values(role.attrs["@terrain_tags"])
        ck(all((passbits[id]&15)==masks[(i//w)%h][i%w] and tags[id]!=10 for i,id in enumerate(tileids) if id),
           "new ground made any hunting terrain or incorrect collisions")
        for cap in (north,south,side):check_cell(stitched,role,*cap)
        folder=out/str(mid);folder.mkdir()
        result={f"Map{mid}.candidate.rxdata":stitched,"role.rxdata":lab.gon.serialize([None,role])}
        b=io.BytesIO();atlas.save(b,format="PNG",optimize=False);result[label+".png"]=b.getvalue()
        for k,v in result.items():(folder/k).write_bytes(v)
        report[mid]={"files":{k:sha(v) for k,v in result.items()},"north":north,"south":south,"side":side,
          "verified_main_cells":len(active),"files_previous":before_p["files"],"prior_action_unchanged":eid,
          "north_south_transfer_held":True,"unproven_flanks_held":True}
        print(f"GALAR_CENTRAL_DRY_TRAIL map={mid} cells={len(active)} prior_action={eid} held=true")
    (out/"receipt.json").write_bytes(enc({"maps":report,"armed":False,"native":False,"installer":False}))
    print("MAPID_GALAR_G05_DUSTY_CAP_CENTRAL_DRY_SOURCE_OK maps=2 three_stances_each=true no_added_transfers=true native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
