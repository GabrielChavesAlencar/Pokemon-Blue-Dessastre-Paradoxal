"""Build authored Route 7 east/west and keeper/bridge on a pinned QA snapshot."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("r05",ROOT/"qa/kalos_r05_native/overlay.py")
r05=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r05)
r04=r05.r04
import kalos_route_seven as bridge

need=r05.need
LABELS=r05.LABELS|bridge.LABELS
START=(19,9)
# Source behavior names are asserted after the actual event, not serialized
# as dispatches; each A row remains a real native interact input.
PLAN=(
    ("D","R07_OESTE"),("A",501),("D","R07_OESTE"),("A",501),
    ("A",501),("A",501),("A",501),("D","R07_OESTE"),
    ("A",501),("A",501),("T","R07_OESTE"),("A",501),
    ("B",(1,13,4)),("T","R07_LESTE"),
)

def aliases(physical,leaves):
    ids=set(physical)
    on_disk={int(n[1]) for p in leaves if (n:=r04.SLOT.fullmatch(p))}
    need(ids<=on_disk,"Missing indexed map in original recipe")
    candidates=sorted(set(range(1,442))-r04.EXCLUDED-ids-on_disk)
    need(len(candidates)>=len(LABELS),"Insufficient QA slots")
    return dict(zip(sorted(LABELS),candidates[:len(LABELS)],strict=True))


def graph(sheets,ids,marker):
    need(set(ids)==set(LABELS) and len(set(ids.values()))==21,"Expected only 21 existing author symbols")
    blobs,_,_=r05.make(sheets,{n:ids[n] for n in r05.LABELS},marker)
    shapes=r04.opening_layouts(route_seven=True)
    land,ports,actors={},{},{}
    for area in ("R07_LESTE","R07_OESTE"):
        layout=shapes[area]
        obj,walk=r04.native_map(layout,sheets[layout["kanto_map_role"]])
        native=r04.ports_for(area,shapes,walk)
        for g in native:
            target=g["target"]
            pair=(area,target)
            page=r04.event_page(warp=(ids[target],*g["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=g["arrival_direction"]
            if pair in r05.west.GATES:
                r05.west.apply_gate(page,r05.west.GATES[pair][0])
            if pair==bridge.BRIDGE:
                bridge.apply_gate(page)
            x,y=g["trigger"]
            obj.attrs["@events"][g["event"]]=r04.ruby("RPG::Event",id=g["event"],x=x,y=y,
                    name=b"QA R07 native portal",pages=[page])
            ports[pair]=g
        events=r05.west.bind_events(obj,area,walk,native,marker)
        events+=bridge.bind_events(obj,area,walk,native,marker)
        actors[area]={e["event"]:tuple(e["tile"]) for e in events}
        land[area]=walk-{tuple(g["trigger"]) for g in native}-set(actors[area].values())
        blobs[f"Map{ids[area]:03d}.rxdata"]=r04.serialize(obj,r04.EVENT_CLASSES)
    need(len(blobs)==21 and ("R07_LESTE","R06") in ports and
         set(shapes["R07_OESTE"]["links"])=={"R07_LESTE"},
         "Future west destinations or prerequisite boundaries changed")

    area,at="R07_LESTE",START
    rows=[]
    def walk(end):
        nonlocal at
        for (x,y),d in r04.path(at,end,land[area]):
            rows.append(("W",ids[area],x,y,d))
        at=end
    for op,target in PLAN:
        if op in ("D","T"):
            g=ports[area,target]
            walk(tuple(g["standing"]))
            d=r04.direction(at,tuple(g["trigger"]))
            rows.append((op,ids[area],*at,g["event"],d,*(
                (ids[target],*g["arrival"],g["arrival_direction"]) if op=="T" else ())))
            if op=="T":
                area,at=target,tuple(g["arrival"])
        elif op=="B":
            x,y,d=target
            need(area=="R07_OESTE" and (x-1,y) not in land[area] and
                 all(tuple(g["trigger"])!=(x-1,y) for (src,_),g in ports.items() if src==area),
                 "The cave frontier is not sealed")
            walk((x,y))
            rows.append(("B",ids[area],*at,d))
        else:
            x,y=actors[area][target]
            opts=[]
            for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
                near=x+dx,y+dy
                if near in land[area]:
                    try: steps=r04.path(at,near,land[area])
                    except ValueError: continue
                    opts.append((len(steps),near))
            need(opts,"Can't reach authored Snorlax keeper or west sign")
            walk(min(opts)[1])
            rows.append((op,ids[area],*at,target,r04.direction(at,(x,y))))
    stats=dict(Counter(row[0] for row in rows))
    need(area=="R07_LESTE" and at==(1,9) and {k:v for k,v in stats.items() if k!="W"}=={"A":8,"D":3,"T":2,"B":1},
         "Wrong exact Route 7 itinerary")
    return blobs,rows,{"ids":ids,"start":(ids["R07_LESTE"],*START),"steps":stats,
                       "transfers":["R07_OESTE","R07_LESTE"]}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted",
         "GitHub hosted Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-r07-snorlax-overlay" and not out.exists() and not out.is_symlink(),
         "Detached stage only")
    raw=r04.read(base,"Data/MapInfos.rxdata")
    need(sha256(raw).hexdigest()==r04.BASE_INDEX,"Exact published source changed")
    old=r04.loads(raw)
    ids=aliases(old,[p.name for p in (base/"Data").iterdir()])
    roster=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    stock=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(roster[k]) is int and roster[k] in old for k in ("5","7")),"Installed donor IDs not proven")
    sheets={k:r04.native_role(base,k,roster[k],stock)[0] for k in ("5","7")}
    markers=[m for m in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{m}.png").is_file() and
             r04.read(base,f"Graphics/Characters/{m}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(markers,"No existing approved event graphic")
    blobs,rows,meta=graph(sheets,ids,markers[0])
    merged=old.copy()
    order=max(m.attrs["@order"] for m in old.values())
    for n,key in enumerate(sorted(ids),1):
        merged[ids[key]]=r04.ruby("RPG::MapInfo",name=("QA Kalos - "+LABELS[key]).encode(),
            parent_id=0,order=order+n,expanded=False,scroll_x=0,scroll_y=0)
    index=r04.serialize(merged)
    readback=r04.loads(index)
    need(set(readback)-set(old)==set(ids.values()) and all(readback[k]==v for k,v in old.items()),
         "Original map entries cannot change")
    blobs["MapInfos.rxdata"]=index
    blobs["manifest.qa.json"]=json.dumps(meta,sort_keys=True).encode("ascii")
    blobs["steps.txt"]="".join(",".join(map(str,r))+"\n" for r in rows).encode("ascii")
    for name in ("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb",bridge.RUNTIME):
        blobs[name]=(ROOT/"scripts/regions"/name).read_bytes()
    out.mkdir()
    for name,raw in blobs.items():
        with (out/name).open("xb") as writer:
            writer.write(raw)
    print("KALOS_R07_SNORLAX_OVERLAY_ONLY:"+str(meta["steps"]),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
