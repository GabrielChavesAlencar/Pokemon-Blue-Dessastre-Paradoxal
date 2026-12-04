# K04 · Guardião de Shabboneau e desvio para a Rota 6

O [gerador](../../scripts/regions/kalos_camphrier.py) já tem o guardião no Castelo Shabboneau (evento **401**, **9,4**) e um guia que usa o mesmo número na vila (evento **401**, **15,12**). O [inventário MapID pinado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/qa/mapid_lab/kalos_lab_candidate.json) fixa o Castelo em **5139**, a Vila em **5022** e a saída real de Rota 7 Leste **5112** para Rota 6 **5111**. O problema estava no callback: a conversa do guardião podia gravar `shabboneau_briefed` sem o contato real ou quando o diálogo perdia o contexto.

A correção só grava esse recibo se a página ativa, o mapa, ator e registro da campanha ainda forem os mesmos após a conversa. O guia da vila continua apenas informativo. A mesma página em alias legado baixo conserva compatibilidade; página falsa, alvo copiado e mapa errado não contam. Repetir o encontro não entrega a flauta nem inicia o labirinto. Nenhuma outra condição da Rota 5, Rota 6, Palácio, CUT, flauta ou ponte foi alterada.

O teste leve usa os eventos do gerador e verifica a regra de abrir a Rota 6, sem rodar a travessia nem repetir a [prova Windows histórica](R05_CAMPHRIER_CASTELO_PROVA_NATIVA.md). Sem novas reservas, arquivos de jogo, integração de instalador ou publicação.
