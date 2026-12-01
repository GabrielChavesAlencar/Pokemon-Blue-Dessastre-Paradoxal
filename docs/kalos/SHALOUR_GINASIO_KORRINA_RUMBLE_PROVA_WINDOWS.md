# Korrina no ginásio de Shalour: Rumble e recusa do TM98 errado

Esta prova começa no ponto anterior da pista. Reproduz as conquistas dos patinadores já registradas no [run nativo das quatro vitórias](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46717507160): primeiro o portão nega entrada a **3/4**, depois o quarto recibo anterior libera a porta física. Não injeta vitória sobre a líder.

O motor carrega o evento 1501 e a ficha autoral da líder Korrina, não a lutadora da Torre: Mienfoo fêmea 29 com Inner Focus, Machoke macho 28 com Guts e Hawlucha fêmea 32 com Unburden, com os movimentos autorais. A equipe QA usa Mewtwo Lv.100 e Psystrike verificado na tabela da base. A vitória, três KOs reais e uma única insígnia Rumble são exigidos. A volta física inclui 78 passos e duas transferências. A repetição não inicia revanche.

**A recompensa de Power-Up Punch não é entregue nesta baseline.** O TM98 da base original ensina Rock Smash e não existe outro item da base que ensine Power-Up Punch. O código original deve recusar o item incorreto tanto após a vitória quanto na nova conversa, sem item no inventário e sem marcar o prêmio como recebido. Esse teste não troca o TM98, não instala outro item, não ativa a batalha Mega e não publica.

Recibo: KALOS_WINDOWS_SHALOUR_KORRINA_NATIVE_OK:THREE_NATIVE_KOS_RUMBLE_ONCE_STOCK_TM98_REFUSED.
