# A03j · Casa do jogador em Cabo Poco, 8027, dois andares selados

O spawn original é no **quarto, junto à mesa**, não na rua, no Centro de Los
Platos, na casa de Nemona ou em menu de inicial. O [início gravado de
Violet](https://www.youtube.com/watch?v=dLwBy9JLR0c&t=198s) permite acompanhar
quarto → escada → térreo → mãe na cozinha. As capturas do jogo em
[entrada/térreo](https://archives.bulbagarden.net/wiki/File:Player_House_Entryway_SV.png),
[cozinha](https://archives.bulbagarden.net/wiki/File:Player_House_Kitchen_SV.png)
e [fachada própria](https://archives.bulbagarden.net/wiki/File:Cabo_Poco_Player_house_SV.png)
distinguem as funções e o acesso. É uma transposição 2D original da orientação
local (escada à frente da entrada; sala e cozinha do outro lado do corredor),
não uma planta extraída nem reprodução das coordenadas/câmera 3D. A arte, a
escala e a geometria dos arquivos da referência não são copiadas.

A casa usa a reserva **existente** `paldea:sv:player_home` 8027, com estado
ainda `reference_only`; o gerador também confere o marco existente em 8000
(10,12), sem mudar o exterior ou a fachada de Nemona. O mapa candidato de
36×26 tem duas componentes: quarto **338** células e térreo **339** células.
Há 8 marcos de ida/volta. Os dois pontos de escada e a porta ficam sólidos e
não são transferências. Os móveis são abstrações com a paleta Kanto Museu
[autenticada antes em A04x](A04X_SAGUAO_ACADEMIA_SEM_EVENTOS.md). A CI usa o
recibo de passabilidade e testou serializar/desserializar o RXDATA em
memória; o teste opcional compara com a paleta extraída do FRLG autorizado.

Não registra spawn, owner regional, fallback, inventário, ator de mãe,
Skwovet, Clavell, ligação 8027↔8000, `MapInfos`, save ou instalação.
Para provar o nascimento real em Paldea, ainda é preciso provar escada e
porta nos dois sentidos, os pontos de retorno fora dos gatilhos e a
identidade da casa no índice compilado, depois montar um perfil de início
real com os guardas nativos intactos. Voltar ao Centro de Los Platos antes
da visita pularia eventos; o balcão não é fallback inicial. Não houve
derrota nem execução Windows. Este mapa acrescenta um **candidato numerado
de terreno** no ramo QA (13/88), não uma implantação; **2/20 fases** aceitas.
