# Laverre: Valerie e a Insígnia Fada (QA nativo Windows)

Sonda descartável com dois mapas: a ala leste e a arena.
Usa `kalos_laverre_gym.py` (`2504f81943220368c2b4d71683156f4df958fe5d`)
e `KalosLaverreGym.rb` (`7139bba376e9165a4a231237863d99bf0814c45f`).
Restaura as quatro vitórias e os dois selos já comprovados e usa
[a mesma passagem física](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46824637687).
Não semeia a vitória, a insígnia ou um item. Só compila a ficha autoral
de Valerie (Mawile Lv38, Mr. Mime Lv39, Sylveon Lv42). O motor precisa
registrar três KOs, a Insígnia Fada apenas no registro regional e
um pagamento original de 6.720 Pokédolares (42 × 160) uma vez.

A MT99 do estoque Windows é **Waterfall**, não Dazzling Gleam.
O callback autoral é executado e deve recusar a entrega por segurança;
a sonda não substitui seu efeito, não altera o item e não concede
outra MT com Dazzling Gleam. Depois da saída e reentrada físicas,
a interação não pode repetir luta ou pagamento. A nova tentativa
autoral da MT continua recusada e a bolsa fica igual. Volta à ala
leste por movimento nativo. Sem fábrica, conteúdo posterior ou lançamento.

Marcador:
`KALOS_WINDOWS_LAVERRE_VALERIE_NATIVE_OK:THREE_NATIVE_KOS_FAIRY_6720_ONCE_WRONG_TM99_REFUSED_REENTRY_RETURN`.
