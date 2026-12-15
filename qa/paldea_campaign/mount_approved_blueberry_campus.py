"""Mount approved Blueberry school-room collision islands after central ID preflight."""
import argparse
import json
from pathlib import Path
from mount_approved_cabo_poco_path import ROOT
from mount_approved_sector_group import stage_group
from registry import validate  # qa/mapid_lab is on this source workflow's PYTHONPATH

PURPLE={(v,v,v+23) for v in range(89,149)}
DORM={(r,r-d,r-d-e) for r in range(16,241) for d,e in [(9,-27),(9,10),(9,14),(11,21)]
      if 0<=r-d<=255 and 0<=r-d-e<=255}
DINE={(r,r-13,r-30) for r in range(116,191)}
CLASS={(r,r+4,r+31) for r in range(85,146)}|{(197,201,194)}
SITES=[
  (8088,"blueberry_league_club","Clube da Liga de Blueberry",(
    ("interiores/29-blueberry-clube-liga/mapa.png",((2,29,11,19),PURPLE,27,(16,19),(7,14),118)),
  )),
  (8089,"blueberry_dormitory","Dormitório de Blueberry",(
    ("interiores/30-blueberry-dormitorio-jogador/mapa.png",((2,19,8,13),DORM,27,(11,13),(8,10),64)),
  )),
  (8090,"blueberry_cafeteria","Cafeteria de Blueberry",(
    ("interiores/31-blueberry-cafeteria/mapa.png",((2,33,8,20),DINE,27,(18,19),(15,11),182)),
  )),
  (8091,"blueberry_classroom_1_4","Sala 1-4 de Blueberry",(
    ("interiores/32-blueberry-sala-1-4/mapa.png",((2,29,7,18),CLASS,27,(22,18),(24,16),186)),
  )),
]

if __name__=="__main__":
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())
    validate(registry)
    assert registry["maps"]["paldea:sv:chargestone_cavern"]["id"]==8087
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage_group(a.base,a.archive,a.out,SITES,"blueberry-terrain-receipt.json",6,
                "blueberry-campus-terrain.json","PALDEA_BB_CAMPUS_INTERIORS_STATIC_OK")
