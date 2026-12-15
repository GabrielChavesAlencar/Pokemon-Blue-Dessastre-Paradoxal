# Hisui — interiores e cavernas Kanto v02

Aprovados visualmente por Gabriel em 15/12/2026 às 12:12 BRT: **32 ambientes, 36 plantas** ao separar os cinco pavimentos de Snowpoint Temple. Não há MapIDs, portas funcionais, instalação, teste no motor ou alteração fora da documentação neste commit.

| Planta | Grade (tile nativo de 32 px) | PNG | Matriz |
|---|---:|---|---:|
| I01 | 20 × 15 | [PNG](./I01.png) | [RLE](./I01.json) |
| I02 | 37 × 28 | [PNG](./I02.png) | [RLE](./I02.json) |
| I03 | 37 × 28 | [PNG](./I03.png) | [RLE](./I03.json) |
| I04 | 37 × 28 | [PNG](./I04.png) | [RLE](./I04.json) |
| I05 | 37 × 28 | [PNG](./I05.png) | [RLE](./I05.json) |
| I06 | 19 × 15 | [PNG](./I06.png) | [RLE](./I06.json) |
| I07 | 14 × 13 | [PNG](./I07.png) | [RLE](./I07.json) |
| I08 | 17 × 15 | [PNG](./I08.png) | [RLE](./I08.json) |
| I09 | 17 × 15 | [PNG](./I09.png) | [RLE](./I09.json) |
| I10 | 18 × 16 | [PNG](./I10.png) | [RLE](./I10.json) |
| I11 | 18 × 17 | [PNG](./I11.png) | [RLE](./I11.json) |
| I12 | 16 × 14 | [PNG](./I12.png) | [RLE](./I12.json) |
| I13 | 16 × 14 | [PNG](./I13.png) | [RLE](./I13.json) |
| I14-1F | 30 × 22 | [PNG](./I14-1F.png) | [RLE](./I14-1F.json) |
| I14-2F | 28 × 22 | [PNG](./I14-2F.png) | [RLE](./I14-2F.json) |
| I14-3F | 32 × 24 | [PNG](./I14-3F.png) | [RLE](./I14-3F.json) |
| I14-4F | 36 × 28 | [PNG](./I14-4F.png) | [RLE](./I14-4F.json) |
| I14-B1F | 24 × 25 | [PNG](./I14-B1F.png) | [RLE](./I14-B1F.json) |
| I15 | 39 × 49 | [PNG](./I15.png) | [RLE](./I15.json) |
| I16 | 33 × 34 | [PNG](./I16.png) | [RLE](./I16.json) |
| I17 | 40 × 33 | [PNG](./I17.png) | [RLE](./I17.json) |
| I18 | 35 × 34 | [PNG](./I18.png) | [RLE](./I18.json) |
| I19 | 33 × 37 | [PNG](./I19.png) | [RLE](./I19.json) |
| I20 | 34 × 32 | [PNG](./I20.png) | [RLE](./I20.json) |
| I21 | 36 × 35 | [PNG](./I21.png) | [RLE](./I21.json) |
| I22 | 39 × 38 | [PNG](./I22.png) | [RLE](./I22.json) |
| I23 | 44 × 34 | [PNG](./I23.png) | [RLE](./I23.json) |
| I24 | 42 × 31 | [PNG](./I24.png) | [RLE](./I24.json) |
| I25 | 35 × 26 | [PNG](./I25.png) | [RLE](./I25.json) |
| I26 | 22 × 24 | [PNG](./I26.png) | [RLE](./I26.json) |
| I27 | 44 × 31 | [PNG](./I27.png) | [RLE](./I27.json) |
| I28 | 33 × 26 | [PNG](./I28.png) | [RLE](./I28.json) |
| I29 | 34 × 26 | [PNG](./I29.png) | [RLE](./I29.json) |
| I30 | 46 × 34 | [PNG](./I30.png) | [RLE](./I30.json) |
| I31 | 26 × 23 | [PNG](./I31.png) | [RLE](./I31.json) |
| I32 | 34 × 29 | [PNG](./I32.png) | [RLE](./I32.json) |

[Catálogo e fontes](../CATALOGO_INTERIORES.md) · [exteriores aprovados](../exteriores-kanto-v02/README.md) · [manifesto de hashes](./manifest.json).

As matrizes em `layers_rle` têm três camadas, em ordem base, parede e objeto. Os pares são `[tile_id, quantidade]`, por linha; zero é transparente. IDs de folhas Kanto a partir de 384, oito colunas, tiles de 32 × 32 px. A água especial 48 é composta de quadrantes 27, 28, 33 e 34 do Sea.png autenticado na documentação exterior. Os PNGs no diretório preservam o conteúdo em pixels das prévias aprovadas; não incluem capturas do jogo original nem folhas dos tiles. A escala e a topologia 3D → 2D permanecem aproximações documentadas por planta.
