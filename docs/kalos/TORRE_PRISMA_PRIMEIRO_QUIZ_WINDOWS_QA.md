# Torre Prisma: primeira pergunta do quiz (QA nativo Windows)

Dois mapas descartáveis: recepção e sala original das estações. Arquivos
autorais fixados: `scripts/regions/kalos_prism_tower.py`
(`fb9ef700e8c494b058972bc85eab38cad8ee3c49`) e
`scripts/regions/KalosPrismTower.rb`
(`4320ded207e0adbebd9f2a65b5df7be6047c34ce`).

A sonda começa na recepção da [prova anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46795277127).
Restaura somente o recibo de transmissão comprovado antes no console, não
repete a restauração. A porta original 2 aplica a trava de energia e conduz
pela geometria nativa ao salão. Bonnie recusa a segunda estação primeiro, sem
pergunta nem combate. A primeira pergunta original oferece Emolga, Dedenne,
Pikachu e Cancelar. A entrada controlada seleciona Pikachu (índice original
2) e, depois, comandos normais de combate. O compilador nativo carrega
apenas a ficha autoral de Finnian: Dedenne macho, nível 34, sem sobrescrever
habilidade ou movimentos do estoque. O motor precisa derrubar o oponente
de verdade e concluir a batalha; só então a rotina original marca a
primeira estação. O próprio motor paga 1.088 Pokédolares (nível 34 ×
valor-base 32) uma única vez. Repetir a interação não deve acionar outra
luta ou duplicar o pagamento. A
volta usa a porta física original. Nenhum treino da segunda estação,
arena, Clemont, insígnia, táxi, Rota 12 ou publicação neste escopo.

Marcador esperado:
`KALOS_WINDOWS_PRISM_FIRST_QUIZ_NATIVE_OK:REAL_ENTRY_SECOND_DENIED_FINNIAN_KO_FIRST_ONLY_RETURN`.
