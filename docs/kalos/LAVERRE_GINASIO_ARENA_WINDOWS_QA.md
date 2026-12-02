# Laverre: entrada e retorno físicos da arena de Valerie (QA nativo Windows)

Arquivos autorais `kalos_laverre_gym.py`
(`2504f81943220368c2b4d71683156f4df958fe5d`) e `KalosLaverreGym.rb`
(`7139bba376e9165a4a231237863d99bf0814c45f`). Monta somente a ala leste
e a arena em um perfil descartável. Começa no ponto de entrada da ala
leste já comprovado. Restaura as quatro vitórias e o selo oeste dos
[testes](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46820726422)
[nativos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46822775266),
sem replay, pagamento ou item.

A porta original 3 em `(10,2)` deve executar o impedimento autoral
quando falta apenas o selo leste, mesmo com as quatro vitórias. Depois
de uma recusa real, a sonda recupera somente o selo leste já comprovado.
A mesma porta então transfere fisicamente para `(10,14)`, e o jogador
caminha até `(10,5)` em frente ao evento original de Valerie. Não
interage com a líder, não carrega sua ficha de batalha e retorna pela
porta original 1 `(10,15)` à ala leste. Sem Insígnia Fada, TM99 ou
publicação.

Marcador:
`KALOS_WINDOWS_LAVERRE_ARENA_ENTRY_NATIVE_OK:MISSING_EAST_DENIED_CERTIFIED_SEALS_PHYSICAL_ARENA_RETURN_NO_BATTLE`.
