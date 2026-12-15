# Hisui — exteriores Kanto v02 aprovados

Aprovados visualmente por Gabriel em 15/12/2026 às 12:03 BRT. São sete imagens nativas, 105 pontos de revisão; não são 105 MapIDs. Nenhuma montagem, transferência, alteração na main ou teste no motor. Escala de adaptação: 4,25 px da referência normalizada por tile, uniforme nos dois eixos; cada tile mede 32 × 32 px nativos. A escala física do 3D não foi inferida.

| Zona | Grade | Pontos | Arte | Matriz |
|---|---:|---:|---|---|
| alab | 128 × 112 | 15 | [PNG](./alab-native.png) | [RLE](./alab-matrix.rle.json) |
| cobalt | 124 × 109 | 21 | [PNG](./cobalt-native.png) | [RLE](./cobalt-matrix.rle.json) |
| coronet | 128 × 112 | 19 | [PNG](./coronet-native.png) | [RLE](./coronet-matrix.rle.json) |
| jubi | 128 × 135 | 12 | [PNG](./jubi-native.png) | [RLE](./jubi-matrix.rle.json) |
| mire | 126 × 112 | 18 | [PNG](./mire-native.png) | [RLE](./mire-matrix.rle.json) |
| obs | 127 × 112 | 19 | [PNG](./obs-native.png) | [RLE](./obs-matrix.rle.json) |
| retreat | 180 × 180 | 1 | [PNG](./retreat-native.png) | [RLE](./retreat-matrix.rle.json) |

## Reproduzir

`layers_rle` tem três camadas em ordem chão, decoração, objetos. Cada par é `[tile_id, quantidade consecutiva]` na ordem por linhas. `0` é transparente; `48` é a água de Sea.png composta dos quadrantes 27, 28, 33 e 34 numa folha de seis colunas de 16 px. IDs >= 384 são tiles 32 px da Outside.png em oito colunas. SHA-256 das folhas: Outside `269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650`, Sea `abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0`. Os PNGs foram compactados sem alterar os pixels. O manifesto registra os hashes das versões arquivadas. A planta aprovável anterior de Prelude Beach v01 continua como histórico.

Mapas de referência: [MewMaps](https://www.mewmaps.org/legends-arceus) e [Gamepedia (Ancient Retreat)](https://gamepedia.jp/pokemon-legends-arceus/maps/8037). Tiles: [TheTinfoilTemplar / Essentials FRLG](https://eeveeexpo.com/resources/1797/). Nenhuma folha da fonte ou captura comparativa se inclui no GitHub.
