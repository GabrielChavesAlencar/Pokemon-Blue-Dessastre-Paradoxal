# Striaton e Dreamyard: rascunho autoral sem montagem

Trabalho independente enquanto o aceite de UN01 está pendente. As plantas são próprias, feitas com a mesma paleta Blue da Rota 2, e não reproduzem mapa do cartucho nem usam o mapa de Beatha. O desenho é uma referência, não UN03 aberta.

| Encaixe | Primeira soleira / chegada | Segunda soleira / chegada |
|---|---|---|
| Rota 2 norte ↔ Striaton sul | Rota 2 (12,0) / (12,1) | Striaton (12,27) / (12,26) |
| Striaton leste ↔ Dreamyard oeste | Striaton (35,10) / (34,10) | Dreamyard (0,12) / (1,12) |

Cada soleira é vizinha de uma chegada interna sem gatilho, e os caminhos têm ida e volta na análise em fonte. O desenho da Rota 2 com o encaixe norte é feito sobre uma cópia; o norte continua fechado no perfil descartável já validado. O ginásio tem só um volume indicativo sem entrada ou interior. Não há NPC, treinador, encontros, item, C-Gear, passagem nativa ou montagem. 4066, 4018 e 4067 continuam apenas referências. O workflow empacota somente três desenhos SVG e um relatório JSON, sem dados do jogo.

Para uma rodada além do rascunho: revisar as duas plantas, conferir colisões reais e só então testar montagem em perfil descartável se o gate de fontes permitir. Preparar em separado o comportamento BW1 do rival, dos líderes, do inicial e do Cut; não criar uma casa sem função.

[Workflow 47427330932](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47427330932), tentativa 1, job 145371174149, revisão `4fbe78a3f459480cec67ebf68c8acc9d5c42738f`: `UNOVA_UN03_STRIATON_DREAMYARD_PREVIEW_SOURCE_ONLY`, 97 testes Python. Modelos de Rota 2 (32×34), Striaton (36×28) e Dreamyard (34×24) com 38, 38 e 25 passos de caminho analítico e retorno. Nenhum teste de motor. [Prévias SVG](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47427330932/artifacts/15892345138). Próximo recorte autorizado: conferir passabilidade com os tiles do piloto somente em memória, sem alterar o mapa real, e preparar critérios de progressão em separado sem eventos ativos.

## Colisões da paleta Blue em fonte

[Workflow 47432204666](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47432204666), tentativa 1, job 145388107336, revisão `110544938000a913abeea0f5cd2c8c5168607d9c`: `UNOVA_UN03_STRIATON_DREAMYARD_NATIVE_PALETTE_SOURCE_ONLY`, 102 testes Python. As quatro propostas direcionais, duas por par, passaram com a tabela de colisão gerada pela mesma receita `BlueLab_UnovaOpening` do piloto. As distâncias foram 38 passos na prévia da Rota 2, 38 em Striaton e 25 em Dreamyard. Foram rejeitadas chegada bloqueada, borda extra aberta e alterações indevidas nas regras da paleta. A silhueta do ginásio segue fechada. Nenhum MapInfos ou evento foi gerado; o norte da Rota 2 existente permanece fechado e não houve execução no Game.exe. Próxima preparação em fonte: cruzar regras de ginásio, Cut, Dreamyard e C-Gear, sem instalar eventos.
