# A04b: terreno fechado da Área Sul 1, Paldea

A Área Sul 1 autoral ocupa somente o ID já reservado **8012**
(`paldea:sv:province_01`), em uma planta 58×52 com tiles originais de
Kanto. Não é a campanha, um patch ou uma cópia de um mapa importado.

A [referência do local](https://bulbapedia.bulbagarden.net/wiki/South_Province_(Area_One))
ancora o vale em volta de Los Platos, rio entre Poco Path e Los Platos,
lagos a leste, o santuário no extremo sudeste e o Centro antes do
portão sul de Mesagoza. O [percurso do jogo lançado](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#Road_to_Mesagoza)
distingue as estradas oeste/norte de Los Platos, que se unem só
diante de Mesagoza. O [atlas PD05](../PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md)
fornece as vistas. As posições abaixo são uma adaptação 2D para o Blue,
não coordenadas exportadas do jogo.

| Abordagem no terreno de QA | Ponto | Comportamento atual |
| --- | --- | --- |
| Poco Path | (28,50) | Cap sul fechado. |
| Rio | (28,43) → (28,39) | Somente a ponte de 9 tiles cruza o rio a pé; margens seguras e sem nado. |
| Los Platos, lado baixo | (28,30) | Cap fechado; o setor sul não chega ao setor norte pelo mapa. |
| Los Platos, estrada oeste | (16,27) | Diferente da estrada norte, permanece fechada. |
| Los Platos, estrada norte | (36,27) | Diferente da estrada oeste, permanece fechada. Os dois caminhos superiores convergem em (28,9). |
| Centro sul de Mesagoza | (40,8) | Só fachada aberta e espaço diante do portão; nenhum serviço/gatilho. |
| Portão sul de Mesagoza | (28,1) | Cap norte fechado, sem ligação direta desde Poco Path. |
| Selo Grasswither | (50,47) | Marco opcional sudeste, fechado; sem estaca, encontro, acesso ou nova reserva. |

A barreira entre setores é uma contenção explícita desta prévia,
não afirma que no mundo aberto original sempre exista uma parede
intransponível. Quando houver composição, o único caminho inicial
proposto é passar pelas pontas corretas de Los Platos. Não imitar
mundo aberto com um teleporte direto.

A prova estática com os bytes reais da paleta Kanto deixou **873** células
na metade sul e **1.345** na norte, sem encontro entre elas; os seis caps
continuaram fechados. Remover a ponte torna a margem norte do rio
inalcançável a partir de Poco Path. Os testes também recusam cortar a
barreira de Los Platos ou inventar uma segunda travessia de água.
Os 221 registros do índice da fonte não mudaram. SHA-256 do Map8012
no slot da paleta fonte: `4193f2da006d8e75637568c2b47090e5fe70c9e2523afe86dd059dc29fcf8fd0`.

Não foram executados Game.exe, NPC, serviço, save, publicação ou integração.
A03 e A04 continuam abertas. A próxima prova do corredor deve manter
as três chegadas distintas de [Los Platos](A04A_LOS_PLATOS_TERRENO.md).
