"""Stage the final base-game artwork checklist without releasing routes or story events."""
import argparse
from pathlib import Path
from append_approved_sectors import append_sectors
from mount_approved_sector_group import shade,stage_group

HERBA=shade(59,109,(0,7),(5,14))
BROWN=shade(94,145,(20,30),(24,39))
OCHRE=shade(76,127,(15,23),(17,30))
SAND=shade(91,149,(7,17),(27,47))
STONE=shade(84,140,(0,11),(19,33))

SITES=[
 (8009,"medali",(
  ("interiores/17-paldea-17-treasure-eatery/restaurante.png",((15,17,14,17),{(107,90,73)},27,(15,14),(17,17),10)),
  ("interiores/17-paldea-17-treasure-eatery/arena.png",((30,35,15,18),shade(75,97,(-39,-34),(38,44)),27,(30,15),(35,18),22)),
 )),
 (8014,"province_03",(
  ("cavernas/a05-herba-doce-klawf/mapa.png",((10,17,14,18),HERBA,27,(12,15),(17,18),40)),
  ("cavernas/b02-sul3-tunel-de-campo/mapa.png",((19,22,7,9),shade(104,162,(29,39),(30,51)),27,(19,7),(21,7),5)),
 )),
 (8015,"province_04",(
  ("cavernas/b01-sul4-oeste1-gible/mapa.png",((16,20,13,15),shade(96,148,(8,18),(29,47)),27,(16,13),(19,15),9)),
 )),
 (8017,"province_06",(
  ("cavernas/b03-sul6-hawlucha/mapa.png",((19,24,9,12),shade(72,125,(-13,-1),(18,29)),27,(19,9),(24,12),24)),
 )),
 (8018,"province_07",(
  ("cavernas/a06-herba-amarga-bombirdier/mapa.png",((10,17,14,18),HERBA,27,(12,15),(17,18),40)),
 )),
 (8023,"province_12",(
  ("cavernas/a07-herba-salgada-orthworm/mapa.png",((10,17,14,18),HERBA,27,(12,15),(17,18),40)),
  ("cavernas/b04-leste1-leste3-transito/mapa.png",((27,31,7,11),BROWN,27,(29,8),(31,11),19)),
  ("cavernas/b05-leste3-pyroar/mapa.png",((11,16,8,12),BROWN,27,(12,9),(16,11),25)),
  ("cavernas/b06-leste3-espeon/mapa.png",((20,24,8,11),OCHRE,27,(20,9),(24,11),20)),
  ("cavernas/b07-leste3-galeria-rio/mapa.png",((18,24,7,10),OCHRE,27,(18,8),(24,10),27)),
  ("cavernas/b08-leste3-ortworm-tm029/mapa.png",((18,24,10,13),SAND,27,(18,10),(24,12),18)),
  ("cavernas/b09-leste3-monte-rio/mapa.png",((17,22,7,10),SAND,27,(18,8),(22,10),23)),
  ("cavernas/b10-leste3-pedreira-centro-norte/mapa.png",((8,12,8,11),SAND,27,(8,9),(12,11),18)),
  ("cavernas/b17-leste3-pedreira-sudoeste/mapa.png",((13,17,8,10),shade(91,150,(24,32),(27,43)),27,(14,9),(13,8),5)),
 )),
 (8024,"province_13",(
  ("cavernas/b15-norte1-tres-tms/mapa.png",((12,19,9,12),STONE,27,(13,10),(19,12),32)),
 )),
 (8026,"province_15",(
  ("cavernas/b11-glaseado-norte3-tm170/mapa.png",((26,30,9,12),shade(85,139,(0,10),(18,32)),27,(27,9),(30,12),18)),
 )),
 (8036,"casseroya_lake",(
  ("cavernas/a09-herba-picante-casseroya/mapa.png",((10,17,14,18),HERBA,27,(12,15),(17,18),40)),
  ("cavernas/b16-casseroya-glaseado/mapa.png",((12,16,13,15),STONE,27,(13,14),(16,15),15)),
 )),
 (8040,"glaseado_mountain",(
  ("cavernas/b12-glaseado-tm083/mapa.png",((6,10,7,9),shade(57,99,(-3,5),(13,21)),27,(7,7),(10,9),14)),
  ("cavernas/b13-glaseado-tm081/mapa.png",((9,14,7,10),shade(94,146,(-17,-2),(14,22)),27,(9,8),(14,10),17)),
  ("cavernas/b14-glaseado-tm158/mapa.png",((7,11,7,9),shade(55,100,(-3,5),(13,22)),27,(8,7),(11,9),15)),
 )),
]
LIGHTHOUSE=[(8030,"initial_lighthouse","Laboratório do farol",(
  ("interiores/20-farol-poco-path-laboratorio/mapa.png",((9,14,16,19),shade(80,99,(-19,-19),(-7,-7)),27,(9,16),(14,19),24)),
))]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--lighthouse",action="store_true")
    a=p.parse_args()
    if a.lighthouse:
        stage_group(a.base,a.archive,a.out,LIGHTHOUSE,"provincial-caves-and-eatery-receipt.json",22,
                    "lighthouse-lab-receipt.json","PALDEA_APPROVED_LIGHTHOUSE_LAB_STATIC_OK")
    else:
        append_sectors(a.base,a.archive,a.out,SITES,"area-zero-caves-receipt.json",11,
                       "provincial-caves-and-eatery-receipt.json","PALDEA_APPROVED_PROVINCIAL_CAVES_EATERY_STATIC_OK")
