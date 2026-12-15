# MapID Android — checkpoint do POCO (14/12/2026)

Checkpoint de desenvolvimento que complementa \`android/poco-20261213\`. Nao e um instalador. Nao muda o Windows, a branch principal ou a versao do Google Play.

- Kalos: saida sul Laverre/14, habitats da Rota 7 nos dois trechos, Surf da praia ate a ilha da Rota 8 e TM19 regional (Roost). Os tres testes direcionados rodaram em uma copia descartavel no JoiPlay/mkxp-z; a instalacao principal recebeu os mesmos arquivos.
- Unova BW1: piloto de sete mapas entre Nuvema e Accumula, via New Game e NPC. Musica de encontro selvagem e de vitoria verificadas em jogo. Musicas de treinadores configuradas, sem teste de audicao. Nao e a campanha inteira.
- Decades: 206 mapas receberam gravuras compactadas com a composicao de tiles original preservada. Conferencia visual no POCO em Cherryhill.
- Kanto: Flash regional e mapeamento da musica original do Rock Tunnel no codigo.

\`overlay/\` contem apenas alteracoes de jogo. \`manifest.json\` lista SHA-256 por arquivo e os nove audios BW1 esperados da instalacao de referencia; os OGG originais nao sao redistribuidos aqui. O bootstrap Android depende das outras entradas instaladas da base indicada; nao copie essa pasta sobre uma build diferente sem validar os arquivos protegidos. Nenhum save, screenshot, arquivo temporario de teste, instalador ou log bruto faz parte deste checkpoint.

Sequencia: comparar os SHA-256, validar os audios existentes, verificar a pasta descartavel com JoiPlay/mkxp-z, e so entao incorporar o delta a distribuicao de destino. A gravacao de um save particular nao e necessaria para validar o delta.
