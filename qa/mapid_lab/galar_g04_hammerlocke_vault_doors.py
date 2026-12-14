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
    # Match the south face of the approved Vault footprint x6..21,y6..13.
    # Check the compiled layers, and prove the frontage leads to the
    # already-reviewed roads even if a signed atlas seam separates them.
    bands={}
    for bi,block in enumerate(row["bands"]):
        key=f"hammerlocke-{bi}"
        band=dry.Plane(city,key,key+".rxdata",7005,block["sha256"])
        lo,hi=block["rows"]
        ck(band.h==hi-lo and band.w==88,"incorrect signed band geometry")
        bands[bi]=(band,lo,hi)
    flags={(x,y+lo):f for q,lo,_hi in bands.values() for (x,y),f in q.flags.items() if (x,y) not in q.grass}
    seam={(x,s["global_south_row"]) for s in row["seam_candidates"] for x in s["reciprocal_dry_candidates_x"]}
    streets={tuple(v["exact_stand"]) for v in routes["endpoints"].values() if v["region_role_reservation"]==7005}
    ck(len(streets)==2,"expected the exact R6 and R7 approaches")
    def walk(origin,blocked=()):
        from collections import deque
        ck(origin in flags and flags[origin]!=15,"invalid dry street origin")
        done={origin:(0,0)}; queue=deque([origin])
        while queue:
            x,y=queue.popleft(); a=flags[x,y]
            for f,dx,dy,outward,back in dry.DIR:
                q=x+dx,y+dy
                if q in done or q in blocked or flags.get(q,15)==15:continue
                crossing=dx==0 and any(hi==max(y,q[1]) for _,_,hi in bands.values())
                if crossing:
                    if (x,max(y,q[1])) not in seam:continue
                elif a&outward or flags[q]&back:continue
                d,b=done[x,y]
                done[q]=(d+1,b+int(crossing));queue.append(q)
        return done
    options=[]
    sx,sy=row["guards"]["vault_stand_global"]
    ck(row["guards"]["vault_door_candidate_reached"] and row["guards"]["vault_lawn_path"][0]==[sx,sy],
       "wrong exact signed visual approach")
    for x in (sx,):
        for delta in (sy-14,):
            cy=13+delta
            if (x,cy) not in flags or flags[x,cy]!=15 or flags.get((x,cy+1),15)==15:continue
            for i,(city_plane,lo,hi) in bands.items():
                if not lo<=cy<cy+1<hi:continue
                cap=(x,cy-lo);stand=(x,cy+1-lo);start=lo;b=row["bands"][i]
                city_name=f"hammerlocke-{i}"
                city_raw=(city/(city_name+".rxdata")).read_bytes()
                role=dry.GO.loads(city_plane.role)[1]
                check_cell(city_raw,role,cap,stand,8)
                if not streets<=walk((x,cy+1)).keys():continue
                for cell,f in city_plane.flags.items():
                    cx,yy=cell
                    dist=abs(cx-x)+abs(yy-stand[1])
                    if (not 2<=dist<=13 or f==15 or cell in (stand,cap) or (cx,yy+lo) in streets or
                        [cx,yy+lo] in row["guards"]["vault_lawn_path"]):continue
                    reached=walk((x,cy+1),((cx,yy+lo),))
                    if not streets<=reached.keys():continue
                    for face,dx,dy,_out,_back in dry.DIR:
                        talk=(cx-dx,yy-dy); t=(talk[0],talk[1]+lo)
                        if t in reached and t not in streets and talk!=stand and city_plane.seat(talk,cell):
                            options.append((abs(x-14)+3*delta,dist,reached[t][0],i,stand,cap,cell,talk,face,
                                            max(reached[s][1] for s in streets)))
    ck(options,"No dry Vault south-frontage Action with a signed path to both streets; do not move collision")
    _,_,steps,i,stand,cap,actor,talk,facing,seam_count=min(options)
    b=row["bands"][i]
    city_raw=(city/(f"hammerlocke-{i}.rxdata")).read_bytes()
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
      "street_walk_witness":{"streets":sorted(streets),"max_seams":seam_count,"seams_mounted":False},
      "route6_authorized":False,"native":False,"installer":False,"mounted":False}
    (out/"receipt.json").write_text(json.dumps(data,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_HAMMERLOCKE_VAULT_ENTRIES_STAGED reciprocal=2 raihan=1 sonia_preserved=true native=false")

if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
