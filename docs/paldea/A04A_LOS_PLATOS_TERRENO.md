# A04a: terreno fechado de Los Platos

Mapa autoral 38×30 no slot já reservado 8001 (`paldea:sv:los_platos`),
separado da campanha, dos saves e do instalador. Prossegue em paralelo
enquanto os assets e a chegada baixa de A03 estão pendentes.

A [referência do local](https://bulbapedia.bulbagarden.net/wiki/Los_Platos)
situa o único Centro aberto a leste, com o carrinho de sorvete logo a
oeste, e indica a margem do lago. A [rota no jogo lançado](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#Road_to_Mesagoza)
mostra duas saídas, oeste e norte, que convergem somente depois em frente
a Mesagoza. O [atlas PD05](../PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md)
orienta jardim, desnível sul, praça e clínica aberta. O centro a leste,
os três pontos de atendimento, a banca a oeste e o lago são desenhados
como marcos reconhecíveis. Nenhum interior de NPC sem função foi criado.

| Ponta fechada | Aproximação | Continuação conceitual |
| --- | --- | --- |
| Sul | (15,28) | Área Sul 1, rumo a Poco Path |
| Oeste | (1,15) | Área Sul 1, estrada oeste para Mesagoza |
| Norte | (21,1) | Área Sul 1, estrada norte para Mesagoza |

Não é um atalho direto a Mesagoza. O futuro terreno de Área Sul 1 tem
o slot reservado 8012, porém não foi montado ou alterado. Sem cura,
loja, fabricação de MTs, item, evento, warp ou acesso ao lago neste lote.

A [planta original](../../qa/mapid_lab/paldea_los_platos_layout.json)
utiliza somente o `Outside` de Kanto, conferindo hash de arte, autotile
e tabelas reais. Prova estática com a paleta exata: 803 células em ida
e volta e as três bordas negativas, 221 registros originais intactos,
Map8001 `f857d45c5f651695c726df7014827842b3bf98d1887741bbc1d9d14bd877b8d0`
(no slot de paleta fonte). Nenhum arquivo do jogo foi publicado.
Precisa de prova no Game.exe e do corredor A04 real. **A04 segue aberta**.
