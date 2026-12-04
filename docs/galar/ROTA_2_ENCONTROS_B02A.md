# Galar B02a · encontros da Rota 2, catálogo sem ativação

**Escopo:** MapID 7012, a [Rota 2 autoral e selada](ROTA_2_SELADA_B02A.md). Nenhum encontro, NPC, spawn de overworld, PBS, água, trem ou retorno de campanha é montado. Esta etapa não altera MapIDs, instalação, Johto ou Kalos. Os dados são fatos de referência de Sword/Shield, não um dump de ROM ou uma confirmação de jogo nativo.

## Origem e escolhas de fidelidade

- Tabelas, níveis e variantes cruzadas via [Bulbapedia](https://bulbapedia.bulbagarden.net/wiki/Galar_Route_2) e [Serebii Pokéarth](https://serebii.net/pokearth/galar/route2.shtml). No terreno seco o catálogo separa encontros visíveis Nv. 5–7 dos ocultos Nv. 4–6; o lago a noroeste fica Nv. 38–40, e a margem opcional tem visíveis Nv. 40–43 e ocultos Nv. 37–40. Pesca, Curry e os cinco Pokémon visíveis de posição fixa são referências, sem coordenadas validadas.
- Seedot e Lotad são **alternativas nas versões originais**. Os pools Sword e Shield mantêm a mesma vaga com espécie distinta; nenhum sorteio unificado ou divisão artificial foi escolhido para Blue. Zigzagoon é a forma **Galar**, `[ZIGZAGOON,1]`, conferida no [PBS do Decades fixado](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/PBS/pokemon_forms.txt). Números separados de Magikarp 50%+9% reproduzem os slots de Serebii e equivalem aos 59% agregados da outra fonte. O Curry da margem soma 99,99% publicada por arredondamento; isso não é reponderado nem habilitado. Nenhum modificador de clima/horário é inventado.
- Lapras depende da insígnia sombria e da bicicleta aquática; Drednaw é informação da ilha e Obstagoon da margem noroeste, ambos com a dependência da bicicleta. Eventos raros também não recebem local/cooldown no Blue por este catálogo. Hop/Wooloo, diálogos e acesso ao Weald continuam fora.

## Grade exportável para futura QA

`galar_route02_encounter_catalog.py` produz somente uma ficha JSON com máscaras na grade de `RPG::Map`, índice zero, intervalos `[y, x_início_inclusivo, x_fim_exclusivo]`. O prefixo `main_grass_` usa as manchas conectadas de grama já desenhadas (181 células); uma linha nunca cobre os buracos nem atravessa estrada/ponte/terraço. Cada máscara nomeia as tabelas candidatas mas mantém `spawn_enabled=false`.

As quatro zonas opcionais ficam separadas:
- Lago superior de água genuína recebe somente referência do pool aquático tardio, com Water Mode desligado.
- Margem noroeste isolada aponta para seus pools tardios, mas nesta geometria ainda **não tem grama renderizada nem acesso**. O motor não deve consumir esse polígono como local de spawn ainda.
- Ilha e canal do sul **não** recebem pool randômico. A ilha só preserva o contexto referencial de Drednaw. O canal não herda a tabela do lago por proximidade.
- Pesca, Curry e posições fixas não são emitidas nos polígonos sem primeiro provar condições e posições adequadas.

A CI confronta os IDs/forma contra as definições PBS originais (por hash) e testa limites, não sobreposição e proteção dos bloqueios. O relatório é contrato para a QA futura; não equivale a passar, iniciar ou executar Game.exe e não sobe o número de mapas/terrenos.
