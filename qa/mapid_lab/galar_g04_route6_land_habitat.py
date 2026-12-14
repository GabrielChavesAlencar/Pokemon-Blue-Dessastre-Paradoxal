"""Build legal grass-only Route 6 habitat in scratch, without scheduling encounters."""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from PIL import Image

import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g04_g05_road_candidates import BOARDS
from galar_g04_route6_story_seats import walk

SLUG="06-rota-06-v2"
EAST=(63,42)
WEST=(1,11)

def sha(x):return sha256(x).hexdigest()
def adjacent(pt):
    x,y=pt
    return {(x+dx,y+dy) for _,dx,dy,_ in lab.DIRS}

def groups(pending):
    left=set(pending)
    result=[]
    while left:
        first=min(left)
        connected=set(walk(first,left,set()))
        left-=connected
        result.append(connected)
    return result

def stage(art,seed,roads,seats,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
             "fresh habitat output only")
    meta=(art/(SLUG+".json")).read_bytes()
    png=(art/(SLUG+".png")).read_bytes()
    mid,(w,h),git,pin,*_=BOARDS[SLUG]
    lab.need(mid==7016 and lab.blob(meta)==git and sha(png)==pin,"not the signed V2 artwork")
    mask=json.loads(meta)["geometria"]["visual_mask_rows"]
    road={(x,y) for x in range(1,w-1) for y in range(1,h-1) if mask[y][x]=="P"}
    grass={(x,y) for x in range(1,w-1) for y in range(1,h-1) if mask[y][x]=="G"}
    contact=json.loads(seats.read_bytes())
    lab.need(contact["reserved_id"]==7016 and contact["original_steps"]==97 and not contact["mounted"],
             "unverified story contacts")
    pinned_roads=json.loads((roads/"receipt.json").read_bytes())["rooms"][SLUG]
    lab.need(pinned_roads["approved_image_sha256"]==pin and pinned_roads["reserved_id"]==7016,"wrong road data")
    blocked={tuple(c["actor"]) for c in contact["contacts"].values()}
    protected={tuple(c["stand"]) for c in contact["contacts"].values()}|{EAST,WEST}
    normal=walk(EAST,road,set())
    lab.need(normal.get(WEST)==97 and walk(EAST,road,blocked).get(WEST)==97,"invalid dry path at baseline")
    early={p for p,t in normal.items() if t<=36}
    legal=set()
    skipped=[]
    candidates=[]
    sealed_contacts=set()
    for index,g in enumerate(groups(grass),1):
        borders=set().union(*(adjacent(p) for p in g))&road
        trial=road|legal|g
        entrances=borders&set(normal)
        verdict=(not entrances or bool(entrances&(early|protected|blocked)) or
                 walk(EAST,trial,blocked).get(WEST)!=97 or walk(EAST,trial,set()).get(WEST)!=97)
        if verdict:
            skipped.append({"group":index,"cells":len(g)})
            continue
        legal|=g
        isolated=borders-entrances
        for cell in isolated:
            for grass_cell in adjacent(cell)&g:
                sealed_contacts.add((cell,grass_cell))
                sealed_contacts.add((grass_cell,cell))
        candidates.append({"group":index,"cells":len(g),"road_entries":sorted(entrances),
                           "road_contacts_kept_sealed":sorted(isolated)})
    lab.need(legal and not legal&(road|early|protected|blocked),"no safe habitat in approved grass")
    traversable=road|legal
    flags=[[15]*w for _ in range(h)]
    for x,y in traversable:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in traversable or ((x,y),(x+dx,y+dy)) in sealed_contacts)
    _,tpl,tables=lab.donor_interior(seed)
    image=Image.open(io.BytesIO(png)).convert("RGBA")
    layers=visual.render_layers(image,road,grass,w,h)
    out.mkdir()
    rendered={}
    all_marked=set()
    for i,b in enumerate(pinned_roads["bands"],1):
        lo,hi=b["range_y"]
        name=f"{SLUG}-band-{i}"
        raw=(roads/(name+".rxdata")).read_bytes()
        lab.need(sha(raw)==b["native_format_sha256"] and b["map_id"] is None,"wrong baseline band")
        h2=hi-lo
        band_flags=[row[:] for row in flags[lo:hi]]
        band_flags[0]=[x|8 for x in band_flags[0]]
        band_flags[-1]=[x|1 for x in band_flags[-1]]
        strip=[im.crop((0,lo*32,w*32,hi*32)) for im in layers]
        g={(x,y-lo) for x,y in legal if lo<=y<hi}
        body,role,atlas=lab.layer.materialize(strip,band_flags,g,tpl,tables,1,f"QA_Galar04_R6Grass{i}")
        m=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(m["@data"])
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        masks=lab.gon.table_values(role.attrs["@passages"])[1]
        marked={(j%w,(j//w)%h2) for j,t in enumerate(tiles) if t and tags[t]==10}
        lab.need(dims==(3,w,h2,3) and marked==g and not (m["@events"] or m["@encounter_list"]) and
          all((masks[t]&15)==band_flags[(j//w)%h2][j%w] for j,t in enumerate(tiles) if t),
          "encounter habitat has unsafe tiles or unapproved motion")
        all_marked|={(x,y+lo) for x,y in marked}
        role_raw=lab.gon.serialize([None,role])
        art_raw=lab.visual.png(atlas)
        for suffix,data in ((".rxdata",body),("-role.rxdata",role_raw),("-atlas.png",art_raw)):
            (out/(f"R6-grass-{i}"+suffix)).write_bytes(data)
        rendered[str(i)]={"map_sha256":sha(body),"role_sha256":sha(role_raw),"atlas_sha256":sha(art_raw),
                         "cells":sorted(g),"game_id":None}
    lab.need(all_marked==legal,"a signed grass cell was lost across bands")
    proof={"schema":"mapid-galar-g04-route6-signed-land-habitat-v1","map_reservation":7016,"source_image":pin,
           "bands":rendered,"grass_cells":len(legal),"grass_groups":candidates,"sealed_groups":skipped,
           "dry_steps":97,"mount_permitted":False,"world_events_preserved":False,
           "requires_cast_rebind":True,"encounters_active":False,"native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf-8")
    print(f"MAPID_GALAR_G04_ROUTE6_SIGNED_LAND_SCRATCH_OK grass={len(legal)} dry_steps=97 active=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
