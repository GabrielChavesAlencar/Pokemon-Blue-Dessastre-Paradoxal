"""Open only the already documented Cherrygrove Mart approach in detached QA."""
from collections import deque
from copy import deepcopy
from io import BytesIO
from itertools import product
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
    chosen=None
    for _,_,walk,delta in alternatives:
        edit=list(g.cells)
        for idx,tid in delta:edit[idx]=0
        variant=deepcopy(original)
        variant.attrs["@data"].data=struct.pack("<5I",3,w,h,3,len(edit))+struct.pack(f"<{len(edit)}H",*edit)
        g2=geometry_view(variant,tiles)
        gained={(i%n%w,(i%n)//w) for i,_ in delta}
        after=terrain.walk(g2,ARRIVE,(SHOP,))
        from_town=terrain.walk(g2,(52,24),(SHOP,))
        if (OUTSIDE not in after or OUTSIDE not in from_town or
                not all(g2.plain(p) for p in walk) or g2.plain(SHOP)!=g.plain(SHOP) or
                after.keys()-ENVELOPE!=prior_reach.keys()-ENVELOPE or
                from_town.keys()-ENVELOPE!=prior_from_town.keys()-ENVELOPE or
                any(g.steps(a,b)!=g2.steps(a,b) for a,b in
                    ((ARRIVE,(52,24)),(ARRIVE,(44,0)),((52,24),ENTRY),((52,24),(85,24))))):
            continue
        # No new bypass to another route: retain all shortest distances
        # between pre-existing outside walkable attachments around the edit
        # envelope. Reject any edits that touch the shop/warp/border.
        attachments=sorted(p for p in moved(ENVELOPE)-ENVELOPE if g.plain(p) and p not in protected)
        if any(g.steps(a,b)!=g2.steps(a,b) for i,a in enumerate(attachments) for b in attachments[i+1:]):
            continue
        if any(not g2.plain(p) or g.plain(p) for p in gained):
            continue
        chosen=variant,g2,walk,delta,gained,after,from_town
        break
    need(chosen is not None,"no eligible approach preserved all unrelated outside paths and protected gates")
    variant,g2,walk,delta,gained,after,from_town=chosen
    out=serialize(variant)
    re=loads(out)
    need(all(v==re.attrs[k] for k,v in original.attrs.items() if k!="@data") and
         all(i==j for i,j in zip(g.flags,g2.flags,strict=True)) and g.terrain==g2.terrain and g.priorities==g2.priorities and
         {i for i,(a,b) in enumerate(zip(g.cells,g2.cells,strict=True)) if a!=b}=={i for i,_ in delta} and
         {(x,y) for x in range(w) for y in range(h) if g.plain((x,y))!=g2.plain((x,y))}==gained,
         "game route/event or transit changed outside exact cells")
    return dict(donor_map=80,existing_qa_reference=1003,existing_shop_facade=list(SHOP),
                original_entrance_grid_source_sha256=digest(raw),candidate_map_sha256=digest(out),
                documented_one_cell_approach=[list(p) for p in walk],
                preserved_eastern_lane_attachment_candidates=ports[walk[-1]],only_new_walkable_cells=sorted(gained),
                removed_existing_tree_layers=[{"x":i%n%w,"y":(i%n)//w,"layer":i//n,"old_tile":t}
                                              for i,t in delta],
                before_route29_arrival_to_shop_front=None,after_route29_arrival_to_shop_front=after[OUTSIDE],
                before_town_to_shop_front=None,after_town_to_shop_front=from_town[OUTSIDE],
                preserved_outside_connectivity=True,preserved_old_gate_and_border_distances=True,
                full_original_palette_passage_priority_terrain_equal=True,
                original_events_unchanged=len(original.attrs["@events"]),new_warps=0,new_map_ids=0,
                checked_intended_front_not_shop_activation=True,scratch_only=True,installed=False,
                engine_playtested=False)


if __name__=="__main__":
    cache=Path(sys.argv[1]).resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-cherrygrove-mart-approach" and
         cache.is_relative_to(tmp) and cache!=tmp and not any(cache.iterdir()),"exact disposable Linux only")
    print("JOHTO_CHERRYGROVE_MART_SINGLE_APPROACH_EXACT_SCRATCH_OK "+json.dumps(test(exact(cache)),sort_keys=True),
          flush=True)
