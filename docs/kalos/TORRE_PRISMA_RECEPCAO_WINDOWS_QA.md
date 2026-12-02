# Lumiose Norte ↔ Recepção da Torre Prisma: QA nativo Windows

Sonda descartável no ramo `qa/kalos-fossil-windows-isolated`. Geometria e
callbacks autorais em `scripts/regions/kalos_prism_tower.py`
(`fb9ef700e8c494b058972bc85eab38cad8ee3c49`) e
`scripts/regions/KalosPrismTower.rb`
(`4320ded207e0adbebd9f2a65b5df7be6047c34ce`). Só dois mapas, usando duas
paletas Kanto/FRLG verificadas e aliases efetivamente livres no estoque
Windows. Caminha do ponto de chegada da [prova anterior de Lumiose Norte](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46793164465)
até a porta 4 autoral em `(18,8)`; o trajeto volta por porta 1 da recepção.

Com os recibos anteriores de combate e a prontidão local da sobreposição
de QA, o evento original precisa negar a entrada se falta energia. Só
então é restaurado o valor de transmissão já comprovado no
[console real](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46789692225).
Não é jogado novamente o console, nem dado item. A mesma porta deve aceitar
o jogador e permitir caminhar até o guia original nº 2901, que explica as
quatro perguntas. A volta é por movimento nativo e não altera bolsa, dinheiro,
equipe ou insígnias. A porta 2 e os mapas das estações e arena não são montados;
não há desafio, combate, táxi, Rota 12, publicação ou mudança no jogo instalado.

Marcador: `KALOS_WINDOWS_PRISM_FOYER_NATIVE_OK:COLD_TOWER_DENIED_POWER_RECEIPT_REAL_GUIDE_RETURN`.
