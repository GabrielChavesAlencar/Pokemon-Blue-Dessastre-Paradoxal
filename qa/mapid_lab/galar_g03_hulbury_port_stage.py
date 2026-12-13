"""Materialize the approved Hulbury streets without unlocking the port or Mina 2."""
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import numpy as np
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell

SLUG="15-hulbury-v1"
PINS=("afc203599508bcac76881263e79534a907dc7b91","7923c947fdc6c19bf94e812981305591b61ebe80")
W,H=56,50
DOORS=(((0,31),(1,31),4,7015),((55,45),(54,45),6,7027))
TARGETS={"station":(9,7),"stadium":(32,14),"center":(14,29),
         "restaurant":(26,30),"lighthouse":(49,20),"herbs":(28,38),"incense":(17,41)}

def sq_dist(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=dx*dx+dy*dy
    ratio=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/length)) if length else 0
    return (x-a[0]-ratio*dx)**2+(y-a[1]-ratio*dy)**2

def stage(approved,archive,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
        and not out.resolve().is_relative_to(lab.gon.ROOT),"fresh hosted scratch required")
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    for key,mid in (("hulbury",7004),("route_05",7015),("galar_mine_2",7027)):
        q=registry["galar:swsh:"+key]
        lab.need((q["owner"],q["state"],q["id"])==("galar","reserved",mid),"wrong city reservation")
    meta=(approved/(SLUG+".json")).read_bytes()
    image=(approved/(SLUG+".png")).read_bytes()
    m=json.loads(meta)
    lab.need((lab.blob(meta),lab.blob(image))==PINS and m["dimensoes_grade"]==[W,H] and m["tile_px"]==32
      and m["apenas_geometria_visual"] is True and m["integrado"] is False and
      m["sha256_imagem"]==sha256(image).hexdigest(),"wrong approved Hulbury board")
    g=m["geometria"]
    art=Image.open(io.BytesIO(image)).convert("RGBA")
    lab.need(art.size==(32*W,32*H) and art.getchannel("A").getextrema()==(255,255),"unexpected approved city dimensions")
    lab.need(g["scene_role_positions"]=="Rota 5:0,31;Galar Mine No. 2:55,45" and
      g["whole_trees"]==28 and len(g["site_footprints"])==7 and len(g["roads"])==7,"city landmarks changed")
    solids={(x,y) for _,l,t,w,h,_ in g["site_footprints"]
                     for x in range(l,l+w) for y in range(t,t+h)}
    segments=[(tuple(a),tuple(b)) for span in g["roads"] for a,b in zip(span,span[1:])]
    surveyed={(x,y) for x in range(1,W-1) for y in range(1,H-1) if (x,y) not in solids and
              min(sq_dist(x,y,a,b) for a,b in segments)<=2.25}
    # Confirm the route-color support within the signed centerlines. Blue
    # water, walls and roofs are not made traversable by a polyline alone.
    px=np.asarray(art,dtype=np.int16)
    r,g,b=px[:,:,:3].transpose(2,0,1)
    road=(r>=160)&(g>=134)&(b>=84)&(r>=g+5)&(g>=b+7)
    support={(x,y):int(np.count_nonzero(road[y*32:(y+1)*32,x*32:(x+1)*32])) for x,y in surveyed}
    dry={p for p,n in support.items() if n>=416}
    a,b=DOORS[0][1],DOORS[1][1]
    lab.need(a in dry and b in dry,"city caps are not on the signed road: "+str((support.get(a),support.get(b))))
    connected=lab.distances(a,dry)
    rear=lab.distances(b,dry)
    lab.need(b in connected and connected[b]==rear[a],"no equally reciprocal dry town traversal")
    stale=set(dry)-set(connected)
    dry=set(connected)
    anchors={}
    for label,point in TARGETS.items():
        sx,sy=point
        ranks=sorted((abs(x-sx)+abs(y-sy),connected[(x,y)],x,y)
                     for x,y in dry if abs(x-sx)+abs(y-sy)<=5)
        if ranks:
            gap,distance,x,y=ranks[0]
            anchors[label]={"near":point,"on_road":[x,y],"delta":gap,"steps_from_route5":distance}
    lab.need({"stadium","lighthouse","restaurant"}<=anchors.keys(),"lost one of the required story frontages")
    masks=[[15]*W for _ in range(H)]
    for x,y in dry:
        masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in dry)
    _,template,tables=lab.donor_interior(archive)
    body,role,atlas=lab.layer.materialize(visual.render_layers(art,dry,set(),W,H),masks,
             set(),template,tables,1,"QA_Galar03_Hulbury")
    compiled=lab.gon.loads(body).attrs
    dims,indices=lab.gon.table_values(compiled["@data"])
    flags=lab.gon.table_values(role.attrs["@passages"])[1]
    terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    lab.need(dims==(3,W,H,3) and not compiled["@events"] and not compiled["@encounter_list"] and
      all(t==0 or (flags[t]&15)==masks[(i//W)%H][i%W] and terrain[t]!=10 for i,t in enumerate(indices)),
      "approved roads, water seal or encounter configuration differs")
    for cap,stand,face,_ in DOORS:
        check_cell(body,role,cap,stand,face)
    out.mkdir()
    ro=lab.gon.serialize([None,role])
    im=lab.visual.png(atlas)
    (out/"Map7004.rxdata").write_bytes(body)
    (out/"HulburyRole.rxdata").write_bytes(ro)
    (out/"QA_Galar03_Hulbury.png").write_bytes(im)
    proof={"map":7004,"map_sha256":lab.sha(body),"role_sha256":lab.sha(ro),"atlas_sha256":lab.sha(im),
       "connected_road":len(dry),"dry_steps":connected[b],"unconnected_fragments_excluded":len(stale),
       "frontage":anchors,"sealed_ports":DOORS,"town_events":0,"water_encounters_live":False,
       "native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G03_HULBURY_PORT_SOURCE_OK map=7004 doors=2 steps={connected[b]} landmarks={len(anchors)} native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
