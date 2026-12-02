# Laverre: ala leste, Linnea, Katherine e o selo (QA nativo Windows)

Arquivos autorais: `kalos_laverre_gym.py`
(`2504f81943220368c2b4d71683156f4df958fe5d`) e
`KalosLaverreGym.rb` (`7139bba376e9165a4a231237863d99bf0814c45f`).
A composição é descartável e monta apenas o vestíbulo e a ala leste.
Restaura os recibos reais de Blossom, Kali e do selo oeste
[verificados no motor](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46820726422),
sem repetir ou pagar essas lutas.

Entra pela porta original 3 do vestíbulo e toca o selo leste 3303.
O painel recusa sem vitórias e, depois da vitória real contra Linnea
(Aromatisse Lv40), ainda recusa. Katherine usa Slurpuff Lv40. Cada
vitória precisa de um KO real e paga 2.880 Pokédolares (40 × 72) uma
vez. Só após ambas a interação original acrescenta o selo leste.
A regra autoral `arena_open?` precisa mudar de falsa para verdadeira
só no selo final, porque as quatro vitórias e os dois selos são
exigidos. A arena e sua porta não são montadas, não há Valerie,
insígnia ou lançamento. Repetir o painel não tem efeito e a volta
ao vestíbulo é física pela porta original 2.

Marcador:
`KALOS_WINDOWS_LAVERRE_EAST_SEAL_NATIVE_OK:WEST_RECEIPTS_ZERO_ONE_DENIED_TWO_REAL_KOS_EAST_SEAL_ONCE_ARENA_ELIGIBLE_RETURN`.
