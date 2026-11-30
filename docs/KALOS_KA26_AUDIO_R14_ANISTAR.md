# KA26 — referência sonora da saída de Lumiose à área de Anistar

O [catálogo inerte](../data/regions/kalos/ka26-audio-r14-anistar.json) começa na Rota 14. As avenidas e a Torre Prisma continuam no [recorte anterior](../data/regions/kalos/ka26-audio-coumarine-lumiose.json), sem duplicação. O JSON registra 29 símbolos em 10 categorias e 16 situações específicas; os caminhos e blobs Git das fontes estão fixados.

**Cobertura:** pântano R14; Laverre, Centro, Clube e ginásio de Valerie; Fábrica de Poké Bolas; R15/R16, alas do Hotel Perdido; Dendemille e serviços; Caverna do Gelo; R17 baixa; Anistar, relógio, Centro e ginásio de Olympia. R17 alta e ligação Anistar não são inferidas. A consulta de Anistar não prova melhoria Mega; não há áudio novo para Mamoswine, Flare, fábrica, hotel ou relógio.

**Contextos:** separar entrada no mapa de Surf nativo, desafio de treinador ou líder, concessão real de insígnia, visita ao presidente, serviço de golpes, gelo, luta e resgate de Abomasnow, e visita ao relógio. Cada contexto descreve o que seria preciso comprovar antes de um futuro vínculo. Nenhum vínculo está ativo.

**Análogos Kanto, só referência:** [regras da base](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/f6e7da40a4c81c2c72afccdda58301fe269d316f/data/kanto-music-rules.json) e [inventário](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/f6e7da40a4c81c2c72afccdda58301fe269d316f/data/kanto-music.json) documentam Rota #32, Centro #21, ginásio #25, referência cave Mt. Moon #34, treinador #11, líder #27, vinheta #29 e Surf #52. Nada disso comprova direitos ou aplicação em Kalos. Não criar arquivo de áudio, copiar título como caminho, ajustar loop/volume/fade ou deduzir fallback.

**Manter** escolha atual da engine/evento e personalização do jogador, inclusive ausência de áudio. Falta autorização de arquivos, gatilhos nativos ligados e comprovação de reprodução/loops/mix em Windows e Android.
