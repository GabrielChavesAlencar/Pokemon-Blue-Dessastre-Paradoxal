"""Detached, sealed high landing after Inlet Grotto; never mutates the existing Poco Path."""
from copy import deepcopy
from collections import deque
from hashlib import sha256

import paldea_cabo_poco as kanto
import paldea_inlet_grotto as cave
import paldea_lighthouse_road as road
import paldea_poco_path as poco

MARKER="MAPID_PALDEA_A03H_GROTTO_HIGH_LANDING_TERRAIN_ONLY"
BASE_SHA="0948dacc84e045c51882b0f94f3f0d81807618384e7b90d64276de7774ea8484"
GROTTO_SHA="a2c49fcd0fa63fc18ac2bd9a021966b569efb035eb66edb2ae578b7e47cce45c"
ARCHIVE="48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683"
LEDGE=(24,27,7,11)
LANDING=(25,9)
NEMONA_MARK=(25,8)
GUIDE_MARK=(26,8)
DESCEND_APPROACH=(26,10)
DESCEND_CAP=(27,10)
LOWER_LANDING=(28,10)
HIGH_GROTTO=(33,4)
HIGH_GROTTO_CAP=(33,3)
STONE=1185
CAP=1668
SOURCES={
    "scarlet_play_capture":"https://www.youtube.com/watch?v=xFi5NwtSSwM",
    "violet_play_capture":"https://blog-finn0219.com/entry/2022/11/19/000000",
    "violet_rescue_frame":"https://cdn-ak.f.st-hatena.com/images/fotolife/f/finn0219/20221118/20221118073658.png",
    "upper_ledge_descent_crosscheck":"https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/inlet-grotto-and-poco-path-lighthouse",
}


def condition(edition):
    kanto.need(type(edition) is str and edition in ("scarlet","violet"),"unknown version")
    return dict(mode="unbound_future_native_sequence",edition=edition,
                guide="KORAIDON" if edition=="scarlet" else "MIRAIDON",
                trigger="rescue_after_houndoom_not_wild_victory",
                origin=[8029,*HIGH_GROTTO],arrival=[8028,*LANDING],
                destination_type="authentic_high_poco_path_ledge",
                one_way_future_descent=dict(approach=[8028,*DESCEND_APPROACH],
                    closed_cap=[8028,*DESCEND_CAP],dry_lower_arrival=[8028,*LOWER_LANDING],
                    climb_back_or_reverse_allowed=False),
                later_gift_source="nemona_after_surface_return",
                active=False,grants=[],party_mutation=False)


def own(registry,catalog):
    poco.own_slot(registry,catalog)
    cave.own_slot(registry,catalog)


def sealed(doc,planes,masks,at,cap):
    g=road.Grid(planes,doc["width"],doc["height"])
    kanto.need(abs(at[0]-cap[0])+abs(at[1]-cap[1])==1 and
               road.permits(g,masks,at,15) and not road.permits(g,masks,cap,15) and
               masks[g.cells(cap)[-1]]&15==15,"owned exit is no longer a sealed cap")


def walk_component(g,flags,origin):
    seen={origin}
    q=deque([origin])
    while q:
        x,y=a=q.popleft()
        for dx,dy,out,into in kanto.DIR:
            b=x+dx,y+dy
            if b not in seen and road.permits(g,flags,a,out) and road.permits(g,flags,b,into):
                seen.add(b);q.append(b)
    return seen


def plan(poco_doc,grotto_doc,poco_planes,cave_planes,flags,slot):
    kanto.need(slot==1 and sha256(kanto.pack(poco_doc,slot,poco_planes)).hexdigest()==BASE_SHA,
               "requires the exact source-mode Poco Path terrain, not an installed or occupied map")
    kanto.need(sha256(kanto.pack(grotto_doc,slot,cave_planes)).hexdigest()==GROTTO_SHA,
               "requires the exact source-mode upper cave, not an altered chamber")
    high=[r for r in grotto_doc["sealed_exits"] if r["role"]=="upper_return"]
    kanto.need(high==[dict(role="upper_return",approach=list(HIGH_GROTTO),cap=list(HIGH_GROTTO_CAP),
                         target_key=poco.KEY)],"the origin must be exact high Grotto to Poco Path")
    sealed(grotto_doc,cave_planes,flags,HIGH_GROTTO,HIGH_GROTTO_CAP)
    g=road.Grid(cave_planes,grotto_doc["width"],grotto_doc["height"])
    kanto.need(HIGH_GROTTO in walk_component(g,flags,tuple(grotto_doc["seeds"]["upper"])) and
               all(HIGH_GROTTO not in walk_component(g,flags,tuple(grotto_doc["seeds"][seed]))
                   for seed in ("lower","middle")),"high Grotto origin bypasses closed story chambers")
    w,h=poco_doc["width"],poco_doc["height"]
    old=deepcopy(poco_planes)
    altered=deepcopy(poco_planes)
    high_ground=road.Grid(altered,w,h)
    old_ground=road.Grid(old,w,h)
    x0,x1,y0,y1=LEDGE
    ring={(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1) if x in (x0,x1) or y in (y0,y1)}
    interior={(x,y) for x in range(x0+1,x1) for y in range(y0+1,y1)}
    kanto.need({LANDING,NEMONA_MARK,GUIDE_MARK,DESCEND_APPROACH}<=interior and
               DESCEND_CAP in ring and LOWER_LANDING not in ring|interior,
               "lookout actors or descent lost the actual isolated footprint")
    for x,y in ring:
        i=x+y*w
        kanto.need(road.permits(old_ground,flags,(x,y),15) and old[1][i]==old[2][i]==0,
                   "ledge rim would erase art or close an existing hard barrier")
        altered[1][i]=CAP if (x,y)==DESCEND_CAP else STONE
    kanto.need(all(flags[high_ground.cells(p)[-1]]&15==15 for p in ring),
               "foreground or passability masks the new high rock rim")
    for p in (LANDING,NEMONA_MARK,GUIDE_MARK,DESCEND_APPROACH,LOWER_LANDING):
        kanto.need(road.permits(high_ground,flags,p,15),"a historical role has no safe dry cell")
    upper=walk_component(high_ground,flags,LANDING)
    kanto.need(upper==interior and all(walk_component(high_ground,flags,p)==upper for p in interior),
               "a temporary top landing allows early entry or escape")
    base_seed=tuple(poco_doc["landmarks"]["arrival_from_cabo_poco"])
    path=walk_component(high_ground,flags,base_seed)
    kanto.need(path.isdisjoint(upper) and LOWER_LANDING in path,"ledge or descent absorbed the regular coastal trail")
    kanto.need(all(tuple(p) in path and base_seed in walk_component(high_ground,flags,tuple(p))
                   for p in poco_doc["landmarks"].values()),"old lower-walk markers no longer connected")
    for e in poco_doc["edges"]:
        sealed(poco_doc,altered,flags,tuple(e["approach"]),tuple(e["blocked"]))
    sealed(poco_doc,altered,flags,DESCEND_APPROACH,DESCEND_CAP)
    kanto.need({(i%w,i//w) for i,(x,y) in enumerate(zip(old[1],altered[1])) if x!=y}==ring and
               old[0]==altered[0] and old[2]==altered[2] and old==poco_planes,
               "overlay altered a protected terrain cell or the input")
    world=kanto.pack(poco_doc,slot,altered)
    m=kanto.loads(world).attrs
    kanto.need(m["@events"]=={} and m["@encounter_list"]==[],"the candidate somehow activates a scene")
    return world,dict(marker=MARKER,source=SOURCES,base_hash=BASE_SHA,
        grotto_origin_sha256=GROTTO_SHA,
        candidate_sha256=sha256(world).hexdigest(),rim_cells=len(ring),upper_cells=len(upper),
        before_regular_land=len(walk_component(old_ground,flags,base_seed)),candidate_regular_land=len(path),
        return_landings=[condition(e) for e in ("scarlet","violet")],native_tested=False,
        output_files=0,actual_transfer_events=0,events=0,save_writes=0,integrated=False)


def source_inputs():
    return [kanto.json_read(kanto.HERE/n) for n in
            ("paldea_poco_path_layout.json","paldea_inlet_grotto_layout.json",
             "extended_registry.json","paldea_lab_candidate.json")]
