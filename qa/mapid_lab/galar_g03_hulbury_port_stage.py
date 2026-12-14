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
# Thirteen surveyed grass cells skirt, not intersect, the oversized Herb Shop
# footprint. These are dry decorative lawn, not encounter terrain or stepping-stones.
DRY_BYPASS=((20,34),(20,35),(20,36),(20,37),(27,41),(28,41),(29,41),
            (29,42),(30,42),(30,43),(31,43),(31,44),(32,44))
TARGETS={"station":(9,7),"stadium":(32,14),"center":(14,29),
         "restaurant":(26,30),"lighthouse":(49,20),"herbs":(28,38),"incense":(17,41)}

def sq_dist(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=dx*dx+dy*dy
    ratio=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/length)) if length else 0
    return (x-a[0]-ratio*dx)**2+(y-a[1]-ratio*dy)**2

def story_contacts(dry,entrance,mine,anchors,masks):
    # Test proposed Action cells on the approved collision graph, including
    # occupied actor squares. A dialogue may not become a compulsory roadblock.
    protected={entrance,mine,*(cap for cap,_,_,_ in DOORS),*(stand for _,stand,_,_ in DOORS)}
    role_targets=(("nessa_lighthouse","lighthouse","arrived_from_route5"),
                  ("hop_after_nessa","stadium","water_badge"))
    facing_for_bit={1:2,2:4,4:6,8:8}
    found={}
    occupied=set()
    for role,frontage,story_gate in role_targets:
        target=tuple(anchors[frontage]["on_road"])
        nearby=[]
        for actor in dry-protected-occupied:
            gap=abs(actor[0]-target[0])+abs(actor[1]-target[1])
            if actor==target or gap>4:
                continue
            for bit,dx,dy,reverse in lab.DIRS:
                stand=(actor[0]-dx,actor[1]-dy)
                if stand not in dry-protected-occupied:
                    continue
                if masks[stand[1]][stand[0]]&bit or masks[actor[1]][actor[0]]&reverse:
                    continue
                nearby.append((gap,stand[1],stand[0],actor,stand,facing_for_bit[bit]))
        selected=None
        for _,_,_,actor,stand,face in sorted(nearby):
            reach=lab.distances(entrance,dry-occupied-{actor})
            if reach.get(mine)!=67 or stand not in reach or any(tuple(r["stand"]) not in reach for r in found.values()):
                continue
            if target not in reach:
                continue
            selected=(actor,stand,face)
            break
        lab.need(selected is not None,"no unblocked approved Action contact near "+frontage)
        actor,stand,face=selected
        found[role]={"actor":actor,"stand":stand,"facing":face,"role":frontage,
                     "requires":story_gate,"event_id":None,"action_active":False}
        occupied.add(actor)
        protected.add(stand)
    lab.need(len({tuple(r["actor"]) for r in found.values()})==2,"city contact cells collide")
    return found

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
    grass=(r>=112)&(g>=152)&(g>=r+12)&(g>=b+15)
    clear_road=(r>=170)&(r<=211)&(g>=140)&(g<=176)&(b>=102)&(b<=140)&(r>=g+15)&(g>=b+14)
    water=(r<=104)&(g>=112)&(g<=171)&(b>=128)&(b>=g+3)
    counts=[]
    for x,y in DRY_BYPASS:
        tile=(slice(y*32,(y+1)*32),slice(x*32,(x+1)*32))
        cnt=int(np.count_nonzero((grass|clear_road)[tile]))
        need_dry=(x,y) not in solids and int(np.count_nonzero(water[tile]))==0 and cnt>=850
        lab.need(need_dry,"surveyed lawn bypass is no longer clear at "+str((x,y)))
        counts.append(cnt)
    lab.need(counts==[1024,1024,1024,876,916,1024,1024,1024,996,1024,932,1024,908],
             "exact approved footpath lawn changed")
    dry.update(DRY_BYPASS)
    a,b=DOORS[0][1],DOORS[1][1]
    lab.need(a in dry and b in dry,"city caps are not on the signed road: "+str((support.get(a),support.get(b))))
    connected=lab.distances(a,dry)
    rear=lab.distances(b,dry)
    lab.need(connected.get(b)==67==rear.get(a) and len(connected)==372,"no exact 67-step reciprocal dry town traversal")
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
    contacts=story_contacts(dry,a,b,anchors,masks)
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
       "road_frontage_candidates":anchors,"story_contact_candidates":contacts,"lawn_bypass":[[x,y,c] for (x,y),c in zip(DRY_BYPASS,counts)],
       "restaurant_front_door_unusable":{"graphic":[27,28],"would_stand":[27,29],"water_pixels":576},
       "sealed_ports":DOORS,"town_events":0,"water_encounters_live":False,
       "native":False,"installer":False}
    npc_names={"nessa_lighthouse":"GALAR_HULBURY_NESSA_LIGHTHOUSE",
               "hop_after_nessa":"GALAR_HULBURY_HOP_AFTER_NESSA"}
    contact_pack={"schema":"mapid-galar-g03-hulbury-exterior-contacts-v1","map":7004,"size":[W,H],
       "map_sha256":proof["map_sha256"],"role_sha256":proof["role_sha256"],"atlas_sha256":proof["atlas_sha256"],
       "main_walk":proof["dry_steps"],"restaurant_active":False,"native":False,"installer":False,
       "contacts":{k:{**v,"event_name":npc_names[k]} for k,v in contacts.items()}}
    packed=(json.dumps(contact_pack,sort_keys=True,separators=(",",":"))+"\n").encode("utf8")
    (out/"story-contact-blueprint.json").write_bytes(packed)
    proof["story_contact_blueprint_sha256"]=sha256(packed).hexdigest()
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G03_HULBURY_STORY_CONTACT_CELLS_OK actors=2 main_walk=67 event_ids=0 native=false")
    print(f"MAPID_GALAR_G03_HULBURY_PORT_SOURCE_OK map=7004 doors=2 steps={connected[b]} landmarks={len(anchors)} native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
