"""Source-only pilot for the two approved dry northern Wild Area boards."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell
from galar_g05_giants_mirror_dry_stage import blob,ck

BOARDS=(
  ("motostoke_riverbank","36-motostoke-riverbank-v2",7048,(37,27),
   ("d2fed0200302d41604179d44c893aab4cf3e6be0","0b6a77391c8fc8b95527de28d3be4e4291e99101"),
   ("East Lake Axewell",47,"ponte a pé"),("Bridge Field",47,"terra firme"),(7042,7049)),
  ("bridge_field","37-bridge-field-v3",7049,(48,31),
   ("6cac5439e1dc27e14fac86fe05d62f168e4a00da","dec49eef9ac26c20430eca775fdbe383ccaabd8a"),
   ("Motostoke Riverbank",47,"terra firme"),("Stony Wilderness",53,"terra firme"),(7048,7050)),
)
ROAD=(197,165,113)
MIN_PIXELS=350
def sha(b):return sha256(b).hexdigest()

def pilot(art,template,tables,root,b):
    key,slug,mid,(w,h),pins,sc,nc,peers=b
    meta,png=((art/(slug+ext)).read_bytes() for ext in (".json",".png"))
    row=json.loads(meta);geo=row["geometria"]
    ck(tuple(map(blob,(meta,png)))==pins and sha(png)==row["sha256_imagem"] and
       row["dimensoes_grade"]==[w,h] and row["tile_px"]==32 and
       row["apenas_geometria_visual"] and not row["integrado"],"unapproved north wild board")
    sname,sx,snote=sc;nname,nx,nnote=nc
    ck(["S",sname,sx,100,snote] in geo["walk_intent"] and
       ["N",nname,nx,0,nnote] in geo["walk_intent"],"approved dry peers changed")
    reg=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]["galar:swsh:"+key]
    ck((reg["owner"],reg["id"],reg["state"])==("galar",mid,"reserved"),"registry role conflict")
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"bad signed image")
    p=im.load();s=(sx*w//100,h-1);n=(nx*w//100,0);is_=(s[0],h-2);in_=(n[0],1)
    main=geo["terrain"]["paths"][0]
    ck(len(main)>=5 and main[0][0]==sx and main[-1]==[nx,0] and
       all(a[1]>z[1] for a,z in zip(main,main[1:])),"main painted lane moved")
    def x_at(y):
        y=(100*(y+0.5))/h
        for a,z in zip(main,main[1:]):
            if z[1]<=y<=a[1]:
                return (a[0]+(z[0]-a[0])*(y-a[1])/(z[1]-a[1]))*w/100
        return (sx if y>main[0][1] else nx)*w/100
    def count(x,y):
        return sum(all(abs(u-v)<=9 for u,v in zip(p[x*32+i,y*32+j][:3],ROAD))
                   for i in range(32) for j in range(32))
    counts={(x,y):count(x,y) for y in range(h)
            for x in range(1,w-1) if abs((x+0.5)-x_at(y))<=3.0 or (x,y) in (s,n,is_,in_)}
    lane={q for q,v in counts.items() if 0<q[1]<h-1 and v>=MIN_PIXELS}
    active=set(lab.distances(is_,lane)) if is_ in lane else set()
    # Treat only the proved painted dirt. Never infer deck or water passability
    # from a schematic path annotation or borrow a different board's masks.
    proven=in_ in active and len(active)<w*h//4 and all(counts.get(q,0)>=MIN_PIXELS for q in (s,n,is_,in_))
    proof={"map":mid,"art":sha(png),"south":[s,is_,2,peers[0]],"north":[n,in_,8,peers[1]],
           "mode":"both_dry_contacts_sealed" if proven else "paint_survey_only",
           "connected":len(active),"gates_armed":False,
           "encounters":False,"native":False,"installer":False,
           "paint_by_row":[[y,[[x,c] for (x,z),c in counts.items() if z==y and c>=120]] for y in range(h)]}
    out=root/str(mid);out.mkdir()
    if proven:
        masks=[[15]*w for _ in range(h)]
        for x,y in active:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in active)
        label="QA_Galar_WildNorth_"+str(mid)
        raw,role,atlas=lab.layer.materialize(visual.render_layers(im,active,set(),w,h),masks,set(),template,tables,1,label)
        g=lab.gon.loads(raw).attrs
        dims,tiles=lab.gon.table_values(g["@data"])
        pflags=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        ck(dims==(3,w,h,3) and not g["@events"] and not g["@encounter_list"] and all(
           (pflags[t]&15)==masks[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(tiles) if t),"changed masked ground")
        check_cell(raw,role,s,is_,2);check_cell(raw,role,n,in_,8)
        buffer=io.BytesIO();atlas.save(buffer,format="PNG",optimize=False)
        for fname,data in ((f"Map{mid}.rxdata",raw),("role.rxdata",lab.gon.serialize([None,role])),
                           (label+".png",buffer.getvalue())):
            (out/fname).write_bytes(data)
            proof.setdefault("files",{})[fname]=sha(data)
    for point in (s,is_,n,in_):
        print(f"NORTH_SPINE_PAINT map={mid} xy={point} pixels={counts.get(point,0)}",flush=True)
    print(f"NORTH_SPINE_RESULT map={mid} mode={proof['mode']} connected={len(active)}",flush=True)
    return proof

def stage(art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and seed.resolve().parent==tmp and
       not out.is_symlink() and not out.exists(),"fresh scratch required")
    _,template,tables=lab.donor_interior(seed)
    out.mkdir()
    rows=[pilot(art,template,tables,out,b) for b in BOARDS]
    n=sum(r["mode"]=="both_dry_contacts_sealed" for r in rows)
    (out/"receipt.json").write_text(json.dumps({"boards":rows,"gates_armed":False,"native":False},
        sort_keys=True)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G05_NORTH_SPINE_STRUCTURAL_OK boards=2 dry_candidates={n} gates_armed=false native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
