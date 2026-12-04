# Galar GD06 | piloto de terreno de Postwick (MapID Lab)

Entrega **de terreno autoral**, seguindo [GD03](GALAR_GD03_DESENHO_E_PRIMEIRO_RECORTE.md) e [GD05](GALAR_GD05_ATLAS_VISUAL_E_TILES_KANTO.md). É o exterior de Postwick, **não** é o módulo D01 inteiro. Esta entrega não instala o mapa, não abre acesso pelo NPC e não muda a contagem de mapas jogáveis.

| Elemento | Como ficou no piloto |
|---|---|
| Casas do jogador e de Hop | Duas fachadas com recuos, cercados e acesso a pé pela frente; a casa de Hop fica a leste/nordeste. Os interiores e seus eventos ainda não existem neste piloto. |
| Quintal de Hop | Área aberta, pavimentada e cercada, sem iniciais, batalhas ou gatilhos por enquanto. |
| Rota 1, a norte | Caminho de terra contorna o lado leste, sobe e termina a um tile da borda bloqueada. |
| Slumbering Weald, a oeste | Ramal oeste/sudoeste ao lado da casa do jogador, com o limite fechado. |
| Cenário | Vila rural compacta de 36 × 26 tiles, uma malha própria de caminhos, grama, árvores e cercas. Sem casas de NPCs irrelevantes. |

### Referências de Sword/Shield

- [Pokémon.com: Galar Spotlight](https://www.pokemon.com/us/features/remember-the-region-galar-spotlight) e [brochura oficial de Galar, p. 6](https://assets.pokemon.com/assets/cms2/pdf/video-game/sword-shield/Galar_Tour_Brochure_US.pdf#page=6): Postwick é a vila inicial rural, lar de jogador e Hop.
- [Postwick: vista local](https://archives.bulbagarden.net/wiki/File:Postwick_SwSh.png), [casa do jogador](https://archives.bulbagarden.net/wiki/File:Postwick_Player_house_SwSh.png) e [mapa regional](https://archives.bulbagarden.net/wiki/File:Galar_Postwick_Map.png), reunidos em GD05: referência de cenário e materiais, não de escala.
- [Percurso de Postwick no início](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Sword_and_Shield/Part_1) e [saídas por norte/oeste](https://bulbapedia.bulbagarden.net/wiki/Postwick): separação entre Rota 1 e o ramal da floresta, com o quintal de Hop distinto.

As distâncias e alturas foram reduzidas a uma malha em 2D. Telhados, piso, árvores e cercas usam as equivalências já disponíveis no Kanto. Nenhuma captura, pixel, malha 3D, outro mapa, interior, roteiro ou arquivo do jogo de referência foi incorporado ao repositório.

### Identidade e reprodução

- `galar:swsh:postwick` é a única reserva **7000** em `qa/mapid_lab/extended_registry.json`. O cadastro de candidatos continua `reference_only` e o registro central não é modificado pelo piloto. Rota 1 (7011), Casa do jogador (7021) e Slumbering Weald (7022) não são alocados nem montados nesta etapa.
- O builder resolve a paleta já montada de Pallet, papel Kanto FRLG #5, MapID Lab **276**, e exige identidade de `Outside.png` e das tabelas originais de colisão, prioridades e terreno. Basta a instalação do Lab com Kanto; não pede um novo download.
- O teste estático e a leitura da arte original foram feitos com a paleta confirmada do arquivo FRLG já autorizado. O grid tem **69 tiles existentes** e **564 de 564 células estaticamente livres conectadas**. O Marshal para o slot original da paleta foi lido de volta. O slot da paleta é resolvido novamente quando se usa o builder no Lab, portanto o hash do arquivo montado pode ser diferente do hash do teste.
- Para montar o arquivo solto em uma execução futura, use `python qa/mapid_lab/galar_postwick_pilot.py <jogo MapID Lab> <nova pasta de teste fora do jogo>`. Saída: `Map7000.rxdata` e um recibo JSON. O jogo, catálogo, índices, lançadores e saves são apenas lidos ou não acessados; nada é promovido, instalado ou publicado.
- Próxima prova: inserir a identidade em **um índice temporário** para teste Windows, abrir o mapa e caminhar entre as seis âncoras, verificar o visual e negar as duas saídas ainda não montadas. D01 só fecha com os destinos físicos de Rota 1 e Wedgehurst, a volta e o estado de floresta; não avançar com teleporte substituto ou marcação de campanha concluída.
