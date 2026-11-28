# K06: Game Corner e primeira entrada Rocket

O lote vem depois de Erika e Cut. Esta etapa só confere a fonte original fixada. Não ativa o esconderijo, não escolhe IDs e não entrega Lift Key, elevador ou Silph Scope.

A referência de Celadon tem duas portas para o Game Corner e dois retornos correspondentes. A passagem secreta tem uma página condicional, uma batalha com o vigia e uma volta ao Game Corner. O relatório de fonte analisa os dois mapas e começa pelas seis transferências acima. O jogo não herda os scripts, textos nem switches numéricos da fonte.

No jogo integrado, validar a ida e a volta pelas portas, verificar que a entrada fica fechada antes da batalha e após uma derrota, permitir abertura só pelo fluxo local auditado e conferir se o estado persiste ao reabrir. Sem destino de entrada preparado e retorno seguro, não criar uma porta que pareça ativa. Os andares internos, elevador, Giovanni e Silph Scope ficam em outro lote. Preservar as outras regiões, o save, a Torre Pokémon e as portarias.

## Triagem sem reserva

A [prova de fonte anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46181232700) confirmou as seis transferências e os dois pontos-chave na fonte aprovada. O workflow atual não baixa a fonte uma segunda vez em outro job: reconstrói a revisão pública `2299b47c5` na montagem oficial em runner Windows, analisa a pasta de montagem antes de abrir o motor e verifica os candidatos 280/281 somente em leitura. Confere índice, arquivos, inventário, transferências tipadas, conexões PBS e contratos conhecidos. Não prova compilação nativa nem equivale ao teste de atualização do antecessor Android, não resolve scripts dinâmicos e não registra ocupação nem reserva.

São interiores com função direta de progressão (vigia e acesso Rocket), não casas decorativas. Antes de integrar, consultar o registro central na main e os PRs em paralelo, provar a compatibilidade com o antecessor Android exato e adicionar cada ocupação ao mesmo PR do mapa. Não estender o lote para interiores sem função.
