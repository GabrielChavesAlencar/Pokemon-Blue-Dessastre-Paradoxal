# Reservas das salas da Academia Blueberry

| MapID | Chave do proprietário | Arte aprovada |
|---|---|---|
| 8088 | paldea:sv:blueberry_league_club | I29, 32×22 |
| 8089 | paldea:sv:blueberry_dormitory | I30, 22×16 |
| 8090 | paldea:sv:blueberry_cafeteria | I31, 36×23 |
| 8091 | paldea:sv:blueberry_classroom_1_4 | I32, 32×21 |

Fonte das artes: `e0634cace8f5f201a2d0552fda00ac2b610820cf`. Faixa `8081–8087` preservada; a Caverna Chargestone continua em 8087. Nenhum mapa passa ao estado ocupado no instalador.

Verificação anterior à reserva: árvores completas que não listavam Map8088–Map8091.rxdata, e registro de IDs e quarentena sem as quatro colisões (blob `0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11` nas fontes principais).

| Fonte | Snapshot |
|---|---|
| main | f78be1bce7665c6f54378b069742817769b25baf |
| campanha aprovada | 64d726b74dec5e925a965def5b433c2114956f21 |
| DLC | d206440ccc339633a0d8f92c6c62c6a9304f63b6 |
| POCO Kanto v6 | dd189222d8495457a0a7b667a89eac5fcce8792e |
| campanha base | 47a3a1be3d18848f9b1ac62a3cecc4f68766b638 |
| províncias | 4fc62fa6462de5478d65335b76f3599ba48120c3 |
| Android QA | da66aea0ea72e594ebdcd1a7b0dba73321a02499 |
| encontros | 84ef38d40e815ec589b070382162937479710336 |

O montador valida também o registro, o MapInfos nativo da base extraída, os corpos MapID presentes e o catálogo raster composto. Primeira etapa: arte aprovada e colisões interiores em QA, sem instalar, abrir portas ou validar em jogo.
