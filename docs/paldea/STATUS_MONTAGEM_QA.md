# Paldea: montagem das artes e validação da campanha

Registro de 15/12/2026, 08:25 BRT. Ramo de QA: `qa/mapid-paldea-approved-campaign`.
A origem das artes é [o índice aprovado, fixado por revisão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/e0634cace8f5f201a2d0552fda00ac2b610820cf/docs/mapas-aprovados/paldea/index.json).

| Medida | Confirmado | O que ainda falta |
|---|---:|---|
| Entradas de arte montadas parcialmente em cópia de QA | 164/164 | Colisão completa, conexões, programação e provas de motor onde aplicável |
| Entradas com terreno testado no Game.exe | 17/164 | 147 entradas sem essa prova de terreno |
| História validada em uma mesma partida | Até as duas lutas da Equipe Star e o saguão da Academia | Orientação, Caça ao Tesouro, três arcos, Área Zero, Kitakami e Blueberry |
| Campanha principal liberada | Não | Integração e testes ponta a ponta, sem exceções que pulem etapas |

As 164 entradas são 62 conjuntos exteriores, 32 interiores e 70 pranchas de cavernas. Não são 164 MapIDs. Entradas de múltiplos setores ou estados mantêm a arte aprovada; quando a comprovação só cobre um piso ou uma faixa seca, o restante permanece fechado. Mapas de QA com geometria montada não são destinos instalados na campanha principal.

## Evidências verificadas

- [Game.exe: portão sul de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49523383827): save descartável contínuo através do prólogo, subida pelo farol, Los Platos e portão com Nemona.
- [Game.exe: Equipe Star, Terastalização e saguão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49526580094): duas batalhas concluídas, Tera Orb, Terastalização e reabertura.
- [Montagem final do inventário](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49528457732): 22 entradas provinciais e de Medali, mais o laboratório do farol. As duas artes do restaurante/arena de Medali contam como uma entrada aprovada.
- [Aproximações oeste e leste de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49528841954): 124 células novas de piso, sem abrir portões.
- [Orientação e Caça ao Tesouro no Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49528074777): rodada seguinte; não contada como aprovada neste registro.

Para publicar a campanha falta provar a progressão real, as duas variantes e cada retorno de mapa com saves descartáveis. Este trabalho não altera a main, o instalador, o Android nem saves pessoais.
