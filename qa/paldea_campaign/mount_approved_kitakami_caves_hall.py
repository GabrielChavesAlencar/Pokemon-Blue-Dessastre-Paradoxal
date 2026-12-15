"""Append reviewed Kitakami caves and the Mossui community hall without new MapIDs."""
import argparse
from pathlib import Path
from append_approved_sectors import append_sectors
from mount_approved_sector_group import shade

SITES=[
 (8063,"mossui_town",(
  ("interiores/28-centro-comunitario-mossui/mapa.png",
   ((11,18,11,13),shade(155,177,(-5,-5),(37,37)),27,(11,11),(18,13),24)),)),
 (8064,"kitakami_road",(
  ("cavernas/c008-kitakami-road-grutas/mapa.png",
   ((12,16,8,11),shade(70,137,(8,15),(25,44)),27,(12,9),(16,11),20)),)),
 (8065,"apple_hills",(
  ("cavernas/c009-apple-hills-cachoeira/mapa.png",
   ((10,14,7,10),shade(70,137,(8,15),(25,44)),27,(10,8),(14,10),20)),)),
 (8076,"oni_mountain",(
  ("cavernas/c005-oni-mountain-stream-cave/mapa.png",
   ((8,14,7,10),shade(68,120,(-10,0),(23,38)),27,(8,7),(14,10),27)),)),
 (8079,"infernal_pass",(
  ("cavernas/c006-infernal-pass-west/mapa.png",
   ((9,14,8,11),shade(65,122,(10,18),(17,32)),27,(9,8),(14,11),24)),
  ("cavernas/c007-infernal-pass-north/mapa.png",
   ((8,13,8,12),shade(67,128,(8,16),(12,24)),27,(8,8),(13,12),27)),
 )),
 (8080,"crystal_pool",(
  ("cavernas/c004-crystal-pool-feebas/mapa.png",
   ((11,16,12,17),shade(100,162,(16,26),(25,43)),27,(11,13),(15,15),21)),)),
 (8074,"revelers_road",(
  ("cavernas/c010-revelers-road-gruta/mapa.png",
   ((8,12,10,12),shade(84,160,(14,26),(24,43)),27,(8,10),(12,12),15)),)),
 (8067,"mossfell_confluence",(
  ("cavernas/c011-mossfell-duas-margens/mapa.png",
   ((7,13,8,11),shade(68,125,(-12,0),(21,38)),27,(7,8),(13,11),28)),)),
 (8068,"fellhorn_gorge",(
  ("cavernas/c012-fellhorn-grutas/mapa.png",
   ((12,16,9,12),shade(65,130,(-13,-1),(11,22)),27,(12,9),(16,12),20)),)),
 (8069,"paradise_barrens",(
  ("cavernas/c013-paradise-barrens-grutas/mapa.png",
   ((11,16,9,11),shade(85,164,(16,25),(25,45)),27,(11,9),(16,11),18)),)),
 (8070,"kitakami_wilds",(
  ("cavernas/c014-kitakami-wilds-grutas/mapa.png",
   ((8,12,6,9),shade(70,137,(8,15),(25,44)),27,(8,6),(12,9),20)),)),
 (8071,"timeless_woods",(
  ("cavernas/c015-timeless-woods-grutas/mapa.png",
   ((10,14,8,11),shade(70,137,(8,15),(25,44)),27,(10,8),(14,11),20)),)),
 (8066,"wistful_fields",(
  ("cavernas/c016-wistful-fields-grutas/mapa.png",
   ((8,12,8,11),shade(70,137,(8,15),(25,44)),27,(8,8),(12,11),20)),)),
]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    append_sectors(a.base,a.archive,a.out,SITES,"asado-titan-chamber-receipt.json",1,
                   "kitakami-caves-and-hall-receipt.json","PALDEA_APPROVED_KITAKAMI_CAVES_HALL_STATIC_OK")
