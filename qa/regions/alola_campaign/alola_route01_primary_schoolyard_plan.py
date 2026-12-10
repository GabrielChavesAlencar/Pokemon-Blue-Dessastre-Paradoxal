"""Source-only approval of the Route 1B / School exterior seam.

This plan emits no runtime MapID, events, tile edits or transfers.
The original stable yard reference is not a claim of final visual approval.
"""
import argparse
import hashlib
import json
from pathlib import Path

from alola_route01_primary import WIDTH, HEIGHT, compose, require
import alola_trainers_school as school

ROUTE = ("alola:usum:route_01", 6010)
SCHOOL = ("alola:usum:trainers_school", 6030)
ROUTE_PORT, ROUTE_LANDING = (14, 44), (14, 45)
YARD_PORT, YARD_LANDING = (17, 28), (17, 27)
YARD_INNER_STAND, YARD_INNER_DOOR = (17, 11), (17, 10)
CITY_EDGE = (2, 54)


def unique_owner(registry, role):
    key, mid = role
    maps = registry["maps"]
    require([name for name,row in maps.items() if row.get("id")==mid]==[key] and
            maps[key]["owner"]=="alola", f"Map{mid} is not owned by {key}")


def audit(registry, reference):
    for role in (ROUTE, SCHOOL):
        unique_owner(registry, role)
    ground, upper, top = compose()
    index = lambda p: p[0] + p[1]*WIDTH
    require(len(ground)==len(upper)==len(top)==WIDTH*HEIGHT and
            upper[index(ROUTE_PORT)]==1993 and not any(
                layer[index(ROUTE_LANDING)] for layer in (upper,top)),
            "the approved Rota 1B facade or its landing shifted")
    require(ROUTE_PORT[0]==ROUTE_LANDING[0] and ROUTE_PORT[1]+1==ROUTE_LANDING[1],
            "invalid route-side Action")
    yard = json.loads((reference/"alola_trainers_school_layout.json").read_text(encoding="utf8"))
    tiles, blocked = school.geometry(yard)
    width,height = yard["size"]
    require(tuple(yard["anchors"]["route_approach"])==YARD_LANDING and
            tuple(yard["anchors"]["school_door_stand"])==YARD_INNER_STAND and
            YARD_PORT in blocked and YARD_INNER_DOOR in blocked,
            "yard threshold, building or landing shifted")
    require(YARD_PORT[0]==YARD_LANDING[0] and YARD_PORT[1]==YARD_LANDING[1]+1,
            "invalid yard-side Action")
    dry = school.finish(yard,tiles,blocked)
    hall = [(17,y) for y in range(27,10,-1)]
    require(set(hall)<=dry and {(0,y) for y in range(height)}<=blocked and
            {(width-1,y) for y in range(height)}<=blocked,
            "yard approach or rim has an unexpected opening")
    evidence = {"marker":"ALOLA_PRIMARY_SCHOOLYARD_SEAM_PLAN_OK",
        "route":ROUTE[1],"yard":SCHOOL[1],"route_port":ROUTE_PORT,"yard_port":YARD_PORT,
        "route_landing":ROUTE_LANDING,"yard_landing":YARD_LANDING,
        "yard_walk_steps":len(hall)-1,"yard_tiles_sha256":hashlib.sha256(
            json.dumps(tiles,separators=(",",":")).encode("ascii")).hexdigest(),
        "rotom_story_required":True,"building_open":False,"city_open":False,
        "native_transfers":0,"installed":False}
    return evidence


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("--registry",type=Path,required=True)
    arg.add_argument("--reference",type=Path,required=True)
    ns=arg.parse_args()
    print(json.dumps(audit(json.loads(ns.registry.read_text(encoding="utf8")),ns.reference),sort_keys=True))
