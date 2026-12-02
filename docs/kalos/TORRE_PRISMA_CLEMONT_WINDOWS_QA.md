# Torre Prisma: Clemont, Insígnia Voltage e MT24 (QA nativo Windows)

A prova Windows descartável usa as fontes de Kalos
`kalos_prism_tower.py` (`fb9ef700e8c494b058972bc85eab38cad8ee3c49`) e
`KalosPrismTower.rb` (`4320ded207e0adbebd9f2a65b5df7be6047c34ce`).
Restaura apenas os resultados de transmissão e das quatro estações
já demonstrados em testes nativos, sem lutar ou remunerar nenhuma
delas. Usa a [passagem física já comprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46805370502)
entre o salão e a arena. Não semeia a vitória de Clemont, a insígnia ou o item.

A ficha compilada contém somente a batalha autoral: Emolga Lv35 (Static),
Magneton Lv35 (Sturdy; gênero neutro no motor), Heliolisk Lv37 (Dry Skin).
A entrada de QA apenas escolhe comandos do jogador; vitória e três KOs
precisam ocorrer no motor. São verificados a Insígnia Voltage regional
sem escrever o array de insígnias nativo, o pagamento original de
5.920 Pokédolares (37 × 160) e a MT24 original de Thunderbolt, recebida
uma única vez pelo método nativo, sem substituir ou ensinar a MT.
Depois o jogador sai, retorna, fala com Clemont de novo sem revanche
ou prêmio duplicado, e sai pela porta original. Sem conteúdo posterior
à arena ou publicação.

Marcador esperado:
`KALOS_WINDOWS_PRISM_CLEMONT_NATIVE_OK:THREE_NATIVE_KOS_VOLTAGE_TM24_5920_ONCE_REENTRY_RETURN`.
