"""Compose original Eric opponents with a sealed monorail departure contact."""
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
import galar_postwick_pilot as native
import galar_g02_sonia_native_pages as pages
from galar_g02_south_delta import load_checked
from galar_g02_six_map_bundle import check_cell
from galar_g05_six_map_wild_corridor_source import distances
def ck(v,m):
    if not v:raise ValueError(m)
def sha(b):return sha256(b).hexdigest()
def enc(o):return(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n").encode()
def stage(world,typed,held,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    pre=tmp/"wyndon-held-portal-preimage"
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
        p.resolve().parent==tmp and not p.is_symlink() for p in (world,typed,held,out,pre)), "isolated hosted source only")
    a=(world/"receipt.json").read_bytes();b=(typed/"receipt.json").read_bytes()
    c=(held/"receipt.json").read_bytes();d=(pre/"receipt.json").read_bytes()
    w,t,h,p=map(json.loads,(a,b,c,d))
    ck(w["maps"]==47 and w["rose_reception"]==7037 and w["cup_story_parties"]==14 and
       w["late_gym_parties"]==w["midgame_parties"]==4 and t["prior"]==sha(a) and t["active_battles"]==0 and
       h["actual_transfers"]==0 and p["ordinary_train_untouched"] and not any(x["native"] or x["installer"] for x in (w,t,h,p)) and
       not (w["monorail_open"] or h["rose_line_open"] or p["rose_line_open"] or w["active_bindings"]), "upstream assembly or scope changed")
    previous={n:load_checked(world,n,hs) for n,hs in w["files"].items()}
    files=previous.copy()
    keys={"trainers.dat":3,"trainer_types.dat":1}
    ck(t["catalog"].keys()==keys.keys() and set(t["eric"])=={"1","2","3"} and
       all(e["physical_spot"] is None and not e["battle_enabled"] for e in t["eric"].values()) and
       t["eric"]["1"]["party"][0]==["MEOWTH",47,2],"wrong Eric trainer catalog or active hunt")
    for n,num in keys.items():
        k="Data/"+n;row=t["catalog"][n]
        ck(sha(files[k])==row["before"] and row["added"]==num,"unexpected trainer overwrite")
        files[k]=load_checked(typed,n,row["after"])
    m=h["maps"]["monorail"];pr=p["station_roles"]["monorail"]
    ck(m["live_map_id"] is None and pr["live_map_id"] is None and m["candidate_events"]==[7667] and
       m["before"]==pr["map_sha256"] and pr["walk_steps"]==6 and pr["thresholds"]["rose_line"]==[[10,5],[10,6],8] and
       h["contacts"]["monorail_to_concourse"]["stand"]==[10,12],"physical departure cap or existing return changed")
    platform=load_checked(held,"monorail.candidate.rxdata",m["after"])
    role=native.loads((pre/"monorail-role.rxdata").read_bytes())[1]
    check_cell(platform,role,(10,5),(10,6),8)
    ck(distances(platform,role,(10,12)).get((10,6))==6,"no dry path to the approved platform cap")
    tower=files["Data/Map7037.rxdata"]
    tt=native.loads(tower).attrs
    tower_role=native.loads(files["Data/Tilesets.rxdata"])[tt["@tileset_id"]]
    check_cell(tower,tower_role,(15,21),(15,20),2)
    ck(set(tt["@events"])=={7673} and (15,8) in distances(tower,tower_role,(15,20)),"exact receiving lobby changed")
    before=native.loads(platform).attrs
    # Local-only authoring identifier: the room has no native map reservation.
    local=1
    ck(set(before["@events"])=={7667} and not before["@encounter_list"],"platform has an unexpected actor or encounter")
    event=pages.action(local,10,5,"GALAR_ROSE_MONORAIL_HELD_DEPARTURE",[
      pages.cmd(355,0,b"BlueGalarRoseMonorailHeld.offer(self) if defined?(BlueGalarRoseMonorailHeld)"),pages.cmd(0,0)])
    detached=pages.mount_only_pages(platform,{local:event})
    after=native.loads(detached).attrs
    ck(after["@events"]=={**before["@events"],local:event} and
       all(after[k]==v for k,v in before.items() if k!="@events") and
       [x.attrs["@code"] for x in after["@events"][local].attrs["@pages"][0].attrs["@list"]]==[355,0],
       "only a held local departure Action may be added")
    ck(len([n for n in files if re.fullmatch(r"Data/Map\d+\.rxdata",n)])==47 and
       {n for n in files if files[n]!=previous[n]}=={"Data/"+n for n in keys},"earlier map, item or gate changed")
    extra="CandidateOnly/g06-rose-monorail-held-departure.rxdata"
    ck(extra not in files,"monorail source would overwrite an earlier candidate")
    files[extra]=detached
    out.mkdir()
    for n,data in files.items():
        f=out/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
    (out/"receipt.json").write_bytes(enc({"maps":47,"old_maps_preserved":47,"rose_reception":7037,"cup_story_parties":14,
      "late_gym_parties":4,"midgame_parties":4,"eric_parties":3,"eric_source":sha(b),"parent":sha(a),
      "blocked_viaduct_maps":w["blocked_viaduct_maps"],"platform":{"role":"monorail","map_id":None,
      "platform_source":sha(c),"platform_preimage":sha(d),"entry":[10,12],"departure_cap":[10,5],"stand":[10,6,8],
      "held_local_action":local,"existing_return_actor":7667,"official_line":"wyndon_rose","travel_mode":"monorail",
      "receipt_requires_three_unique_eric_wins":True,"receipt_requires_piers_key":True,
      "destination":[7037,15,20],"destination_map_sha256":sha(tower),"physical_contact_active":False},
      "monorail_open":False,"lobby_guard_mounted":False,"active_bindings":False,"active_battles":0,
      "actual_transfers":0,"native":False,"installer":False,"launch_permitted":False,
      "files":{n:sha(x) for n,x in sorted(files.items())}}))
    print("MAPID_GALAR_G06_ROSE_MONORAIL_ERIC_47_SOURCE_OK maps=47 eric=3 departure_held=1 return_preserved=7667 destination=7037 live_transfers=0 native=false")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
