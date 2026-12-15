"""Stage the Bridge Field to Stony shoulder pair, not an elevated crossing."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g02_south_delta as pins
import galar_post_ceremony_sealed_layouts as visual
import galar_g05_giants_mirror_dry_stage as mirror
import galar_g05_stony_east_dry_stage as stony
import galar_g05_stony_mirror_pair as e_pair
import galar_g05_north_spine_split_pair as w_pair
from galar_g02_six_map_bundle import check_cell
from galar_g05_axewell_riverbank_pair import plane

ROWS={
 "bridge_to_stony":{"map":7049,"event":7578,"cap":[25,0],"stand":[25,1],"face":8,"target":[7050,30,26,8]},
 "stony_to_bridge":{"map":7050,"event":7579,"cap":[30,27],"stand":[30,26],"face":2,"target":[7049,25,1,2]}
}
def sha(data):return sha256(data).hexdigest()
def enc(data):return (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(ok,label):
    if not ok:raise ValueError(label)
def run(art,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and seed.resolve().parent==tmp and
       out.resolve().parent==tmp and not out.exists() and not out.is_symlink(),"isolated proof only")
    west,east,giant,stony_prior=[tmp/("g05-stony-south-"+n) for n in ("west","east","giant","stony-prior")]
    w_pair.stage(art,seed,west)
    stony.stage(art,seed,east)
    mirror.stage(art,seed,giant)
    e_pair.stage(east,giant,stony_prior)
    wr,json_e,pr=[json.loads((d/"receipt.json").read_bytes()) for d in (west,east,stony_prior)]
    wb=wr["maps"]["7049"]
    ck(wb["north"]==[[25,0],[25,1],8] and wb["blocked_bands"]==[5,27] and
       json_e["map"]==7050 and json_e["east"]==[[57,9],[56,9],6] and not json_e["bridge_walkable"] and
       not any(x["native"] for x in (wr,json_e,pr)) and not wr["gates_armed"] and not pr["guard_mounted"],
       "wrong or active earlier source stage")
    pc=(pins.load_checked(stony_prior,"Map7050.candidate.rxdata",pr["maps"]["7050"]))
    before=lab.gon.loads(pc).attrs
    ck(set(before["@events"])=={7570} and not before["@encounter_list"],"original Stony east page differs")
    w,h=stony.W,stony.H
    pixs=(art/(stony.SLUG+".png")).read_bytes()
    meta=(art/(stony.SLUG+".json")).read_bytes()
    ck((stony.blob(meta),stony.blob(pixs))==stony.PINS and
       sha(pixs)==json.loads(meta)["sha256_imagem"],"wrong Stony approved art")
    # The older receipt field is a hash of its rebuilt native atlas, not
    # the raw authored PNG. Verify the two asset identities separately.
    pins.load_checked(east,stony.ROLE+".png",json_e["art_sha256"])
    im=Image.open(io.BytesIO(pixs)).convert("RGBA");p=im.load()
    target=(197,165,113)
    def count(x,y):
        return sum(all(abs(a-b)<=9 for a,b in zip(p[x*32+i,y*32+j][:3],target))
               for j in range(32) for i in range(32))
    ck([count(30,y) for y in range(24,28)]==[448,1016,1016,1012],
       "signed Stony south painted approach changed")
    # South lamps and elevated deck only appear in the bitmap. Rows 23–24
    # remain solid; a painted glimpse underneath does not prove traversal.
    new={(x,y) for x in range(28,33) for y in (25,26) if count(x,y)>=350}
    southern=set(lab.distances((30,26),new))
    ck(southern=={(29,25),(30,25),(30,26),(31,26)},"unexpected southern safe shoulder")
    role_prior=lab.gon.loads(pins.load_checked(east,"role.rxdata",json_e["role_sha256"]))[1]
    dims,tiles=lab.gon.table_values(before["@data"])
    _,tile_flags=lab.gon.table_values(role_prior.attrs["@passages"])
    ck(dims==(3,w,h,3),"wrong Stony map dimensions")
    prev_masks={}
    for y in range(h):
        for x in range(w):
            cell={tile_flags[t]&15 for z in range(3) if (t:=tiles[z*w*h+y*w+x])}
            ck(len(cell)==1,"invalid prior masks")
            prev_masks[(x,y)]=next(iter(cell))
    old={pt for pt,v in prev_masks.items() if v!=15}
    ck(not old&southern and all(y not in (23,24) for x,y in old),"prior east role walked on the viaduct")
    joined=old|southern
    masks=[[15]*w for _ in range(h)]
    for x,y in joined:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in joined)
    ck(all(masks[y][x]==prev_masks[(x,y)] for x,y in old) and
       all(all(f==15 for f in masks[y]) for y in (23,24)) and
       set(lab.distances((56,9),joined))==old,
       "a directional bypass or existing path changed")
    _,tpl,tables=lab.donor_interior(seed)
    name="QA_Galar_Stony_SouthAndEast"
    st_raw,st_role,st_atlas=lab.layer.materialize(visual.render_layers(im,joined,set(),w,h),masks,set(),tpl,tables,1,name)
    st_full=pages.mount_only_pages(st_raw,before["@events"])
    ck(lab.gon.loads(st_full).attrs["@events"]==before["@events"],"lost original 7570 east event")
    check_cell(st_full,st_role,*stony.EAST)
    wbroot=west/"7049"
    wbraw=pins.load_checked(wbroot,"Map7049.candidate.rxdata",wb["files"]["Map7049.candidate.rxdata"])
    wbrole=lab.gon.loads(pins.load_checked(wbroot,"role.rxdata",wb["files"]["role.rxdata"]))[1]
    ck(set(lab.gon.loads(wbraw).attrs["@events"])=={7575},"lost original 7575 south event")
    bodies={7049:wbraw,7050:st_full};roles={7049:wbrole,7050:st_role}
    materialized={}
    out.mkdir()
    for key,row in ROWS.items():
        mid,eid=row["map"],row["event"]
        cap,stand=tuple(row["cap"]),tuple(row["stand"])
        face=row["face"];base=bodies[mid];role=roles[mid]
        check_cell(base,role,cap,stand,face)
        peer=next(r for r in ROWS.values() if r["map"]!=mid)
        ck(row["target"]==[peer["map"],*peer["stand"],10-peer["face"]],"signed target not exact reciprocal")
        x,y=stand;dy=1 if face==8 else -1
        here,inner=plane(base,role,stand),plane(base,role,(x,y+dy))
        out_bit,in_bit=((1,8) if dy==1 else (8,1))
        ck(here and inner and all(not (r[0]&out_bit) and r[2]!=10 for r in here) and
           all(not (r[0]&in_bit) and r[2]!=10 for r in inner),"unwalkable inland from destination")
        old_fields=lab.gon.loads(base).attrs
        ck(not any((e.attrs["@x"],e.attrs["@y"]) in (cap,stand) for e in old_fields["@events"].values()),
           "new gate overlaps existing event or action stance")
        cond=f"defined?(BlueGalarBridgeStonyGate) && BlueGalarBridgeStonyGate.authorize!(:{key},self)".encode("ascii")
        e=pages.action(eid,*cap,"GALAR_BRIDGE_STONY_"+key.upper(),[
            pages.cmd(111,0,12,cond),pages.cmd(201,1,0,*row["target"],0),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
        raw=pages.mount_only_pages(base,{eid:e})
        fields=lab.gon.loads(raw).attrs
        ck(fields["@events"]=={**old_fields["@events"],eid:e} and
           all(v==fields[k] for k,v in old_fields.items() if k!="@events"),"unexpected behavior outside held page")
        (out/f"Map{mid}.candidate.rxdata").write_bytes(raw);materialized[str(mid)]=sha(raw)
    rgb=io.BytesIO();st_atlas.save(rgb,format="PNG",optimize=False)
    st_roles=lab.gon.serialize([None,st_role]);(out/"stony-role.rxdata").write_bytes(st_roles)
    (out/(name+".png")).write_bytes(rgb.getvalue())
    report={"maps":materialized,"rows":ROWS,"south_cells":sorted(southern),"east_unchanged":True,
      "stony_roles":sha(st_roles),"stony_atlas":sha(rgb.getvalue()),"old_pages":{"7049":[7575],"7050":[7570]},
      "installed":False,"native":False,"gates_armed":False,"closed_viaduct_rows":[23,24]}
    (out/"receipt.json").write_bytes(enc(report))
    print("MAPID_GALAR_G05_BRIDGE_STONY_SPLIT_PAIR_SOURCE_OK paired=2 new_dry=4 raised_rows_closed=true gates_armed=false native=false")
if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
