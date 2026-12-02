# Torre Prisma: quarta pergunta do quiz (QA nativo Windows)

A prova monta apenas a recepção e a sala original das estações, a partir
de `kalos_prism_tower.py` (`fb9ef700e8c494b058972bc85eab38cad8ee3c49`)
e `KalosPrismTower.rb` (`4320ded207e0adbebd9f2a65b5df7be6047c34ce`).
Restaura a transmissão e os três resultados anteriores comprovados em
[46798841802](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46798841802),
[46800861497](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46800861497)
e [46802030651](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46802030651),
sem repetir ou pagar essas lutas.

O personagem passa pela porta nativa da recepção. Na quarta estação
a pergunta é qual Pokémon evolui de Spewpa, com Butterfree, Vivillon,
Mothim e Cancelar. O cancelamento não inicia batalha, não paga e não
muda o progresso. A escolha Vivillon carrega somente a ficha autoral
da Lydie: Plusle fêmea nível 34, com habilidade e movimentos padrão do
estoque. O motor deve registrar um KO e pagar 2.720 Pokédolares (34 ×
80) uma vez. Só a quarta conclusão é acrescentada. A rotina autoral
`arena_open?` deve ser falsa antes da vitória e verdadeira depois,
mas a arena e sua porta física não são montadas neste teste. Repetir
a interação não deve reabrir combate ou duplicar o pagamento. Volta pela
porta original à recepção. Sem teste de Clemont, insígnia ou publicação.

Marcador esperado:
`KALOS_WINDOWS_PRISM_FOURTH_QUIZ_NATIVE_OK:THREE_RECEIPTS_CANCEL_LYDIE_KO_PAYOUT_ONCE_ARENA_ELIGIBLE_RETURN`.
