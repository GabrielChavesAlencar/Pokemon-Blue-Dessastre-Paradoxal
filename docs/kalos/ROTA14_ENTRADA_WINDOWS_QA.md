# Lumiose Norte ↔ Rota 14: portão após Clemont (QA nativo Windows)

Prova descartável com dois mapas, baseada em `kalos_laverre_trail.py`
(`c764a32ba9daaae4a223825ea979f23b74e67c96`) e `KalosLaverreTrail.rb`
(`1d75e14c35f006305218a7ad27968e0ce7cbdc96`). Preserva as lagoas
originais usando exatamente 124 células de água tag 6 do stock de Kanto
no Windows, sem converter em caminho seco. Caminha do ponto já comprovado
de Lumiose Norte até a porta 5, em `(25,0)`.

Mesmo com transmissão e quatro resultados do quiz comprovados, o portão nativo
deve recusar até a vitória de Clemont. Só após essa recusa restaura os
dois valores necessários verificados no [duelo anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46807361904):
a conclusão de Clemont e a Insígnia Voltage no estado regional. Não repete
a luta nem a MT ou o pagamento. Depois, a mesma porta atravessa para a
Rota 14 em `(17,27)`. Lê o letreiro original, chega a pé na passarela
`(15,18)` e volta fisicamente a Lumiose pelo portão original. Sem
rival/Trevor, travessia a nado, batalha, TM06, chegada a Laverre,
táxi, Rota 12 ou publicação.

Marcador esperado:
`KALOS_WINDOWS_ROUTE14_ENTRY_NATIVE_OK:POWER_ONLY_DENIED_VOLTAGE_RECEIPT_DRY_CAUSEWAY_RETURN`.
