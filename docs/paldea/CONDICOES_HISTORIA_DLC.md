# Condições de início das histórias de Kitakami e Blueberry

O arquivo `qa/paldea_campaign/paldea_expansion_gate.rb` verifica apenas as condições da história. Não abre destinos, não registra finais e não toca no instalador. Aprovação das artes e testes de locomoção não equivalem à conclusão de uma história.

| História | Condição |
|---|---|
| Kitakami / The Teal Mask | A Caça ao Tesouro já foi anunciada. O final de Paldea não é exigido. |
| Blueberry / The Indigo Disk | Final da história base e final de Kitakami. Um final sem o outro não libera a história de Blueberry. |

A regra de Kitakami vem da [nota oficial de lançamento da Parte 1](https://press.pokemon.com/en/The-Hidden-Treasure-of-Area-Zero-Part-1-The-Teal-Mask-DLC-for-Pokemon-). A condição combinada vem da [nota oficial de lançamento da Parte 2](https://press.pokemon.com/en/The-Hidden-Treasure-of-Area-Zero-Part-2-The-Indigo-Disk-DLC-for-Pokemo).

Os campos de final só devem ser preenchidos pelos eventos de conclusão ainda pendentes de prova. Os testes unitários usam dados descartáveis e verificam as combinações dos marcos e que ler uma condição não modifica o estado da partida.
