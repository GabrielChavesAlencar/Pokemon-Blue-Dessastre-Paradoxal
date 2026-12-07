# Hotel Perdido: MT56 no emissor certo (proposta fonte)

A [gravação do X/Y original](https://www.youtube.com/watch?v=Qh0iUmdtMCk) corrobora a entrega de Fling pela personagem da ala sul, acessada pela Rota 16 após Strength. A implementação de Blue amarra a ação ao slot autoral do mapa 5095, evento 3602 em (16,4), sem importar geometria original. A regra não reabre saída, não mistura alas, não adiciona IDs e preserva os dois requisitos existentes.

O helper stock `pbReceiveItem` em Decades mostra diálogo antes de adicionar na bolsa global. Esta entrega específica usa a bolsa do contato e a flag do mesmo perfil, grava ambos antes da mensagem e recusa outro mapa, ator, evento, bag ou perfil. Falta de espaço não consome o recibo. Verifica-se o `TM56 -> FLING` de Decades sem mudar a classificação TR do item-base. O ensaio lê e executa apenas métodos nativos dos itens/bolsa com fachadas controladas de mapa e diálogo. Sem executar o jogo, sem montagem, publicação ou saves.
