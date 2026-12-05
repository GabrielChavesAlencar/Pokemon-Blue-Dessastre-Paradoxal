# K05 · Restauração de fósseis em Ambrette

A Rota 8 e Ambrette já têm um [percurso candidato verificado separadamente](AMBRETTE_R08_DOIS_NIVEIS_PROVA_NATIVA.md). O identificador 5070 do laboratório consta do [inventário MapID fixado](../../qa/kalos_campaign/k05_ambrette_mapid_slice.json). O gerador de Ambrette já coloca o pesquisador no evento 701, em (8,4), com a página `BlueKalosAmbrette.lab_restore`. Esta mudança não cria mapa, reserva, ligação ou nova fonte de arte.

O restauro exige o contato que abriu a conversa, no mesmo mapa, posição, equipe e bolsa, também depois dos diálogos. Se o jogador trocar de contexto, não se consome nada. Uma execução aceita troca exatamente um Fóssil Mandíbula por Tyrunt nível 20 ou um Fóssil Vela por Amaura nível 20. Recusa, equipe cheia e falta de item continuam sem efeito. Se a inclusão nativa falhar, o fóssil é devolvido; se não couber na bolsa, o laboratório preserva a devolução pendente sem criar outro Pokémon. O formato de devolução de saves anteriores não mudou.

A prova desta rodada é de **fonte**, com dados de teste em memória, e não substitui nova passagem nativa. A implantação conjunta de Fóssil → Grant → Reflexos continua pendente de uma montagem regional autêntica; nenhum ponto de validação no motor foi adicionado.
