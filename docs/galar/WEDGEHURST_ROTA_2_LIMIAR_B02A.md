# Galar B02a · fronteira Wedgehurst–Rota 2, ainda selada

**Não é uma ligação Rota 1↔Rota 2.** O [mapa e relato de Wedgehurst](https://bulbapedia.bulbagarden.net/wiki/Wedgehurst#Role) e o [percurso ilustrado de Sword/Shield](https://video-game-guide-walkthrough.supersoluce.com/solution/pokemon-sword-and-shield-guide-walkthrough/pokemon-sword-and-shield-story/professor-magnolias-house/) separam a chegada da Rota 1 (7011), a cidade (7001) e a saída para a Rota 2 (7012). O encaixe geográfico aparece a leste/nordeste no original; as bordas **norte/sul** são a projeção já desenhada do projeto 2D com o tileset de Kanto. Nenhuma coordenada interna do cartucho é reivindicada.

| Ponta | Aproximação já desenhada | Borda que continua sólida |
|---|---|---|
| Wedgehurst 7001 | (19,1), olhar norte | (19,0), tile 809 |
| Rota 2 7012 | (8,40), olhar sul | (8,41), tile 808 |

Registro **candidato e inerte**, apenas para futura revisão: `[7001,N,19,7012,S,8]`. Releitura somente leitura do atlas/tabelas reais de Kanto confirmou as duas aproximações e **90 células de borda seladas**. Os mapas inteiros continuam com os hashes de origem no slot de referência: Wedgehurst `9f21df04aa6cc9e6f35d8b74655bc90e2cfac33a5ef08f5d6fcbf0c7a1b4092a`, Rota 2 `61cc131c41f13ec85267b3395e7bebee53d287f94a9f076fb8a29900e46c6459`. Nenhum RXDATA, evento, tabela/mapa global ou arquivo de conexão foi alterado. Reprova deslocamento diferente, terceiro mapa, corredor que contorne Wedgehurst ou até um único cap aberto.

## Ordem documentada, não uma flag do jogo

Na primeira chegada a Wedgehurst, a abertura leva ao momento do inicial em Postwick. No retorno, a saída para a Rota 2 ainda está bloqueada. Seguem a visita ao laboratório, a obtenção da Pokédex regional com Sonia e a orientação no Centro Pokémon; no original, a parte didática do tutorial pode ser recusada sem bloquear o avanço. Essa é uma ordem observada na campanha, **não** uma extração técnica da flag de Sword/Shield. O teste também recusa como equivalentes ter uma Pokédex prévia de outra região, simplesmente entrar no laboratório, consumir um endosso de fase posterior ou pular a orientação.

A entrada do laboratório de Sonia tem MapID reservado **7024** e fachada vista em Wedgehurst, mas este lote não monta o interior, o diálogo ou a prova da entrega. A orientação com Hop também ainda carece de fonte autorizada de sprite e prova nativa; não há substituto, bypass ou recibo forjado. Mesmo o cenário sintético que satisfaz toda a ordem retorna **fechado**. Próximo passo independente possível: cenário autoral selado do laboratório, desde que seu interior esteja comprovado por referência original. Abertura real só após os recibos próprios e prova nativa reversível nos dois sentidos. Nada é instalado nem aumenta a barra de mapas neste lote.
