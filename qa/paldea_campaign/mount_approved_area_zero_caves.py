"""Append Area Zero chambers as sealed geometry on the existing region owners."""
import argparse
from pathlib import Path
from append_approved_sectors import append_sectors
from mount_approved_sector_group import shade

SITES=[
 (8051,"area_zero_descent",(
  ("cavernas/e01-cavidade-pequena-estacao-2/mapa.png",((23,28,8,12),shade(98,131,(-10,-10),(10,11)),27,(23,8),(28,12),30)),
  ("cavernas/e02-caverna-estacao-3-direita/mapa.png",((26,31,6,8),shade(74,103,(-20,-20),(-10,-10)),27,(27,6),(31,8),17)),
  ("cavernas/e03-caverna-suspensa-da-cascata/mapa.png",((30,37,9,13),shade(85,123,(-24,-24),(-10,-10)),27,(30,9),(37,13),33)),
  ("cavernas/e04-caverna-gramada-e-simbolos/mapa.png",((21,28,17,22),shade(95,133,(-35,-35),(40,40)),27,(21,17),(26,21),29)),
 )),
 (8057,"area_zero_underdepths",(
  ("cavernas/e06-arquivo-e-passagem-glimmora/mapa.png",((11,19,22,27),shade(70,94,(-24,-24),(-32,-32)),27,(11,22),(19,24),32)),
  ("cavernas/e07-galeria-alta-do-noivern/mapa.png",((10,17,38,43),shade(105,130,(-28,-25),(-25,-19)),27,(11,38),(17,43),47)),
  ("cavernas/e08-desvio-paradox-underdepths/mapa.png",((8,13,31,36),shade(70,94,(-24,-24),(-32,-32)),27,(9,34),(13,32),20)),
  ("cavernas/e09-espiral-lago-e-arvore-cristal/mapa.png",((36,44,40,44),shade(101,132,(-29,-29),(-24,-24)),27,(36,43),(44,44),20)),
  ("cavernas/e10-camara-de-terapagos/mapa.png",((28,41,26,30),shade(120,143,(-33,-33),(-20,-16)),27,(28,27),(41,30),67)),
  ("cavernas/e11-fenda-oculta-de-garchomp/mapa.png",((41,46,17,22),shade(100,125,(-36,-28),(-25,-24)),27,(41,17),(46,22),16)),
  ("cavernas/e12-camara-de-recompensas-oculta/mapa.png",((26,30,24,27),shade(125,154,(-33,-30),(-19,-14)),27,(26,24),(30,27),20)),
 )),
]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    append_sectors(a.base,a.archive,a.out,SITES,"blueberry-caves-and-rooms-receipt.json",18,
                   "area-zero-caves-receipt.json","PALDEA_APPROVED_AREA_ZERO_CAVES_STATIC_OK")
