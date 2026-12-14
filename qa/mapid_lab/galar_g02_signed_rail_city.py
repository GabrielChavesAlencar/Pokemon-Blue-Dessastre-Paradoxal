"""Add the proven rail Action pages to the signed Wedgehurst snapshot in scratch.

The base opening is not rewritten. The new Wedgehurst manifest is a proposal
for a future consumer, not permission to mount any map, slot, or installer ID.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import galar_g02_rail_native_pack as rail
import galar_g02_sonia_native_pages as pages
import galar_g02_wedgehurst_lab_stage as lab
from galar_g02_first_rail_public_pair import bound_role
from galar_g02_six_map_bundle import check_cell

STOCK="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
KNOWN={"city":7001,"wedgehurst_hall":7023,"meetup":7038}
SIZE={"city":(56,47),"wedgehurst_hall":(27,17),"wild_hall":(29,17),"meetup":(24,20)}
BASE_EVENTS=[2,7241,7243,7251]
FORMAT="mapid-galar-g02-first-rail-city-scratch-v1"

def sha(data):return sha256(data).hexdigest()
def packed(row):return json.dumps(row,separators=(",",":"),ensure_ascii=False).encode()

def rebind_wedge_pin(row):
    def contact(c):
        return None if c is None else {k:c[k] for k in ("id","xy","approach","facing")}
    return sha(packed([
        [[k,*[m[f] for f in ("id","size","sha256")]] for k,m in sorted(row["maps"].items())],
        [[k,m["depart"],m["arrive"],m["facing"],contact(m["contact"])] for k,m in sorted(row["ports"].items())],
        [[k,contact(v)] for k,v in sorted(row["actors"].items())],
        row["dex_index"],row["dex_list_sha256"]
    ]))

def structural_id_guard(root,base,map_catalog):
    rows=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    for key,mid in (("wedgehurst",7001),("wedgehurst_station",7023),("meetup_spot",7038)):
        r=rows["galar:swsh:"+key]
        lab.need((r["owner"],r["state"],r["id"])==("galar","reserved",mid),"signed railway reservation changed")
    probe=rail.RAIL_IDS["wild_hall"]
    lab.need(probe==7099 and not any("wild_area_station" in k or r["id"]==probe for k,r in rows.items()),
             "historic QA-only Wild Area placeholder is no longer free")
    head=subprocess.check_output(["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()
    lab.need(head==STOCK,"wrong baseline inventory")
    names=subprocess.check_output(["git","-C",str(base),"ls-tree","-r","--name-only","HEAD"],text=True).splitlines()
    physical={int(m[1]) for n in names if (m:=re.fullmatch(r"Data/Map(\d+)\.rxdata",n,re.I))}
    targets={7023,7038,probe}
    lab.need(not targets&(physical|set(map_catalog)) and 7001 in map_catalog,"rail peer occupies a real identity")
    lab.need(all(not (targets&{row[0],row[3]}) for row in
         lab.gon.loads((root/"Data/map_connections.dat").read_bytes())),"opening already touches a rail peer")

def add_leon_clear_page(raw):
    """Keep the exact early page; compile only a dormant, empty late page."""
    stock=lab.gon.loads(raw)
    body=deepcopy(stock)
    events=body.attrs["@events"]
    leon=events[2].attrs
    early=deepcopy(leon["@pages"][0])
    lab.need(len(leon["@pages"])==1 and leon["@name"]==b"GALAR_B01_LEON_STATION" and
      (leon["@x"],leon["@y"])==(14,41) and not early.attrs["@through"],
      "late page attached to the wrong Leon")
    late=pages.action(2,14,41,"GALAR_B01_LEON_STATION",[pages.cmd(0,0)]).attrs["@pages"][0]
    late.attrs["@through"]=True
    late.attrs["@condition"].attrs["@self_switch_valid"]=True
    leon["@pages"].append(late)
    candidate=lab.gon.serialize(body,extra_classes=pages.RULES)
    check=lab.gon.loads(candidate)
    got=check.attrs["@events"][2].attrs["@pages"]
    c=got[1].attrs["@condition"].attrs
    lab.need(len(got)==2 and got[0]==early and got[1]==late and
      c["@self_switch_valid"] and c["@self_switch_ch"]==b"A" and
      not (c["@switch1_valid"] or c["@switch2_valid"] or c["@variable_valid"]) and
      got[1].attrs["@through"] and got[1].attrs["@trigger"]==0 and
      got[1].attrs["@graphic"].attrs["@character_name"]==b"" and
      [x.attrs["@code"] for x in got[1].attrs["@list"]]==[0],
      "late page is not a harmless gated empty page")
    got.pop()
    lab.need(check==stock,"adding the late page modified another event or tile")
    return candidate

def stage(opening,base,stations,meetup,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.resolve()==tmp and
             not out.resolve().is_relative_to(lab.gon.ROOT),"fresh GitHub Actions scratch required")
    root=opening/"windows-layout"
    proof=json.loads((opening/"receipt.json").read_bytes())
    opening_json=(opening/"opening_manifest_candidate.json").read_bytes()
    wedge_json=(root/"Runtime/wedgehurst_manifest.json").read_bytes()
    manifest=json.loads(opening_json)
    wedge=json.loads(wedge_json)
    lab.need(proof["native"] is False and proof["installer"] is False and proof["new_game_enabled"] is False and
      sha(opening_json)==proof["manifest_candidate_sha256"] and sha(wedge_json)==proof["wedgehurst_data_sha256"] and
      wedge["maps"]["town"]["id"]==7001 and wedge["active_load"] is False and
      rebind_wedge_pin(wedge)==wedge["chapter_readiness_digest"],"not the exact inactive Wedgehurst opening")
    city="Data/Map7001.rxdata"
    city_map=(root/city).read_bytes()
    lab.need(sha(city_map)==manifest["files"][city]==wedge["maps"]["town"]["sha256"] and
      manifest["maps"]["7001"]==BASE_EVENTS,"unexpected signed Wedgehurst map")
    levels={}
    for n in ("Data/Tilesets.rxdata","Data/MapInfos.rxdata","Data/map_connections.dat"):
        body=(root/n).read_bytes()
        lab.need(sha(body)==manifest["files"][n],"wrong signed resource "+n)
        levels[n]=lab.gon.loads(body)
    structural_id_guard(root,base,levels["Data/MapInfos.rxdata"])
    city_model=lab.gon.loads(city_map).attrs
    lab.need(sorted(city_model["@events"])==BASE_EVENTS,"existing trainer/transition events changed")
    leon=city_model["@events"][2].attrs
    lab.need(leon["@name"]==b"GALAR_B01_LEON_STATION" and (leon["@x"],leon["@y"])==(14,41) and
       len(leon["@pages"])==1 and not leon["@pages"][0].attrs["@through"],"early Leon contact has drifted")
    station=json.loads((stations/"receipt.json").read_bytes())
    public=json.loads((stations/"public-pair.json").read_bytes())
    exterior=json.loads((meetup/"receipt.json").read_bytes())
    lab.need(station["trains"]==station["warps"]==exterior["encounters"]==exterior["warps"]==0 and
       not station["native"] and not station["installer"] and not public["native"] and not public["active"] and
       not exterior["mounted"] and station["halls"]["wedgehurst"]["reserved_map_id"]==7023 and
       station["halls"]["wild_area"]["reserved_map_id"] is None and exterior["reserved_id"]==7038,
       "not the approved detached railway rooms")
    maps={"city":city_map,"wedgehurst_hall":(stations/"wedgehurst.rxdata").read_bytes(),
      "wild_hall":(stations/"wild_area.rxdata").read_bytes(),"meetup":(meetup/"meetup-candidate.rxdata").read_bytes()}
    roles={"city":levels["Data/Tilesets.rxdata"][city_model["@tileset_id"]],
      "wedgehurst_hall":bound_role(stations,"wedgehurst-role.rxdata"),
      "wild_hall":bound_role(stations,"wild_area-role.rxdata"),
      "meetup":bound_role(meetup,"meetup-role.rxdata")}
    lab.need(public["endpoints"]["wild_area_station"]["map_id"] is None and
      public["endpoints"]["meetup_spot"]["map_id"]==7038 and
      public["endpoints"]["wild_area_station"]["role_sha256"]==sha((stations/"wild_area-role.rxdata").read_bytes()) and
      public["endpoints"]["meetup_spot"]["role_sha256"]==sha((meetup/"meetup-role.rxdata").read_bytes()),
      "public pair no longer belongs to the signed roles")
    lab.need(sha(maps["wedgehurst_hall"])==station["halls"]["wedgehurst"]["data_sha256"] and
      sha(maps["wild_hall"])==station["halls"]["wild_area"]["data_sha256"]==public["endpoints"]["wild_area_station"]["map_sha256"] and
      sha(maps["meetup"])==exterior["map_sha256"]==public["endpoints"]["meetup_spot"]["map_sha256"],
      "hall or exterior bytes differ from signed geometry")
    for k,raw in maps.items():
        m=lab.gon.loads(raw).attrs
        lab.need((m["@width"],m["@height"])==SIZE[k] and not m["@encounter_list"] and
           (k=="city" or not m["@events"]),"unexpected hall dimensions or existing events")
    mounted=rail.compile_events(pages,lab.need,check_cell,maps,roles)
    actions={}
    for key,(src,dst,eid,_,stand,face,reverse) in rail.RAIL_CONTACTS.items():
        before=lab.gon.loads(maps[src]).attrs
        after=lab.gon.loads(mounted[src]).attrs
        actor=after["@events"][eid].attrs
        commands=actor["@pages"][0].attrs["@list"]
        rev=rail.RAIL_CONTACTS[reverse]
        expect=[0,rail.RAIL_IDS[dst],*rev[4],rail.OPP[rev[5]],0]
        lab.need(all(after["@events"][i]==old for i,old in before["@events"].items()) and
           commands[0].attrs["@code"]==111 and commands[1].attrs["@code"]==201 and
           commands[1].attrs["@indent"]==1 and commands[1].attrs["@parameters"]==expect and
           b"authorize!" in commands[0].attrs["@parameters"][1],"rail page bypassed event guard or modified early actions")
        actions[key]=dict(source=src,destination=dst,event_id_qa=eid,approach=stand,facing=face,arrival=expect[2:5])
    rebased=deepcopy(wedge)
    rebased["maps"]["town"]["sha256"]=sha(mounted["city"])
    rebased["events"]=[[mid,sorted(lab.gon.loads(mounted["city"]).attrs["@events"]) if mid==7001 else old]
                       for mid,old in wedge["events"]]
    rebased["chapter_readiness_digest"]=rebind_wedge_pin(rebased)
    lab.need(rebased["chapter_readiness_digest"]!=wedge["chapter_readiness_digest"] and
      set(rebased["maps"])==set(wedge["maps"]) and rebased["ports"]==wedge["ports"] and
      rebased["actors"]==wedge["actors"] and rebased["dex_list_sha256"]==wedge["dex_list_sha256"] and
      all(v==wedge["maps"][k] for k,v in rebased["maps"].items() if k!="town"),
      "rebased witness changed a protected opening role")
    out.mkdir()
    for role,body in mounted.items():(out/(role+".candidate.rxdata")).write_bytes(body)
    (out/"rebased-wedgehurst.json").write_bytes(packed(rebased)+b"\n")
    receipt={"schema":FORMAT,"prior_native_run":49094103778,"native":False,"installer":False,
      "active_load":False,"world_indices_changed":False,"scope":"isolated scratch, requires native destination audit",
      "opening_manifest_sha256":sha(opening_json),"original_wedgehurst_sha256":wedge["maps"]["town"]["sha256"],
      "old_wedgehurst_digest":wedge["chapter_readiness_digest"],"rebased_wedgehurst_digest":rebased["chapter_readiness_digest"],
      "map_sha256":{k:sha(v) for k,v in mounted.items()},"known_roles":KNOWN,"wild_hall_production_id":None,
      "historical_wild_hall_qa_only":rail.RAIL_IDS["wild_hall"],"actions":actions,
      "early_events_preserved":BASE_EVENTS,"station_leon":{"map":7001,"event":2,"actor":[14,41],
        "early_page_unchanged":True,"rail_blocked_until_magnolia_exchange":True,
        "shared_approach_requires_phase_visibility_at_attach":True,"visibility_mounted":False}}
    (out/"receipt.json").write_bytes(packed(receipt)+b"\n")
    print("MAPID_GALAR_G02_SIGNED_RAIL_CITY_SCRATCH_OK maps=4 guarded_actions=6 early_events_unchanged=4 wild_hall_production_id=false mounted=false")

    # Separate candidate from the existing rail witness and compiled map.
    # The A key has an effect only when the scoped native consumer is mounted.
    staged_leon_city=add_leon_clear_page(mounted["city"])
    leon_wedge=deepcopy(rebased)
    leon_wedge["maps"]["town"]["sha256"]=sha(staged_leon_city)
    leon_wedge["chapter_readiness_digest"]=rebind_wedge_pin(leon_wedge)
    lab.need(leon_wedge["chapter_readiness_digest"]!=rebased["chapter_readiness_digest"],
             "late page failed to bind the city seal")
    (out/"city-with-leon-page.candidate.rxdata").write_bytes(staged_leon_city)
    (out/"rebased-wedgehurst-with-leon-page.json").write_bytes(packed(leon_wedge)+b"\n")
    leon_receipt={"schema":"mapid-galar-g02-station-leon-late-page-v1","role":"city","map":7001,
       "event":2,"actor":[14,41],"switch":"A","early_page_unchanged":True,
       "late_page_empty":True,"late_page_through":True,"source_map_sha256":sha(mounted["city"]),
       "candidate_map_sha256":sha(staged_leon_city),"readiness_digest":leon_wedge["chapter_readiness_digest"],
       "mounted":False,"native":False,"installer":False}
    (out/"station-leon-late-page-receipt.json").write_bytes(packed(leon_receipt)+b"\n")
    print("MAPID_GALAR_G02_LEON_LATE_PAGE_SCRATCH_OK events_unchanged_except_one_page=true mounted=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
