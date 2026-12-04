# Galar B01b | Wedgehurst, terreno exterior

Primeiro lote de [B01b](PLANO_EXECUCAO_WORKFLOWS.md), na sequência da Rota 1 (B01a). **Mapa autoral de laboratório**, não cidade integrada. São 38 × 30 tiles, com 143 células no percurso pavimentado, ponte de 3 × 2 tiles e 83 tiles de água da paleta Kanto Outside.

- Via estreita e ponte na chegada pelo sul, de Rota 1. Praça central dá acesso a pé aos três marcos; saída de Rota 2 segue ao norte, ainda fechada.
- Fachadas funcionais e distintas: estação larga a oeste/centro em Kanto âmbar, Centro Pokémon de telhado vermelho a leste da praça, laboratório de Sonia no extremo leste em azul-escuro. Telhados, rio e ponte são equivalências 2D da paleta já usada; nenhum pixel do Switch foi copiado. Sem inserir casas de NPC irrelevantes.
- Portas não têm transferência e as duas bordas são sólidas. Ainda não há entradas em interiores, trem, Centro ativo, eventos de Sonia/Hop, encontros, metadata de Surf ou desbloqueio R02. O Centro fica como fachada: **nenhuma nova reserva** para interior nesta etapa.
- Registro lido: Wedgehurst 7001; R01 7011, R02 7012, estação 7023 e laboratório 7024 como identidades de referência. Nenhum ID ou índice compartilhado é modificado.
- Builder: `python qa/mapid_lab/galar_wedgehurst.py <MapID Lab com Kanto> <nova pasta de teste fora do jogo>`. Exige hashes da paleta existente de Kanto e escreve só Map7001 + recibo isolados.

Referências: [atlas GD05](../GALAR_GD05_ATLAS_VISUAL_E_TILES_KANTO.md), [vista local de Sword/Shield](https://archives.bulbagarden.net/wiki/File:Wedgehurst_SwSh.png), [brochura oficial, exemplos Tudor](https://assets.pokemon.com/assets/cms2/pdf/video-game/sword-shield/Galar_Tour_Brochure_US.pdf#page=23), [sequência original de visita ao laboratório e Centro](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Sword_and_Shield/Part_2) e [percurso pela ponte](https://www.gamesradar.com/pokemon-sword-and-shield-walkthrough/3/). Fontes externas são referência de traçado e marcos, nunca mapas ou arte importáveis.

A checagem desta rodada usa a estrutura serializada, as identidades, a rota contínua sem bypass seco do rio, a falha quando a ponte/borda muda e a inexistência de eventos. O teste visual e a travessia no Game.exe continuam pendentes. O próximo recorte de B01b é o interior da estação, isolado e com o trem fechado; não ligar o corredor até a etapa B01c.
