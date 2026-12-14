"""Pair the signed Vault threshold with a real exterior Raihan Action."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_south_land_seam_audit as dry
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell

SLUG="16-hammerlocke-v1"
VAULT="16-hammerlocke-vault-tapecarias-v1"
def sha(a):return sha256(a).hexdigest()
def ck(v,msg):
    if not v:raise ValueError(msg)

def stage(city,rooms,sonia,seats,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(x.resolve().parent==root and not x.is_symlink() for x in
         (city,rooms,sonia,seats,out)) and not out.exists(),"fresh hosted data only")
    ex=json.loads((city/"receipt.json").read_bytes())
    inside=json.loads((rooms/"receipt.json").read_bytes())
    actors=json.loads((sonia/"receipt.json").read_bytes())
    routes=json.loads(seats.read_bytes())
    row=ex["boards"][SLUG]
    ck(row["reserved_id"]==7005 and not ex["portals_open"] and actors["reserved_id"]==7034 and
       inside["rooms"][VAULT]["mapid"] is None and not routes["active_doors"],"role not detached or identity changed")
    x,y=14,14
    found=[(i,b) for i,b in enumerate(row["bands"]) if b["rows"][0]<=y<=b["rows"][1]-1]
    ck(len(found)==1,"Vault turnout was lost in the signed bands")
    i,b=found[0]; start=b["rows"][0]
    city_name=f"hammerlocke-{i}"
    city_plane=dry.Plane(city,city_name,city_name+".rxdata",7005,b["sha256"])
    city_raw=(city/(city_name+".rxdata")).read_bytes()
    stand=(14,14-start); cap=(14,13-start)
    role=dry.GO.loads(city_plane.role)[1]
    check_cell(city_raw,role,cap,stand,8)
    # Never move an existing approach to make room for the story actor.
    peers={tuple(v["local_stand"]) for v in routes["endpoints"].values()
           if v["region_role_reservation"]==7005 and v["band"]==i}
    ck(peers,"Vault sector must connect to a reviewed city street in this band")
    options=[]
    for cell,flags in city_plane.flags.items():
        cx,cy=cell;delta=abs(cx-16)+abs(cy-(14-start))
        if delta>5 or flags==15 or cell in peers or cell in (stand,cap):continue
        reached=city_plane.distances(stand,(cap,cell))
        if not peers<=reached.keys():continue
        for face,dx,dy,_o,_b in dry.DIR:
            talk=(cx-dx,cy-dy)
            if talk in reached and talk not in peers and talk!=stand and city_plane.seat(talk,cell):
                options.append((delta,reached[talk],cell,talk,face))
    ck(options,"Raihan has no dry side contact on the exact approved band")
    _,steps,actor,talk,facing=min(options)
    vault_base=(rooms/(VAULT+".rxdata")).read_bytes()
    vault_tile=dry.GO.loads((rooms/(VAULT+"-role.rxdata")).read_bytes())[1]
    ck(sha(vault_base)==inside["rooms"][VAULT]["map_hash"],"wrong sealed Vault interior")
    check_cell(vault_base,vault_tile,(17,19),(17,18),2)
    vault_raw=(sonia/"VaultSonia.candidate.rxdata").read_bytes()
    ck(sha(vault_raw)==actors["map_sha256"],"wrong approved Sonia Action")
    rc=pages.action(7540,*actor,"GALAR_HAMMERLOCKE_RAIHAN_VAULT",[
       pages.cmd(355,0,b"BlueGalarVaultEntrance.active&.raihan!(self) if defined?(BlueGalarVaultEntrance)"),
       pages.cmd(0,0)],"BlueGalarRaihanQA")
    def door(key,eid,xy,arr):
        permit=("defined?(BlueGalarVaultEntrance) && BlueGalarVaultEntrance.active && "+
                f"BlueGalarVaultEntrance.active.authorize!(:{key},self)").encode()
        return pages.action(eid,*xy,"GALAR_VAULT_"+key.upper(),[
          pages.cmd(111,0,12,permit),pages.cmd(201,1,0,*arr,0),pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
    prepared=pages.mount_only_pages(city_raw,{7540:rc,7541:door("enter",7541,cap,[7034,17,18,8])})
    vault=pages.mount_only_pages(vault_raw,{7543:door("leave",7543,(17,19),[7005,*stand,2])})
    ck(dry.GO.loads(vault).attrs["@events"][7542]==dry.GO.loads(vault_raw).attrs["@events"][7542],"existing Sonia page mutated")
    out.mkdir()
    (out/"HammerlockeVaultBand.candidate.rxdata").write_bytes(prepared)
    (out/"Vault.candidate.rxdata").write_bytes(vault)
    data={"candidate_band":i,"logical_rows":b["rows"],"stable_exterior_id_required":7005,
      "reserve_vault_id":7034,"city_before":sha(city_raw),"city_after":sha(prepared),"vault_before":sha(vault_raw),"vault_after":sha(vault),
      "raihan":{"id":7540,"xy":actor,"stand":talk,"face":facing,"sprite":"BlueGalarRaihanQA","walk_from_vault":steps},
      "enter":{"id":7541,"xy":cap,"stand":stand,"face":8,"destination":[7034,17,18,8]},
      "leave":{"id":7543,"xy":[17,19],"stand":[17,18],"face":2,"destination":[7005,*stand,2]},
      "source_road_seats":sha(seats.read_bytes()),"road_seats_preserved":True,"band_id_installed":False,
      "route6_authorized":False,"native":False,"installer":False,"mounted":False}
    (out/"receipt.json").write_text(json.dumps(data,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_HAMMERLOCKE_VAULT_ENTRIES_STAGED reciprocal=2 raihan=1 sonia_preserved=true native=false")

if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
