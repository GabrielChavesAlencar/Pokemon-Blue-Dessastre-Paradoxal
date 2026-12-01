# Korrina: MT de Power-Up Punch descartável, sem tocar no TM98 original

No [run baseline](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46720684993), a líder original foi vencida e concedeu Rumble uma vez. A recompensa não saiu: o TM98 desta base é Rock Smash e não havia outro item de Power-Up Punch.

Esta sonda Windows separada prova apenas uma solução de QA: registra em memória a chave BLUE_KALOS_TM98_POWERUPPUNCH como máquina consumível de Power-Up Punch, em vez de sobrescrever o TM98. Da fonte exata da líder, destaca somente o corpo de claim_tm e muda só as duas referências ao item na cópia descartável. Não grava novo PBS de itens ou Data/items.dat e não edita código de produção.

O portão recusa novamente em 3/4, reproduz os recibos dos patinadores já provados e atravessa a pista. Antes da vitória real, o inventário e o recibo da recompensa continuam vazios. O teste exige três KOs reais, exatamente um Rumble, entrega única pelo pbReceiveItem do jogo e nenhum novo item/revanche na conversa repetida. Depois remove o item de QA do inventário e do registro, remove só o recibo descartável e restaura o método original. Compara hashes de 207 mapas da base, Data/items.dat inteiro e registro detalhado do TM98; a prova não usa Mega, salva ou publica. Não se testa ensinar o golpe.

Recibo: KALOS_WINDOWS_SHALOUR_POWERUP_NATIVE_OK:NATIVE_LEADER_WIN_NAMESPACED_ITEM_ONCE_STOCK_UNCHANGED_ROLLBACK.
