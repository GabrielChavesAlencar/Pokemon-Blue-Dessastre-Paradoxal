# Kalos: protótipo de circulação do corredor inicial

[Grids do protótipo](KA02_CORREDOR_PROTOTIPO.json), derivados do [desenho do corredor](KA02_PREPARACAO_CORREDOR_SEM_MAPIDS.md). São 11 áreas simbólicas e dez ligações de ida e volta. O protótipo é de documentação/QA, não um conjunto de mapas do jogo. Não usa MapIDs nem modifica saves, instaladores ou outras regiões.

- Cada linha é uma fileira de tiles conceituais. `#` é bloqueio, `.` é circulação e letras marcam conectores. Coordenadas locais `[x, y]` começam no canto superior esquerdo.
- `trigger` é o ponto de saída da área atual. A chegada na outra área usa o `standing` do conector inverso, fora do gatilho. `optional_milestone` é um espaço para um marco futuro, não um evento implementado.
- No quarto, `new_game_spawn` indica o início simbólico do jogo, distinto do ponto de chegada da escada. O teste exige um caminho do início até a escada.
- Aquacorde reserva espaço para o encontro e a praça; a floresta separa a trilha principal das derivações. Centro e Ginásio têm entradas distintas em Santalune. Casas de NPC sem função ficam como fachadas, sem interiores. Não há saídas ativadas para R04 nem R22.
- Para produzir os mapas, usar as [referências do atlas](../KALOS_KD05_ATLAS_VISUAL_E_TILES_KANTO.md), com o traçado de Kalos e os tiles já usados em Kanto. Estes grids não representam escala final, arte, colisão do motor ou eventos de roteiro.

Na raiz do repositório: `python -m unittest discover -s tests -p test_kalos_symbolic_corridor.py`. O teste valida as ligações recíprocas, os pontos de chegada e a circulação de cada área sem atravessar outro gatilho. Antes de integrar, ainda faltam a compatibilidade com saves e regiões existentes, o registro central de IDs e as verificações no jogo descritas no [roteiro de aceitação](KA02_PREPARACAO_CORREDOR_SEM_MAPIDS.md). Este protótipo não conclui KA02 nem aumenta as barras de progresso jogável.
