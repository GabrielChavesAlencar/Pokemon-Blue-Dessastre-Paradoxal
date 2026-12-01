"""Authored Route 9 and Glittering Cave phase 1: native gate and first Flare."""
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("ambrette_native",ROOT/"qa/kalos_ambrette_native/overlay.py")
amb=importlib.util.module_from_spec(spec)
spec.loader.exec_module(amb)
cave=amb.cave
r04=amb.r04
need=amb.need
import kalos_glittering as author
from kalos_opening_terrain import INDOOR

LABELS=amb.LABELS|author.LABELS
START=(26,1)
TRANSFERS=("R09","CINTILANTE_GALERIA","CINTILANTE_ESCAVACAO",
           "CINTILANTE_GALERIA","R09","AMBRETTE")
CHANGED=("AMBRETTE",*author.LABELS)


def aliases(index,files):
    on_disk={int(m[1]) for n in files if (m:=r04.SLOT.fullmatch(n))}
    need(set(index)<=on_disk,"An existing map is missing")
    slots=sorted(set(range(1,442))-set(index)-on_disk-r04.EXCLUDED)
    need(len(slots)>=len(LABELS),"No sufficient quarantined aliases")
    return dict(zip(sorted(LABELS),slots[:len(LABELS)],strict=True))


def geometry(sheets,ids,marker,cave_layout):
    prior,_,_=amb.geometry(sheets,{n:ids[n] for n in amb.LABELS},marker,cave_layout)
    layouts=r04.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True)
    need(set(layouts)==set(ids)==set(LABELS) and len(set(ids.values()))==31,"Wrong Glittering shape")
    layouts["CAVERNA_CONEXAO"]=cave_layout
    for key in ("CINTILANTE_GALERIA","CINTILANTE_ESCAVACAO"):
        authored=layouts[key]
        need(authored["kanto_map_role"]=="36" and authored["automatic_cave_palette"],"Unexpected cave role")
        # role 36 has already passed the exact authenticated original palette,
        # flat wall 513 + native floor 610. Reuse the authored two-role geometry.
        authored["local_tile_slots"]=[[(610,0) if tuple(c)==INDOOR["floor"] else (513,0)
                                     for c in row] for row in authored["local_tile_slots"]]
    links,actors,ground={},{},{}
    for area in CHANGED:
        sheet=sheets[layouts[area]["kanto_map_role"]]
        obj,dry=r04.native_map(layouts[area],sheet)
        ports=r04.ports_for(area,layouts,dry)
        for p in ports:
            page=r04.event_page(warp=(ids[p["target"]],*p["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=p["arrival_direction"]
            if (area,p["target"])==author.GATE:
                author.apply_gate(page)
            x,y=p["trigger"]
            event=p["event"]
            obj.attrs["@events"][event]=r04.ruby("RPG::Event",id=event,x=x,y=y,name=b"QA Glittering portal",pages=[page])
            links[area,p["target"]]=p
        npcs=amb.author.bind_events(obj,area,dry,ports,marker)
        npcs+=author.bind_events(obj,area,dry,ports,marker)
        actors[area]={item["event"]:tuple(item["tile"]) for item in npcs}
        ground[area]=dry-{tuple(p["trigger"]) for p in ports}-set(actors[area].values())
        prior[f"Map{ids[area]:03d}.rxdata"]=r04.serialize(obj,r04.EVENT_CLASSES)
    external={"R08_ALTA","LAB_FOSSEIS","AQUARIO_AMBRETTE"}
    need(set(links)==({edge for a,b in author.EDGES for edge in ((a,b),(b,a))}|
                       {("AMBRETTE",a) for a in external}) and len(prior)==31,"Unexpected future content")
    area,at="AMBRETTE",START
    route=[]
    def walk(target):
        nonlocal at
        for (x,y),d in r04.path(at,target,ground[area]):
            route.append(("W",ids[area],x,y,d))
        at=target
    def interact(event,label):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
            key=(x+dx,y+dy)
            if key in ground[area]:
                try: steps=r04.path(at,key,ground[area])
                except ValueError: continue
                candidates.append((len(steps),key))
        need(candidates,"Authored Glittering NPC unreachable")
        walk(min(candidates)[1])
        route.append((label,ids[area],*at,event,r04.direction(at,(x,y))))
    def crossing(dest,op="T"):
        g=links[area,dest]
        walk(tuple(g["standing"]))
        route.append((op,ids[area],*at,g["event"],r04.direction(at,tuple(g["trigger"])),ids[dest],
                      *g["arrival"],g["arrival_direction"]))
        return tuple(g["arrival"])
    for i,dest in enumerate(TRANSFERS):
        if i==0:
            interact(701,"A")  # native new guide
        if i==1:
            interact(801,"A")  # native ranger
        if i==2:
            crossing(dest,"D")
            interact(801,"N")  # no detached authorization to start
            interact(801,"F")  # actual first fight
        if i==3:
            interact(803,"A")  # deeper lab gate, no invented fossil
        at=crossing(dest)
        area=dest
    counts=dict(Counter(r[0] for r in route))
    need({k:v for k,v in counts.items() if k!="W"}=={"A":3,"D":1,"F":1,"N":1,"T":6} and
         (area,at)==("AMBRETTE",(33,14)),"Wrong Glittering itinerary")
    return prior,route,{"ids":ids,"walk":counts,"transfers":TRANSFERS,"start":(ids["AMBRETTE"],*START)}


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted",
         "Hosted disposable Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-glittering-entrance-native-overlay" and not out.exists() and not out.is_symlink(),
         "Unexpected scratch scope")
    raw=r04.read(base,"Data/MapInfos.rxdata")
    need(cave.sha(raw)==r04.BASE_INDEX,"Exact published index changed")
    old=r04.loads(raw)
    ids=aliases(old,[p.name for p in (base/"Data").iterdir()])
    roles=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    tiles=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(roles[k]) is int and roles[k] in old for k in cave.ROLES),"Missing installed native donor")
    cave_tile,layout=cave.cave_source(base,roles,tiles)
    sheets={k:r04.native_role(base,k,roles[k],tiles)[0] for k in ("5","7")}|{"36":cave_tile}
    pictures=[p for p in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{p}.png").is_file() and
              r04.read(base,f"Graphics/Characters/{p}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(pictures,"No approved installed event marker")
    files,route,meta=geometry(sheets,ids,pictures[0],layout)
    new=old.copy()
    start_order=max(p.attrs["@order"] for p in old.values())
    for n,key in enumerate(sorted(ids),1):
        new[ids[key]]=r04.ruby("RPG::MapInfo",name=("QA Kalos - "+LABELS[key]).encode(),parent_id=0,
                   order=start_order+n,expanded=False,scroll_x=0,scroll_y=0)
    packed=r04.serialize(new)
    check=r04.loads(packed)
    need(set(check)-set(old)==set(ids.values()) and all(check[k]==v for k,v in old.items()),"Existing MapInfos altered")
    files["MapInfos.rxdata"]=packed
    files["manifest.qa.json"]=json.dumps(meta,sort_keys=True).encode("ascii")
    files["steps.txt"]="".join(",".join(map(str,x))+"\n" for x in route).encode("ascii")
    for name in ("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb",
                 cave.author.RUNTIME,amb.author.RUNTIME,author.RUNTIME):
        files[name]=(ROOT/"scripts/regions"/name).read_bytes()
    files["movement_qa.rb"]=(ROOT/"qa/kalos_connecting_native/check_cave.rb").read_bytes()
    fragments=author.source_fragments(base,ids)
    for key in author.PBS_NAMES[:2]:
        files[Path(key).name]=fragments[key]
    out.mkdir()
    for name,data in files.items():
        with (out/name).open("xb") as fh:
            fh.write(data)
    print("KALOS_GLITTERING_ENTRANCE_AUTHOR_REHEARSAL:"+str(meta["walk"]),flush=True)

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
