# A04e: Mesagoza, portões e fachada fechados

Mapa original **54 × 44** do projeto, no ID reservado `8002`, titular
Paldea. Mantém a topologia de Scarlet/Violet e reinterpreta a cidade
com a paleta Kanto **Outside**, sem importar outro mapa, imagem, cargo
de NPC ou interior de casa. Mesagoza é a cidade central da região e
abriga a academia; Scarlet e Violet têm nomes e outros detalhes de
escola diferentes ([comunicado oficial](https://press.pokemon.com/pt-BR/NEW-DETAILS-REVEALED-FOR-POKEMON-SCARLET-AND-POKEMON-VIOLET-INCLUDING-)).
O primeiro recorte usa uma fachada neutra: ainda não implementa
bandeiras, emblemas, uniformes ou diferença de escolas por versão.

O [guia do recorte urbano](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_3)
ancora a praça, a escadaria larga ao norte e os três portões. A
[visão oficial do caminho ao sul](https://www.pokemon.com/uk/features/reminisce-on-pokemon-scarlet-and-violet-with-the-pokemon-tcg)
mostra a chegada desde Los Platos e a presença do portão; os recursos
são para referência visual, não distribuídos. A cidade tem dois
passeios laterais, praça pavimentada central, seis lances de degraus
em largura 5, platô superior e fachada fechada. Não é a cidade 3D
completa: lojas, cenas, academia interna, encontros e respawn não
foram ligados.

| Aproximação | Piso → cap | Vizinho declarado, não montado |
| --- | --- | --- |
| Sul | (26,42) → (26,43) | Área Sul 1, `8012` |
| Oeste | (1,26) → (0,26) | Área Sul 2, `8013` |
| Leste | (52,26) → (53,26) | Área Sul 3, `8014` |
| Academia | (26,9) → (26,8) | Academia, `8031` |

O audit confere as cinco identidades já reservadas, mantém o índice
original e produz apenas um candidato RXDATA em memória. No arquivo
FRLG autorizado, a paleta real deu **1.887 células caminháveis**;
confirmados os **30 tiles de escadaria**, nenhum vazamento pelo
perímetro e nenhum caminho lateral da praça para a academia que
contorne as escadas. SHA-256 do RXDATA de origem:
`b2c7b134a8134ddbd0f5ab7bc25982633b4e76c1571b573e0256d4b864ad7c34`.
Permanece pendente validar o chão em Game.exe, ligar os dois pontos
exatos do portão sul e montar as portas laterais e serviços.
A primeira rodada Windows encontrou uma sobreposição decorativa
passável em cima do cap da academia. A arte passável foi removida desse
cap; o telhado da mesma fachada usa os tiles sólidos equivalentes, e o
audit agora confere a camada mais alta para não esconder outra passagem.
Nenhum portão, coordenada, serviço ou escadaria externa mudou. A04 não
foi promovida.
