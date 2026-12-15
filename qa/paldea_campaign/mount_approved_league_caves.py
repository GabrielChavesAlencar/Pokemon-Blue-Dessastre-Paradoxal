"""Mount League and selected cave geometry from the pinned approved archive."""
import argparse
from pathlib import Path
from mount_approved_sector_group import shade,stage_group

SITES=[
 (8033,"pokemon_league","Liga Pokémon",(
  ("exteriores/33-liga-exterior-e-terraco/mapa.png",
   ((17,40,19,25),{(173,170,164),(191,186,177)},27,(18,21),(40,25),168)),
  ("interiores/18-entrevista-de-rika/mapa.png",
   ((2,9,11,16),{(158,159,156)},27,(2,11),(9,16),48)),
  ("interiores/19-arena-interna-elite-quatro/mapa.png",
   ((6,16,9,13),{(143,158,148)},27,(6,9),(16,13),54)),
 )),
 (8039,"dalizapa_passage","Passagem Dalizapa",(
  ("exteriores/37-passagem-dalizapa-aberta/mapa.png",
   ((31,34,16,21),{(185,173,149),(182,170,137)},27,(33,16),(34,21),19)),
  ("cavernas/a03-dalizapa-passage/mapa.png",
   ((21,28,6,13),shade(75,130,(-11,-3),(-13,-6)),27,(23,7),(28,13),47)),
 )),
 (8077,"onis_maw","Oni's Maw",(
  ("cavernas/c001-onis-maw/mapa.png",
   ((12,17,14,19),shade(65,130,(-13,-1),(11,22)),27,(12,14),(17,19),36)),
 )),
 (8078,"dreaded_den","Dreaded Den",(
  ("cavernas/c002-dreaded-den/mapa.png",
   ((8,12,7,10),shade(65,128,(10,18),(17,32)),27,(9,7),(12,10),20)),
 )),
 (8072,"chilling_waterhead","Chilling Waterhead",(
  ("cavernas/c003-chilling-waterhead/mapa.png",
   ((38,42,23,27),shade(65,130,(-13,-1),(11,22)),27,(40,25),(42,27),23)),
 )),
 (8087,"chargestone_cavern","Chargestone Cavern",(
  ("cavernas/d01-chargestone-cavern/mapa.png",
   ((33,38,5,9),shade(65,125,(-18,-4),(-5,2)),27,(34,6),(38,9),30)),
  ("cavernas/d01-chargestone-cavern/setor-inferior.png",
   ((23,28,25,28),shade(58,111,(-16,-3),(-5,2)),27,(24,27),(28,28),18)),
 )),
]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage_group(a.base,a.archive,a.out,SITES,"area-zero-terrain-receipt.json",10,
                "league-caves-terrain-receipt.json","PALDEA_APPROVED_LEAGUE_CAVES_STATIC_OK")
