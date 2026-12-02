# Rota 14 ↔ praça sul de Laverre (QA nativo Windows)

O teste descartável monta só os dois mapas autorais de
`kalos_laverre_trail.py` (`c764a32ba9daaae4a223825ea979f23b74e67c96`)
e `KalosLaverreTrail.rb` (`1d75e14c35f006305218a7ad27968e0ce7cbdc96`).
As 124 células de lagoa mantêm tag nativa de água 6 e ficam de fora do
trajeto terrestre. A sonda parte da chegada na Rota 14 previamente
[comprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46809562853),
repondo só transmissão e resultados anteriores necessários, sem lutas,
itens ou pagamentos. Não restaura o resultado facultativo de Serena
nem a comparação com Trevor.

Atravessa a passarela `(15,18)` a pé e o portão direto 1 `(17,0)`,
caminha na praça sul até o letreiro original 3101, que explica o
limite da praça, e retorna pela porta 1 `(12,17)`. O trajeto repassa
a mesma passarela a pé e volta ao ponto inicial da Rota 14. Os
dois portões são transferências autorais sem condições adicionais:
nenhum rival, Trevor, Surf, batalha, troca, serviço ou ginásio é
necessário para chegar à praça. Não prova acesso ao restante da cidade.

Marcador esperado:
`KALOS_WINDOWS_ROUTE14_LAVERRE_NATIVE_OK:DRY_CAUSEWAY_PHYSICAL_SOUTH_PLAZA_NO_OPTIONAL_EVENTS_RETURN`.
