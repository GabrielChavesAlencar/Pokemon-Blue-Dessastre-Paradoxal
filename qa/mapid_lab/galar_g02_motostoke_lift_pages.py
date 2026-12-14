"""Compile Motostoke's approved tier motions, with no executable activation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

import galar_g02_motostoke_city_layers as city
import galar_g02_south_land_seam_audit as land
import galar_g02_sonia_native_pages as stock

LIFT={ "ascent":(7345,(55,21),(55,22),8,(55,16),8),
       "descent":(7346,(55,17),(55,16),2,(55,22),2)}
ROLE=7002
def sha(b):return sha256(b).hexdigest()
def ck(x,m):
    if not x:raise ValueError(m)

def build(source,actions,out):
    scratch=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and all(p.resolve().parent==scratch and not p.is_symlink() for p in
       (source,actions,out)) and not out.exists(),"new hosted candidate only")
    gs=(source/"receipt.json").read_bytes()
    g=json.loads(gs)
    a=json.loads((actions/"receipt.json").read_bytes())
    ck(a["geometry"]==sha(gs) and a["prepared"]==6 and a["armed"] is False and g["lift_bypass"] is False,
       "not the detached reviewed 7002 candidate")
    p=land.Plane(source/"city","city","city-candidate.rxdata",ROLE,g["maps"]["city"]["body"])
    raw=(actions/f"Map{ROLE}.candidate.rxdata").read_bytes()
    obj=p.flags
    ck(sha(raw)==a["maps"]["city"]["candidate"] and city.LOWER in p.distances(city.LOWER_ENTRY) and
      city.UPPER not in p.distances(city.LOWER_ENTRY) and not p.grass,"wrong tiers/stock overlay")
    pages={}
    pts={}
    directions={d:(dx,dy,bit) for d,dx,dy,bit,_ in land.DIR}
    for key,(i,cap,stand,face,arrival,facing) in LIFT.items():
        dx,dy,bit=directions[face]
        ck((stand[0]+dx,stand[1]+dy)==cap and obj[cap]==15 and obj[stand]!=15 and bool(obj[stand]&bit) and
           arrival!=cap and obj[arrival]!=15 and city.LOWER_ENTRY not in (stand,cap,arrival),
           "unsigned lift console footprint")
        line=("defined?(BlueGalarMotostokeLift) && BlueGalarMotostokeLift.active && "+
              f"BlueGalarMotostokeLift.active.authorize!(:{key},self)").encode()
        pages[i]=stock.action(i,*cap,"GALAR_MOTOSTOKE_LIFT_"+key.upper(),
          [stock.cmd(111,0,12,line),stock.cmd(201,1,0,ROLE,*arrival,facing,0),
           stock.cmd(0,1),stock.cmd(412,0),stock.cmd(0,0)])
        pts[key]={"id":i,"action":cap,"stand":stand,"facing":face,"native_landing":[ROLE,*arrival,facing]}
    # Signed upper destinations remain possible entirely on foot, but nothing
    # opens the Inn or stadium through this isolated lift candidate alone.
    upper=p.distances(city.UPPER)
    ck(all(city.NAMED[k] in upper for k in ("inn","stadium","r03_closed_approach","outskirts_closed_approach")),
       "upper tier destinations detached")
    out.mkdir()
    changed=stock.mount_only_pages(raw,pages)
    check=land.GO.loads(changed).attrs["@events"]
    ck(sorted(check)==[7336,7345,7346] and check[7336]==land.GO.loads(raw).attrs["@events"][7336],
       "existing East Lake return changed")
    (out/"Map7002.candidate.rxdata").write_bytes(changed)
    body=dict(map=ROLE,base=sha(raw),candidate=sha(changed),ports=pts,
      dry_paths=dict(lower_center_to_console=p.distances(city.NAMED["lower_pokemon_center"])[city.LOWER],
                     upper_console_to_stadium=upper[city.NAMED["stadium"]],upper_console_to_inn=upper[city.NAMED["inn"]]),
      lower_to_upper_by_walking=False,upper_inn_open=False,stadium_open=False,native=False,armed=False,
      requires_visit_and_leon_key=True)
    (out/"receipt.json").write_text(json.dumps(body,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_MOTOSTOKE_LIFT_PAGES_STAGED consoles=2 lower_return_preserved=true native=false armed=false")
if __name__=="__main__":build(*map(Path,sys.argv[1:]))
