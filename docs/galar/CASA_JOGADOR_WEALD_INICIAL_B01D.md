# Galar B01d | casa do jogador e trecho inicial da Weald

Avanço de terreno após o [corredor B01c comprovado no Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47320717800). Dois mapas autorais destacados, sem campanha, instalação, publicação ou teste Windows nesta rodada. As reservas existentes já são de Galar: **7021 casa do jogador** e **7022 Slumbering Weald**; nenhuma outra casa ou ID novo.

| Mapa | Croqui autoral e limites |
|---|---|
| Casa do jogador, 34 × 13 | Quatro cômodos no mesmo piso, da esquerda para a direita: sala familiar, vestíbulo, cozinha e quarto. São 292 células internas conectadas. O vestíbulo e uma porta sugerida têm barreiras sólidas; nada cria outro cômodo, escada ou casa de NPC irrelevante. |
| Weald inicial, 35 × 26 | Aproximação de Postwick ao leste, caminho para oeste, ponte de seis células, bolsões de grama e curva ao norte. São 110 células de trilha conectadas; o riacho corta a passagem terrestre e não há outro caminho seco. O limite inicial da névoa continua selado; nenhuma trilha leva ao altar ou setor profundo. |

## Fontes e tradução visual

- [Interior da entrada de Sword/Shield](https://archives.bulbagarden.net/wiki/File:Player_House_Entryway_SwSh.png), [quarto do jogador](https://archives.bulbagarden.net/wiki/File:Players_house_female_players_room_SwSh.png) e [organização horizontal da casa](https://bulbapedia.bulbagarden.net/wiki/Player%27s_house#Galar). Manter ordem, corredor e ambientes, sem reproduzir móveis, mídia ou texto pixel a pixel. A paleta interna é a mesma auditada em Kanto Map278.
- [Entrada da Weald](https://archives.bulbagarden.net/wiki/File:Slumbering_Weald_entrance_SwSh.png), [interior na névoa](https://archives.bulbagarden.net/wiki/File:Slumbering_Weald_depth_SwSh.png), [percurso da primeira visita](https://marriland.com/sword-shield/walkthrough/grass-badge/slumbering-weald/) e [atlas GD05](../GALAR_GD05_ATLAS_VISUAL_E_TILES_KANTO.md). Traduzimos curva, ponte, grama e ambiente denso com a paleta externa já usada no Kanto (Map276); névoa de verdade, névoa profunda e história ficam para outra rodada. Nenhum mapa ou asset de Sword/Shield foi extraído/importado.

## Prova delimitada e o que falta

O builder `python qa/mapid_lab/galar_b01d_terrain.py <Kanto MapID Lab> <nova pasta de teste>` valida os dois IDs, origem da paleta, passagem de chão/móveis e o hash de cada saída. Escreve exclusivamente dois mapas selados e recibo na nova pasta. O CI leve verifica identidade, conectividade, rio/ponte, saídas fechadas e RPG::Map sem eventos nem encontros. Não lê nem escreve saves.

Não modelar pela metade mãe/Munchlax, escolha do inicial, batalha contra Hop, Wooloo, neblina animada, encontro de tutorial, o retorno pelo portão ou o desafio de lendário. O próximo passo é a comprovação nativa dos dois terrenos isolados em slot liberado; somente depois montar e auditar a ligação com Postwick e estados de campanha. Nenhuma saída de B01c mudou.
