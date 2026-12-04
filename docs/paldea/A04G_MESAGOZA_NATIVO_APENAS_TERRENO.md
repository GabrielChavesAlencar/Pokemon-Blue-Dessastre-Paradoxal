# A04g: prova Windows do terreno de Mesagoza

O [workflow](../../.github/workflows/mapid-lab-paldea-mesagoza-native.yml)
passou no Windows da rodada [47325912925](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47325912925),
job `145016895264`, com marcador
`MAPID_PALDEA_A04G_MESAGOZA_NATIVE_STAIRS_FOUR_CAPS_OK mesagoza_city:172:4`.
O artefato `15836953362` contém só o recibo.
O mapa é o [mesmo recorte A04e](A04E_MESAGOZA_PORTOES_E_ACADEMIA_FECHADOS.md)
de Mesagoza, ID 8002, sem mudar cenários ou serviços. A prova monta
somente a cidade, em uma cópia descartável. Nenhuma província, rota,
academia interna ou save do jogador está presente.

O roteiro da paleta original Kanto parte de (26,42), recusa o portão
sul, passa pela praça e pelos passeios laterais, recusa os portões
oeste e leste, sobe a escadaria inteira e recusa a porta da academia.
Desce a escadaria e volta ao piso inicial. Cada passo tem posição
esperada, usa colisão e passos comuns do motor e não pode acionar
evento. Resultado confirmado: **172 passos**, **4 caps fechados**, subida e
descida da mesma escada, nenhum teleporte ou serviço. Não existe
batalha com Nemona neste recorte.

Os 385 mapas anteriores são compilados antes da montagem. Depois,
as impressões digitais verificam a base (mapas, índice, grafo e
paleta), o mapa acrescentado e a ausência de saves. A prova
estática com o arquivo oficial FRLG confirmou os mesmos índices de
itinerário e colisão na paleta original e no slot 26 simulado:
`9b8dbac04c48515f66192c96a2e981a933f2c3e72a023ecba43741f04ee6b829`.
A [primeira rodada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47325196017)
encontrou uma camada decorativa passável sobre o bloqueio da academia.
O ajuste removeu essa sobreposição e tornou sólido o telhado da mesma
fachada; a rota e os outros três limites não mudaram. A nova prova
confirmou o bloqueio fisicamente. O marco A04 continua aberto para
viagem, serviços, a cena de entrada e a academia interna.
