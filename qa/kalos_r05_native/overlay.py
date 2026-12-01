"""Hosted QA-only R05/Camphrier authored graph, no stable MapIDs or installer."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
lib=importlib.util.spec_from_file_location("r04_qa",ROOT/"qa/kalos_r04_native/overlay.py")
r04=importlib.util.module_from_spec(lib)
lib.loader.exec_module(r04)
import kalos_camphrier as west

need=r04.need
LABELS=r04.LABELS|west.LABELS
FLOW=(
    ("D","R05"),("D","R05"),("T","R05"),("P",(29,18)),("P",(17,10)),
    ("T","CAMPHRIER"),("A",401),("T","R07_LESTE"),("A",401),("B",(5,9,4)),("D","R06"),
    ("T","CAMPHRIER"),("T","SHABBONEAU"),("A",401),("T","CAMPHRIER"),("T","R05"),("T","LUMIOSE_SUL"),
)


def aliases(index,filenames):
    old=set(index)
    occupied={int(x[1]) for n in filenames if (x:=r04.SLOT.fullmatch(n))}
    need(old<=occupied,"Missing indexed map in exact QA base")
    allowed=sorted(set(range(1,442))-r04.EXCLUDED-old-occupied)
    need(len(allowed)>=len(LABELS),"Too few temporary aliases")
    return dict(zip(sorted(LABELS),allowed[:len(LABELS)],strict=True))


def make(sheets,ids,sprite):
    layouts=r04.opening_layouts(camphrier=True)
    need(set(layouts)==set(ids)==set(LABELS) and len(set(ids.values()))==20,"Wrong 20 author symbols")
    place={}
    land={}
    ports={}
    npcs={}
    for region,spec in layouts.items():
        sheet=sheets[spec["kanto_map_role"]]
        if region in ("R02","FLORESTA","R03","R04"):
            spec,sheet,_=r04.grass_layout(region,spec,sheet)
        world,walk=r04.native_map(spec,sheet)
        gates=r04.ports_for(region,layouts,walk)
        for gate in gates:
            target,e=gate["target"],gate["event"]
            page=r04.event_page(warp=(ids[target],*gate["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=gate["arrival_direction"]
            edge=(region,target)
            if edge==("AQUACORDE","R02"):
                r04.route2_gate(page)
            if edge==("SANTALUNE","R04"):
                r04.post.gate_r04(page)
            if edge in west.GATES:
                west.apply_gate(page,west.GATES[edge][0])
            x,y=gate["trigger"]
            world.attrs["@events"][e]=r04.ruby("RPG::Event",id=e,x=x,y=y,name=b"Kalos Camphrier QC passage",pages=[page])
            ports[edge]=gate
        events=r04.bind_story(world,region,walk,gates,sprite)
        events+=r04.post.bind_events(world,region,walk,gates,sprite)
        events+=west.bind_events(world,region,walk,gates,sprite)
        npcs[region]={e["event"]:tuple(e["tile"]) for e in events}
        land[region]=walk-{tuple(g["trigger"]) for g in gates}-set(npcs[region].values())
        place[region]=world
    edges=set(r04.EDGES+r04.post.EDGES+west.EDGES)
    need(set(ports)==edges|{(b,a) for a,b in edges} and len(ports)==38,"Camphrier authored graph changed")

    current,at="LUMIOSE_SUL",(15,18)
    start=(ids[current],*at)
    rows=[]
    visited=[]
    def walk(target):
        nonlocal at
        for (x,y),d in r04.path(at,target,land[current]):
            rows.append(("W",ids[current],x,y,d))
        at=target

    for op,target in FLOW:
        if op in ("D","T"):
            gate=ports[current,target]
            walk(tuple(gate["standing"]))
            d=r04.direction(at,tuple(gate["trigger"]))
            rows.append((op,ids[current],*at,gate["event"],d,*(
                (ids[target],*gate["arrival"],gate["arrival_direction"]) if op=="T" else ())))
            if op=="T":
                current,at=target,tuple(gate["arrival"])
                visited.append(current)
        elif op=="P":
            walk(target)
            rows.append(("P",ids[current],*at))
        elif op=="B":
            x,y,d=target
            need(current=="R07_LESTE" and (x-1,y) not in land[current] and
                 all(tuple(gate["trigger"])!=(x-1,y) for (k,_),gate in ports.items() if k==current),
                 "Western bridge is not physically sealed in the authored scope")
            walk((x,y))
            rows.append(("B",ids[current],*at,d))
        else:
            x,y=npcs[current][target]
            opts=[]
            for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
                neighbor=x+dx,y+dy
                if neighbor in land[current]:
                    try:
                        opts.append((len(r04.path(at,neighbor,land[current])),neighbor))
                    except ValueError:
                        pass
            need(opts,"Actual Camphrier NPC can't be reached by feet")
            walk(min(opts)[1])
            rows.append(("A",ids[current],*at,target,r04.direction(at,(x,y))))
    counts=Counter(row[0] for row in rows)
    n=counts.pop("W",0)
    need(counts==Counter({"T":8,"D":3,"A":3,"P":2,"B":1}) and n>150 and at==(1,18) and
         current=="LUMIOSE_SUL" and visited==["R05","CAMPHRIER","R07_LESTE","CAMPHRIER","SHABBONEAU","CAMPHRIER","R05","LUMIOSE_SUL"],
         "Unexpected native walk, actions or final return")
    records={f"Map{ids[k]:03d}.rxdata":r04.serialize(obj,r04.EVENT_CLASSES) for k,obj in place.items()}
    return records,rows,{"ids":ids,"start":start,"steps":dict(Counter(row[0] for row in rows)),"transfers":visited}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","GitHub hosted Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-r05-camphrier-overlay" and not out.exists() and not out.is_symlink(),
         "Detached fixture boundary")
    raw=r04.read(base,"Data/MapInfos.rxdata")
    need(sha256(raw).hexdigest()==r04.BASE_INDEX,"Exact pinned product changed")
    original=r04.loads(raw)
    ids=aliases(original,[p.name for p in (base/"Data").iterdir()])
    receipt=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    stock=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(receipt[k]) is int and receipt[k] in original for k in ("5","7")),"Installed role receipt changed")
    sheets={k:r04.native_role(base,k,receipt[k],stock)[0] for k in ("5","7")}
    sprites=[s for s in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{s}.png").is_file()
              and r04.read(base,f"Graphics/Characters/{s}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(sprites,"No installed eligible marker")
    files,rows,manifest=make(sheets,ids,sprites[0])
    index=original.copy()
    order=max(m.attrs["@order"] for m in original.values())
    for n,key in enumerate(sorted(ids),1):
        index[ids[key]]=r04.ruby("RPG::MapInfo",name=("QA Kalos - "+LABELS[key]).encode(),parent_id=0,
                       order=order+n,expanded=False,scroll_x=0,scroll_y=0)
    changed=r04.serialize(index)
    check=r04.loads(changed)
    need(set(check)-set(original)==set(ids.values()) and all(check[i]==v for i,v in original.items()),
         "Legacy indexed map altered")
    files["MapInfos.rxdata"]=changed
    files["manifest.qa.json"]=json.dumps(manifest,sort_keys=True).encode("ascii")
    files["steps.txt"]="".join(",".join(map(str,r))+"\n" for r in rows).encode("ascii")
    for script in ("KalosOpeningStory.rb","KalosPostViola.rb",west.RUNTIME):
        files[script]=(ROOT/"scripts/regions"/script).read_bytes()
    out.mkdir()
    for name,raw in files.items():
        with (out/name).open("xb") as result:
            result.write(raw)
    print("KALOS_R05_CAMPHRIER_OVERLAY_ONLY:20 maps, 38 direct portals; "+str(manifest["steps"]),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
