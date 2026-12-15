"""Stage the eastern Asado sand cohort against exact post-Titan native geometry."""
import argparse
from collections import deque
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT, loads, serialize, table
from mount_approved_gym_towns import crop
from paldea_open_world_encounters import assemble_map
from stage_approved_artazon_road import samples
from stage_approved_asado_titan import (MID, DESERT, CHAMBER, ANCHOR, CHASE, CHAMBER_TRAIL, MOUTH,
    MOUTH_STAND, START, START_ACTOR, CHASE_ACTOR, SAND, RETURN, MEAL)
from stage_approved_opening_art import child, require

MAP=f"Data/Map{MID}.rxdata"
TILES="Data/Tilesets.rxdata"
PNG=f"Graphics/Tilesets/PaldeaApprovedGeometry{MID}.png"
PLAN="Data/blue-paldea-habitat/Asado8034.json"
RUNTIME="Data/blue-paldea-habitat/Runtime.rb"
PROOF="asado-sand-habitat-source.json"
SAND_ART="22790b58bb511105d1bb2fada76a8c6a0d50f2920386bb73de02b39a0d900fbf"
SOURCE=("https://bulbapedia.bulbagarden.net/wiki/Asado_Desert#Pok%C3%A9mon",
        "https://pokeidb.com/location/asado-desert",
        "https://www.serebii.net/pokearth/paldea/asadodesert.shtml")
SPEC=((20,"PHANPY",19,22),(20,"DONPHAN",25,26),(90,"CACNEA",20,24),
      (60,"RUFFLET",21,26),(5,"LARVESTA",24,26),(30,"SILICOBRA",22,26),
      (30,"BRAMBLIN",25,26),(30,"CAPSAKID",19,26),(80,"RELLOR",26,26))
EXCLUSIVE=(5,"STONJOURNER",20,26)
EDI=("scarlet","violet")
PERIOD=("morning","day","evening","night")
TAG=241

def sha(raw):return sha256(raw).hexdigest()

def terrain(raw):
    b=raw.data
    dims,w,h,z,n=struct.unpack_from("<5I",b)
    require((dims,w,h,z)==(1,n,1,1) and len(b)==20+2*n,"Invalid native palette table")
    return list(struct.unpack_from(f"<{n}H",b,20))

def neighbors(p):
    x,y=p
    return [(x-1,y),(x,y-1),(x,y+1),(x+1,y)]

def trail(floor,start,dest):
    require(start in floor and dest in floor,"Signed Asado story stance missing")
    walked={start:None}
    fringe=deque([start])
    while fringe and dest not in walked:
        point=fringe.popleft()
        for other in neighbors(point):
            if other in floor and other not in walked:
                walked[other]=point
                fringe.append(other)
    require(dest in walked,"Native Asado story trail became unwalkable")
    seq=[]
    while dest is not None:
        seq.append(dest)
        dest=walked[dest]
    return seq

def entrances(base,w,h,mid=MID):
    native=[]
    for path in sorted((base/"Data").glob("Map[0-9]*.rxdata")):
        owner_mid=int(path.stem[3:])
        game,_,_=read_cells(path.read_bytes())
        for eid,event in game.attrs["@events"].items():
            for page in event.attrs["@pages"]:
                for command in page.attrs["@list"]:
                    args=command.attrs["@parameters"]
                    if (command.attrs["@code"]==201 and len(args)>=4 and args[:2]==[0,mid]):
                        x,y=args[2:4]
                        require(type(x) is int and type(y) is int and 0<=x<w and 0<=y<h,
                                "Unbounded Asado native arrival")
                        native.append((owner_mid,eid,x,y))
    return sorted(set(native))

def go(base,archive,impl,out):
    base,archive,impl=(p.resolve(strict=True) for p in (base,archive,impl))
    require(not out.exists() and not any(out.resolve().is_relative_to(p) for p in (base,archive,impl)),
            "A fresh isolated Asado QA delta is required")
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in owners.items() if v["id"]==MID]==["paldea:sv:asado_desert"],"MapID owner changed")
    story=json.loads(child(base,"asado-titan-story-receipt.json").read_bytes())
    chamber=json.loads(child(base,"asado-titan-chamber-receipt.json").read_bytes())
    local_caves=[part for row in chamber["maps"] if row["mapid"]==MID for part in row["sectors"]
                 if part["file"]==CHAMBER]
    require(len(local_caves)==1 and story["mapid"]==MID and story["outside_visual"]==SAND_ART and
            story["cave_visual"]==local_caves[0]["sha256"] and len(story["actors"])==5 and
            story["campaign_installed"] is False and story["native_gameplay_tested"] is False,
            "Asado is not the exact mounted Titán geography/story stage")
    cave=local_caves[0]
    ox,oy=cave["offset"]
    cw,ch=cave["tiles"]
    cave_sector={(x,y) for x in range(ox,ox+cw) for y in range(oy,oy+ch)}
    def inside(point): return (point[0]+ox,point[1]+oy)
    art,meta=crop(archive,json.loads(child(archive,"index.json").read_bytes())["maps"],DESERT)
    art=art.convert("RGB")
    require(tuple(meta["tiles"])==(82,50) and meta["sha256"]==SAND_ART,"Signed eastern desert changed")
    raw=child(base,MAP).read_bytes()
    game,(w,h),before=read_cells(raw)
    carried=child(base,TILES).read_bytes()
    graphic=child(base,PNG).read_bytes()
    slot=game.attrs["@tileset_id"]
    old_tiles=loads(carried)
    new=deepcopy(old_tiles)
    here=new[slot]
    require(here.attrs["@id"]==slot and here.attrs["@tileset_name"]==b"PaldeaApprovedGeometry8034" and
            all(not obj or TAG not in terrain(obj.attrs["@terrain_tags"]) for obj in old_tiles),
            "Asado tileset already customized or habitat terrain number collides")
    keys=("@passages","@priorities","@terrain_tags")
    p,q,t=(terrain(here.attrs[k]) for k in keys)
    require(len(p)==len(q)==len(t)==386,"Unexpected Asado native palette length")
    for key,val in zip(keys,(p+[0],q+[0],t+[TAG])):
        here.attrs[key]=table(val)
    require(not game.attrs["@encounter_list"],"Existing native Asado encounters need an explicit compose recipe")
    events=game.attrs["@events"]
    positions={k:(e.attrs["@x"],e.attrs["@y"]) for k,e in events.items()}
    expected={"first":START_ACTOR,"pursuit":CHASE_ACTOR,"entry":MOUTH,
              "meal":inside(MEAL),"exit":inside(RETURN)}
    require(all(positions.get(story["actors"][key])==xy for key,xy in expected.items()),
            "Changed Titan fight, chase, chamber entry or meal actor")
    inbound=entrances(base,w,h)
    arrivals={(x,y) for _m,_e,x,y in inbound}
    require({MOUTH_STAND,inside(CHAMBER_TRAIL[-2])}<=arrivals,
            "Direct two-way chamber warp preimage is not the known story binding")
    # Use only existing dry natural floor, independent of party/save/story state.
    dry={(i%w,i//w) for i,c in enumerate(before[:w*h])
         if c==385 and i%w<82 and i//w<50}
    occupied=set(positions.values())
    free=dry-occupied
    story_route=set()
    targets=(ANCHOR,START,CHASE,MOUTH_STAND)
    for a,b in zip(targets,targets[1:]):
        story_route.update(trail(free,a,b))
    special=occupied|arrivals|set(targets)|{inside(p) for p in CHAMBER_TRAIL}
    band={(x,y) for x,y in free if min(abs(x-i)+abs(y-j) for i,j in special)>=3 and
          (x,y) not in story_route and not set(neighbors((x,y)))&story_route}
    # Native witnesses use the lower central dune lane. The independently checked cohort is
    # east of the center line, inland, on the native basin's sand colors. No generic flattening.
    exterior_candidates={(x,y) for x,y in free if 53<=x<=62 and 27<=y<=36 and
                         sum(px in SAND for px in samples(art,(x,y)))>=56}
    active=exterior_candidates&band-cave_sector
    require(7<=len(active)<=65 and not active&special and not active&story_route,
            f"No independently signed cohort separated from owned Asado story trail ({len(active)})")
    reserve=(cave_sector|special|story_route|(exterior_candidates-active))
    require(not active&reserve,"Asado habitat intersects a chamber, event or protected tile")
    mask=["".join("W" if (x,y) in active else "." for x in range(w)) for y in range(h)]
    cooked,picked=assemble_map(raw,map_id=MID,expected_sha256=sha(raw),mask=mask,reserved=reserve,
       dry_floor=385,wilderness=386,passages=p+[0],priorities=q+[0],terrain_tags=t+[TAG],
       land_tag=TAG,tileset_png=graphic)
    updated,dims,after=read_cells(cooked)
    require(dims==(w,h) and set(picked)==active and
            all(updated.attrs[k]==v for k,v in game.attrs.items() if k!="@data") and
            {i for i,(a,b) in enumerate(zip(before,after)) if a!=b}=={y*w+x for x,y in active} and
            len(new)==len(old_tiles) and [i for i,(a,b) in enumerate(zip(old_tiles,new)) if a!=b]==[slot],
            "Asado unexpectedly changed a story event, crossing, transfer, cave tile or shared tileset")
    table_bytes=serialize(new)
    require(loads(table_bytes)==new,"Asado table did not round-trip")
    config={"format":1,"maps":[{"map_id":MID,"shape":[w,h],"map_sha256":sha(cooked),
        "reserved":sorted(reserve),"habitats":[{"method":"land","step_chance":17,"cells":picked,
             "pools":{edition:{time:SPEC+((EXCLUSIVE,) if edition=="scarlet" else ())
                              for time in PERIOD} for edition in EDI}}]}]}
    artefacts={MAP:cooked,TILES:table_bytes,PLAN:(json.dumps(config,indent=2)+"\n").encode(),
               RUNTIME:child(impl,"paldea_habitat_runtime.rb").read_bytes(),
               "preimage/Data/Map8034.rxdata":raw,"preimage/Data/Tilesets.rxdata":carried,
               "preimage/Graphics/Tilesets/PaldeaApprovedGeometry8034.png":graphic}
    report={"status":"qa_delta_only","scope":"east basin dry sand only","source":SOURCE,"map_id":MID,
            "terrain_tag":TAG,"tile":386,"signed_approved_png_sha256":SAND_ART,
            "base":{MAP:sha(raw),TILES:sha(carried),PNG:sha(graphic)},"slot":slot,
            "unchanged_tile_table_records":len(old_tiles),"active_points":sorted(active),
            "east_candidate_cells":len(exterior_candidates),"external_inbound_direct_transfers":sum(mid!=MID for mid,*_ in inbound),
            "all_native_transfer_arrivals":inbound,"detached_same_map_cave_cells":len(cave_sector),
            "protected_titan_story_trail":sorted(story_route),"protected_story_actors":expected,
            "species_count":{"scarlet":len(SPEC)+1,"violet":len(SPEC)},"scarlet_exclusive":"STONJOURNER",
            "excluded":"western-only, water, airborne-only, post-Lurking-Steel Orthworm, fixed and Titan encounters",
            "story_unchanged":True,"new_external_travel":False,"runtime_boot":False,"gameplay":False,
            "files":{name:sha(blob) for name,blob in artefacts.items()}}
    artefacts[PROOF]=(json.dumps(report,indent=2)+"\n").encode()
    for pth,body in artefacts.items():
        path=out/pth
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(body)
    print("PALDEA_ASADO_EAST_DUNE_HABITAT_STATIC_OK",MID,len(active),len(exterior_candidates),
          len(story_route),len(cave_sector),len(inbound),len(SPEC)+1,len(SPEC))
if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","impl","out"):cli.add_argument("--"+k,type=Path,required=True)
    a=cli.parse_args()
    go(a.base,a.archive,a.impl,a.out)
