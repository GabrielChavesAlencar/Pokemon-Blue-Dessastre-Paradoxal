"""Prepare a possible approved Dusty Bowl to Giant's Mirror ramp, never a viaduct bypass."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g05_giants_mirror_dry_stage as mirror
import galar_g05_dusty_cap_central as dusty
import galar_post_ceremony_sealed_layouts as visual
from galar_g05_stony_inner_north_source import near
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell

CONFIG={
  7051:("39-dusty-bowl-v2",(49,42),("0d0e156919cf8a38aaeb51de767c6c9fe92a663b","8a486b36c5206ba97e0ed70021e82f8a562da30c"),
        ["E","Giant’s Mirror",100,42,"rampa"],2,((48,17),(47,17),6),1,7582),
  7052:(mirror.SLUG,(30,46),mirror.PINS,["W","Dusty Bowl",0,46,"rampa"],1,((0,21),(1,21),4),2,7583)
}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(x):return sha256(x).hexdigest()
def doc(d):return json.loads((d/"receipt.json").read_bytes())
def enc(x):return(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()

def stage(art,seed,corridor,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(x.resolve().parent==root and not x.is_symlink()
       for x in (seed,corridor,out)) and not out.exists(),"hosted scratch only")
    r=doc(corridor)
    ck(not r["native"] and not r["launch_permitted"] and r["blocked_viaduct_maps"]==[7048,7049,7050],
       "the three separate ground-layer blockers must stay closed")
    dc=root/"g05-ramp-central-input"
    dusty.stage(art,seed,dc)
    dr=doc(dc)
    sources={};roles={};surveys={};pending={};atlas0={}
    out.mkdir()
    for mid,(slug,(w,h),pins,edge,index,(cap,stand,face),oldpages,eid) in CONFIG.items():
        metadata=(art/(slug+".json")).read_bytes()
        raster=(art/(slug+".png")).read_bytes()
        m=json.loads(metadata); geo=m["geometria"]
        ck((mirror.blob(metadata),mirror.blob(raster))==pins and m["sha256_imagem"]==sha(raster) and
           edge in geo["walk_intent"] and m["dimensoes_grade"]==[w,h] and not m["integrado"],"unapproved ramp")
        if mid==7051:
            src=dc/str(mid);hints=dr["maps"][str(mid)]["files"]
            rel=f"Map{mid}.candidate.rxdata";rn="role.rxdata"
            pn=next(k for k in hints if k.endswith(".png"))
        else:
            src=corridor/str(mid);z=r["maps"][str(mid)]
            rel="map.rxdata";rn="role.rxdata";pn=z["atlas_name"]+".png"
            hints={rel:z["map"],rn:z["role"],pn:z["atlas"]}
        body=load_checked(src,rel,hints[rel]);role=load_checked(src,rn,hints[rn])
        sources[mid]=body;roles[mid]=role;atlas0[mid]=(pn,load_checked(src,pn,hints[pn]))
        before=lab.gon.loads(body).attrs
        ck(len(before["@events"])==oldpages and eid not in before["@events"] and not before["@encounter_list"],
           "existing crossings are not preserved")
        image=Image.open(io.BytesIO(raster)).convert("RGBA")
        ck(image.size==(w*32,h*32) and image.getchannel("A").getextrema()==(255,255),"wrong signed frame")
        pixels=image.load()
        trail=geo["terrain"]["paths"][index]
        ck((edge[0]=="E" and trail[-1]==[100,42]) or (edge[0]=="W" and trail[-1]==[0,46]),
           "trace is not the named reciprocal ramp")
        _,vals=lab.gon.table_values(before["@data"])
        oldrole=lab.gon.loads(role)[1]
        _,flag=lab.gon.table_values(oldrole.attrs["@passages"])
        prev={}
        for y in range(h):
            for x in range(w):
                bits={flag[t]&15 for z in range(3) if (t:=vals[z*w*h+y*w+x])}
                ck(len(bits)==1,"prior directional flags disagree across planes")
                prev[x,y]=next(iter(bits))
        dry={p for p,v in prev.items() if v!=15}
        rgb=(197,165,113) if mid==7051 else pixels[16*32+8,3*32+10][:3]
        def samples(p):
            x,y=p
            q=(pixels[x*32+i,y*32+j][:3] for i in range(32) for j in range(32))
            return sum(all(abs(a-b)<=9 for a,b in zip(c,rgb)) or (mid==7051 and c==(219,182,122)) for c in q)
        signed={(x,y) for y in range(1,h-1) for x in range(1,w-1) if
                any(near(x,y,a,b,w,h) for a,b in zip(trail,trail[1:])) and samples((x,y))>=350}
        local=set(lab.distances(stand,signed|dry)) if stand in signed else set()
        used=local&signed
        occupied={(e.attrs["@x"],e.attrs["@y"]) for e in before["@events"].values()}
        forward=(stand[0]+(1 if face==4 else -1),stand[1])
        proved=forward in local and forward not in occupied and samples(cap)>=350 and samples(stand)>=350 and stand in local and bool(local&dry) and not occupied&{cap,stand}
        surveys[mid]={"painted_cap_pixels":samples(cap),"painted_stand_pixels":samples(stand),
                      "signed_trail_cells":len(signed),"inland_component":len(local),"touches_signed_existing_ground":bool(local&dry),
                      "existing_actions":sorted(before["@events"]),"approved_contact_candidate":[cap,stand,face]}
        if proved:
            pending[mid]=(image,dry,used,prev,before,w,h)
    staged={};rows={}
    if set(pending)==set(CONFIG):
        _,tpl,tables=lab.donor_interior(seed)
        for mid,(image,dry,used,prev,old,w,h) in pending.items():
            joined=dry|used
            masks=[[15]*w for _ in range(h)]
            for x,y in joined:
                masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in joined)
            for x,y in dry:
                diff=prev[x,y]^masks[y][x]
                expected=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) in used-dry)
                ck(not(diff&~expected) and not(masks[y][x]&diff),"new ramp rewrote an old direction")
            role_name=f"QA_Galar_DustyMirrorRamp_{mid}"
            body,role,atlas=lab.layer.materialize(visual.render_layers(image,joined,set(),w,h),masks,set(),tpl,tables,1,role_name)
            body=pages.mount_only_pages(body,old["@events"])
            cap,stand,face=CONFIG[mid][5]
            peer=7052 if mid==7051 else 7051
            dest=[peer,*CONFIG[peer][5][1],10-CONFIG[peer][5][2]]
            eid=CONFIG[mid][-1]
            name="dusty_to_mirror" if mid==7051 else "mirror_to_dusty"
            check_cell(body,role,cap,stand,face)
            pg=(f"defined?(BlueGalarDustyMirrorRamp) && BlueGalarDustyMirrorRamp.authorize!(:{name},self)").encode()
            e=pages.action(eid,*cap,"GALAR_DUSTY_MIRROR_RAMP_"+name.upper(),[
              pages.cmd(111,0,12,pg),pages.cmd(201,1,0,*dest,0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
            result=pages.mount_only_pages(body,{eid:e});after=lab.gon.loads(result).attrs
            ck(after["@events"]=={**old["@events"],eid:e} and all(v==after[k] for k,v in old.items() if k not in ("@data","@events")),
               "ramp changed earlier story contacts, metadata or encounters")
            staged[mid]=(result,lab.gon.serialize([None,role]),role_name+".png",lab.visual.png(atlas))
            rows[name]={"map":mid,"role":role_name,"id":eid,"cap":cap,"stand":stand,"face":face,"target":dest}
    for mid in CONFIG:
        folder=out/str(mid);folder.mkdir()
        bundle=staged.get(mid,(sources[mid],roles[mid],*atlas0[mid]))
        files={}
        for filename,content in zip(("map.rxdata","role.rxdata",bundle[2]),(bundle[0],bundle[1],bundle[3])):
            (folder/filename).write_bytes(content);files[filename]=sha(content)
        surveys[mid]["files"]=files
    report={"maps":surveys,"rows":rows,"authored_pair":len(rows)==2,"viaducts_unmodified":[7048,7049,7050],
        "gate_armed":False,"native":False,"installer":False}
    (out/"receipt.json").write_bytes(enc(report))
    print("MAPID_GALAR_G05_DUSTY_MIRROR_RAMP_SOURCE_OK held_actions=%d blocked=%s native=false"%(len(rows),str(not rows).lower()))
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
