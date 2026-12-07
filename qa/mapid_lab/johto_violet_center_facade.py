"""Read-only authentic Violet facade feasibility; never allocates or mounts a map."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

from johto_jv05_violet_gym_approach_floor import ROOT
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from johto_visual import CHERRYGROVE_BUSINESSES, REGIONAL_DOORS
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_source as source
from qa.unified_campaign import johto_violet_gym as gym
from qa.unified_campaign import johto_violet_corridor as violet
from qa.unified_campaign import johto_sprout_entry as sprout
from qa.unified_campaign import johto_route32_gate as r32
from server.ruby_marshal import loads, text

BRANCH="qa/mapid-johto-violet-center-facade"
VIOLET=81
TOWNS={80:"Cherrygrove City",81:"Violet City",82:"Azalea Town",87:"Mahogany Town",88:"Blackthorn City"}
ART="Graphics/Tilesets/JohtoCompactExterior.png"
ART_SHA="4e44c1435579c9c6b15680d0fedb18f41d98651b6d1112d5b16ec089ba5454f2"
ASSIGNED=(32,30)
ANCHOR=(57,38)
OFFSETS=[(dx,dy) for dy in range(-5,1) for dx in range(-4,5)]

def req(condition,message):
    if not condition:
        raise ValueError(message)

def sha(raw):
    return sha256(raw).hexdigest()

def take(root):
    keys=["Data/MapInfos.rxdata","Data/Tilesets.rxdata",ART]+[f"Data/Map{i:03}.rxdata" for i in TOWNS]
    reviewed=geometry.reviewed()
    pins={n:reviewed[n] for n in keys}
    raw=geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
        source.acquire(root,fetch_exact_author_archive),[geometry.ROOT+"/"+n for n in keys])
    return geometry.checked_stream(raw,pins)

def facade(g,point):
    x,y=point
    z=g.width*g.height
    # Retain positions of exact architectural paint, not duplicate empty cells or natural ground.
    result={}
    for dx,dy in OFFSETS:
        a,b=x+dx,y+dy
        if not (0<=a<g.width and 0<=b<g.height):
            continue
        q=b*g.width+a
        for layer in (1,2):
            chip=g.cells[q+layer*z]
            if chip>=384 and g.flags[chip]&15==15:
                result[dx,dy,layer]=chip
    return result

def scan(parts):
    refs={80:CHERRYGROVE_BUSINESSES[684][1]}
    refs.update({mid-521:point for mid,point,_,kind in REGIONAL_DOORS
                 if mid-521 in (82,87,88) and kind=="center"})
    req(set(refs)==set(TOWNS)-{VIOLET},"historical reviewed Center reference set changed")
    registry=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_bytes())["maps"]
    ledger={p["source_id"]:p for p in registry}
    tiles=loads(parts["Data/Tilesets.rxdata"])
    infos=loads(parts["Data/MapInfos.rxdata"])
    maps={i:loads(parts[f"Data/Map{i:03}.rxdata"]) for i in TOWNS}
    req(sha(parts[ART])==ART_SHA and text(tiles[23].attrs["@tileset_name"])=="JohtoCompactExterior" and
        all(ledger[i]["title"]==TOWNS[i]==text(infos[i].attrs["@name"]) and
            ledger[i]["sha256"]==sha(parts[f"Data/Map{i:03}.rxdata"]) and
            ledger[i]["tileset"]==maps[i].attrs["@tileset_id"]==23 for i in TOWNS) and
        ledger[VIOLET]["id"]==1004,"shared source atlas, town bytes or existing Violet reference changed")
    grounds={}
    for i,world in maps.items():
        view=deepcopy(world);view.attrs["@events"]={}
        grounds[i]=violet.Ground(view,tiles)
    ground=grounds[VIOLET]
    sources={mid:facade(grounds[mid],p) for mid,p in refs.items()}
    common=Counter((where,chip) for shape in sources.values() for where,chip in shape.items())
    corpus={where:chip for (where,chip),n in common.items() if n>=3}
    threshold={where:t for where,t in corpus.items() if abs(where[0])<=1 and where[1]>=-1}
    played=json.loads((ROOT/"data/regions/johto-stage11-violet.json").read_bytes())
    legacy_center=next(w for w in played["warps"] if w["key"]=="JH_VIOLET_TOWN_TO_CENTER")
    legacy_gym=next(w for w in played["warps"] if w["key"]=="JH_VIOLET_TOWN_TO_GYM")
    req((legacy_center["x"],legacy_center["y"])==gym.THRESHOLD==ASSIGNED,
        "review source again: Center/Gym historic conflict changed")
    original={str(text(e.attrs["@name"])):(e.attrs["@x"],e.attrs["@y"])
              for e in maps[VIOLET].attrs["@events"].values()}
    occupied=set(original.values())|{gym.THRESHOLD,gym.OUTSIDE,sprout.THRESHOLD,sprout.OUTSIDE,
              r32.GATE,r32.RETURN_LANDING,(legacy_gym["x"],legacy_gym["y"])}
    occupied.update((x,y) for sym,(x,y),_,_,_ in violet.ORDER if sym==violet.VIOLET)
    occupied.update((x,y) for sym,_,(x,y),_,_ in violet.ORDER if sym==violet.VIOLET)
    for mid,p,_,_ in REGIONAL_DOORS:
        if mid==602:
            occupied.update((p,(p[0],p[1]+1)))
    matches=[]; top={m:[] for m in refs}; veto={}
    # Town architecture varies. For each independently documented Center,
    # require exact equality of the whole solid foreground footprint, not a
    # thresholded similarity or best-score match. The similarity is diagnostic.
    credible={m:s for m,s in sources.items()
              if len(s)>=25 and len(set(s.values()))>=16 and
              sum(abs(x)<=1 and y>=-1 for x,y,_ in s)>=2}
    negative_roots={gym.THRESHOLD,sprout.THRESHOLD,(legacy_gym["x"],legacy_gym["y"])}
    negative_roots.update(p for mid,p,_,_ in REGIONAL_DOORS if mid==602)
    negative=[facade(ground,p) for p in negative_roots]
    for y in range(5,ground.height-1):
        for x in range(4,ground.width-4):
            p=(x,y)
            shape=facade(ground,p)
            for m,s in credible.items():
                score=sum(shape.get(k)==v for k,v in s.items())
                top[m].append((score,p))
            whole=[m for m,s in credible.items() if shape==s and s not in negative]
            if not whole:
                continue
            south=(x,y+1)
            impacts=[]
            if p in occupied or south in occupied:
                impacts.append("owned coordinates")
            if violet.distance(ground,south,p)!=1:
                impacts.append("authored contact blocked")
            walk=violet.distance(ground,ANCHOR,south,(occupied-{ANCHOR})|{p})
            if walk is None:
                impacts.append("no dry path from known plaza")
            if impacts:
                veto[str(p)]=impacts
            matches.append((p,south,walk,whole))
    qualified=matches[0] if len(matches)==1 and not veto else None
    return {"proof":"unique exact whole original Center facade + dry contact" if qualified else
                    "not authenticated, fail closed",
            "references":refs,"reference_architecture_cells":{m:len(s) for m,s in sources.items()},
            "shared_calibrating_cells":len(corpus),"shared_distinct_chips":len(set(corpus.values())),
            "shared_doorframe_cells":len(threshold),"exact_motif_hits":matches,
            "nearest_variant_scores":{m:sorted(rows,reverse=True)[:3] for m,rows in top.items()},
            "exact_individual_reference_size":{m:len(s) for m,s in credible.items()},
            "rejected_contacts":veto,"distinct_dry_contact":qualified,
            "original_exterior_events":original,"existing_violet_reference":ledger[VIOLET]["id"],
            "preserved_gym_threshold":gym.THRESHOLD,"no_new_ids":True,
            "maps_or_events_changed":0,"published_assets":False,"engine_run":False}

if __name__=="__main__":
    root=Path(sys.argv[1]).resolve(strict=True)
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    req(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
        os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
        "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
        os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and root.is_relative_to(temp) and
        root.name.startswith("violet-facade-"),"disposable GitHub Linux scratch only")
    print("JOHTO_VIOLET_CENTER_FACADE_CENSUS "+json.dumps(scan(take(root)),sort_keys=True),flush=True)
