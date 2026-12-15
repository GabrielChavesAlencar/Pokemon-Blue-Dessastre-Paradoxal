"""Add the exact East Lake pedestrian approach to an isolated layered base."""
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
import numpy as np
from PIL import Image
import galar_g02_axewell_land_layers as land
from galar_g02_six_map_bundle import check_cell
import galar_g02_wedgehurst_lab_stage as lab

GO=land.GO
NORTH=((47,0),(47,1),8)
DECK={(47,y) for y in range(1,10)}|{(46,9),(46,10),(45,9),(45,10)}
SHORE=(45,10)
BODY_PIN="920cc08e7c7405b235551f60e75ec20a36798331f95ca8db309c0e90e1a9a559"
def sha(b):return sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)

def stage(art,archive,out):
    t=Path(os.environ["RUNNER_TEMP"]).resolve()
    need(os.getenv("GITHUB_ACTIONS")=="true" and archive.resolve().parent==t and out.resolve().parent==t and
         not out.is_symlink() and not out.exists(),"fresh isolated candidate")
    base=out.with_name(out.name+"-base")
    land.stage(art,archive,base)
    out.mkdir()
    original=(base/"east.rxdata").read_bytes()
    role_base=GO.loads((base/"east-role.rxdata").read_bytes())[1]
    before=GO.loads(original).attrs
    meta=(art/"31-east-lake-axewell-v2.json").read_bytes()
    png=(art/"31-east-lake-axewell-v2.png").read_bytes()
    board=json.loads(meta)
    cfg=land.MAPS["east"]
    need(lab.blob(meta)==cfg["meta"] and sha(png)==BODY_PIN and cfg["mid"]==7042 and
        board["dimensoes_grade"]==[58,66] and not board["integrado"] and
        {"neighbor":"motostoke-riverbank","anchor_global":[370,517],"anchor_local_grid":[47.25,5.5],
         "direction":"N","kind":"bridge dry visual, 3-cell threshold at center","active":False}
          in board["geometria"]["visual_neighbor_proposals"],"unapproved physical approach")
    raw_atlas,template,tables=land.r.core.prior.palette_inputs(archive)
    donor=Image.open(io.BytesIO(raw_atlas)).convert("RGBA")
    need(sha(donor.crop((224,0,256,32)).tobytes())==land.GRASS_SHA,"exact grass source changed")
    im=np.asarray(Image.open(io.BytesIO(png)).convert("RGBA"))
    layers,water,_void,_obstacles,stairs,grass,_trees=land.render_art(im,board,cfg,donor)
    _,_,road,_,_=land.masks(im)
    w,h=58,66
    def region(x,y):return np.s_[32*y:32*(y+1),32*x:32*(x+1)]
    def counts(x,y):
        q=region(x,y);plate=im[q][:,:,:3]
        return tuple(map(int,(np.count_nonzero(road[q]),
             np.count_nonzero(np.all(plate==[168,120,79],axis=-1)),np.count_nonzero(water[q]))))
    need(counts(47,0)==(1024,0,0) and counts(47,1)==(256,384,0) and
         all(counts(47,y)==(0,768,0) for y in range(2,9)) and
         counts(47,9)==(0,448,0) and counts(46,9)==(136,448,0) and
         counts(45,10)==(1020,0,0) and all(counts(*p)[2]==0 for p in DECK),
         "one of the pinned deck or land tiles contains non-validated pixels")
    dims,ids=GO.table_values(before["@data"]);pflags=GO.table_values(role_base.attrs["@passages"])[1]
    oldtags=GO.table_values(role_base.attrs["@terrain_tags"])[1]
    need(dims==(3,w,h,3) and not before["@events"] and not before["@encounter_list"],"wrong dry base")
    def flags_at(x,y):
        z=[pflags[t]&15 for j in range(3) if (t:=ids[j*w*h+y*w+x])]
        need(z and len(set(z))==1,"original directional semantics differ by layer")
        return z[0]
    old_masks=[[flags_at(x,y) for x in range(w)] for y in range(h)]
    old_active={(x,y) for y in range(h) for x in range(w) if old_masks[y][x]!=15}
    old_tall={(x,y) for y in range(h) for x in range(w) if any(
              oldtags[ids[j*w*h+y*w+x]]==10 for j in range(3) if ids[j*w*h+y*w+x])}
    extension=old_active|DECK
    # Source-safe fail closed: prove that the new deck reaches the existing
    # walkable bank rather than introducing a disconnected or grass landing.
    need(SHORE in old_active and SHORE not in old_tall and
         old_active&DECK and not (old_tall&DECK),"original dry shore not an accepted landing")
    active=lab.distances(NORTH[1],extension)
    need(SHORE in active and all(p in active for p in DECK),"pedestrian approach not four-way connected")
    changed=DECK-old_active
    masks=[[15]*w for _ in range(h)]
    for x,y in extension:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in extension)
    for x,y in old_active:
        delta=old_masks[y][x]^masks[y][x]
        allowed=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) in changed)
        need((delta&~allowed)==0 and (masks[y][x]&delta)==0,"altered old road directional masks")
    protected=[(22,9),(11,55)]
    need(all(old_masks[y][x]==masks[y][x] for x,y in protected),"existing first-visit contact neighborhood changed")
    label="QA_Galar_EastLakePedestrianNorth"
    body,role,atlas=land.r.core.materialize(layers,masks,old_tall,template,tables,1,label)
    raw=GO.loads(body).attrs
    # Never export an active transfer or convert a water piece into an encounter.
    need(all(v==raw[k] for k,v in before.items() if k!="@data") and not raw["@events"],
         "native metadata changed")
    check_cell(body,role,*NORTH)
    buffer=io.BytesIO();atlas.save(buffer,format="PNG",optimize=False)
    sealed={f"Map7042.north-draft.rxdata":body,"role.rxdata":GO.serialize([None,role]),label+".png":buffer.getvalue()}
    for k,v in sealed.items():(out/k).write_bytes(v)
    receipt={"map":7042,"native":False,"installer":False,"gates_armed":False,
        "authored_north":NORTH,"visual_peer":7048,"old_native_body":sha(original),
        "signed_art":sha(png),"new_dry_tiles":sorted(changed),"grass_unchanged":True,
        "no_transfer_pages":True,"requires_recomposition_with_existing_7334_7335":True,
        "files":{k:sha(v) for k,v in sealed.items()}}
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G05_AXEWELL_PEDESTRIAN_NORTH_SOURCE_OK map=7042 dry_added={len(changed)} gates_armed=false native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
