"""Stage four exact layered maps and audit the three first-visit land seams."""
from collections import deque
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_axewell_land_layers as land
import galar_g02_meetup_layers as meetup
import galar_g02_motostoke_city_layers as city

GO=land.GO
DIR=((2,0,1,1,8),(4,-1,0,2,4),(6,1,0,4,2),(8,0,-1,8,1))
PORTS=(("meetup","out","rolling","start"),
       ("rolling","end","east","start"),("east","end","city","in"))
def sha(raw):return sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)

class Plane:
    def __init__(self,folder,stem,body,mid,pin):
        raw=(folder/body).read_bytes()
        need(sha(raw)==pin,"candidate map digest changed")
        self.mid,self.pin=mid,pin
        self.role=(folder/(stem+"-role.rxdata")).read_bytes()
        self.atlas=(folder/(stem+"-atlas.png")).read_bytes()
        m=GO.loads(raw).attrs
        ts=GO.loads(self.role)
        need(len(ts)==2 and ts[0] is None and m["@tileset_id"]==ts[1].attrs["@id"]==1 and
             not m["@events"] and not m["@encounter_list"],"map cannot already be active")
        self.w,self.h=m["@width"],m["@height"]
        dims,tiles=GO.table_values(m["@data"])
        _,passes=GO.table_values(ts[1].attrs["@passages"])
        _,tags=GO.table_values(ts[1].attrs["@terrain_tags"])
        need(dims==(3,self.w,self.h,3),"wrong native 3-layer map")
        self.flags={};self.grass=set()
        area=self.w*self.h
        for i in range(area):
            rows=[tiles[i+z*area] for z in range(3) if tiles[i+z*area]]
            p=(i%self.w,i//self.w)
            need(bool(rows) and len({passes[t]&15 for t in rows})==1,"visual overlay changed directional collision")
            self.flags[p]=passes[rows[0]]&15
            if any(tags[t]==10 for t in rows):self.grass.add(p)
    def seat(self,stand,cap):
        if not stand or not cap:return None
        stand,cap=tuple(stand),tuple(cap) # JSON receipt coordinates are arrays.
        x,y=stand; a,b=cap
        face=next((f for f,dx,dy,_,_ in DIR if (a-x,b-y)==(dx,dy)),None)
        if face is None or self.flags.get(stand,15)==15 or stand in self.grass or cap not in self.flags or cap in self.grass:
            return None
        return dict(stand=list(stand),action=list(cap),face=face)
    def near(self,guess,prefer):
        # Search only the compiled role's already identified local dry area;
        # an unresolved predecessor is never replaced by an arbitrary seat.
        if guess is None:return None
        x,y=guess
        stands=sorted((p for p,v in self.flags.items()
          if v!=15 and p not in self.grass and abs(p[0]-x)+abs(p[1]-y)<=2),
          key=lambda p:(abs(p[0]-x)+abs(p[1]-y),p))
        for p in stands:
            for f,dx,dy,_,_ in sorted(DIR,key=lambda d:d[0]!=prefer):
                q=(p[0]+dx,p[1]+dy)
                seat=self.seat(p,q)
                # Use a dry passable interior action target for projected
                # seats: no portal painted onto rock, water or a fence.
                if seat and self.flags[q]!=15:return seat
        return None
    def distances(self,start,excluded=()):
        if start not in self.flags or self.flags[start]==15 or start in self.grass or start in excluded:return {}
        seen={start:0};todo=deque([start])
        while todo:
            p=todo.popleft(); a=self.flags[p]
            for _,dx,dy,out,back in DIR:
                n=(p[0]+dx,p[1]+dy)
                if n in seen or n in self.grass or n in excluded or a&out or self.flags.get(n,15)&back:continue
                seen[n]=seen[p]+1;todo.append(n)
        return seen

def build(approved,archive,out):
    scratch=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    need(os.getenv("GITHUB_ACTIONS")=="true" and out.parent.resolve()==scratch and not out.exists(),
         "new hosted dry cohort only")
    out.mkdir()
    m=out/"meetup"; w=out/"wild"; c=out/"city"
    meetup.stage(approved,archive,m)
    land.stage(approved,archive,w)
    city.stage(approved,archive,c)
    mr=json.loads((m/"receipt.json").read_bytes())
    wr=json.loads((w/"receipt.json").read_bytes())["boards"]
    cr=json.loads((c/"receipt.json").read_bytes())
    planes={"meetup":Plane(m,"meetup","meetup-candidate.rxdata",7038,mr["map_sha256"]),
      "rolling":Plane(w,"rolling","rolling.rxdata",7039,wr["rolling"]["native_draft_sha"]),
      "east":Plane(w,"east","east.rxdata",7042,wr["east"]["native_draft_sha"]),
      "city":Plane(c,"city","city-candidate.rxdata",7002,cr["candidate_map_hash"])}
    need(len({p.mid for p in planes.values()})==4,"duplicate approved role id")
    stands=mr["stands"]; caps=mr["caps"]
    a=wr["rolling"]["linked_land_cells"]; b=wr["east"]["linked_land_cells"]
    seats={
      "meetup":{"in":planes["meetup"].seat(stands["station"],caps["station"]),
                "out":planes["meetup"].seat(stands["rolling_fields"],caps["rolling_fields"])},
      "rolling":{"start":planes["rolling"].near(a["meetup"],2),"end":planes["rolling"].near(a["east_lake"],8)},
      "east":{"start":planes["east"].near(b["rolling_fields"],2),"end":planes["east"].near(b["motostoke_stair"],8)},
      "city":{"in":planes["city"].seat(city.LOWER_ENTRY,(55,61))}}
    walking={}
    for name,left,right in (("meetup","in","out"),("rolling","start","end"),("east","start","end")):
        one,two=seats[name][left],seats[name][right]
        walking[name]=(planes[name].distances(tuple(one["stand"]),[tuple(one["action"]),tuple(two["action"])])
                       .get(tuple(two["stand"])) if one and two else None)
        if walking[name] is not None:
            back=planes[name].distances(tuple(two["stand"]),[tuple(one["action"]),tuple(two["action"])])
            need(back.get(tuple(one["stand"]))==walking[name],"dry traversal is not reciprocal")
    p=planes["city"]
    city_reach=p.distances(city.LOWER_ENTRY,[(55,61)])
    need(city.LOWER in city_reach and city.UPPER not in city_reach and
         cr["native_lift"] is False and not p.grass,"lift bypass or unsupported city grass")
    reviewed=[]
    for src,a,dst,b in PORTS:
        x,y=seats[src][a],seats[dst][b]
        reviewed.append(dict(source=planes[src].mid,target=planes[dst].mid,
          source_contact=x,target_contact=y,reciprocal_stands_reviewed=bool(x and y),
          mounted=False))
    all_dry=all(n is not None and n>0 for n in walking.values()) and all(x["reciprocal_stands_reviewed"] for x in reviewed)
    receipt=dict(maps={name:dict(id=v.mid,body=v.pin,role=sha(v.role),atlas=sha(v.atlas),
                                 authored_grass=len(v.grass)) for name,v in sorted(planes.items())},
      contacts=seats,reciprocal_candidates=reviewed,dry_walk_steps=walking,
      entire_land_corridor_reviewed=all_dry,lower_city_path_steps=city_reach[city.LOWER],
      lift_bypass=False,active_warps=0,mounted=False,installer=False,native=False)
    (out/"receipt.json").write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_SOUTH_LAND_SEAM_AUDIT_OK maps=4 reviewed_pairs=%d dry_complete=%s lift_bypass=false native=false"%
          (sum(row["reciprocal_stands_reviewed"] for row in reviewed),str(all_dry).lower()))
if __name__=="__main__":build(*map(Path,sys.argv[1:]))
