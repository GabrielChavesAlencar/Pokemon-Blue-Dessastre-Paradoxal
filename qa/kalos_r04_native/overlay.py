"""Private authored R04/Lumiose QA graph, with the real Viola and source guards."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"qa/kalos_r17_native"),str(ROOT/"scripts/regions")]
import kalos_post_viola as post
from dry_overlay import BASE_INDEX
from kalos_opening_bundle import (
    EDGES, EVENT_CLASSES, LABELS, MARKERS, bind_story, event_page, grass_layout, loads,
    native_map, opening_layouts, ports_for, route2_gate, ruby, serialize,
)
from kalos_opening_battle_data import bind_battles, trainer_pbs_fragments
from opening_corridor_overlay import direction, path
from qa.kalos_opening.mixed_donor_compat import native_role, need, read

LABELS = LABELS | post.LABELS
SLOT = re.compile(r"map([0-9]+)[.]rxdata\Z",re.I)
EXCLUDED = set(range(276,280)) | {297,298,299}
# Santalune denial, real gym win, then forward via Jardins→Avenida Sul→lab
# with sealed north/Route 5 frontiers and a safe return to the point of origin.
FLOW = (
    ("D","R04"),("T","GINASIO"),("V",211),("T","SANTALUNE"),("T","R04"),
    ("A",302),("T","LUMIOSE_SUL"),("B",(21,7,8)),("B",(1,18,4)),
    ("T","LAB_SYCAMORE"),("A",301),("S",302),
    ("T","LUMIOSE_SUL"),("T","R04"),("T","SANTALUNE"),
)
EXPECTED = Counter({"T":8,"D":1,"V":1,"A":2,"B":2,"S":1})


def temporary_ids(index, normal_files):
    indexed=set(index)
    occupied={int(m[1]) for n in normal_files if (m:=SLOT.fullmatch(n))}
    need(indexed<=occupied,"Original indexed map file absent")
    choices=sorted(set(range(1,442))-EXCLUDED-occupied-indexed)
    need(len(choices)>=len(LABELS),"Fewer than 14 aliases available in this exact throwaway")
    return dict(zip(sorted(LABELS),choices[:len(LABELS)],strict=True))


def make(sheets,ids,sprite):
    lay=opening_layouts(post_viola=True)
    need(set(lay)==set(ids)==set(LABELS) and len(set(ids.values()))==len(LABELS),
         "Expected exact 14 authored symbols with unique temporary aliases")
    maps,ports,ground,npcs = {},{},{},{}
    for area,spec in lay.items():
        sheet=sheets[spec["kanto_map_role"]]
        if area in ("R02","FLORESTA","R03","R04"):
            spec,sheet,_=grass_layout(area,spec,sheet)
        world,walkable=native_map(spec,sheet)
        gates=ports_for(area,lay,walkable)
        events=world.attrs["@events"]
        for gate in gates:
            target,e=gate["target"],gate["event"]
            page=event_page(warp=(ids[target],*gate["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=gate["arrival_direction"]
            if (area,target)==("AQUACORDE","R02"):
                route2_gate(page)
            if (area,target)==("SANTALUNE","R04"):
                post.gate_r04(page)
            x,y=gate["trigger"]
            events[e]=ruby("RPG::Event",id=e,x=x,y=y,name=b"Detached Kalos R04 passage",pages=[page])
            ports[area,target]=gate
        records=bind_story(world,area,walkable,gates,sprite)
        records+=bind_battles(world,area,walkable,gates,sprite)
        records+=post.bind_events(world,area,walkable,gates,sprite)
        npcs[area]={r["event"]:tuple(r["tile"]) for r in records}
        ground[area]=walkable-{tuple(g["trigger"]) for g in gates}-set(npcs[area].values())
        maps[area]=world
    edges=set(EDGES+post.EDGES)
    need(set(ports)==edges|{(b,a) for a,b in edges} and len(ports)==26,
         "Route 4 authored graph or a connection outside scope changed")

    at=(15,11)
    state="SANTALUNE"
    start=(ids[state],*at)
    rows=[]
    def walk(end):
        nonlocal at
        for (x,y),d in path(at,end,ground[state]):
            rows.append(("W",ids[state],x,y,d))
        at=end

    for op,target in FLOW:
        if op in ("D","T"):
            g=ports[state,target]
            walk(tuple(g["standing"]))
            d=direction(at,tuple(g["trigger"]))
            rows.append((op,ids[state],*at,g["event"],d,*(
                (ids[target],*g["arrival"],g["arrival_direction"]) if op=="T" else ())))
            if op=="T":
                state,at=target,tuple(g["arrival"])
        elif op=="B":
            x,y,d=target
            blocked=(x-1,y) if d==4 else (x,y-1)
            need(blocked not in ground[state] and all(tuple(g["trigger"])!=blocked
                 for (a,_),g in ports.items() if a==state),"Frontier changed or gained a portal")
            walk((x,y))
            rows.append((op,ids[state],*at,d))
        else:
            npc=npcs[state][target]
            adjacent=(npc[0],npc[1]+1)
            walk(adjacent)
            rows.append((op,ids[state],*at,target,direction(at,npc)))
    stats=Counter(r[0] for r in rows)
    need(stats.pop("W",0)>100 and stats==EXPECTED and state=="SANTALUNE" and at==(15,1),
         "Unexpected native action, transfer count or return")
    files={f"Map{ids[k]:03d}.rxdata":serialize(m,EVENT_CLASSES) for k,m in maps.items()}
    return files, rows, start


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Detached GitHub Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-r04-lumiose-overlay" and not out.exists(),
         "Unexpected detached scope")
    native_index=read(base,"Data/MapInfos.rxdata")
    need(sha256(native_index).hexdigest()==BASE_INDEX,"Wrong published base")
    old=loads(native_index)
    ids=temporary_ids(old,[p.name for p in (base/"Data").iterdir()])
    receipt=json.loads(read(base,"Data/blue-kanto-install.json"))["maps"]
    native=loads(read(base,"Data/Tilesets.rxdata"))
    need(all(type(receipt[r]) is int and receipt[r] in old for r in ("5","7")),"Donor not in recipe")
    sheets={r:native_role(base,r,receipt[r],native)[0] for r in ("5","7")}
    sprites=[m for m in (*MARKERS,"Object ball") if (base/f"Graphics/Characters/{m}.png").is_file()
             and read(base,f"Graphics/Characters/{m}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(bool(sprites),"Missing installed approved sprite")
    files,steps,start=make(sheets,ids,sprites[0])
    added=old.copy()
    order=max(m.attrs["@order"] for m in old.values())
    for seq,key in enumerate(sorted(ids),1):
        added[ids[key]]=ruby("RPG::MapInfo",name=("QA Kalos - "+LABELS[key]).encode(),parent_id=0,
                            order=order+seq,expanded=False,scroll_x=0,scroll_y=0)
    index=serialize(added)
    reread=loads(index)
    need(set(reread)-set(old)==set(ids.values()) and all(reread[k]==v for k,v in old.items()),
         "Existing map index changed")
    files.update(trainer_pbs_fragments(base))
    # No Sycamore trainer or ready marker: reaching the desk is not the
    # subsequent Professor battle, Kanto starter grant or campaign release.
    for script in ("KalosOpeningStory.rb",post.RUNTIME):
        files[script]=(ROOT/"scripts/regions"/script).read_bytes()
    files["MapInfos.rxdata"]=index
    files["manifest.qa.json"]=json.dumps({"ids":ids,"start":start,
        "counts":dict(Counter(r[0] for r in steps))},sort_keys=True).encode("ascii")
    files["steps.txt"]="".join(",".join(map(str,r))+"\n" for r in steps).encode("ascii")
    out.mkdir()
    (out/"PBS").mkdir()
    for name,raw in files.items():
        with (out/name).open("xb") as f:
            f.write(raw)
    print("KALOS_R04_OVERLAY_ONLY:14 maps, 26 native portals, "+str(Counter(r[0] for r in steps)),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
