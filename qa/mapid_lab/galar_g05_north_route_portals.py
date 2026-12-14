"""Authorize only the actual V2 land approaches before assigning transport IDs."""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import numpy as np
import galar_g02_wedgehurst_lab_stage as lab
import galar_g04_g05_road_candidates as roads
import galar_g05_town_walks as towns
import galar_post_ceremony_sealed_layouts as visual

R7="07-rota-07-v2"
PATCH=(20,7)
ARCH_APPROACH=(21,3)
ARCH_ACTOR_ONLY=(21,2)
P7_START=(1,24)
P8_SOUTH=(29,71)
P8_NORTH=(30,1)

def sha(b):return sha256(b).hexdigest()

def stage(approved,seed,roads_out,towns_out,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
             "new hosted scratch only")
    original=json.loads((roads_out/"receipt.json").read_bytes())["rooms"]
    city=json.loads((towns_out/"receipt.json").read_bytes())["towns"]["circhester"]
    lab.need(city["reserved"]==7008 and city["entry"]==[22,41] and city["thresholds_sealed"][0]==[22,42],
             "Circhester south artwork changed")
    mid,(w,h),ms,ps,_,_,_=roads.BOARDS[R7]
    raw=(approved/(R7+".json")).read_bytes()
    png=(approved/(R7+".png")).read_bytes()
    lab.need(lab.blob(raw)==ms and sha(png)==ps and original[R7]["reserved_id"]==mid==7017,
             "Route 7 signed source does not match")
    doc=json.loads(raw)
    m=doc["geometria"]["visual_mask_rows"]
    im=Image.open(io.BytesIO(png)).convert("RGBA")
    rgb=np.asarray(im,dtype=np.int16)[:,:,:3]
    # A grass-painted tile covers part of a continuous road at its bend.
    # Only that one visually proven mixed tile becomes walkable. The next
    # grass tile is not the road. Do not activate encounter production in CI.
    sw=np.median(rgb[5*32+10:5*32+22,21*32+10:21*32+22],axis=(0,1))
    def tan(x,y):
        return int(np.all(np.abs(rgb[y*32:(y+1)*32,x*32:(x+1)*32]-sw)<=10,axis=2).sum())
    lab.need(m[7][20]==m[7][21]=="G" and tan(20,7)==448 and tan(21,7)==44 and tan(19,7)==984,
             "Route 7 road/grass overlap differs from the approved frame")
    d={(x,y) for y in range(3,h-1) for x in range(1,w-1) if m[y][x]=="P"}|{PATCH}
    witness=roads.distances(P7_START,d)
    lab.need(len(witness)==342 and witness.get(PATCH)==36 and witness.get(ARCH_APPROACH)==41 and
             witness.get((64,25))==68 and ARCH_ACTOR_ONLY not in d and
             ARCH_APPROACH not in roads.distances(P7_START,d-{PATCH}),"Route 7 approach, blocker or reachability changed")
    d=set(witness)
    grass={PATCH}
    flags=[[15]*w for _ in range(h)]
    for x,y in d:
        flags[y][x]=sum(b for b,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in d)
    _,tpl,tables=lab.donor_interior(seed)
    layers=visual.render_layers(im,d,grass,w,h)
    bands,edges=roads.split_bands(layers,flags,d,w,h)
    out.mkdir(); encoded=[]
    for i,(lo,hi,count) in enumerate(bands):
        mask=[x[:] for x in flags[lo:hi]]
        for x in range(w):
            mask[0][x]|=8
            mask[-1][x]|=1
        cut=[v.crop((0,lo*32,w*32,hi*32)) for v in layers]
        tag_cells={(x,y-lo) for x,y in grass if lo<=y<hi}
        final,role,atlas=lab.layer.materialize(cut,mask,tag_cells,tpl,tables,1,f"QA_Galar05_R7North_{i}")
        a=lab.gon.loads(final).attrs
        dim,cells=lab.gon.table_values(a["@data"])
        p=lab.gon.table_values(role.attrs["@passages"])[1]
        t=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dim==(3,w,hi-lo,3) and not a["@events"] and not a["@encounter_list"] and
                 all((p[v]&15)==mask[(j//w)%(hi-lo)][j%w] for j,v in enumerate(cells) if v) and
                 {(j%w,(j//w)%(hi-lo)) for j,v in enumerate(cells) if v and t[v]==10}==tag_cells,
                 "compiled Route 7 does not match the authorized tile")
        role_data=lab.gon.serialize([None,role]); picture=lab.visual.png(atlas)
        for s,b in ((".rxdata",final),("-role.rxdata",role_data),("-atlas.png",picture)):
            (out/(f"r7-{i}"+s)).write_bytes(b)
        encoded.append({"map_id":None,"global_y":[lo,hi],"variants":count,"map_sha256":sha(final),
                        "role_sha256":sha(role_data),"atlas_sha256":sha(picture)})
    r8=original["08-rota-08-v2"]
    lab.need(r8["reserved_id"]==7018 and r8["origin"]==list(P8_SOUTH) and
             [list(P8_NORTH),103] in r8["destinations"] and all(x["map_id"] is None for x in r8["bands"]),
             "candidate Route 8 is not the exact approved Steamdrift road")
    for i,row in enumerate(r8["bands"],1):
        lab.need(sha((roads_out/f"08-rota-08-v2-band-{i}.rxdata").read_bytes())==row["native_format_sha256"],
                 "Route 8 band tampered")
    for i,row in enumerate(city["bands"]):
        lab.need(sha((towns_out/f"circhester-band-{i}.rxdata").read_bytes())==row["map_sha256"],
                 "Circhester band tampered")
    seams=[
       {"a":[7017,ARCH_ACTOR_ONLY,ARCH_APPROACH],"b":[7018,(29,72),P8_SOUTH],"story_condition_mounted":False,"open":False},
       {"a":[7018,(30,0),P8_NORTH],"b":[7008,(22,42),(22,41)],"story_condition_mounted":False,"open":False},
    ]
    (out/"receipt.json").write_text(json.dumps({"r7":encoded,"r7_sealed_band_edges":edges,"r8":r8["bands"],
      "circhester":city["bands"],"seams":seams,"r7_bridge_route_steps":68,"signed_grass_only":PATCH,
      "warps":0,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G05_NORTH_ROUTE_APPROACHES_OK routes=2 city=1 added_grass=1 warps=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
