"""Stage actual Mt. Moon-backed Connecting Cave for isolated forward/return QA."""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("r07_native",ROOT/"qa/kalos_r07_native/overlay.py")
r07=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r07)
r04=r07.r04
need=r07.need
import kalos_connecting as author
from server.ruby_marshal import text

LABELS=r07.LABELS|author.LABELS
ROLES=("5","7","36")
START=(35,11)  # the native west landing from R07 east
TRANSFERS=("CAVERNA_CONEXAO","R08_ALTA","CAVERNA_CONEXAO","R07_OESTE")
CAVE_PNG="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
CAVE_TABLE={
    "@passages":"e8f58e51740374837ca11e286c2c4fb80a89c4a06ae523dce782883cf866c135",
    "@terrain_tags":"6970fde21dc7262b39002abf74c3911032c6422aaafff54fb0b6f7505be0a6a2",
    "@priorities":"c229c717784b06fd39f87d2fa2e7c50792bb7249fc4df1003aba1e51342b6a43",
}
AUTO={
    "Sea":"abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0",
    "Sea without shore":"1372e0609a2377b1248d0774a77ff61d938d2667e885384aadc9e52ac0899645",
    "Sea deep":"a30338d8db57ec3381a8655a6f2544ed7006db4f151f9dcc59c4db66ced8f9c7",
    "Waterfall crest":"8711e1904d326f4a25d0a387359f1c7ddd8ac22c2fd019ea8c2503452c21614d",
    "Waterfall":"d2309a1b90f18a7e859cb00eebc33c44a0804be01221628b5755f40191118549",
    "Waterfall bottom":"48884e1dae11afd2a88cd1c03ca7541f3c6c8aaf442ac521efcb2de3db8635ac",
}
AUTO_ORDER=("Sea","Sea without shore","Sea deep","","Waterfall crest","Waterfall","Waterfall bottom")


def sha(data):
    return sha256(data).hexdigest()


def aliases(index,files):
    old=set(index)
    on_disk={int(m[1]) for n in files if (m:=r04.SLOT.fullmatch(n))}
    need(old<=on_disk,"An existing map is missing")
    slots=sorted(set(range(1,442))-old-on_disk-r04.EXCLUDED)
    need(len(slots)>=len(LABELS),"No sufficient aliases for this isolated proof")
    return dict(zip(sorted(LABELS),slots[:len(LABELS)],strict=True))


def cave_source(base,roles,tiles):
    donor=r04.loads(r04.read(base,f"Data/Map{roles['36']:03d}.rxdata"))
    need(donor.name=="RPG::Map" and type(donor.attrs["@tileset_id"]) is int,"Mt. Moon donor is not native")
    slot=donor.attrs["@tileset_id"]
    palette=tiles[slot].attrs
    prefixes=("","FRLG_Preview_","FRLG_Pilot_")
    sheet=text(palette["@tileset_name"])
    need(sheet in {p+"Caves" for p in prefixes},"Native Mt. Moon palette changed")
    png=r04.read(base,f"Graphics/Tilesets/{sheet}.png")
    width,height=struct.unpack_from(">II",png,16)
    need((width,height)==(256,6368) and sha(png)==CAVE_PNG,"Original cave PNG changed")
    need(all(sha(palette[key].data)==hex_value for key,hex_value in CAVE_TABLE.items()),
         "Native cave collision, priority or terrain changed")
    incoming=[text(x) for x in palette["@autotile_names"]]
    need(len(incoming)==len(AUTO_ORDER),"Unexpected cave autotile slot count")
    for got,want in zip(incoming,AUTO_ORDER,strict=True):
        if not want:
            need(got=="","Cave group formerly unassigned not empty")
        else:
            need(got in {p+want for p in prefixes} and sha(r04.read(base,f"Graphics/Autotiles/{got}.png"))==AUTO[want],
                 "Native cave autotile has wrong identity")
    tileset=(slot,palette["@passages"].data,384+8*(height//32),
             {v for (v,) in struct.iter_unpack("<H",donor.attrs["@data"].data[20:])},
             CAVE_PNG,palette["@terrain_tags"])
    adapted=author.adapt_cave(base,roles,tiles,r04.opening_layouts(route_seven=True,connecting=True)["CAVERNA_CONEXAO"],r04.read)
    need(set(q for row in adapted["local_tile_slots"] for q in row)=={(610,0),(513,0)},
         "Common flat cave floor/wall selection changed")
    return tileset,adapted


def geometry(sheets,ids,marker,cave_layout):
    prior,_,_=r07.graph(sheets,{n:ids[n] for n in r07.LABELS},marker)
    layouts=r04.opening_layouts(route_seven=True,connecting=True)
    need(set(layouts)==set(ids)==set(LABELS) and len(set(ids.values()))==24,"Wrong Connecting Cave source graph")
    layouts["CAVERNA_CONEXAO"]=cave_layout
    actors,ground,links={}, {}, {}
    for area in ("R07_OESTE","BATTLE_CHATEAU","CAVERNA_CONEXAO","R08_ALTA"):
        obj,dry=r04.native_map(layouts[area],sheets[layouts[area]["kanto_map_role"]])
        portals=r04.ports_for(area,layouts,dry)
        if area=="CAVERNA_CONEXAO":
            need((obj.attrs["@width"],obj.attrs["@height"],len(dry))==(29,19,171),"Authored cave shape drifted")
        for gate in portals:
            to=gate["target"]
            page=r04.event_page(warp=(ids[to],*gate["arrival"]),touch=True)
            page.attrs["@list"][0].attrs["@parameters"][4]=gate["arrival_direction"]
            x,y=gate["trigger"]
            event=gate["event"]
            obj.attrs["@events"][event]=r04.ruby("RPG::Event",id=event,x=x,y=y,name=b"QA cave portal",pages=[page])
            links[area,to]=gate
        npcs=r07.bridge.bind_events(obj,area,dry,portals,marker)
        npcs+=author.bind_events(obj,area,dry,portals,marker)
        actors[area]={r["event"]:tuple(r["tile"]) for r in npcs}
        ground[area]=dry-{tuple(p["trigger"]) for p in portals}-set(actors[area].values())
        prior[f"Map{ids[area]:03d}.rxdata"]=r04.serialize(obj,r04.EVENT_CLASSES)
    need(len(prior)==24 and set(layouts["R08_ALTA"]["links"])=={"CAVERNA_CONEXAO"},
         "Unreviewed R08/Cyllage/shore exit exists")
    area,at="R07_OESTE",START
    route=[]
    def walk(target):
        nonlocal at
        for (x,y),d in r04.path(at,target,ground[area]):
            route.append(("W",ids[area],x,y,d))
        at=target
    def interact(event):
        x,y=actors[area][event]
        candidates=[]
        for dx,dy in ((0,1),(-1,0),(1,0),(0,-1)):
            candidate=x+dx,y+dy
            if candidate in ground[area]:
                try: steps=r04.path(at,candidate,ground[area])
                except ValueError: continue
                candidates.append((len(steps),candidate))
        need(candidates,"Authored cave conversation inaccessible")
        walk(min(candidates)[1])
        route.append(("A",ids[area],*at,event,r04.direction(at,(x,y))))
    interact(501)
    for dest in TRANSFERS:
        if area=="CAVERNA_CONEXAO" and dest=="R08_ALTA":
            interact(601)
            interact(601)
        elif area=="R08_ALTA":
            interact(601)
            walk((11,17))
            need((11,18) not in ground[area] and len(layouts[area]["links"])==1,"Coastal exit unexpectedly open")
            route.append(("B",ids[area],11,17,2))
        g=links[area,dest]
        walk(tuple(g["standing"]))
        route.append(("T",ids[area],*at,g["event"],r04.direction(at,tuple(g["trigger"])),ids[dest],
                      *g["arrival"],g["arrival_direction"]))
        area,at=dest,tuple(g["arrival"])
    expected=dict(Counter(row[0] for row in route))
    need(expected["W"]>150 and {k:v for k,v in expected.items() if k!="W"}=={"A":4,"T":4,"B":1} and
         area=="R07_OESTE" and at==(1,13),"Wrong cave corridor scope")
    meta={"ids":ids,"walk":expected,"transfers":TRANSFERS,"start":(ids["R07_OESTE"],*START)}
    return prior,route,meta


def stage(base,out):
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted",
         "Hosted disposable Windows only")
    work=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=base.resolve(strict=True)
    out=out.absolute()
    need(base==work/"BlueFontes" and out==work/"kalos-connecting-native-overlay" and not out.exists() and not out.is_symlink(),
         "Unexpected scratch scope")
    raw=r04.read(base,"Data/MapInfos.rxdata")
    need(sha(raw)==r04.BASE_INDEX,"Exact published index changed")
    old=r04.loads(raw)
    ids=aliases(old,[p.name for p in (base/"Data").iterdir()])
    roles=json.loads(r04.read(base,"Data/blue-kanto-install.json"))["maps"]
    tiles=r04.loads(r04.read(base,"Data/Tilesets.rxdata"))
    need(all(type(roles[k]) is int and roles[k] in old for k in ROLES),"Missing installed native donor")
    cave,cave_layout=cave_source(base,roles,tiles)
    sheets={k:r04.native_role(base,k,roles[k],tiles)[0] for k in ("5","7")}|{"36":cave}
    pictures=[p for p in (*r04.MARKERS,"Object ball") if (base/f"Graphics/Characters/{p}.png").is_file() and
              r04.read(base,f"Graphics/Characters/{p}.png").startswith(bytes.fromhex("89504e470d0a1a0a"))]
    need(pictures,"No approved installed event marker")
    files,route,meta=geometry(sheets,ids,pictures[0],cave_layout)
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
    for name in ("KalosOpeningStory.rb","KalosPostViola.rb","KalosCamphrier.rb","KalosRouteSeven.rb",author.RUNTIME):
        files[name]=(ROOT/"scripts/regions"/name).read_bytes()
    out.mkdir()
    for name,data in files.items():
        with (out/name).open("xb") as fh:
            fh.write(data)
    print("KALOS_CONNECTING_CAVE_ROLE36_REHEARSAL:"+str(meta["walk"]),flush=True)


if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
