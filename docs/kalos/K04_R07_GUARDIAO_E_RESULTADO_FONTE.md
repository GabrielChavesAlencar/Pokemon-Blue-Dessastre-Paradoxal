# K04 · Guardião da ponte e desfecho de Snorlax na Rota 7

O [gerador da Rota 7](../../scripts/regions/kalos_route_seven.py) usa o guardião **501**, tile **(6,9)**, na bifurcação da Rota 7 Leste (**5112**). A fase já aceita resultado nativo de derrota ou captura, e não abre com fuga. O callback, porém, não verificava a identidade do guardião da ponte e podia registrar vitória depois de perder o contexto do contato.

Agora só a página ativa do guardião real diante do jogador inicia a sequência. O contato é conferido novamente depois dos dois diálogos e após a batalha, preservando a origem, o jogador e posição ao registrar o resultado. Alias legado baixo mantém o mesmo contrato de página. A fuga não gera recibo, preserva a ponte fechada e permite tentar de novo; o resultado nativo **1** (KO) ou **4** (captura) continua gravado uma vez. O empréstimo da flauta sozinho não abre a ponte.

O ensaio CI usa a definição do gerador e simula saídas do motor para testar contexto trocado, fuga, KO, captura e tentativas repetidas. Não é novo ensaio no Game.exe; sem alteração de mapa, espécie, nível, regra global, instalador ou integração.
