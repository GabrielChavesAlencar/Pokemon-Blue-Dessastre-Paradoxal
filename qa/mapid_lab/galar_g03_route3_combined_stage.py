"""Compose Route 3 items, native terrain, and six optional trainer pages together."""
from collections import deque
from hashlib import sha256
import json,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
import galar_g03_first_mine_materialize as corridor
import galar_g03_r03_optional_pages as optionals
import galar_g03_route3_grass_stage as field

DIRS={2:(0,1,1,8),4:(-1,0,2,4),6:(1,0,4,2),8:(0,-1,8,1)}
STOCK={
 "LASS":("db973f08590cf7c08ac4b30ecd8d37560ab702de","cca159c04161bf23d9ef585ae028a90fc4330923"),
 "YOUNGSTER":("b82d94b70c283d6ec0d64e23a302df57652b23ce","b430a0a4f6011a9a815b18c7c84d1407cc5b7617"),
 "GENTLEMAN":("51677e0cbebc8bde8a639e753b92856c3d6bdc53","b2f7921723193ed2e6b8d5b6079fa4517c82d325")
}
SITES={
 "rei":(7421,(53,29),"LASS","LASS"),
 "hannah":(7422,(45,29),"LASS","SCHOOLGIRL"),
 "marvin":(7423,(37,20),"YOUNGSTER","SCHOOLBOY"),
 "kayleigh":(7424,(28,20),"LASS","SCHOOLGIRL"),
 "tad":(7425,(21,9),"GENTLEMAN","POSTMAN"),
 "peter":(7426,(17,8),"YOUNGSTER","SCHOOLBOY")
}

def sha(v):return sha256(v).hexdigest()
def walk(allowed,flags,origin):
    q=deque([origin])
    distances={origin:0}
    while q:
        x,y=q.popleft()
        for dx,dy,bit,back in DIRS.values():
            nxt=x+dx,y+dy
            if nxt in allowed and nxt not in distances and not any(p&bit for p,_ in flags[(x,y)]) and not any(
                p&back for p,_ in flags[nxt]):
                q.append(nxt);distances[nxt]=distances[(x,y)]+1
    return distances

def stage(base,faces,inside,seed,pins,out):
    bodies,roles,parent=corridor.stage(faces,inside,seed,pins,out)
    items,items_report=optionals.assemble(faces,bodies["r03"],roles["r03"],out)
    before,role,wild_report=field.assemble(faces,seed,items,roles["r03"],out)
    original=lab.gon.loads(before).attrs
    old=original["@events"]
    data=corridor.flags(before,role)
    fixed={(e.attrs["@x"],e.attrs["@y"]) for e in old.values()}
    text=json.loads((faces/"03-rota-03-v2.json").read_bytes())["geometria"]["visual_mask_rows"]
    dry={xy for xy,f in data.items() if f and all(p!=15 and t!=10 for p,t in f)
         and text[xy[1]][xy[0]] in ".P"}
    blocked={p for p in fixed if p in dry}
    # Hidden sign still lets the party walk through its spot when there is a road.
    blocked.discard(optionals.ROWS["burn_heal"][1])
    required={(56,28),(19,1),(35,18)}
    required.update(r[2] for r in optionals.ROWS.values())
    reach=walk(dry-blocked,data,(56,28))
    lab.need(required<=reach.keys() and reach[(19,1)]==64,"pre-existing story contact not reachable")
    extra={}
    report={}
    sources={}
    for role_name,(ow,front) in STOCK.items():
        p=base/"Graphics"/"Characters"/("trainer_"+role_name+".png")
        q=base/"Graphics"/"Trainers"/(role_name+".png")
        a,b=p.read_bytes(),q.read_bytes()
        lab.need(lab.blob(a)==ow and lab.blob(b)==front,"wrong stock role graphics")
        sources[role_name]=(a,b)
    path=out/"Graphics"/"Trainers";path.mkdir(parents=True)

    for key,(eid,anchor,sprite_role,type_name) in SITES.items():
        ax,ay=anchor
        options=[]
        for x,y in dry-fixed-required-blocked:
            at=(x,y)
            near=abs(x-ax)+abs(y-ay)
            if near>3:
                continue
            for face,(dx,dy,bit,back) in DIRS.items():
                stand=x-dx,y-dy
                if stand not in dry or stand in blocked or stand in fixed or stand in required:
                    continue
                if any(p&bit for p,_ in data[stand]) or any(p&back for p,_ in data[at]):
                    continue
                after=walk(dry-blocked-{at},data,(56,28))
                if (required|{stand})<=after.keys() and after[(19,1)]==64:
                    options.append((near,after[stand],at,stand,face))
        lab.need(bool(options) and eid not in old, "no valid source-proximate side contact for "+key)
        _,distance,at,stand,face=min(options)
        stable="GALAR_R03_TRAINER_"+key.upper()
        command=(f"if defined?(BlueGalarRoute3Trainers); if BlueGalarRoute3Trainers.won?(:{key}); "
                 f"pbMessage('Boa luta!'); else; BlueGalarRoute3Trainers.offer(:{key},self); end; end").encode()
        sprite="trainer_"+sprite_role
        event=pages.action(eid,*at,stable,[pages.cmd(355,0,command),pages.cmd(0,0)],sprite)
        event.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]={2:8,4:6,6:4,8:2}[face]
        extra[eid]=event;blocked.add(at);required.add(stand)
        _,portrait=sources[sprite_role]
        (path/("BLUE_GALAR_R03_"+type_name+".png")).write_bytes(portrait)
        report[key]={"event_id":eid,"name":stable,"at":at,"stand":stand,"face":face,"sprite":sprite,
                     "front":sha(portrait),"reference_anchor_hint":anchor,"walk_from_east":distance}
    final=pages.mount_only_pages(before,extra)
    attrs=lab.gon.loads(final).attrs
    lab.need(set(attrs["@events"])==set(old)|set(extra) and attrs["@data"]==original["@data"] and
             all(attrs["@events"][k]==v for k,v in old.items()),"overwrote earlier native pages or map plane")
    (out/"Map7013_combined.rxdata").write_bytes(final)
    proof={"map":7013,"candidate":sha(final),"prior_event_stage":items_report["candidate"],"grass_stage":wild_report["candidate"],
           "exact_grass":len(wild_report["mine"])+len(wild_report["motostoke"]),"native_optional_trainers":report,
           "dry_story_path":64,"native":False,"installer":False,"gameplay_executed":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G03_ROUTE3_COMBINED_AUTHORING_OK items=3 healer=1 trainers=6 grass=117 dry_walk=64 native=false")
    return {**bodies,"r03":final},{**roles,"r03":role},proof

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
