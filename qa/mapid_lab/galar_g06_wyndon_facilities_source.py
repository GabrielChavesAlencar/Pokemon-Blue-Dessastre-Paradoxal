"""Materialize approved hotel and Rose lobby floors, leaving every portal inert."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell

ROOMS={
 "wyndon_hotel":("25-wyndon-hotel-saguao-v1","35429c530c58c50f033d03a90d6036667e79ee16",
   "a3c2b4698c4596c97642cdd707dc69c82403014e",(34,24)),
 "rose_reception":("27-rose-tower-recepcao-v1","9a31b54f19a3c8139b02824fe29425f79186953b",
   "06464516f1d3f4b7c30e756616863e1282278599",(30,23)),
}
def box(x0,y0,x1,y1):
    return {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)}
def sha(b):return sha256(b).hexdigest()
def enc(r):return (json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(art,seed,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.resolve().parent==t and
       not out.is_symlink() and seed.resolve().parent==t,"require fresh isolated stage")
    _,template,tables=lab.donor_interior(seed)
    out.mkdir();r={}
    for key,(slug,mp,pp,(w,h)) in ROOMS.items():
        src,png=((art/(slug+ext)).read_bytes() for ext in (".json",".png"))
        j=json.loads(src)
        ck((lab.blob(src),lab.blob(png))==(mp,pp) and j["tile_grid"]==[w,h] and
           j["drawing_only"] and not j["playable"] and j["map_id"] is None and j["collision"] is None and
           not j["events"] and not j["warps"],"room shape not the approved art")
        im=Image.open(io.BytesIO(png)).convert("RGBA");p=im.load()
        ck(im.size==(w*32,h*32) and im.getchannel("A").getextrema()==(255,255),"exact image shape lost")
        xy=lambda x,y:p[x*32+16,y*32+16][:3]
        if key=="wyndon_hotel":
            # Only the public lobby between framed floor and center ring;
            # sofas/flanking private decorations and the elevated desk remain solid.
            ck(xy(17,22)==(125,53,45) and xy(17,21)==(81,68,71) and xy(17,10)==(91,57,53) and
               xy(5,16)==(184,224,248),"hotel threshold/furniture check failed")
            contacts={"street":((17,22),(17,21),2)}
            public=box(8,11,25,21);floor=public
            witnesses=[(17,11),(9,16),(24,17)]
            no_walk=box(0,0,33,10)|box(4,15,7,18)|box(26,15,29,18)
        else:
            # Rose reception's dark planter separates two paved aisles.
            ck(xy(15,21)==(150,171,174) and xy(15,20)==(132,130,158) and xy(15,7)==(84,98,115) and
               xy(15,8)==(132,130,158) and xy(15,15)==(47,66,88),"Rose threshold/planter check failed")
            contacts={"from_plaza":((15,21),(15,20),2),"elevator":((15,7),(15,8),8)}
            floor=box(9,8,20,10)|box(9,20,20,20)|box(9,11,10,19)|box(20,11,20,19)
            witnesses=[(15,8),(9,16),(20,16)]
            no_walk=box(11,11,19,19)|box(0,0,29,7)
        start=next(iter(contacts.values()))[1]
        explored=lab.distances(start,floor)
        ck(set(explored)==floor and set(witnesses)<=floor and not floor&no_walk and
           not any(cap in floor for cap,_,_ in contacts.values()) and
           all(0<x<w-1 and 0<y<h-1 for x,y in floor),"floor crossed a designed obstacle")
        masks=[[15]*w for _ in range(h)]
        for x,y in floor:
            masks[y][x]=sum(b for b,u,v,_ in lab.DIRS if (x+u,y+v) not in floor)
        label="QA_GalarG06_Facility_"+key
        raw,role,atlas=lab.layer.materialize(visual.render_layers(im,floor,set(),w,h),masks,set(),template,tables,1,label)
        v=lab.gon.loads(raw).attrs
        dims,ids=lab.gon.table_values(v["@data"])
        _,passage=lab.gon.table_values(role.attrs["@passages"])
        _,tags=lab.gon.table_values(role.attrs["@terrain_tags"])
        ck(dims==(3,w,h,3) and not v["@events"] and not v["@encounter_list"] and
           all((passage[id]&15)==masks[(i//w)%h][i%w] and tags[id]!=10 for i,id in enumerate(ids) if id),
           "new terrain or events appeared")
        for touch in contacts.values():check_cell(raw,role,*touch)
        buf=io.BytesIO();atlas.save(buf,format="PNG",optimize=False)
        files={key+".rxdata":raw,key+"-role.rxdata":lab.gon.serialize([None,role]),label+".png":buf.getvalue()}
        for n,b in files.items():(out/n).write_bytes(b)
        r[key]={"files":{n:sha(b) for n,b in files.items()},"art":sha(png),"caps":contacts,
             "surface_cells":len(floor),"witness_walks":[[p,explored[p]] for p in witnesses],"map_id":None,
             "nonwalkable":sorted(no_walk),"events":0,"transfers":0}
        print(f"GALAR_G06_FACILITY_DRY_ROOM role={key} floor={len(floor)} contacts_held={len(contacts)} native=false")
    (out/"receipt.json").write_bytes(enc({"rooms":r,"gates_armed":False,"native":False,"installer":False}))
    print("MAPID_GALAR_G06_WYNDON_HOTEL_ROSE_RECEPTION_SOURCE_OK rooms=2 held_contacts=3 events=0 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
