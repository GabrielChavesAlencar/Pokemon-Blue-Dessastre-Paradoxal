# Torre Prisma: segunda pergunta do quiz (QA nativo Windows)

Dois mapas descartáveis: recepção e sala original das estações.
Geometria e regras autorais fixadas em `kalos_prism_tower.py`
(`fb9ef700e8c494b058972bc85eab38cad8ee3c49`) e `KalosPrismTower.rb`
(`4320ded207e0adbebd9f2a65b5df7be6047c34ce`).

Restaura o valor de transmissão e **somente** a primeira conclusão já
provada no [teste nativo anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46798841802).
Não repete nem remunera a primeira luta. Entra pela porta nativa da
recepção, caminha até a terceira estação, constata a recusa fora
de ordem e volta à segunda. Bonnie pergunta qual Pokémon evolui
para Fletchinder. São provadas as opções originais Fletchling,
Pidgey, Taillow, Cancelar, com escolha de Cancelar sem luta primeiro.
Depois escolhe Fletchling: o compilador carrega apenas a ficha autoral
de Estel, Raichu fêmea Lv35, com habilidade e golpes do estoque.
A vitória deve ter um KO real, marcar somente a segunda estação,
e pagar 2.100 Pokédolares uma única vez (35 × 60). Reinteragir
não paga de novo, não reluta e não abre a arena. A volta é física.

Sem teste da batalha da terceira/quarta estação, da arena, de
Clemont, de insígnias, de táxi ou da Rota 12. Sem publicação.

Marcador esperado:
`KALOS_WINDOWS_PRISM_SECOND_QUIZ_NATIVE_OK:FIRST_RECEIPT_THIRD_DENIED_CANCEL_ESTEL_KO_PAYOUT_ONCE_RETURN`.
