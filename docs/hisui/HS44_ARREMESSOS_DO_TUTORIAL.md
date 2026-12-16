# HS44 — Arremessos do tutorial

A sessão de QA liga o comando de mirar a um alvo específico e aguarda o resultado do mesmo arremesso. Rejeita alvo fora do mapa ou já capturado, resultado duplicado e retorno de outro alvo. Só um arremesso pode estar em andamento. A animação e a prova de acerto/erro vêm do adaptador nativo depois que o mapa experimental estiver montado; não são simuladas por chance aleatória.

O acerto avança o treino, o erro conta como tentativa, o último Pokémon ainda escapa uma vez e a captura de treino não coloca nada no time nem usa a mochila real. Cancelamento antes de uma tentativa comprovada não consome a bola. Tudo segue restrito à cópia de QA; nenhum arquivo de jogo, save, ID, teste ou main foi alterado.
