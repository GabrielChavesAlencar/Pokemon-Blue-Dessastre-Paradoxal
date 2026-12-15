# Hisui — redesenho dos mapas de Legends: Arceus

## Procedimento
1. Inventariar os locais por missão e área. Classificar em exterior, interior, caverna, arena ou setor; não contar cada nome como um MapID.
2. Usar mapa e capturas do próprio **Pokémon Legends: Arceus** para posição, escala relativa, orientação, desníveis e saídas. O detonado confirma a ordem de passagem, não substitui a referência visual.
3. Desenhar em grade 2D usando tiles auditados do projeto. Apresentar prévia ao lado da referência (não incorporar a captura original aos assets), com zoom nas transições e legenda de níveis. Só arquivar como aprovado depois da revisão.
4. Antes da montagem, conferir o registro central, o titular de cada ID e as colisões. Nenhum ID foi reservado para este rascunho. Arte montada, teste no motor e campanha jogável são métricas distintas.

## Fila inicial — seis blocos geográficos

| Ordem | Bloco | Primeiros marcos para recortar | Observação |
|---|---|---|---|
| 1 | Jubilife Village | Prelude Beach, campo de prática, portão costeiro, Canala Avenue e ponte, Galaxy Hall, alojamento | Separar fachada, interiores e circulação da vila. |
| 2 | Obsidian Fieldlands | Fieldlands Camp, Aspiration Hill, Horseshoe Plains, caminhos até Grandtree Arena, Lake Verity | Distinguir o percurso inicial das áreas abertas mais tarde. |
| 3 | Crimson Mirelands | Mirelands Camp, Solaceon Ruins, Diamond Settlement, Brava Arena, Lake Valor | Marcar lama, água e bordas altas como tipos diferentes. |
| 4 | Cobalt Coastlands | Acampamentos, costa, Firespit Island, Molten Arena | Não unir ilhas por uma faixa de terra inexistente. |
| 5 | Coronet Highlands | Highlands Camp, Wayward Cave, Ancient Quarry, Moonview Arena, Temple of Sinnoh | Separar galerias e níveis reais; não inventar rampas. |
| 6 | Alabaster Icelands | Snowfields Camp, Snowpoint Temple, Icepeak Arena, Lake Acuity | Distinguir o exterior do templo de seus interiores e conservar as escadas. |

O total de mapas individuais depende do inventário fino e da divisão em setores. Ancient Retreat deve ter levantamento próprio quando a sequência das missões o exigir. Pós-jogo e caminhos opcionais ficam marcados à parte; não abrir acesso no desenho por conveniência.

## Lote 01 — primeira prévia: Prelude Beach + campo de prática
- Âncora oeste/sudoeste: praia pequena, píer e embarcação; cabana vista por fora, sem interior inventado.
- Âncora sudeste do portão costeiro: campo de prática, separado da areia. Conferir o percurso físico praia → campo.
- Âncora norte: saída em direção ao portão costeiro; não confundir com o portão de expedições usado para ir a Obsidian Fieldlands.
- Próximo recorte, separado do primeiro: portão costeiro → Canala Avenue → ponte sobre o Milkiwa → Floaro Main Street / Galaxy Hall.
- Para a primeira revisão: bordas contínuas de areia/água, três marcos reconhecíveis (píer, campo e portão), passagens com destino e orientação claramente marcados, cabana sem portal e sem acesso direto a Obsidian Fieldlands.
- A geometria não ativa tutorial de captura, não libera viagem, não cria NPC nem modifica o registro. Esses itens terão sua própria verificação quando a arte for aprovada.

## Referências
- [Site oficial: Hisui, Jubilife Village e Obsidian Fieldlands](https://legends.arceus.pokemon.com/en-gb/story/).
- [Captura do mapa de Jubilife Village no jogo](https://bulbapedia.bulbagarden.net/wiki/File:Jubilife_Village_Map.png), para comparação.
- [Praia, campo de prática, avenida e ponte](https://bulbapedia.bulbagarden.net/wiki/Jubilife_Village#Sublocations).
- [Ordem dos acontecimentos do prólogo](https://bulbapedia.bulbagarden.net/wiki/Appendix:Legends:_Arceus_walkthrough/Section_1).
- [Registro de MapIDs do projeto](../../qa/mapid_lab/extended_registry.json).

**Estado inicial:** 6 blocos inventariados em alto nível; 0 artes prontas, 0 IDs atribuídos e 0 testes no motor. Não houve mudança em Paldea, `main`, instalador ou saves.
