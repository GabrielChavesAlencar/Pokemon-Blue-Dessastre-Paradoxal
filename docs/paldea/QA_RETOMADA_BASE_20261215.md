# Paldea base: retomada da campanha em QA

Este ramo parte de `64d726b74dec5e925a965def5b433c2114956f21`. Não altera a main, o instalador principal, a instalação do JoiPlay ou saves pessoais. Programação primeiro; rastros de Game.exe existentes no relatório anterior continuam históricos, e não foram reexecutados nesta rodada.

| Incremento | Verificação no ramo | Limite |
| --- | --- | --- |
| Lote de 12 províncias | [Pré-validação e pacote](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49584077850) | Sem Game.exe para esse lote; não somar às 60 artes com terreno testado. |
| Klawf: segunda luta | A rotina de QA agora confirma a seleção nativa de alvo na luta 2 contra 1. Confere que Klawf é o alvo vivo e aguarda o retorno real do menu, sem forçar resultado. A primeira fase individual não abria esse menu. | Sintaxe verificada; falta repetição nativa depois de terminar a programação. O Dash segue fora do movimento ativo. |
| Cascarrafa: Kofu | Depois do leilão de Porto Marinada, a recepcionista externa leva à recepção aprovada, depois à quadra. Inclui Veluza Lv. 29, Wugtrio Lv. 29 e Crabominable Lv. 30 com Tera Água, derrota com nova tentativa, insígnia regional única e MT022/Chilling Water recuperável se a Bolsa estiver cheia. | A ligação à rede maior de Paldea pela saída de Cortondo/Oeste 1 ainda falta. Sprites do ginásio são provisórios de QA. |
| Sul 3 ↔ Artazon | Dois portais acionáveis em trechos secos das artes aprovadas; 66 células de colisão. Exige a apresentação da Caça ao Tesouro, mas não vitória sobre Klawf ou Katy. | Sem partida contínua no motor nesta rodada. Não cria novos encontros na estrada (trabalho separado). |
| Artazon: prova e Brassius | Inscrição, dez Sunflora físicos, retorno à recepção, três batalhas com repetição permitida, Petilil Lv. 16/Smoliv Lv. 16/Sudowoodo Lv. 17 com Tera Planta, retorno da quadra, insígnia e MT020/Trailblaze não duplicáveis. | A busca é adaptação 2D com ledger e não anima seguidores; líder usa sprite provisório de QA. |

[Preflight dos novos eventos e colisões](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49587281418) (commit `e06ab40b3e04b12d098f2d97a3b8a7e318547643`; artefato `16903435444`). Valida pré-requisitos, exclusividade das recompensas, alterações restritas aos donos e compilação dos eventos. Não é teste de batalha no motor, renderização em Windows ou teste no Android.

Próximo lote: fechar o trajeto original de Cortondo para Oeste 1 e Cascarrafa, completar os cinco ginásios restantes, Titãs e Equipe Star, ligar os três desfechos à Área Zero, validar Scarlet/Violet e somente então gerar os dois pacotes com saves descartáveis. A sequência de referência em [captura de jogo Scarlet](https://www.youtube.com/watch?v=rkPoOZ5oYZU&t=17102s) começa em Cortondo. O pacote compartilhado deve aplicar só arquivos regionais de Paldea/IDs 8xxx e acrescentar entradas nas tabelas comuns sem substituir dados de outras regiões.
