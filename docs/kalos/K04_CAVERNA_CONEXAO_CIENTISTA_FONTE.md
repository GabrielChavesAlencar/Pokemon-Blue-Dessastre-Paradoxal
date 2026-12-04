# K04 · Cientista da Caverna de Conexão

O [gerador](../../scripts/regions/kalos_connecting.py) coloca o cientista no corredor sul: MapID **5025**, evento **601**, posição **(14,12)**. O [observador da prova nativa anterior](../../qa/kalos_connecting_native/check_cave.rb) cobria a ordem normal de aceitar/recusar, a cura e o checkpoint existente. O callback ainda aceitava uma confirmação de diálogo mesmo depois de trocar de mapa ou equipe e chamava a cura no jogador encontrado naquele momento.

O contato agora exige o evento real, a página ativa e o contexto local da ponte já liberada. Depois que o diálogo retorna, a cura usa a mesma equipe que pediu ajuda, somente se mapa, jogador, posição, página e membros ainda forem os mesmos. Não é um Centro Pokémon: o callback não altera o respawn. Nenhum bloqueio do túnel ou regra opcional do Château foi alterado.

O CI leve verifica o papel do gerador e os casos de recusa, mapa/página/jogador/equipe trocados, reentrada e cura aceita. A prova é de código, não um novo teste no motor. Sem alterar mapa, ID, instalador ou publicar.
