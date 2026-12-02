# Torre Prisma: terceira pergunta do quiz (QA nativo Windows)

Composição descartável da recepção e sala original das estações, usando
as revisões autorais `kalos_prism_tower.py`
(`fb9ef700e8c494b058972bc85eab38cad8ee3c49`) e `KalosPrismTower.rb`
(`4320ded207e0adbebd9f2a65b5df7be6047c34ce`).

A sonda restaura o recibo de transmissão anterior, a [primeira vitória](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46798841802)
e a [segunda vitória](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46800861497).
Não repete nem remunera essas duas lutas. Deve realizar a entrada nativa
no salão, encontrar a quarta estação e ser recusada por estar fora
de ordem. Na terceira, Bonnie pergunta qual Pokémon é do tipo Água,
com Pansage, Pansear, Panpour ou Cancelar. A sondagem cancela uma vez
sem batalha, pagamento ou progresso. Depois escolhe Panpour (índice 2).
O compilador carrega só a ficha autoral de Rico, Ampharos macho Lv36,
com habilidade e movimentos padrão do estoque. O motor precisa registrar um
KO, o pagamento nativo de 3.600 Pokédolares uma vez (36 × 100) e somente
o novo sinal da terceira estação. A quarta e a arena continuam fechadas;
não são montados a arena ou o adversário de insígnia. Repetir a terceira
interação não inicia outra batalha, nem remunera novamente. Volta física.

Marcador esperado:
`KALOS_WINDOWS_PRISM_THIRD_QUIZ_NATIVE_OK:TWO_RECEIPTS_FOURTH_DENIED_CANCEL_RICO_KO_PAYOUT_ONCE_RETURN`.
