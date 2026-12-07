"""Open only the already documented Cherrygrove Mart approach in detached QA."""
from collections import Counter,deque
from copy import deepcopy
from io import BytesIO
from itertools import combinations,product
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from PIL import Image
from johto_jv02_slowpoke_well_floor import (
    ROOT,geometry,source,fetch_exact_author_archive,loads,text,table_values,need,digest,serialize
)
from johto_visual import CHERRYGROVE_BUSINESSES
from qa.unified_campaign.johto_author_r29_gate import GATES,Ground
from qa.unified_campaign import johto_route32_south_audit as terrain

MAP="Data/Map080.rxdata"
ART="Graphics/Tilesets/JohtoCompactExterior.png"
MAP_SHA="8d093bea6142e2d809f2c3371f44c19a14443db1a3189ddadbeb5b2b0c33f2d6"
ART_SHA="4e44c1435579c9c6b15680d0fedb18f41d98651b6d1112d5b16ec089ba5454f2"
OUTSIDE=(69,11); SHOP=(69,10)
ENVELOPE={(x,y) for x in (69,70) for y in range(11,23)}
ENTRY, ARRIVE=GATES[80][:2]
ANCHORS=(ENTRY,ARRIVE,(52,24),(44,0),(85,24))
NATIVE_TREE={656,657,664,665,670,671,672,673,678,679,680,681}
ADJ=((1,0),(-1,0),(0,1),(0,-1))


def exact(cache):
    known=geometry.reviewed()
    take=("Data/MapInfos.rxdata",MAP,"Data/Tilesets.rxdata",ART)
    pins={n:known[n] for n in take}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                 source.acquire(cache,fetch_exact_author_archive),
                                 [geometry.ROOT+"/"+n for n in pins])
    return geometry.checked_stream(raw,pins)


def moved(points):
    return {(x+dx,y+dy) for x,y in points for dx,dy in ADJ}


def geometry_view(room,tiles):
    g=deepcopy(room);g.attrs["@events"]={}
    return Ground(g,tiles)


def test(parts):
    raw=parts[MAP];original=loads(raw)
    tiles=loads(parts["Data/Tilesets.rxdata"])
    info=loads(parts["Data/MapInfos.rxdata"])
    registry=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    rows=[r for r in registry if r["source_id"]==80]
    name,door,sprite=CHERRYGROVE_BUSINESSES[685]
    need(len(rows)==1 and (rows[0]["id"],rows[0]["title"],rows[0]["sha256"])==(1003,"Cherrygrove City",MAP_SHA) and
         (name,door,sprite)==("Loja Pokémon de Cherrygrove",SHOP,"doors4") and
         digest(raw)==MAP_SHA and digest(parts[ART])==ART_SHA and text(info[80].attrs["@name"])=="Cherrygrove City" and
         original.attrs["@tileset_id"]==23 and text(tiles[23].attrs["@tileset_name"])=="JohtoCompactExterior",
         "shop attribution or authentic source changed")
    g=geometry_view(original,tiles)
    need(g.shape==(86,55),"not the source Cherrygrove geometry")
    w,h=g.shape;n=w*h
    protected={SHOP,*ANCHORS}|{(e.attrs["@x"],e.attrs["@y"]) for e in original.attrs["@events"].values()}
    need(not protected&ENVELOPE,"shop corridor overlaps an existing gate/event")
    footprint=tuple(g.cells[SHOP[1]*w+SHOP[0]+z*n] for z in range(3))
    # The established shop's trigger is Player Touch, so a passable
    # threshold is valid. Require the foreground façade frame in the exact
    # donor art around it; do not open or step through the threshold itself.
    surround=[[x,y,[g.cells[y*w+x+z*n] for z in range(3)]]
              for y in range(8,11) for x in range(68,72)]
    print("JOHTO_MART_AUTHORED_FACADE "+json.dumps({"shop_stack":footprint,
          "passable_threshold_before":g.plain(SHOP),"authored_facade_frame":surround},sort_keys=True),flush=True)
    frame={(x,y):tuple(stack) for x,y,stack in surround}
    need(footprint==(396,0,0) and frame[(68,10)]==(396,0,1457) and frame[(70,10)]==(396,0,1459)
         and frame[(69,9)]==(396,0,1450),"no exact known hollow shop threshold and authored side frame")
    prior_reach=terrain.walk(g,ARRIVE,(SHOP,))
    prior_from_town=terrain.walk(g,(52,24),(SHOP,))
    need(OUTSIDE not in prior_reach and OUTSIDE not in prior_from_town and
         all(p in prior_reach for p in (ENTRY,(52,24),(44,0))) and (85,24) not in prior_reach,
         "documented path is not blocked or native safety checks differ")
    # y22 itself is part of the blocked historical envelope; connection
    # may instead be to the already accessible eastern lane or its southern
    # continuation immediately beside it. Never edit those lane tiles.
    ports={p:sorted(q for q in moved({p})-ENVELOPE
                    if (q[0]==71 or q[1]==23) and q in prior_reach and q in prior_from_town and g.plain(q))
           for p in ENVELOPE if p[1]>=18}
    ports={p:neighbors for p,neighbors in ports.items() if neighbors}

    pic=Image.open(BytesIO(parts[ART])).convert("RGBA")
    def cert_tree(t):
        if not (384<=t<384+pic.height//32*8 and g.flags[t]&15==15 and g.terrain[t] in (0,2)):
            return False
        row,col=divmod(t-384,8)
        chip=pic.crop((32*col,32*row,32*(col+1),32*(row+1)))
        px=[(r,G,b) for r,G,b,a in chip.getdata() if a>=224]
        grassy=sum(G>=r+14 and G>=b+8 for r,G,b in px)
        return t in NATIVE_TREE or (len(px)>=160 and grassy>=len(px)*.27)
    def cell(x,y):
        q=y*w+x
        return tuple(g.cells[q+z*n] for z in range(3))
    def clearable(p):
        x,y=p;q=y*w+x
        if g.plain(p):
            return []
        stack=cell(x,y)
        ob=[(z,t) for z,t in enumerate(stack) if t and g.flags[t]&15]
        if not ob or any(z==0 or not cert_tree(t) for z,t in ob):
            return None
        remove={z for z,t in ob}
        rest=[t for z,t in enumerate(stack) if t and z not in remove]
        if not rest or not any(g.priorities[t]==0 for t in rest) or any(
                    g.flags[t]&15 or g.terrain[t] not in (0,2) for t in rest):
            return None
        return [(q+z*n,t) for z,t in ob]
    eligible={p:clearable(p) for p in ENVELOPE}
    print("JOHTO_MART_APPROACH_BASELINE "+json.dumps({
          "facade":list(SHOP),"original_shop_stack":list(footprint),"required_front":list(OUTSIDE),
          "walkable_actual_east_lane_attachments":sorted((p,v) for p,v in ports.items()),
          "corridor_source":[[x,y,list(cell(x,y)),None if eligible[(x,y)] is None
                              else [t for _,t in eligible[(x,y)]]]
                             for x,y in sorted(ENVELOPE)],
          "original_front_reachable_from_route29":False},sort_keys=True),flush=True)
    need(ports,"no preexisting dry eastern lane adjacent to the authored approach envelope")
    def record(columns):
        ordered=[(columns[0],11)]
        for m in range(1,len(columns)):
            x,y=columns[m],11+m
            ordered.append((columns[m-1],y))
            if x!=columns[m-1]:
                ordered.append((x,y))
        bad=[p for p in ordered if eligible[p] is None]
        if bad or ordered[-1] not in ports:
            return None
        clear=tuple(sorted({pair for p in ordered for pair in eligible[p]}))
        if not clear:
            return None
        return len(clear),len(ordered),tuple(ordered),clear
    alternatives=sorted({s for ymax in sorted({y for x,y in ports})
                          for cols in product((69,70),repeat=ymax-11)
                          if (s:=record((69,*cols))) is not None})
    need(alternatives,"no one-cell route to the exact shop front using only original forest obstacles")
    # Graph cut: only original dormant courtyard nodes can receive a native
    # side-tree stamp. Even a currently inaccessible segment is protected if
    # any original outside dry lane can reach it without passing through the
    # Mart. No seal may touch the physical entry or a route border.
    all_plain={(x,y) for x in range(w) for y in range(h) if g.plain((x,y)) and (x,y)!=SHOP}
    def reach(free,seeds):
        done=set(seeds)&free;q=deque(done)
        while q:
            p=q.popleft()
            for v in moved({p}):
                if v in free and v not in done:
                    q.append(v);done.add(v)
        return done
    originally_outside=reach(all_plain,all_plain-ENVELOPE)
    eligible_seals={p for p in (all_plain&ENVELOPE)-originally_outside-protected-{OUTSIDE}
                    if cell(*p) in ((394,0,0),(396,0,0))}
    left=reach(all_plain,{ARRIVE})
    need(ARRIVE in left and OUTSIDE not in left,"original conservative dry geography drift")
    stamp=657
    need(stamp in NATIVE_TREE and cert_tree(stamp) and
         any(t==stamp for v in eligible.values() if v for _,t in v),
         "no original native solid stamp occurs in the same verified yard")
    attempts=Counter()
    nearest=None
    entry=None
    seen=set()
    for _,_,walk,delta in alternatives:
        if delta in seen:
            continue
        seen.add(delta)
        openings={(i%n%w,(i%n)//w) for i,_ in delta}
        detached=all_plain|openings
        if not set(walk)<=detached:
            attempts["not_continuous"]+=1
            continue
        can_seal=sorted(eligible_seals-set(walk))
        for size in (0,1,2):
            for seal in combinations(can_seal,size):
                free=detached-set(seal)
                reachable=reach(free,{ARRIVE})
                if OUTSIDE not in reachable or not left<=reachable:
                    attempts["front_not_reached_or_old_route_lost"]+=1
                    continue
                new=reachable-left
                spill=new-ENVELOPE
                touches=sorted((inside,outside) for inside in new for outside in moved({inside})&left)
                approach_edges=[(p,l) for p,l in touches if p in ports and l in ports[p]]
                # Keep the best counterexample so a blocker names the exact
                # bound rather than saying only that a smoke test failed.
                report=(len(spill),len(touches),len(delta),len(seal))
                if nearest is None or report<nearest[0]:
                    nearest=(report,sorted(spill),touches,sorted(openings),list(seal))
                if spill:
                    attempts["would_gain_outside_envelope"]+=1
                    continue
                if len(touches)!=1 or len(approach_edges)!=1:
                    attempts["not_a_single_existing_lane_contact"]+=1
                    continue
                # Re-evaluate with native directional semantics, not the
                # conservative graph alone. No protected outside connection
                # or its shortest distance may change.
                new_layers={i:0 for i,_ in delta}
                for x,y in seal:
                    new_layers[y*w+x+n]=stamp
                edit=list(g.cells)
                for i,t in new_layers.items():edit[i]=t
                variant=deepcopy(original)
                variant.attrs["@data"].data=struct.pack("<5I",3,w,h,3,len(edit))+struct.pack(f"<{len(edit)}H",*edit)
                g2=geometry_view(variant,tiles)
                after=terrain.walk(g2,ARRIVE,(SHOP,));town=terrain.walk(g2,(52,24),(SHOP,))
                dnew=after.keys()-prior_reach.keys()
                contacts=set()
                for a in dnew:
                    for dx,dy,bit in terrain.MOVEMENT:
                        b=(a[0]+dx,a[1]+dy)
                        if b in prior_reach and ((terrain.allows(g2,a,bit) and terrain.allows(g2,b,8//bit)) or
                            (terrain.allows(g2,b,8//bit) and terrain.allows(g2,a,bit))):
                            contacts.add((a,b))
                att=sorted(q for q in moved(ENVELOPE)-ENVELOPE if g.plain(q) and q not in protected)
                pairs=((ARRIVE,(52,24)),(ARRIVE,(44,0)),((52,24),ENTRY),((52,24),(85,24)),
                       *((a,b) for i,a in enumerate(att) for b in att[i+1:]))
                if (OUTSIDE not in after or OUTSIDE not in town or not prior_reach.keys()<=after.keys() or
                    not prior_from_town.keys()<=town.keys() or
                    after.keys()-ENVELOPE!=prior_reach.keys()-ENVELOPE or
                    town.keys()-ENVELOPE!=prior_from_town.keys()-ENVELOPE or
                    contacts!=set(approach_edges) or
                    any(g.steps(a,b)!=g2.steps(a,b) for a,b in pairs)):
                    attempts["native_direction_or_existing_distance_disagrees"]+=1
                    continue
                entry=variant,g2,delta,seal,new_layers,approach_edges[0],after,town
                break
            if entry is not None:break
        if entry is not None:break
    print("JOHTO_MART_REVIEWED_YARD_CUT_CENSUS "+json.dumps({
        "authored_yard_bounds":[69,11,70,22],"original_outside_attached_yard_tiles":sorted(originally_outside&ENVELOPE),
        "certified_native_tree_side_seal_positions":sorted(eligible_seals),
        "distinct_witness_paths":len(seen),"rejected":dict(attempts),
        "nearest_safe_tree_edit":None if nearest is None else
                                   {"score":nearest[0],"outside_spill_exact":nearest[1],
                                    "prior_lane_contacts":nearest[2],"openings":nearest[3],"seals":nearest[4]},
        "map_output_proven":entry is not None,
    },sort_keys=True),flush=True)
    need(entry is not None,"authored yard has no certified one-ended pocket with native tree stamps")
    variant,g2,delta,seal,new_layers,contact,after,town=entry
    blob=serialize(variant);actual=loads(blob)
    changed_points={(i%n%w,(i%n)//w) for i in new_layers}
    need(changed_points<=ENVELOPE and not changed_points&protected and
         all(v==actual.attrs[k] for k,v in original.attrs.items() if k!="@data") and
         {i for i,(a,b) in enumerate(zip(g.cells,g2.cells,strict=True)) if a!=b}==set(new_layers) and
         {(x,y) for x in range(w) for y in range(h) if g.plain((x,y))!=g2.plain((x,y))}==changed_points and
         (g.flags,g.priorities,g.terrain)==(g2.flags,g2.priorities,g2.terrain),
         "a protected original cell/event/tileset/route moved")
    return dict(donor_map=80,existing_qa_reference=1003,shop_facade_not_activated=SHOP,
                source_room_sha256=digest(raw),candidate_room_sha256=digest(blob),
                removed_tree_cells=sorted({(i%n%w,(i%n)//w) for i,t in delta}),
                isolated_in_yard_native_side_stamps=seal,only_existing_lane_attachment=contact,
                newly_reachable_yard_tiles=sorted(after.keys()-prior_reach.keys()),
                source_gate_to_approach_before=None,source_gate_to_approach_after=after[OUTSIDE],
                source_city_to_approach_before=None,source_city_to_approach_after=town[OUTSIDE],
                original_events_unchanged=len(original.attrs["@events"]),no_new_bypass=True,
                changed_cells_outside_yard=0,registered_ids_created=0,installed_maps_changed=0,
                candidate_in_memory_only=True,engine_playtested=False)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-cherrygrove-mart-yard-cut" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"exact disposable Linux only")
    print("JOHTO_MART_AUTHORED_SINGLE_ENDED_YARD_OK "+json.dumps(test(exact(cache)),sort_keys=True),flush=True)
