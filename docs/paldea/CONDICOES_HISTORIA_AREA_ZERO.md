# Área Zero: condições de história em QA

A [Nintendo](https://www.nintendo.com/us/store/products/pokemon-scarlet-switch/) apresenta as três histórias de Paldea como caminhos paralelos. A batalha final de cada caminho deve ser concluída: Nemona depois da Liga, Arven depois dos Titãs e Penny depois da Equipe Star. Só então abre a descida à Área Zero. As rotas originais podem ser conferidas nas gravações de [Scarlet](https://www.youtube.com/watch?v=lHdoYL3ibAU) e [Violet](https://www.youtube.com/watch?v=xtkWW49MMhA).

A regra em `qa/paldea_campaign/paldea_area_zero_story_gate.rb` exige os três finais, as quatro estações antes do laboratório e as duas lutas finais da versão. Scarlet distingue Sada e Koraidon; Violet distingue Turo e Miraidon. Nenhuma batalha isolada, vitória contra o professor da versão errada ou captura fora do evento pode liberar os créditos.

Esta entrega não monta cenas, não registra vitória em save, não abre o portal e não liga estações, laboratório ou créditos ao jogo. O módulo é somente leitura. O roteiro e as animações do Game.exe devem comprovar os eventos reais antes da integração. A liberação de Blueberry segue [a regra separada de DLC](CONDICOES_HISTORIA_DLC.md), que também exige o fim de Kitakami.
