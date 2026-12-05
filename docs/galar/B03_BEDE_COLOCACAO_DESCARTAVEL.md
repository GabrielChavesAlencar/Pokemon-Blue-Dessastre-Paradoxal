# Galar B03 · Bede colocado na primeira mina, somente em ambiente descartável

No [percurso original](https://marriland.com/sword-shield/walkthrough/grass-badge/galar-mine/), o jogador cruza a única ponte, encontra Bede no trecho norte da primeira mina e sai rumo à Rota 4. O [registro visual do original](https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/the-gym-challenge-part-1/galar-mine) confirma Bede na câmara final. Essa ordem está registrada em [B03_REQUISITOS_DE_CENA](B03_REQUISITOS_DE_CENA.md); não se inventa seu combate ou se pula Motostoke.

A montagem de QA usa a versão selada exata da [mina 7026](PRIMEIRA_MINA_SELADA_B03A.md). Ela insere **um evento local 1, nome Bede, em (37,6)**, ponto de autoria da câmara norte. A frente visual está para a chegada pelo sul (jogador em (37,7) olhando norte). O ID 1 só vale nessa cópia sem eventos prévios; não reserva ID no resto da campanha e não muda o registro de mapas. O gráfico 4×4 usado é o [substituto temporário de Kanto](B03_SPRITES_TEMPORARIOS_KANTO.md) já verificado, `trainer_PSYCHIC_M`, sem trocar a identidade de Bede.

- Página sem condições de história, parada, direcional e com colisão; a lista de evento é **apenas o terminador 0**. Sem script, conversa, combate, item, som novo, recibo, gravação de save ou teleporte. A folha de caminhada não vira sprite de batalha.
- Nenhuma boca se abre. O caminho seco interno continua possível em 47 passos no circuito principal e em 41 até o ramal, mesmo evitando o tile ocupado. A vitória real de Bede continua necessária para uma futura integração. **A presença de um sprite não valida essa vitória.**
- Ao tirar o único evento, a serialização volta byte a byte ao mapa aprovado. O GitHub Linux produz só o RXDATA temporário e recibo no runner; não carrega Game.exe nem envia arquivos do jogo. O mapa não é instalado em nenhum produto.

A etapa nativa seguinte é verificar leitura, pose, colisão e ausência de ação no Game.exe descartável, preservando a base Kanto e os três bloqueios. Não inicia combate, nem autoriza abrir as rotas.
