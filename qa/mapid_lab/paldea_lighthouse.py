"""Build an original two-height Paldea lighthouse terrain, with every story edge sealed."""
from collections import deque
from hashlib import sha256

import paldea_cabo_poco as cabo

ID=8030
KEY="paldea:sv:initial_lighthouse"
LAYOUT="paldea_lighthouse_layout.json"
MARKER="MAPID_PALDEA_A03E_INITIAL_LIGHTHOUSE_SOURCE_ONLY"
INDEX="Data/MapInfos.rxdata"
WORLD="Data/Map8030.rxdata"
LOWER={"poco_approach":(8,26),"area_one_approach":(8,12),"arven_window_pose":(19,21),
       "ladder_foot":(23,20),"lighthouse_rear_walk":(19,13),"turn_to_clearing":(12,22)}
UPPER={"ladder_top":(16,6),"nemona_north_view":(15,2)}
EDGES=(
    ("poco_path",LOWER["poco_approach"],(8,27),8028,"paldea:sv:poco_path"),
    ("south_province_area_one",LOWER["area_one_approach"],(8,11),8012,"paldea:sv:province_01"),
    ("sealed_lab",LOWER["arven_window_pose"],(19,20),None,None),
    ("ladder_up",LOWER["ladder_foot"],(23,19),None,None),
    ("ladder_down",UPPER["ladder_top"],(16,7),None,None),
)
SOURCE={
    "captured_geography":"https://www.youtube.com/watch?v=xFi5NwtSSwM",
    "captured_lab_front":"https://daynglsgameguides.com/wp-content/uploads/2022/11/poco-1.png",
    "sequence_crosscheck":"https://marriland.com/scarlet-violet/walkthrough/the-academy/inlet-grotto/",
    "north_view_crosscheck":"https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/inlet-grotto-and-poco-path-lighthouse",
}
W,H=30,28
STONE,CAP,SEA=1185,1668,96
PAVEMENT=(652,653,654,655)
DIRT=(484,485,486,487)
FACADE=((1968,1969,1970,1971,1972),(1976,1977,1978,1979,1980),
        (1984,1985,1986,1987,1988),(2000,2001,2005,2006,2007),
        (1984,1985,1986,1987,1988),(2000,2001,2005,2006,2007),
        (2008,2009,2005,2006,2007))
BUILD_ORIGIN=(17,14)
PLATFORM=(10,19,1,7)
COAST=(28,28,28,29,29,29,29,28,28,28,27,26,26,26,27,27,26,26,26,27,27,27,26,26,27,28,28,28)


def own(registry,catalog):
    ids=cabo.validate(registry)
    cabo.need(catalog["owner"]=="paldea","wrong Paldea catalog")
    for mid,key in ((ID,KEY),*((r[3],r[4]) for r in EDGES if r[3] is not None)):
        row=registry["maps"].get(key,{})
        matches=[r for r in catalog["maps"] if r["key"]==key or r["id"]==mid]
        cabo.need(ids.get(mid)==key and row.get("owner")=="paldea" and row.get("state")=="reserved"
             and row.get("evidence")==cabo.PLAN and len(matches)==1 and matches[0]["key"]==key
             and matches[0]["id"]==mid and matches[0]["state"]=="reference_only",
             f"wrong or occupied Paldea slot: {key}")


def edge_rows():
    return [dict(role=role,approach=list(p),closed_tile=list(q),candidate_target=target)
            for role,p,q,_,target in EDGES]


def require_layout(doc):
    cabo.need(doc==dict(schema="blue-mapid-paldea-a03e-lighthouse-v1",map_id=ID,key=KEY,width=W,height=H,
                       lower={k:list(v) for k,v in LOWER.items()},upper={k:list(v) for k,v in UPPER.items()},
                       coast=list(COAST),platform=list(PLATFORM),facade=list(BUILD_ORIGIN),
                       source=SOURCE,edges=edge_rows()),"unsigned lighthouse topology or destination")


def paint(doc):
    require_layout(doc)
    planes=[[0]*(W*H) for _ in range(3)]
    def cell(x,y): return x+y*W
    for y in range(H):
        for x in range(W):
            n=cell(x,y)
            planes[0][n]=SEA if x>=COAST[y] else 385+(x+7*y+x*y)%5
            if x<COAST[y] and (x in (0,COAST[y]-1) or y in (0,H-1) or 8<=y<=11):
                planes[1][n]=STONE
            if y<8 and x<COAST[y] and not (10<x<19 and 1<=y<7):
                planes[1][n]=STONE
            if 10<=x<=19 and 1<=y<=7:
                planes[0][n]=PAVEMENT[(x+2*y)%4]
            if 7<=x<=10 and 12<=y<=26 or 8<=x<=22 and 21<=y<=23:
                planes[0][n]=DIRT[(x+3*y)%4]
    for y,row in enumerate(FACADE,BUILD_ORIGIN[1]):
        for x,tile in enumerate(row,BUILD_ORIGIN[0]):
            n=cell(x,y)
            cabo.need(not planes[1][n] and planes[0][n]!=SEA and (x,y) not in LOWER.values(),
                      "lighthouse stamp would overwrite an approach")
            planes[1][n]=tile
    for _,_,(x,y),_,_ in EDGES:
        n=cell(x,y)
        cabo.need(planes[0][n]!=SEA,"sealed threshold moved out to sea")
        planes[1][n]=CAP
    return planes


def audit(doc,planes,passage):
    require_layout(doc)
    def on(p):
        x,y=p
        return 0<=x<W and 0<=y<H
    def layers(p):
        x,y=p
        return [row[x+y*W] for row in planes if row[x+y*W]]
    def allows(p,bits):
        return on(p) and all(not passage[t]&bits for t in layers(p))
    def walk(a):
        reached={a}
        todo=deque([a])
        while todo:
            x,y=p=todo.popleft()
            for dx,dy,out,into in cabo.DIR:
                q=(x+dx,y+dy)
                if q not in reached and allows(p,out) and allows(q,into):
                    reached.add(q); todo.append(q)
        return reached
    lower_seed=LOWER["poco_approach"]
    upper_seed=UPPER["ladder_top"]
    lo,hi=walk(lower_seed),walk(upper_seed)
    cabo.need(lo.isdisjoint(hi) and all(y>=12 for _,y in lo) and all(y<=6 for _,y in hi),
              "lookout can be bypassed without the future ladder")
    for area,seed,marks in ((lo,lower_seed,LOWER),(hi,upper_seed,UPPER)):
        cabo.need(all(p in area and allows(p,15) and seed in walk(p) for p in marks.values()),
                  "a lighthouse landmark lacks a physical return path")
        cabo.need(all(0<x<COAST[y]-1 and 0<y<H-1 and layers((x,y))[0]!=SEA for x,y in area),
                  "coastal edge or sea is reachable")
    for _,approach,cap,_,_ in EDGES:
        delta=abs(approach[0]-cap[0])+abs(approach[1]-cap[1])
        cabo.need(delta==1 and approach in lo|hi and cap not in lo|hi and layers(cap)[-1]==CAP
                  and passage[layers(cap)[-1]]&15==15 and not allows(cap,15),
                  "unsealed threshold or foreground bypass")
    ox,oy=BUILD_ORIGIN
    cabo.need(all(passage[layers((x,y))[-1]]&15==15 for x in range(ox,ox+5) for y in range(oy,oy+7)),
              "a lighthouse foreground masks the structure collision")
    return dict(lower_cells=len(lo),lookout_cells=len(hi),closed_caps=len(EDGES))


def prepare(read_file,mode,doc,registry,catalog):
    own(registry,catalog)
    prior,slot,masks,art=cabo.anchor_pallet(read_file,mode,expected_open_id=ID)
    planes=paint(doc)
    evidence=audit(doc,planes,masks)
    world=cabo.pack(doc,slot,planes)
    info=cabo.RubyObject("RPG::MapInfo",{"@name":b"Farol de Poco Path","@parent_id":0,
        "@expanded":False,"@scroll_x":W*16,"@scroll_y":H*16,
        "@order":max(r.attrs["@order"] for r in prior.values())+1})
    index=cabo.serialize({**prior,ID:info})
    cabo.need(cabo.loads(index)=={**prior,ID:info},"MapInfos lost existing rows")
    m=cabo.loads(world).attrs
    cabo.need(m["@events"]=={} and m["@encounter_list"]==[] and m["@tileset_id"]==slot,
              "lighthouse shell acquired an event or another palette")
    return {WORLD:world,INDEX:index},dict(marker=MARKER,map_id=ID,palette=art,source_geometry=SOURCE,
        map_sha256=sha256(world).hexdigest(),preserved_entries=len(prior),**evidence,events=0,warps=0,
        encounters=0,physical_files_written=0,runtime_tested=False,installed=False)


def local_inputs():
    return [cabo.json_read(cabo.HERE/n) for n in (LAYOUT,"extended_registry.json","paldea_lab_candidate.json")]
