"""Certify the physical Casseroya bridge; leave unproven external joins closed."""
import argparse
import json
import shutil
from pathlib import Path

from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from stage_approved_artazon_road import samples
from stage_approved_legends_trail import NativeMap, LAKE_LAND, WATER, neighbors, signed
from stage_approved_opening_art import child, require

LAKE="exteriores/38-lago-casseroya/mapa.png"
EAST="exteriores/21-paldea-east-area-3/mapa.png"
WEST="exteriores/24-paldea-west-area-3/mapa.png"
EAST_DRY={(203,176,132),(145,125,88),(181,155,104)}
LAKE_DECK=(154,155,163)
LAKE_DRY=LAKE_LAND | {(178,160,128),(176,163,120),(138,140,107),
                       LAKE_DECK,(200,202,212)}
NON_WALK_WATER=WATER | {(71,121,141),(48,82,95),(89,166,190),(107,185,215)}

# Selected on the signed 32-pixel raster. Stay south of the river; cross only
# where the actual gray bridge deck is drawn, not the river one tile east.
ACCESS=((41,50),(41,51),(40,51),(39,51),(39,52),(38,52),(37,52),(36,52),
        (36,53),(35,53),(34,53),(33,53),(33,54),(32,54),(31,54),(30,54),
        (29,54),(28,54),(27,54),(26,54),(26,55),(26,56))
BRIDGE=tuple((27,y) for y in range(47,57))
COAST_LAUNCH=(51,46)
ISLAND_LAUNCH=(40,33)
COAST_STAND=(51,47)
ISLAND_STAND=(40,32)

def compile_lake(game,img):
    total=set(ACCESS)|set(BRIDGE)
    require(ACCESS[0] in game.floor and game.occupied.isdisjoint(total),
            "Unsafe start or prior event on the Casseroya approach")
    for f in total:
        s=samples(img,f)
        require(sum(p in LAKE_DRY for p in s)>=52 and NON_WALK_WATER.isdisjoint(s),
                f"Casseroya tile {f} is not certified dry")
    for f in BRIDGE[1:-1]:
        require(sum(p==LAKE_DECK for p in samples(img,f))>=56,"Missing gray bridge decking")
    def tile(p):
        return game.cells[p[0]+p[1]*game.w]
    for f in ((28,50),(28,51),(28,52)):
        require(tile(f)!=385 and sum(p in WATER for p in samples(img,f))>=27,
                "Unbridged river was unexpectedly walkable")
    require(all(b in neighbors(a) for a,b in zip(ACCESS,ACCESS[1:])) and
            all(b in neighbors(a) for a,b in zip(BRIDGE,BRIDGE[1:])), "Disconnected survey")
    game.paint(total-game.floor,385)
    dry={(i%game.w,i//game.w) for i,c in enumerate(game.cells[:game.size]) if c==385}
    wet={(i%game.w,i//game.w) for i,c in enumerate(game.cells[:game.size]) if c==386}
    require(total | {COAST_STAND} <= connected(dry-game.occupied, ACCESS[0]),
            "The native walk does not reach the dock")
    require(ISLAND_LAUNCH in connected(wet,COAST_LAUNCH) and ISLAND_STAND in dry and
            ISLAND_STAND not in connected(dry,COAST_STAND),"Island must remain a swim-only approach")
    require(all(c==385 for c in game.touched.values()) and not total & wet,
            "Swimming terrain changed")
    return {"map":game.mid,"footprint":sorted(total),"new_dry_cells":len(game.touched),
            "bridge_deck":BRIDGE[1:-1],"swimmable_tiles":len(wet),
            "local_dock_to_bridge":True,"external_transfer_armed":False}

def east_audit(game,img):
    # Broaden lateral survey only, not approved floor. No changes or events
    # are serialized for East Province or for Levincia's gated court.
    dry=signed(img,(43,20,87,47),lambda r,g,b:(r,g,b) in EAST_DRY or
               (203<=r<=213 and r-g==30 and g-b==53) or
               (120<=r<=155 and g-r==38 and r-b==47),40)
    blocked=game.occupied | {(i%game.w,i//game.w) for i,c in
                           enumerate(game.cells[:game.size]) if c not in (384,385)}
    reachable=connected((dry|game.floor)-blocked,(48,37))
    spur={(71,y) for y in range(41,46)}
    require(not reachable & spur,"Potential quarry/Levincia route found; inspect terrain before arming")
    return {"map":game.mid,"reached_dry_cells":sum(1 for x,y in reachable if x<88 and y<47),
            "isolated_coastal_road_survey":sorted(spur&dry),
            "external_transfer_armed":False}

def west_audit(img):
    road={(198,171,114),(181,155,104),(145,125,88)}
    banks={(122,191,170),(99,173,166),(81,159,160),(84,151,153),(204,216,158)}
    def certify(x,y):
        s=samples(img,(x,y))
        return banks.isdisjoint(s) and sum((r,g,b) in road or
                 (123<=r<=151 and g-r==38 and r-b==47) for r,g,b in s)>=43
    dry={(x,y) for x in range(42) for y in range(45) if certify(x,y)}
    flooded=(6,26)
    require((9,27) in dry and (3,25) in dry and (3,25) not in connected(dry,(9,27)),
            "Potential West3 lake approach found; inspect approved bridge geometry")
    s=samples(img,flooded)
    water_sample_count=sum(p in banks for p in s)
    require(water_sample_count>=20 and flooded not in dry,"West3 stream evidence changed")
    return {"map":8020,"stream_cell":flooded,"water_and_bank_samples":water_sample_count,
            "western_shore_reachable":False,"external_transfer_armed":False}

def finale_audit(base,previous):
    front,lab=NativeMap(base,8028),NativeMap(base,8030)
    area=NativeMap(base,8012)
    def owner(key,game):
        row,=[r for r in previous["events"] if r[0]=="story" and r[1]==key and r[2]==game.mid]
        _,_,_,eid,name,x,y,sx,sy=row
        e=game.events[eid]
        require(e.attrs["@name"]==name.encode() and
                (e.attrs["@x"],e.attrs["@y"])==(x,y) and (sx,sy) in neighbors((x,y)),
                "Arven physical event owner changed")
        pg,=e.attrs["@pages"]
        return pg.attrs["@list"],(sx,sy)
    def warp(commands):
        return [c.attrs["@parameters"] for c in commands if c.attrs["@code"]==201]
    enter,door=owner("enter",front)
    leave,inside=owner("leave",lab)
    talk,prof=owner("lab",lab)
    battle,duel=owner("duel",front)
    gates=[e for e in area.events.values() if e.attrs["@name"]==b"Paldea: south road back to Poco Path [QA]"]
    require(len(gates)==1,"The existing south-road return actor is absent")
    ret,=gates[0].attrs["@pages"]
    returned,=warp(ret.attrs["@list"])
    require(returned[1:4]==[8028,25,1],"Existing Area One return no longer lands at the lighthouse")
    origin=tuple(returned[2:4])
    dry=connected(front.floor-front.occupied,origin)
    require({origin,door,duel}<=dry and {inside,prof}<=connected(lab.floor-lab.occupied,inside),
            "Warm Arven branch not reachable from authentic return")
    require(warp(enter)==[[0,8030,*inside,8,0]] and warp(leave)==[[0,8028,*door,2,0]]
            and b"PaldeaLegendsTrail.guard?(:story,:enter,@" in enter[0].attrs["@parameters"][1],
            "Lab door must be gated and reciprocal")
    for commands,token in [(talk,b"PaldeaLegendsTrail.action(:story,:lab,@"),
                           (battle,b"PaldeaLegendsTrail.action(:story,:duel,@")]:
        require(any(c.attrs["@parameters"] and isinstance(c.attrs["@parameters"][0],bytes) and
                    token in c.attrs["@parameters"][0] for c in commands),
                "Missing physical lab or finale dispatch")
    return {"province_return_map":8012,"lighthouse_arrival":origin,"lab_entry":door,
            "lab_scene":prof,"arven_duel":duel,"warm_branch_static":True}

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need fresh Legends route output")
    previous=json.loads(child(base,"legends-trail-story-receipt.json").read_bytes())
    require(len(previous["events"])==27 and not previous["campaign_installed"],"Missing linked local Titan trials")
    require(child(base,"medali-larry-receipt.json").is_file(),"Missing Medali predecessor")
    inventory=json.loads(child(archive,"index.json").read_bytes())["maps"]
    def raster(rel):
        png,meta=crop(archive,inventory,rel)
        return png.convert("RGB")
    finale=finale_audit(base,previous)
    west=west_audit(raster(WEST))
    east=east_audit(NativeMap(base,8023),raster(EAST))
    lake_game=NativeMap(base,8036)
    lake=compile_lake(lake_game,raster(LAKE))
    shutil.copytree(base,out)
    lake_game.write(out)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f"Data/{f.name}"!=lake_game.path),"Unrelated map data changed")
    receipt={"local_casseroya_ingress":lake,"west_province_3":west,"east_province_3":east,"warm_arven_route":finale,
             "armed_external_transfers":0,"native_gameplay_tested":False,"campaign_installed":False}
    (out/"legends-trail-ingress-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_LEGENDS_LAKE_LOCAL_STATIC_OK",len(lake["footprint"]),lake["new_dry_cells"],lake["swimmable_tiles"])
    print("PALDEA_LEGENDS_ARVEN_WARM_ROUTE_STATIC_OK", finale)
    print("PALDEA_LEGENDS_EXTERNAL_GATES_CLOSED",west["water_and_bank_samples"],east["reached_dry_cells"])

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    stage(**vars(p.parse_args()))
