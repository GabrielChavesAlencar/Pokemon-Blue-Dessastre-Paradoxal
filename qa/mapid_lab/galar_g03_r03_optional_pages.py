"""Place four optional actions on the already sealed G03 Route 3 map."""
from collections import deque
from hashlib import sha256
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
import galar_postwick_pilot as ctx
import galar_g02_sonia_native_pages as pages
import galar_g03_first_mine_materialize as corridor

# Position means MapID adaptation on the approved artwork, not retail coordinates.
ROWS={
 "heal_balls":(7411,(52,27),(52,28),8,"Object ball","G"),
 "burn_heal":(7412,(55,27),(55,28),8,"","P"),
 "super_potion":(7413,(16,9),(17,9),4,"Object ball","G"),
 "mine_healer":(7414,(21,4),(20,4),6,"BlueGalarRoute3HealerQA",".")
}
DIRS={2:(0,1,1,8),4:(-1,0,2,4),6:(1,0,4,2),8:(0,-1,8,1)}

def stage(faces,inside,seed,pins,out):
    bodies,roles,receipt=corridor.stage(faces,inside,seed,pins,out)
    return assemble(faces,bodies["r03"],roles["r03"],out)

def assemble(faces,body,role,out):
    source=ctx.loads(body).attrs
    meta=json.loads((faces/"03-rota-03-v2.json").read_bytes())["geometria"]["visual_mask_rows"]
    flags=corridor.flags(body,role)
    old=source["@events"]
    occupied={(r.attrs["@x"],r.attrs["@y"]) for r in old.values()}
    optionals={}
    for key,(eid,at,stand,face,sprite,kind) in ROWS.items():
        dx,dy,bit,back=DIRS[face]
        x,y=at
        u,v=stand
        ctx.check((x,y)==(u+dx,v+dy) and at not in occupied and stand not in occupied and eid not in old
            and meta[y][x]==kind and meta[v][u]=="P" and flags[at] and flags[stand]
            and all(not p&bit and tag!=10 for p,tag in flags[stand]) and
            (key=="burn_heal" or all(not p&back for p,_ in flags[at]))
            and all(t!=10 for _,t in flags[at]),
            f"optional {key} lacks its signed visual habitat/action stance: {at=} {stand=} "
            f"flags={flags.get(at)} stand_flags={flags.get(stand)}")
        label="GALAR_R03_OPTIONAL_"+key.upper()+(" HiddenItem" if key=="burn_heal" else "")
        call=f"BlueGalarRoute3Optionals.interact(:{key},self) if defined?(BlueGalarRoute3Optionals)".encode()
        ev=pages.action(eid,x,y,label,[pages.cmd(355,0,call),pages.cmd(0,0)],sprite)
        pg=ev.attrs["@pages"][0]
        pg.attrs["@through"]=key=="burn_heal"
        if key!="mine_healer":
            absent=pages.action(eid,x,y,label,[pages.cmd(0,0)]).attrs["@pages"][0]
            absent.attrs["@through"]=True
            absent.attrs["@condition"].attrs["@self_switch_valid"]=True
            ev.attrs["@pages"].append(absent)
        else:
            pg.attrs["@graphic"].attrs["@direction"]=4
        optionals[eid]=ev
    removed={at for key,(_,at,_,_,_,_) in ROWS.items() if key!="burn_heal"}|{(35,17)}
    dry={pos for pos,a in flags.items() if a and all(p!=15 and tag!=10 for p,tag in a)
         and meta[pos[1]][pos[0]] in ".P"}-removed
    q=deque([(56,28)]); cost={q[0]:0}
    while q:
        a,b=q.popleft()
        for dx,dy,bit,back in DIRS.values():
            n=a+dx,b+dy
            if n in dry and n not in cost and not any(p&bit for p,_ in flags[(a,b)]) and not any(p&back for p,_ in flags[n]):
                q.append(n);cost[n]=cost[(a,b)]+1
    ctx.check(cost.get((19,1))==64 and all(r[2] in cost for r in ROWS.values()),
         "an optional actor cut the approved dry story route or has no reachable stance")
    compiled=pages.mount_only_pages(body,optionals)
    final=ctx.loads(compiled).attrs
    ctx.check(all(final["@events"][eid]==e for eid,e in old.items()) and
         set(final["@events"])==set(old)|set(optionals) and final["@data"]==source["@data"],
         "an approved Route 3 page or graphics plane changed")
    (out/"Map7013_optionals.rxdata").write_bytes(compiled)
    sheet=Image.new("RGBA",(128,128)); draw=ImageDraw.Draw(sheet)
    for d in range(4):
        for frame in range(4):
            x=frame*32;y=d*32
            draw.rectangle((x+10,y+12,x+21,y+22),fill="#81aea9",outline="#36575b")
            draw.rectangle((x+11,y+6,x+20,y+13),fill="#d2a481" if d!=3 else "#606577",outline="#515969")
            draw.rectangle((x+9,y+4,x+22,y+7),fill="#d4dfde",outline="#426567")
            draw.rectangle((x+11,y+23,x+14,y+29-(frame%2)),fill="#354963")
            draw.rectangle((x+17,y+23,x+20,y+28+(frame%2)),fill="#354963")
    sheet.save(out/"BlueGalarRoute3HealerQA.png")
    proof={"map":7013,"parent_pages":sorted(old),"new_optional_pages":sorted(optionals),
           "candidate":sha256(compiled).hexdigest(),"base":sha256(body).hexdigest(),"dry_walk_steps":64,
           "story_warps_changed":False,"native_grass_activated":False,"native":False,"installer":False,
           "references":["https://marriland.com/sword-shield/walkthrough/grass-badge/route-3/",
                         "https://www.serebii.net/pokearth/galar/route3.shtml"]}
    (out/"route3-optionals-receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G03_ROUTE3_OPTIONALS_DETACHED_OK items=3 healer=1 story_path=64 native=false installer=false")

    return compiled,proof

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
