# AL01k · passeio do pátio da Escola (Windows em fila)

A prova Linux AL01i–j da [planta 6030](ALOLA_ESCOLA_PATIO_AL01I.md) já validou 840 células conectadas e a colisão das 1.044 células contra o Outside original. O driver hospedado está **estacionado**: a publicação destes arquivos no ramo exterior não aciona Windows. O controlador pode criar `qa/mapid-alola-trainers-school-native` na mesma revisão e avançá-lo em commit para o caminho do workflow, respeitando a única vaga pesada. Não disparar em PC, Codex ou save do jogador.

Primeiro roda o baseline descartável Kanto para compilar. Em seguida, monta apenas Map6030 no temporário e usa o motor para mover-se de uma origem controlada pelo pátio, quadras oeste e leste, porta imóvel, grama ocidental e volta ao ponto inicial. **106 passos e três recusas** são obrigatórios (porta, cerca e borda da Rota 1). O exportador recusa ocupação prévia de 6030. Verificar os 385 arquivos anteriores, todos os registros anteriores e Tilesets byte a byte; nenhum outro mapa de Alola e nenhum save pode aparecer. Apenas recibo, nunca artefato de mapa ou arte externa.

Não representa travessia real da Rota 1, encontro, NPC, história, integração ou prova do instalador.
