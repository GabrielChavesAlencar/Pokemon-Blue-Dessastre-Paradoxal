"""Locate nonblocking staged Route 6 story contacts on the approved V2 road."""
from collections import deque
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import galar_g02_wedgehurst_lab_stage as lab
from galar_g04_g05_road_candidates import BOARDS
from galar_g03_first_mine_materialize import dry_visual_actor

SLUG="06-rota-06-v2"
EAST=(63,42)
WEST=(1,11)
ORDER=("yell_one","yell_two","hop","opal")
DIRS=((0,1,2),(-1,0,4),(1,0,6),(0,-1,8))

def sha(b):return sha256(b).hexdigest()

def walk(start,dry,blocked):
    q=deque([start])
    dist={start:0}
    while q:
        x,y=q.popleft()
        for dx,dy,_ in DIRS:
            p=(x+dx,y+dy)
            if p in dry and p not in dist and p not in blocked:
                dist[p]=dist[(x,y)]+1
                q.append(p)
    return dist

def stage(art,roads,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.resolve()==tmp,
        "fresh hosted contact survey required")
    meta=(art/(SLUG+".json")).read_bytes()
    png=(art/(SLUG+".png")).read_bytes()
    mid,(w,h),meta_git,png_pin,origin,_,_=BOARDS[SLUG]
    lab.need(mid==7016 and origin==EAST and lab.blob(meta)==meta_git and sha(png)==png_pin,
        "not the signed Route 6 V2 bridge")
    mask=json.loads(meta)["geometria"]["visual_mask_rows"]
    dry={(x,y) for x in range(1,w-1) for y in range(1,h-1) if mask[y][x]=="P"}
    ref=json.loads((roads/"receipt.json").read_bytes())["rooms"][SLUG]
    lab.need(ref["reserved_id"]==mid and ref["approved_image_sha256"]==png_pin,
             "road bands belong to a different artwork revision")
    bands={}
    for i,b in enumerate(ref["bands"],1):
        lo,hi=b["range_y"]
        rel=f"{SLUG}-band-{i}"
        body=(roads/(rel+".rxdata")).read_bytes()
        r=(roads/(rel+"-role.rxdata")).read_bytes()
        atlas=(roads/(rel+"-atlas.png")).read_bytes()
        lab.need(sha(body)==b["native_format_sha256"] and b["map_id"] is None and
          not b["band_edges_opened"],"unapproved route band")
        bands[i]=(lo,hi,body,lab.gon.loads(r)[1],sha(r),sha(atlas))
    initial=walk(EAST,dry,set())
    lab.need(initial.get(WEST)==97,"main approved dry path moved")
    occupied=set()
    used={EAST,WEST}
    contacts={}
    lo_dist=1
    for key in ORDER:
        chosen=None
        for stand,n in sorted(initial.items(),key=lambda item:(item[1],item[0])):
            if not (lo_dist<=n<=36) or stand in occupied or stand in used:continue
            for dx,dy,d in DIRS:
                actor=(stand[0]+dx,stand[1]+dy)
                if actor in occupied or actor in used or actor not in dry:continue
                reach=walk(EAST,dry,occupied|{actor})
                if reach.get(WEST)!=97 or stand not in reach or not used<=set(reach):continue
                for i,(lo,hi,body,role,rs,at) in bands.items():
                    if lo<=stand[1]<hi and lo<=actor[1]<hi and dry_visual_actor(
                        body,role,(actor[0],actor[1]-lo),(stand[0],stand[1]-lo),d):
                        chosen=(actor,stand,d,i,n,sha(body),rs,at)
                        break
                if chosen:break
            if chosen:break
        lab.need(chosen is not None,"no nonblocking dry story position for "+key)
        actor,stand,d,i,n,bs,rs,at=chosen
        occupied.add(actor);used.add(stand);lo_dist=n+1
        contacts[key]={"actor":actor,"stand":stand,"facing":d,"band":i,"steps_from_east":n,
          "band_map_sha256":bs,"role_sha256":rs,"atlas_sha256":at,"event_id":None}
    lab.need(len(contacts)==4 and walk(EAST,dry,occupied)[WEST]==97,"placing actors broke the dry road")
    receipt={"schema":"mapid-galar-g04-route6-story-contact-seats-v1","reserved_id":mid,"contacts":contacts,
      "original_steps":97,"active_actors":0,"mounted":False,"native":False,"installer":False}
    out.write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_ROUTE6_CONTACT_SEATS_OK actors=4 main_walk=97 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
