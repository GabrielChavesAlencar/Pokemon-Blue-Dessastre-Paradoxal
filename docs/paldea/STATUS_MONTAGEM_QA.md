# Paldea: montagem das artes e validação da campanha

Registro de 15/12/2026, 08:56 BRT. Ramo de QA: `qa/mapid-paldea-approved-campaign`.
A origem das artes é [o índice aprovado, fixado por revisão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/e0634cace8f5f201a2d0552fda00ac2b610820cf/docs/mapas-aprovados/paldea/index.json).

| Medida | Confirmado | O que ainda falta |
|---|---:|---|
| Entradas de arte montadas parcialmente em cópia de QA | 164/164 | Colisão completa, conexões, programação e provas de motor onde aplicável |
| Entradas com terreno testado no Game.exe | 60/164 | 104 entradas sem essa prova de terreno |
| História validada em uma mesma partida | Até o Desafio da Azeitona, com vitória da Katy usando equipe controlada de QA | Balanceamento com equipe natural, demais ginásios, Titãs, Equipe Star, Área Zero, Kitakami e Blueberry |
| Campanha principal liberada | Não | Integração e testes ponta a ponta, sem exceções que pulem etapas |

As 164 entradas são 62 conjuntos exteriores, 32 interiores e 70 pranchas de cavernas. Não são 164 MapIDs. Entradas de múltiplos setores ou estados mantêm a arte aprovada; quando a comprovação só cobre um piso ou uma faixa seca, o restante permanece fechado. Mapas de QA com geometria montada não são destinos instalados na campanha principal.

## Evidências verificadas

- [Game.exe: portão sul de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49523383827): save descartável contínuo através do prólogo, subida pelo farol, Los Platos e portão com Nemona.
- [Game.exe: Equipe Star, Terastalização e saguão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49526580094): duas batalhas concluídas, Tera Orb, Terastalização e reabertura.
- [Montagem final do inventário](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49528457732): 22 entradas provinciais e de Medali, mais o laboratório do farol. As duas artes do restaurante/arena de Medali contam como uma entrada aprovada.
- [Aproximações oeste e leste de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49528841954): 124 células novas de piso, sem abrir portões.
- [Orientação e Caça ao Tesouro no Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49528074777): as cinco salas, a abertura da Caça ao Tesouro e a persistência passaram.

- [Game.exe: saídas de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49529733947): bloqueio antes da Caça ao Tesouro e ida/volta para Sul 2 e Sul 3 após os convites.
- [Game.exe: Desafio da Azeitona](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49531805705): acesso, inscrição, movimento físico e persistência no meio e ao término da prova. Não inclui a batalha da Katy.
- [Katy em Cortondo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49532303326): arena e progressão da insígnia/MT021 programadas na cópia isolada; [Game.exe aprovou a batalha e a persistência da recompensa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49537576403), usando uma equipe temporária de QA só na luta e restaurando a equipe original antes de salvar.
- [Kofu e a prova do leilão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49533269196): carteira, condições e lances cobertos por teste unitário; sem mapa/nativo nessa rodada. O vínculo com o cais e o NPC do mercado já foi testado [estaticamente](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49537935584), sem caminhada contínua no motor.
- [Kitakami, primeiro lote de terreno no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49531769458): 14 artes comprovadas, em 13 MapIDs. O teste confirmou movimento, bloqueio e raster, sem usar campanha ou save.

- [Blueberry e Terário, segundo lote de terreno no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49534091562): 18 artes passaram pelo movimento e pela verificação do raster, sem campanha ou save.
- [Área Zero: cavernas no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49535454377): 11 artes tiveram movimento, raster e colisão testados. Não comprova a história da Área Zero.

Para publicar a campanha falta provar a progressão real, as duas variantes e cada retorno de mapa com saves descartáveis. Este trabalho não altera a main, o instalador, o Android nem saves pessoais.
- [Kitakami Road e Mossui](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49539177322): as artes se alinham em 383 de 390 amostras. Corredores de 55 e 29 tiles montados nas folhas 8064 e 8063. Viagem, passagens e porta do Centro Comunitário continuam fechadas.
- [Kofu: estradas entre Cascarrafa, Asado e Porto Marinada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49538728625): quatro ligações condicionais passaram na checagem estática. A entrega da carteira no exterior também [passou na checagem](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49539725857); a porta do ginásio continua fechada.
- [Violet: prólogo até as duas saídas de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49538728693): a preparação Linux passou. A [rodada no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49540079995) também passou na mesma partida de Violet, incluindo Miraidon, Turo, Academia Uva e ida e volta pelas duas saídas de Mesagoza. Não inclui Katy em Violet.
- [Kitakami: convite e viagem com Briar](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49541037366): quatro eventos e três transferências condicionais passaram na montagem QA. O passeio é posterior ao anúncio da Caça ao Tesouro, como no [jogo original](https://www.nintendo.com/pt-br/store/products/part-1-the-teal-mask-70050000040500-switch/). Sem passagem ao Centro Comunitário, partida no motor ou publicação.
- [Mossui: batalha com Carmine e saguão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49541712264): na cópia QA, o Centro Comunitário abre após uma vitória ou derrota real contra Carmine e tem retorno ao exterior. Sem descanso, Roto-Stick ou prova no motor.
- [Klawf no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49537934926): o jogo chegou à segunda batalha e parou na animação de entrada do parceiro. O sprite de costas de QA foi acrescentado para a repetição; a revanche e a refeição ainda não estão comprovadas nesta etapa.
- [Mossui: roteiro e pacote de prova no motor](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49543203440): o roteiro estático tem 1.476 instruções no total; a continuação de Kitakami exige 15 interações e cinco reaberturas. A rodada Windows foi enfileirada depois da repetição de Klawf.
- [Área Zero: condições de campanha](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49543466568): 76 verificações das condições dos três arcos, quatro estações e Sada/Koraidon ou Turo/Miraidon. Regra codificada, não ligada ao portal, às cenas ou às batalhas finais.
