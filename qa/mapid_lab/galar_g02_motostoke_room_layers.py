"""Compile three signed approved Galar interiors into editable sealed RGSS roles.

The approved room illustrations supply pixels, not passability or map IDs.
Room floor, decorations and object foreground are separate; no full-board
picture event, unsourced portal, campaign flag, gift or installer change.
"""
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from PIL import Image
import numpy as np

import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_route2_v3_source_diagnostic as gates

# Art SHA pairs from the approved interior commit (not main).
# Bounding boxes are half-open approved furniture, deliberately not actor positions.
PINS = {
    "lobby": dict(slug="08-motostoke-lobby-v1", size=(26,18),
        image="6877db2a14adde7ff0235f8cc1433ede315a7ba5",
        layout="c393d61d850cb2815fb649ff9a2218469a0af642",
        floor=(64,256,80,272), area=(64,128,768,544),
        cap=(12,17), start=(12,16), expected=(262,254),
        inner_seal={(i,2) for i in range(11,15)},
        contacts={"reception":(8,7,13),"registration":(18,7,15),"stadium_gate_approach":(12,3,13)},
        objects=[(62,155,96,208),(734,155,768,208),(126,157,275,201),(542,157,691,201),
                 (94,290,193,340),(638,290,738,340),(94,418,193,468),(638,418,738,468)]),
    "arena": dict(slug="08-motostoke-arena-v1", size=(40,29),
        image="2308cbc85e3d93e0dbf3a7accd5c1eb28f2534aa",
        layout="fe3464c80cc6e9abdd663f18dc08ecaccb437525",
        floor=(386,260,402,276), area=(256,256,1024,676),
        cap=(19,28), start=(19,27), expected=(395,390), inner_seal=set(),
        contacts={"challenger":(20,17,11),"rose":(20,12,16)},
        objects=[(510,17,770,71),(186,196,239,223),(1019,196,1073,223),
                 (186,631,239,657),(1019,631,1073,657)]),
    "budew": dict(slug="09-budew-drop-v1", size=(27,21),
        image="7dac42fb78b821e978dd27bd4ce4e1ea70bc67ef",
        layout="d0ed269b38a028c0b956f801baf401cbe9e4184d",
        floor=(64,224,80,240), area=(64,128,801,640),
        cap=(13,20), start=(13,19), expected=(320,315), inner_seal=set(),
        contacts={"sonia_statue":(13,11,8),"team_yell":(13,14,5),"hotel_counter":(13,5,20)},
        objects=[(128,155,160,210),(669,155,704,210),(340,94,523,139),
                 (363,167,510,337),(127,353,226,404),(639,353,738,404),
                 (127,481,226,532),(639,481,738,532),(62,541,96,594),(768,541,801,594)]),
}

def layers(reference,c):
    ref=np.array(reference)
    f=ref.copy()
    # Replace the known room ground and the entire signed object footprints
    # on layer 0, so moving/hiding objects never exposes a baked-in duplicate.
    x,y,x2,y2=c["floor"]
    swatch=ref[y:y2,x:x2]
    h,w=ref.shape[:2]
    yy,xx=np.indices((h,w))
    loop=swatch[(yy-y)%len(swatch),(xx-x)%swatch.shape[1]]
    a,b,p,q=c["area"]
    f[b:q,a:p]=loop[b:q,a:p]
    obj=np.zeros((h,w),dtype=bool)
    for l,t,r,b in c["objects"]:
        lab.need(0<=l<r<=w and 0<=t<b<=h,"approved furniture lies off-board")
        obj[t:b,l:r]=True
        # Continue the adjacent wall/stand behind raised props outside the
        # repeated floor rectangle, using the neighboring strip on that row.
        fy,fx=np.indices((b-t,r-l))
        back=ref[fy+t,l-4+(fx%4)]
        clipped=(fx+l<a)|(fx+l>=p)|(fy+t<c["area"][1])|(fy+t>=q)
        f[t:b,l:r][clipped]=back[clipped]
    floor_diff=np.any(f!=ref,axis=2)
    # Only changed foreground pixels take priority.  Leave the base intact
    # elsewhere under partial objects rather than turning blank pixels opaque.
    over=obj & floor_diff
    decor=~obj & floor_diff
    transparent=np.zeros_like(ref)
    return [Image.fromarray(f),Image.fromarray(np.where(decor[:,:,None],ref,transparent)),
            Image.fromarray(np.where(over[:,:,None],ref,transparent))]

def stage(art,archive,out):
    gates.registry()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir() and
             not out.resolve().is_relative_to(lab.gon.ROOT),"need fresh hosted scratch outside installed game")
    _,template,tables=lab.donor_interior(archive)
    out.mkdir()
    rows={}
    for k,c in PINS.items():
        raw=(art/(c["slug"]+".json")).read_bytes()
        png=(art/(c["slug"]+".png")).read_bytes()
        lab.need(lab.blob(raw)==c["layout"] and lab.blob(png)==c["image"],"approved room art/diagram mismatch")
        m=json.loads(raw)
        ref=Image.open(io.BytesIO(png)).convert("RGBA")
        w,h=c["size"]
        lab.need(m["visual_only"] is True and m["tile_px"]==32 and tuple(m["grid"])==(w,h) and
                 m["slug"]==c["slug"].removeprefix("08-").removeprefix("09-").removesuffix("-v1") and
                 ref.size==(w*32,h*32) and ref.getchannel("A").getextrema()==(255,255),"bad art identity")
        path=set()
        for x,y,e in m["walkable_row_spans"]:
            lab.need(0<=x<=e<w and 0<=y<h and not any((i,y) in path for i in range(x,e+1)),"bad approved row span")
            path.update((i,y) for i in range(x,e+1))
        lab.need(len(path)==c["expected"][0]==m["walk_cells"] and c["cap"] in path and
                 set(c["inner_seal"])<=path,"room diagram changed")
        dry={(x,y) for x,y in path if 0<x<w-1 and 0<y<h-1}-c["inner_seal"]
        reach=lab.distances(c["start"],dry)
        lab.need(len(reach)==len(dry)==c["expected"][1] and
                 all(reach.get((i,j))==dist for i,j,dist in c["contacts"].values()),"mandatory interior contacts lost")
        flags=[[15]*w for _ in range(h)]
        for x,y in dry:
            flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
        pictures=layers(ref,c)
        lab.need(lab.layer.assemble(pictures).tobytes()==ref.tobytes() and
                 all(i.getbbox() for i in pictures),"re-layering changed approved pixels")
        data,role,atlas=lab.layer.materialize(pictures,flags,set(),template,tables,1,"QA_Galar_Motostoke_"+k)
        native=lab.gon.loads(data).attrs
        dims,native_tiles=lab.gon.table_values(native["@data"])
        passage=lab.gon.table_values(role.attrs["@passages"])[1]
        tags=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not native["@events"] and not native["@encounter_list"] and
            all((passage[t]&15)==flags[(i//w)%h][i%w] and tags[t]!=10 for i,t in enumerate(native_tiles) if t),
            "unexpected movement or event in sealed map")
        atlas_png=lab.visual.png(atlas)
        (out/(k+".rxdata")).write_bytes(data)
        (out/(k+"-role.rxdata")).write_bytes(lab.gon.serialize([None,role]))
        (out/(k+"-atlas.png")).write_bytes(atlas_png)
        rows[k]=dict(map_id=None, exact_rendered_sha256=sha256(ref.tobytes()).hexdigest(),
                      approved_image_git=c["image"], compiled_sha256=sha256(data).hexdigest(),
                      dry=len(dry), closed_cap=c["cap"], arrival_candidate=c["start"], contacts=c["contacts"])
    (out/"receipt.json").write_text(json.dumps(dict(rooms=rows,role="exact artwork, sealed geometry",
                    warps=0,events=0,native=False,installer=False),indent=2)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_MOTOSTOKE_THREE_APPROVED_INTERIORS_STAGED_OK rooms=3 exact_pixels=true ids=0 warps=0")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
