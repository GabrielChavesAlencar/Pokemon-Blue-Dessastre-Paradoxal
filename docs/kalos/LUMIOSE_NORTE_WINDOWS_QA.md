# Rota 13 Sul ↔ Avenida Norte de Lumiose: QA nativo Windows

Teste descartável no ramo `qa/kalos-fossil-windows-isolated`. Fontes originais:
`scripts/regions/kalos_lumiose_north.py` (`7c8be5cb4518a71483ddd8e5f21993884672f2b7`)
e `scripts/regions/KalosLumioseNorth.rb` (`5bfecbc4b89c4d01d27d5caefb7c6cd630fbf79b`).
A sobreposição de dois mapas usa apenas a paleta exterior FRLG verificada e IDs efêmeros
fora de MapInfos, dos mapas físicos e das referências compiladas do estoque Windows.
O trecho monta o letreiro 2603 no original e a porta de toque nativa 3 em
R13 Sul `(27,22)` para Lumiose Norte `(4,1)`. A volta usa a porta 1 em
Lumiose Norte `(4,0)` para R13 Sul `(27,21)`.

O intérprete original deve recusar o mesmo portão no apagão, mesmo com a equipe
Flare já vencida. A etapa parte da mesma evidência anterior de combate e
restaura **apenas** o valor exato do recibo de transmissão depois da recusa,
comprovado antes no [console real](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46789692225).
Não opera ou simula o console, não entrega itens e não repete as lutas. O
letreiro tem de mudar via callback original e o mesmo evento de toque deve
atravessar. A sonda caminha na avenida até `(4,10)` e volta fisicamente ao
ponto de origem. Patrimônio, equipe, bolsa e insígnias ficam iguais.

Resultado esperado: `KALOS_WINDOWS_LUMIOSE_NORTH_NATIVE_OK:COLD_PORT_DENIED_POWER_RECEIPT_PHYSICAL_CITY_ROUNDTRIP`.
Fora do escopo: vínculos/tarifa do táxi, Centro, Avenida Sul, Torre/Prism
Tower, Clemont, Rota 12, lançamentos públicos e saves pessoais.
