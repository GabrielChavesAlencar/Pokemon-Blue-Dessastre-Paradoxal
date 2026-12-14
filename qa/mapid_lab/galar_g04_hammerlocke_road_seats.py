"""Bind four dry caps for the approved Hammerlocke/Route 6/Route 7 crossings."""
import json
import os
from hashlib import sha256
from pathlib import Path
import sys
import galar_g02_wedgehurst_lab_stage as lab
from galar_g02_six_map_bundle import check_cell

SEATS={
 "city_west":("16-hammerlocke-v1",7005,(0,22),(1,22),4,"route6_east"),
 "city_east":("16-hammerlocke-v1",7005,(87,20),(86,20),6,"route7_west"),
 "route6_east":("06-rota-06-v2",7016,(64,42),(63,42),6,"city_west"),
 "route7_west":("07-rota-07-v2",7017,(0,24),(1,24),4,"city_east"),
}
DIR={4:(-1,0),6:(1,0)}

def sha(b):return sha256(b).hexdigest()

def stage(exteriors,roads,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and out.parent.resolve()==tmp and not out.exists(),
      "fresh hosted candidate receipt required")
    e=json.loads((exteriors/"receipt.json").read_bytes())
    r=json.loads((roads/"receipt.json").read_bytes())
    lab.need(not (e["native"] or e["installer"] or e["portals_open"] or r["native"] or r["installer"] or r["warps"]),
      "unexpected active regional geometry")
    seams={}
    for key,(slug,mid,cap,stand,face,peer) in SEATS.items():
        city=slug=="16-hammerlocke-v1"
        root=exteriors if city else roads
        doc=(e["boards"] if city else r["rooms"])[slug]
        lab.need(doc["reserved_id"]==mid and cap==tuple(a+b for a,b in zip(stand,DIR[face])),
                 "authored ownership or facing drifted")
        span="rows" if city else "range_y"
        pin="sha256" if city else "native_format_sha256"
        le=[(i,b) for i,b in enumerate(doc["bands"]) if b[span][0]<=stand[1]<b[span][1]]
        lab.need(len(le)==1,"edge not contained in a single signed band")
        i,d=le[0]
        lo,hi=d[span]
        name=f"hammerlocke-{i}" if city else f"{slug}-band-{i+1}"
        body=(root/(name+".rxdata")).read_bytes()
        role=(root/(name+"-role.rxdata")).read_bytes()
        atlas=(root/(name+"-atlas.png")).read_bytes()
        lab.need(sha(body)==d[pin] and d["map_id"] is None,"unexpected band activation or byte drift")
        tile=lab.gon.loads(role)[1]
        check_cell(body,tile,(cap[0],cap[1]-lo),(stand[0],stand[1]-lo),face)
        seams[key]={"region_role_reservation":mid,"band":i,"rows":[lo,hi],"exact_cap":cap,
          "exact_stand":stand,"facing":face,"local_stand":[stand[0],stand[1]-lo],"peer":peer,
          "map_sha256":sha(body),"role_sha256":sha(role),"atlas_sha256":sha(atlas),"band_map_id":None}
    lab.need(all(seams[b["peer"]]["peer"]==k for k,b in seams.items()),"not a reciprocal signed edge")
    receipt={"schema":"mapid-galar-g04-hammerlocke-road-endpoints-v1","endpoints":seams,
      "active_doors":0,"extra_band_ids_assigned":0,"native":False,"installer":False}
    out.write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G04_HAMMERLOCKE_GATE_SEATS_OK endpoints=4 paired=2 extra_ids=0 native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
