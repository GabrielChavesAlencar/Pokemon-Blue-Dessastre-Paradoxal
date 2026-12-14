"""Compile the approved Motostoke Outskirts image into a dry sealed map."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import io,json,os,sys
import numpy as np
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell

SLUG="23-motostoke-outskirts-v2"
BLOBS=("eedab35b1d45cac7f6a95d8bf48bd23aa328b39d","d04f825f763b7f14a03057e03cf3b2c60bf9f47b")
SIZE=(62,26)
WEST=((0,15),(1,15),4,7002)
EAST=((58,10),(58,11),8,7027)
RIVER_BANDS=(range(21,35),range(12,16))
def sha(x):return sha256(x).hexdigest()
def ck(v,m):
    if not v:raise ValueError(m)
def stage(approved,seed,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==tmp and not out.is_symlink() and not out.exists(),
       "fresh isolated candidate only")
    meta=(approved/(SLUG+".json")).read_bytes()
    png=(approved/(SLUG+".png")).read_bytes()
    ck((lab.blob(meta),lab.blob(png))==BLOBS,"unapproved Outskirts surface")
    row=json.loads(meta)
    g=row["geometria"]
    ck(row["dimensoes_grade"]==list(SIZE) and row["sha256_imagem"]==sha(png) and
       row["apenas_geometria_visual"] and not row["integrado"] and g["encounter_grass_patches"]==6 and
       g["visual_anchors"]==["Motostoke a oeste","Mina de Galar nº 2 a leste, só a boca externa",
          "Ponte entre as duas margens; sem travessia por baixo"],"wrong approved map role")
    regs=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    ck((regs["galar:swsh:motostoke_outskirts"]["id"],regs["galar:swsh:motostoke_outskirts"]["state"])==(7028,"reserved"),
        "Outskirts role is not owned")
    img=Image.open(io.BytesIO(png)).convert("RGBA")
    w,h=SIZE
    ck(img.size==(w*32,h*32) and img.getchannel("A").getextrema()==(255,255),"unexpected source dimensions")
    rgba=np.asarray(img,dtype=np.int16)[...,:3]
    mode=Counter(tuple(int(k) for k in rgb) for rgb in rgba[448:480,32:64,:].reshape(-1,3)).most_common(1)[0][0]
    r,g,b=rgba.transpose(2,0,1)
    ck(130<=mode[0]<=190 and 135<=mode[1]<=190 and 110<=mode[2]<=170,"sample not from the approved sandy road")
    road=np.all(np.abs(rgba-np.asarray(mode,dtype=np.int16))<=18,axis=2)&(np.minimum(r,g)>=b+6)
    steel=(np.max(rgba,axis=2)-np.min(rgba,axis=2)<=35)&(np.min(rgba,axis=2)>=126)&(np.max(rgba,axis=2)<=225)
    mask=road.copy()
    for gx in RIVER_BANDS[0]:
        for gy in RIVER_BANDS[1]:
            by,x=32*gy,32*gx
            mask[by:by+32,x:x+32]|=steel[by:by+32,x:x+32]
    candidates={(x,y) for y in range(1,h-1) for x in range(1,w-1) if
       np.count_nonzero(mask[y*32:(y+1)*32,x*32:(x+1)*32])>=520}
    # Include neither the water banks below the deck nor door caps.
    deck={(x,y) for x,y in candidates if 24<=x<=31}
    dock=lab.distances(WEST[1],candidates)
    east_distance=dock.get(EAST[1])
    ck(bool(east_distance) and 56<=east_distance<=70 and EAST[0] not in dock and WEST[0] not in dock and
       deck and all(y in RIVER_BANDS[1] for x,y in deck) and {24,25,26,27,28,29,30,31}=={x for x,y in deck} and
       EAST[1] not in lab.distances(WEST[1],candidates-deck),"route deck/painted cave threshold invalid or bypassed")
    dry=set(dock)
    flags=[[15]*w for _ in range(h)]
    for x,y in dry:
        flags[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
    _,tpl,tables=lab.donor_interior(seed)
    body,role,atlas=lab.layer.materialize(visual.render_layers(img,dry,set(),w,h),flags,set(),tpl,tables,1,
       "QA_Galar04_MotostokeOutskirts")
    m=lab.gon.loads(body).attrs
    dims,idx=lab.gon.table_values(m["@data"])
    passage=lab.gon.table_values(role.attrs["@passages"])[1]
    terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,w,h,3) and not m["@events"] and not m["@encounter_list"] and
       all((passage[t]&15)==flags[(i//w)%h][i%w] and terrain[t]!=10 for i,t in enumerate(idx) if t),
       "native dry role changed or spawned outside configured patches")
    for cap,stand,face,dest in (WEST,EAST):check_cell(body,role,cap,stand,face)
    out.mkdir()
    raw_role=lab.gon.serialize([None,role]);image=lab.visual.png(atlas)
    for f,b in {"Map7028.rxdata":body,"outskirts-role.rxdata":raw_role,
        "QA_Galar04_MotostokeOutskirts.png":image}.items():(out/f).write_bytes(b)
    (out/"receipt.json").write_text(json.dumps(dict(map=7028,art=row["sha256_imagem"],map_sha256=sha(body),
         role_sha256=sha(raw_role),atlas_sha256=sha(image),dry_steps=east_distance,connected_tiles=len(dry),
         west=WEST,east=EAST,bridge_required=True,encounters_active=False,active_warps=0,native=False,installer=False),
         sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G04_MOTOSTOKE_OUTSKIRTS_DRY_SOURCE_OK map=7028 bridge_required=true water_blocked=true native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
