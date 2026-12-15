"""Add the verified east-to-inner-north Stony dirt; keep the north outlet held."""
from hashlib import sha256
from pathlib import Path
import io,json,math,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g05_stony_east_dry_stage as stony
import galar_g05_bridge_stony_source as prior
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell

SOUTH=((30,27),(30,26),2)
NORTH=(29,4)
EAST=((57,9),(56,9),6)
def sha(b):return sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def near(px,py,a,b,w,h):
    ax,ay=a[0]*w/100,a[1]*h/100
    dx,dy=(b[0]-a[0])*w/100,(b[1]-a[1])*h/100
    x,y=px+.5-ax,py+.5-ay
    f=max(0,min(1,(x*dx+y*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-f*dx,y-f*dy)<=2.6
def stage(art,seed,out):
    rt=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.resolve().parent==rt and
       not out.is_symlink() and seed.resolve().parent==rt,"isolated source only")
    audited=rt/"g05-stony-north-previous"
    prior.run(art,seed,audited)
    sr=json.loads((audited/"receipt.json").read_bytes())
    ck(not sr["native"] and not sr["gates_armed"] and sr["closed_viaduct_rows"]==[23,24] and
       sr["old_pages"]["7050"]==[7570],"prior sealed split candidate changed")
    old=load_checked(audited,"Map7050.candidate.rxdata",sr["maps"]["7050"])
    oldrole=lab.gon.loads(load_checked(audited,"stony-role.rxdata",sr["stony_roles"]))[1]
    prev=lab.gon.loads(old).attrs
    ck(set(prev["@events"])=={7570,7579} and not prev["@encounter_list"],"original two portals must remain")
    j,png=((art/(stony.SLUG+ext)).read_bytes() for ext in (".json",".png"))
    board=json.loads(j);geo=board["geometria"]
    ck((stony.blob(j),stony.blob(png))==stony.PINS and board["sha256_imagem"]==sha(png) and
       ["N","Dusty Bowl",48,0,"rampa"] in geo["walk_intent"] and
       ["viaduto elevado, não atravessável neste plano",49,84] in geo["rendered_props"],
       "the original northern proposal or elevation restriction changed")
    im=Image.open(io.BytesIO(png)).convert("RGBA");pix=im.load()
    w,h=stony.W,stony.H
    ck(im.size==(w*32,h*32),"paintboard sizing")
    def count(x,y):
        return sum(all(abs(a-b)<=9 for a,b in zip(pix[x*32+i,y*32+j][:3],(197,165,113)))
               for j in range(32) for i in range(32))
    trail=geo["terrain"]["paths"]
    segments=[(a,b) for lane in (trail[0],trail[2]) for a,b in zip(lane,lane[1:])]
    corridor={(x,y) for y in range(4,23) for x in range(1,w-1) if
          any(near(x,y,a,b,w,h) for a,b in segments) and count(x,y)>=350}
    reach=set(lab.distances(EAST[1],corridor))
    # The planned north entrance is not a safe exterior contact: the raster
    # above the end of the trail is predominantly rim/void. Don't create one.
    ck(len(reach)==len(corridor)==77 and NORTH in reach and count(*NORTH)==1024 and
       [count(29,y) for y in range(4)]==[0,0,0,124],
       "exact reviewed dry north endpoint changed")
    dims,ids=lab.gon.table_values(prev["@data"])
    _,passage=lab.gon.table_values(oldrole.attrs["@passages"])
    ck(dims==(3,w,h,3),"prior map dimensions changed")
    oldflags={}
    for x in range(w):
      for y in range(h):
        f={passage[v]&15 for z in range(3) if (v:=ids[z*w*h+y*w+x])}
        ck(len(f)==1,"old native layers disagree on collision")
        oldflags[(x,y)]=next(iter(f))
    dry={p for p,f in oldflags.items() if f!=15}
    previous_south=set(lab.distances(SOUTH[1],dry))
    new=dry|reach
    ee=set(lab.distances(EAST[1],new));es=set(lab.distances(SOUTH[1],new))
    ck(len(es)==4 and previous_south==es and not es&ee and NORTH in ee and ee|es==new,
       "changed old split or created a raised-viaduct bypass")
    masks=[[15]*w for _ in range(h)]
    for x,y in new:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in new)
    for x,y in dry:
        delta=oldflags[x,y]^masks[y][x]
        allowed=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) in reach-dry)
        ck(not (delta&~allowed) and not (masks[y][x]&delta),"changed old permissions outside new dirt")
    ck(all(all(f==15 for f in masks[y]) for y in (0,1,2,3,23,24)),
       "unproven northern threshold or viaduct rows no longer sealed")
    _,tpl,tables=lab.donor_interior(seed)
    label="QA_Galar_Stony_InnerNorth"
    raw,role,atlas=lab.layer.materialize(visual.render_layers(im,new,set(),w,h),masks,set(),tpl,tables,1,label)
    final=pages.mount_only_pages(raw,prev["@events"])
    v=lab.gon.loads(final).attrs
    ck(all(val==v[k] for k,val in prev.items() if k!="@data"),"one of the approved existing portals was altered")
    _,tiles=lab.gon.table_values(v["@data"])
    _,passage=lab.gon.table_values(role.attrs["@passages"])
    _,tags=lab.gon.table_values(role.attrs["@terrain_tags"])
    ck(all((passage[id]&15)==masks[(i//w)%h][i%w] and tags[id]!=10 for i,id in enumerate(tiles) if id),
       "new ground changed terrain or other passage")
    check_cell(final,role,*EAST);check_cell(final,role,*SOUTH)
    out.mkdir()
    b=io.BytesIO();atlas.save(b,format="PNG",optimize=False)
    files={"Map7050.candidate.rxdata":final,"role.rxdata":lab.gon.serialize([None,role]),label+".png":b.getvalue()}
    for k,d in files.items():(out/k).write_bytes(d)
    (out/"receipt.json").write_bytes(enc({"map":7050,"files":{k:sha(d) for k,d in files.items()},
        "new_dry_cells":len(new-dry),"central_corridor_cells":len(reach),"inner_north":NORTH,
        "existing_pages":[7570,7579],"south_dry_unchanged":len(es),"north_exit_sealed":True,
        "closed_viaduct_rows":[23,24],"gates_armed":False,"native":False,"installer":False}))
    print(f"MAPID_GALAR_G05_STONY_INNER_NORTH_DRY_SOURCE_OK map=7050 new_dry={len(new-dry)} retained_pages=2 north_exit_sealed=true native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
