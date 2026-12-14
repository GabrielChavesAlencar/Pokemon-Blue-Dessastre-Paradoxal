"""Materialize approved Mine 2 and Kabu's capture room without opening doors."""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell

ROWS={
 "mine2":("14-galar-mine2-v1","5be7c47ec33609574e1e134c9ae6e6aaef79cf22",
          "0e9f2177d52e6892fd338fc14c90599a9ff0a436",(42,48),7027,819,62,
          (((12,0),(12,1),8),((29,47),(29,46),2)),
          (((20,12),19),((30,18),35),((24,24),35),((19,28),40),((28,44),59),((34,36),57))),
 "kabu_mission":("08-motostoke-mission-v1","c83ffd411f39df3e1dfecad7e6793da666d6dd97",
          "fa67bba8c779d346495b54fd9da02a345905fa63",(33,28),None,514,25,
          (((16,27),(16,26),2),((16,0),(16,1),8)),
          (((16,9),17),((10,20),12),((22,20),12)))
}

def sha(data):return sha256(data).hexdigest()

def stage(approved,archive,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
             and not out.resolve().is_relative_to(lab.gon.ROOT),"fresh hosted scratch required")
    reg=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())["maps"]
    row=reg["galar:swsh:galar_mine_2"]
    lab.need((row["owner"],row["state"],row["id"])==("galar","reserved",7027),"Mine 2 reservation changed")
    _,template,tables=lab.donor_interior(archive)
    out.mkdir()
    proof={}
    for tag,(slug,a,b,(w,h),mid,n,steps,caps,anchors) in ROWS.items():
        meta=(approved/(slug+".json")).read_bytes()
        artwork=(approved/(slug+".png")).read_bytes()
        d=json.loads(meta)
        lab.need(lab.blob(meta)==a and lab.blob(artwork)==b and d["grid"]==[w,h] and
            d["visual_only"] is True and d["tile_px"]==32,"wrong exact approved room")
        image=Image.open(io.BytesIO(artwork)).convert("RGBA")
        lab.need(image.size==(32*w,32*h) and image.getchannel("A").getextrema()==(255,255),"wrong room dimensions")
        legal=set()
        for l,y,r in d["walkable_row_spans"]:
            lab.need(0<=l<=r<w and 0<=y<h,"unsourced floor span")
            for x in range(l,r+1):
                if 0<x<w-1 and 0<y<h-1:
                    lab.need((x,y) not in legal,"overlapping floor span")
                    legal.add((x,y))
        origin,exit=caps[0][1],caps[1][1]
        first=lab.distances(origin,legal)
        backward=lab.distances(exit,legal)
        shown={tuple(r["xy"]) for r in d["landmarks"]}
        lab.need(len(legal)==len(first)==len(backward)==n and first.get(exit)==backward.get(origin)==steps and
            all(p in shown and first.get(p)==dist for p,dist in anchors),"lost authored landmarks or path")
        masks=[[15]*w for _ in range(h)]
        for x,y in legal:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in legal)
        body,role,atlas=lab.layer.materialize(visual.render_layers(image,legal,set(),w,h),
           masks,set(),template,tables,1,"QA_Galar04_"+tag)
        m=lab.gon.loads(body).attrs
        dims,ids=lab.gon.table_values(m["@data"])
        passable=lab.gon.table_values(role.attrs["@passages"])[1]
        terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,w,h,3) and not m["@events"] and not m["@encounter_list"] and
                 all((passable[t]&15)==masks[(i//w)%h][i%w] and terrain[t]!=10 for i,t in enumerate(ids) if t),
                 "sealed work accidentally enabled gameplay or changed approved collision")
        for cap,stand,face in caps:
            check_cell(body,role,cap,stand,face)
        (out/(tag+".rxdata")).write_bytes(body)
        role_blob=lab.gon.serialize([None,role])
        (out/(tag+"-role.rxdata")).write_bytes(role_blob)
        ap=lab.visual.png(atlas)
        (out/(tag+"-atlas.png")).write_bytes(ap)
        proof[tag]={"reserved_map_id":mid,"candidate":sha(body),"role_sha256":sha(role_blob),"atlas_sha256":sha(ap),
                   "landmarks":anchors,"sealed_door_approaches":caps,"interior_walk_count":n,"steps":steps}
    (out/"receipt.json").write_text(json.dumps({"roles":proof,"normal_encounters":False,
         "mission_encounters":False,"native":False,"installer":False},sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G04_MINE2_AND_KABU_MISSION_ROLES_OK rooms=2 mine_steps=62 mission_steps=25 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
