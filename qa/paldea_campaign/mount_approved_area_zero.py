"""Mount the approved Area Zero complexes on their reserved MapIDs."""
import argparse
from pathlib import Path
from mount_approved_sector_group import shade,stage_group

STATION12=((22,28,14,20),shade(132,165,(-13,-11),(2,4)),27,(22,14),(27,20),48)
SITES=[
 (8050,"zero_gate","Zero Gate",(
  ("exteriores/40-zero-gate-plato/mapa.png",
   ((23,32,23,33),{(180,179,164),(167,168,155),(175,176,167)},27,(23,23),(32,33),102)),
  ("interiores/21-zero-gate-interior/mapa.png",
   ((13,23,19,23),{(117,132,128),(155,166,163),(138,149,146),(154,165,162),(156,167,164),
                  (151,162,159),(159,170,167),(147,162,158)},27,(13,19),(23,23),27)),
 )),
 (8051,"area_zero_descent","Descida da Área Zero",(
  ("exteriores/41-grande-cratera-area-zero/mapa.png",
   ((38,51,50,57),{(180,178,154)},27,(38,50),(51,57),46)),
 )),
 (8052,"research_station_1","Estação de Pesquisa 1",(
  ("interiores/22-area-zero-estacao-de-pesquisa-1/mapa.png",STATION12),
 )),
 (8053,"research_station_2","Estação de Pesquisa 2",(
  ("interiores/23-area-zero-estacao-de-pesquisa-2/mapa.png",STATION12),
 )),
 (8054,"research_station_3","Estação de Pesquisa 3",(
  ("interiores/24-estacao-pesquisa-3/mapa.png",
   ((9,23,19,20),shade(112,135,(-13,-10),(-6,-3)),27,(9,19),(23,20),22)),
 )),
 (8055,"research_station_4","Estação de Pesquisa 4",(
  ("interiores/25-estacao-pesquisa-4/mapa.png",
   ((17,27,19,20),shade(76,106,(-20,-16),(-12,-8)),27,(17,19),(26,20),18)),
 )),
 (8056,"zero_lab","Laboratório Zero",(
  ("interiores/26-laboratorio-zero/mapa.png",
   ((15,22,21,25),{(39,49,57)},27,(16,21),(21,25),30)),
  ("interiores/27-camara-maquina-do-tempo/mapa.png",
   ((13,23,19,23),shade(52,70,(2,4),(-20,-15)),27,(13,19),(23,23),55)),
 )),
 (8057,"area_zero_underdepths","Profundezas da Área Zero",(
  ("cavernas/e05-profundezas-area-zero-base/mapa.png",
   ((17,29,31,38),{(114,143,161)},27,(17,31),(29,38),46)),
 )),
]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    stage_group(a.base,a.archive,a.out,SITES,"east-north-provinces-terrain-receipt.json",6,
                "area-zero-terrain-receipt.json","PALDEA_APPROVED_AREA_ZERO_STATIC_OK")
