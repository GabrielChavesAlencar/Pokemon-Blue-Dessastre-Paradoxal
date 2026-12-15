"""Mount the approved coastal land, desert and cave sectors without enabling surf or events."""
import argparse
from pathlib import Path
from mount_approved_sector_group import shade,stage_group
from append_approved_sectors import append_sectors

SITES=[
 (8042,"south_paldean_sea","Mar de Paldea Sul",(
  ("exteriores/28-mar-de-paldea-sul/mapa.png",
   ((15,33,11,17),{(149,173,112)},27,(15,11),(33,17),132)),
 )),
 (8043,"west_paldean_sea","Mar de Paldea Oeste",(
  ("exteriores/30-mar-de-paldea-oeste/mapa.png",
   ((28,42,16,23),{(157,160,116)},27,(28,16),(42,23),120)),
 )),
 (8044,"east_paldean_sea","Mar de Paldea Leste",(
  ("exteriores/29-mar-de-paldea-leste/mapa.png",
   ((8,21,18,24),{(141,163,108)},27,(8,18),(21,24),98)),
 )),
 (8045,"north_paldean_sea","Mar de Paldea Norte",(
  ("exteriores/31-mar-de-paldea-norte/mapa.png",
   ((8,22,24,30),{(142,162,123)},27,(8,24),(22,30),105)),
 )),
 (8049,"firescourge_shrine","Firescourge Shrine",(
  ("cavernas/a10-fury-falls-firescourge/mapa.png",
   ((14,19,14,19),shade(60,108,(-4,4),(-12,-5)),27,(15,15),(19,19),35)),
 )),
]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument('--desert',action='store_true')
    a=p.parse_args()
    if a.desert:
        existing=[(8034,"asado_desert",(
            ("cavernas/a08-herba-acida-asado/mapa.png",
             ((10,17,14,18),shade(59,109,(0,7),(5,14)),27,(12,15),(17,18),40)),
        ))]
        append_sectors(a.base,a.archive,a.out,existing,"coasts-terrain-receipt.json",5,
                       "asado-titan-chamber-receipt.json","PALDEA_APPROVED_ASADO_CHAMBER_STATIC_OK")
    else:
        stage_group(a.base,a.archive,a.out,SITES,"league-caves-terrain-receipt.json",9,
                    "coasts-terrain-receipt.json","PALDEA_APPROVED_COASTS_STATIC_OK")
