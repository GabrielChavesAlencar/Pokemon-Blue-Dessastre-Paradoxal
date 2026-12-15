"""Append the approved Blueberry classrooms and Terarium chambers as sealed QA sectors."""
import argparse
from pathlib import Path
from append_approved_sectors import append_sectors
from mount_approved_sector_group import shade

SAVANNA=shade(90,161,(32,46),(25,45))
COAST=shade(79,135,(5,13),(23,42))
CANYON=shade(85,145,(25,39),(20,38))
POLAR=shade(64,110,(-29,-10),(9,17))

SITES=[
 (8081,"blueberry_academy",(
  ("interiores/29-blueberry-clube-liga/mapa.png",((11,21,17,18),shade(105,140,(0,0),(-23,-23)),27,(11,17),(21,18),22)),
  ("interiores/30-blueberry-dormitorio-jogador/mapa.png",((11,18,11,13),shade(118,158,(9,9),(10,10)),27,(11,11),(18,13),24)),
  ("interiores/31-blueberry-cafeteria/mapa.png",((15,18,10,17),shade(120,162,(13,13),(17,17)),27,(16,10),(18,17),28)),
  ("interiores/32-blueberry-sala-1-4/mapa.png",((5,11,17,18),shade(85,130,(-4,-4),(-27,-27)),27,(5,17),(11,18),14)),
 )),
 (8082,"savanna_biome",(
  ("cavernas/d03-central-plaza-cave/mapa.png",((9,16,18,21),SAVANNA,27,(9,18),(16,21),32)),
  ("cavernas/d04-savanna-plaza-cave/mapa.png",((10,16,14,18),SAVANNA,27,(10,14),(16,18),35)),
 )),
 (8083,"coastal_biome",(
  ("cavernas/d02-torchlit-labyrinth/mapa.png",((8,11,26,31),shade(72,124,(17,25),(18,31)),27,(8,26),(11,31),24)),
  ("cavernas/d05-rest-area-cave/mapa.png",((8,12,16,20),COAST,27,(8,16),(12,20),25)),
  ("cavernas/d06-bridgeside-cave/mapa.png",((14,19,12,16),COAST,27,(14,12),(19,16),29)),
 )),
 (8084,"canyon_biome",(
  ("cavernas/d07-east-bridge-cave/mapa.png",((10,14,17,21),CANYON,27,(10,17),(14,21),25)),
  ("cavernas/d08-lower-west-bridge-cave/mapa.png",((10,14,13,17),CANYON,27,(10,13),(14,17),25)),
  ("cavernas/d09-outdoor-classroom-cave/mapa.png",((13,17,17,21),CANYON,27,(13,17),(17,21),25)),
  ("cavernas/d10-waterfall-cave/mapa.png",((11,16,11,14),CANYON,27,(11,11),(16,14),24)),
  ("cavernas/d11-cliffside-cave/mapa.png",((11,16,12,15),CANYON,27,(11,12),(16,15),23)),
 )),
 (8085,"polar_biome",(
  ("cavernas/d12-north-mountain-cave/mapa.png",((9,14,17,21),POLAR,27,(9,17),(14,20),28)),
  ("cavernas/d13-east-mountain-cave/mapa.png",((9,14,19,22),POLAR,27,(9,19),(14,22),24)),
  ("cavernas/d14-polar-plaza-cave/mapa.png",((11,15,16,20),POLAR,27,(11,16),(15,20),25)),
  ("cavernas/d15-iceberg-cave/mapa.png",((7,11,15,20),POLAR,27,(7,15),(11,20),30)),
 )),
]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    append_sectors(a.base,a.archive,a.out,SITES,"kitakami-caves-and-hall-receipt.json",14,
                   "blueberry-caves-and-rooms-receipt.json","PALDEA_APPROVED_BLUEBERRY_CAVES_ROOMS_STATIC_OK")
