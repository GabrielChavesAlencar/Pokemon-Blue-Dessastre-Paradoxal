# Torre Prisma: entrada e volta da arena (QA nativo Windows)

Overlay descartável de dois mapas, a sala das perguntas e a arena
original. Fontes: `kalos_prism_tower.py`
(`fb9ef700e8c494b058972bc85eab38cad8ee3c49`) e `KalosPrismTower.rb`
(`4320ded207e0adbebd9f2a65b5df7be6047c34ce`). A sonda restaura o
recibo de transmissão e só os três primeiros resultados já comprovados
em 46798841802, 46800861497 e 46802030651, sem repetir as batalhas.

A porta 2 em `(15,2)` deve negar a passagem e executar a fala original
sobre Bonnie com apenas três respostas concluídas, mesmo com a Torre
ligada. Depois a sonda restaura somente o quarto resultado comprovado
no [teste nativo anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46804026749),
sem combate ou prêmio. A mesma porta agora leva a `(10,15)` na arena.
O jogador anda até `(10,5)` sem interagir com o evento autoral do
líder e volta pela porta original para o salão. A composição não monta
a ficha de combate de Clemont. Bolsa, dinheiro, estatística de
pagamentos, equipe e insígnias não mudam. Sem batalha, MT ou publicação.

Marcador esperado:
`KALOS_WINDOWS_PRISM_ARENA_ENTRY_NATIVE_OK:THREE_DENIED_FOUR_RECEIPTS_PHYSICAL_ARENA_RETURN_NO_BATTLE`.
