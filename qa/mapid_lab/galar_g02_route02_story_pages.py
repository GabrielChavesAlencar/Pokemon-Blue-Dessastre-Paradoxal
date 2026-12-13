"""Author five Route 2 story Action pages on the authenticated folded maps.

Geometry is an explicit MapID adaptation, not claimed as 1:1 Switch
coordinates. No battle, healing, award, save, or installer is activated.
"""
import json
import os
from hashlib import sha256
from pathlib import Path
import sys
from collections import deque

import galar_g02_six_map_bundle as src

S=src.sonia
M=src.lab.gon
DIR=((2,0,1,1,8),(4,-1,0,2,4),(6,1,0,4,2),(8,0,-1,8,1))
NAMES={
    "leon_tutorial":(7290,"GALAR_R02_LEON_TUTORIAL","trainer_BLUE_GALAR_LEON_QA"),
    "magnolia_chat":(7291,"GALAR_R02_MAGNOLIA_CHAT","trainer_BLUE_GALAR_MAGNOLIA_QA"),
    "hop_outdoors":(7292,"GALAR_R02_HOP_YARD","trainer_BLUE_GALAR_HOP_QA"),
    "star":(7293,"GALAR_R02_WISHING_STAR","trainer_BLUE_GALAR_LEON_QA"),
    "band":(7294,"GALAR_R02_MAGNOLIA_BAND","trainer_BLUE_GALAR_MAGNOLIA_QA")
}

def need(x,reason):
    if not x: raise ValueError(reason)

def digest(raw): return sha256(raw).hexdigest()

def decode(raw,role):
    a=M.loads(raw).attrs
    w,h=a["@width"],a["@height"]
    dims,tiles=M.table_values(a["@data"])
    need(dims==(3,w,h,3) and len(tiles)==w*h*3,"invalid map tile grid")
    limits=M.table_values(role.attrs["@passages"])[1]
    tags=M.table_values(role.attrs["@terrain_tags"])[1]
    cells={}
    for y in range(h):
        for x in range(w):
            ids=[tiles[i*w*h+y*w+x] for i in range(3)]
            ids=[k for k in ids if k!=0]
            if ids and not any(limits[k]&15==15 for k in ids):
                blocked=0
                for k in ids: blocked|=limits[k]&15
                cells[x,y]=(blocked,any(tags[k]==10 for k in ids))
    return cells

def adjacent(cells,xy,next_,out_bit,in_bit):
    return xy in cells and next_ in cells and not(cells[xy][0]&out_bit or cells[next_][0]&in_bit)

def walk(cells,seed,blocked=()):
    seen={seed:None}
    q=deque([seed])
    while q:
        x,y=a=q.popleft()
        for _,dx,dy,m,n in DIR:
            b=x+dx,y+dy
            if b not in seen and b not in blocked and adjacent(cells,a,b,m,n):
                seen[b]=a
                q.append(b)
    return seen

def path(tree,goal):
    need(goal in tree,"objective unreachable")
    p=[]
    while goal is not None:
        p.append(goal)
        goal=tree[goal]
    return p

def solve(cells,seed,protected,specs):
    original=walk(cells,seed)
    keep=set().union(*(path(original,k) for k in protected))
    rooms={}
    for name,want,region in specs:
        c=[]
        for actor,(blocked,grass) in cells.items():
            x,y=actor
            if not(region[0]<=x<=region[2] and region[1]<=y<=region[3]): continue
            if actor in keep or grass or actor not in original: continue
            for face,dx,dy,mb,nb in DIR:
                at=x-dx,y-dy
                if at not in original or cells[at][1] or not adjacent(cells,at,actor,mb,nb):continue
                d=abs(x-want[0])+abs(y-want[1])
                c.append((d,actor,at,face))
        rooms[name]=sorted(c)[:60]
        need(c,"no passable placement for "+name)
    def assign(i,actors,stands,chosen):
        if i==len(specs):
            actual=walk(cells,seed,actors)
            return chosen if all(x in actual for x in (set(protected)|stands)) else None
        name=specs[i][0]
        for _,actor,at,face in rooms[name]:
            if actor in actors or actor in stands or at in actors or at in stands: continue
            landed=assign(i+1,actors|{actor},stands|{at},dict(chosen,**{name:(actor,at,face)}))
            if landed is not None: return landed
        return None
    result=assign(0,set(),set(),{})
    need(result is not None,"story NPC footprint would strand another contact or block the primary corridor")
    return result

def authored(key,xy):
    eid,name,art=NAMES[key]
    command=("c=defined?(BlueGalarRoute2Story) && BlueGalarRoute2Story.active; "
            "if c; c.progress!(:%s,self); end"%key).encode()
    return S.action(eid,*xy,name,[S.cmd(355,0,command),S.cmd(0,0)],art)

def main(outside,inside,archive,out):
    need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
         and not out.resolve().is_relative_to(M.ROOT),"authored pages only in a fresh hosted scratch tree")
    src.stage(outside,inside,archive,out)
    receipt=json.loads((out/"receipt.json").read_bytes())
    cat=M.loads((out/"combined-catalog.rxdata").read_bytes())
    report={}
    bindings={}
    for tag,mid,start,protected,spec in (
      ("route2",7012,(8,40),[(8,40),(42,12)],[
        ("leon_tutorial",(8,36),(5,31,15,39)),
        ("hop_outdoors",(44,15),(38,12,47,21)),
        ("star",(41,16),(37,12,47,23))]),
      ("magnolia",7025,(11,16),[(11,16),(11,12),(7,9),(16,9)],[
        ("magnolia_chat",(7,9),(4,6,7,13)),
        ("band",(17,9),(16,6,19,13))])):
        before=(out/(tag+".candidate.rxdata")).read_bytes()
        need(digest(before)==receipt["sha256"][tag],"inactive exact map identity changed")
        old=M.loads(before)
        role=cat[old.attrs["@tileset_id"]]
        derived=solve(decode(before,role),start,protected,spec)
        events={}
        for k,(xy,at,face) in derived.items():
            e=authored(k,xy)
            eid,ename,_=NAMES[k]
            need(e.attrs["@id"]==eid and e.attrs["@name"]==ename.encode(),"authoring identity changed")
            events[eid]=e
            bindings[k]={"id":eid,"xy":xy,"approach":at,"direction":face,"map":mid}
        final=S.mount_only_pages(before,events)
        actual=M.loads(final).attrs
        pure=old.attrs["@events"]
        need(all(actual["@events"][k]==e for k,e in pure.items()),"existing native doors altered")
        for eid in events:
            p=actual["@events"][eid].attrs["@pages"]
            need(len(p)==1 and p[0].attrs["@trigger"]==0 and
                 [c.attrs["@code"] for c in p[0].attrs["@list"]]==[355,0],
                 "not an isolated stock Action page")
        (out/(tag+".story-draft.rxdata")).write_bytes(final)
        report[tag]={"base_sha256":digest(before),"candidate_sha256":digest(final),"new_pages":sorted(events)}
    (out/"r02-story-pages-receipt.json").write_text(
      json.dumps({"maps":report,"bindings":bindings,"mounted":False,"runtime":False,"installer":False},indent=2)+"\n",
      encoding="utf-8")
    print("MAPID_GALAR_G02_R02_FIVE_STORY_PAGES_OK actors=5 map_peer_doors_preserved=true route_open=true all_approaches_reachable=true mounted=false")

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
