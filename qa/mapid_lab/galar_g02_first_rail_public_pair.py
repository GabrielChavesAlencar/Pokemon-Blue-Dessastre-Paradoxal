"""Verify the first Wild Area station public door and Meetup Spot entrance.

This is a source-side contract, not a new MapID or playable event. Both halves
use the actual serialized floor produced by the approved hall / exterior maps.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys
from galar_g02_six_map_bundle import check_cell
import galar_g02_wedgehurst_lab_stage as lab

def bound_role(parent, file_name):
    row=lab.gon.loads((parent/file_name).read_bytes())
    lab.need(isinstance(row,list) and len(row)==2 and row[0] is None and row[1] is not None,
             "unexpected layered role serialization")
    return row[1]

def build(stations,meetup,out):
    station=json.loads((stations/"receipt.json").read_bytes())
    meet=json.loads((meetup/"receipt.json").read_bytes())
    hall=station["halls"]["wild_area"]
    lab.need(station["warps"]==station["trains"]==meet["warps"]==meet["encounters"]==0 and
        station["installer"] is False and meet["mounted"] is False and
        hall["reserved_map_id"] is None and meet["reserved_id"]==7038,
        "detached role or MapID drift")
    hall_map=(stations/"wild_area.rxdata").read_bytes()
    meet_map=(meetup/"meetup-candidate.rxdata").read_bytes()
    lab.need(sha256(hall_map).hexdigest()==hall["data_sha256"] and
        sha256(meet_map).hexdigest()==meet["map_sha256"],"map proof doesn't match actual serialization")
    a=(13,16);sa=(13,15);b=(14,12);sb=(13,12)
    lab.need(hall["door"]==list(a) and hall["xy"]==list(sa) and
             meet["caps"]["station"]==list(b) and meet["stands"]["station"]==list(sb),"public thresholds changed")
    check_cell(hall_map,bound_role(stations,"wild_area-role.rxdata"),a,sa,2)
    check_cell(meet_map,bound_role(meetup,"meetup-role.rxdata"),b,sb,6)
    lab.need(not out.exists() and out.parent==stations and out.name=="public-pair.json","unexpected receipt destination")
    receipt={"pair":["wild_area_station","meetup_spot"],"active":False,"native":False,"installer":False,
       "endpoints":{
        "wild_area_station":{"map_id":None,"cap":a,"stand":sa,"contact_facing":2,"arrival_facing":8,
            "map_sha256":hall["data_sha256"],"role_sha256":sha256((stations/"wild_area-role.rxdata").read_bytes()).hexdigest(),
            "require_first_rail_arrival":True},
        "meetup_spot":{"map_id":7038,"cap":b,"stand":sb,"contact_facing":6,"arrival_facing":4,
            "map_sha256":meet["map_sha256"],"role_sha256":sha256((meetup/"meetup-role.rxdata").read_bytes()).hexdigest(),
            "require_first_rail_arrival":True}}}
    out.write_text(json.dumps(receipt,sort_keys=True,indent=2)+"\n",encoding="utf8")
    print("MAPID_GALAR_G02_FIRST_RAIL_MEETUP_PAIR_OK exact_layered_maps=2 reciprocal_contacts=2 enabled_warps=0 native=false")

if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
