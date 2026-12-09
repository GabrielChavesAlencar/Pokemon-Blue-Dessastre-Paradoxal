# Rota 2 de Kalos (Map5005) — estudo de tiles de Kanto

- [Pokémon X/Y: recorte da Avance Trail](https://bulbapedia.bulbagarden.net/wiki/File:Kalos_Route_2_XY.png): rio lateral, ponte no acesso sul, trilha e três manchas de relva. Referência para desenhar, sem importar pixels.
- [PokéClicker Wiki: Rota 2 de Kalos](https://wiki.pokeclicker.com/#!Routes/Kalos_Route_2): posição no mapa regional; não serve para medir tiles ou configurar encontros.
- [Guia de referências MapID](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/docs/mapid-referencias-visuais-pokeclicker/docs/MAPID_REFERENCIAS_VISUAIS_POKECLICKER.md).

A primeira versão usa 23×25 tiles e mantém as saídas existentes: Aquacorde pelo sul e Floresta de Santalune pelo norte. A água ocupa a lateral oeste e corta a entrada sul; a travessia usa uma ponte de pedra de três tiles de largura, na linguagem visual de Kanto/FRLG. A trilha passa por três áreas de grama, com passagem sem pisar na grama. A água permanece decorativa, sem liberar Surf neste desenho.

O candidato usa a paleta externa de Kanto já autenticada na montagem e uma cópia local da tabela de terreno só para este mapa. Não muda os dados dos dois eventos de passagem, nem o ID 5005, o registro geral, encontros, enredo ou outras rotas. As coordenadas exatas de X/Y não foram usadas para criar eventos novos; as duas saídas verificadas do MapID são preservadas.

## Aceite da fase de desenho

Montagem descartável: confirmar a terra firme nos quatro pontos de entrada/saída e testar ida e volta, a ausência de atalho sobre o rio, os 30 tiles de grama, as três camadas e a leitura de volta de Map5005 e Tilesets. A prévia renderizada fica na pasta descartável e nenhum recurso de terceiros é publicado pelo workflow.

Depois da fase de desenho, ainda é preciso montar os arquivos no candidato jogável e testar a travessia no jogo. Não confundir o verificador de mapa com um teste de câmera, transição e eventos no runtime.
