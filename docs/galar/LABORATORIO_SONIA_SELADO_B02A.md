# Galar B02a · salão de Sonia, original e selado

**ID 7024** já pertence exclusivamente à reserva `galar:swsh:sonia_lab` (Laboratório de Sonia). Não foi criado nem alterado registro. A fachada de Wedgehurst (7001) permanece como estava. Este lote não representa a casa de Magnolia (7025).

## Referência e recorte

A [captura direta do laboratório em Pokémon Sword/Shield](https://archives.bulbagarden.net/wiki/File:Pokemon_Research_Lab_SwSh.png) mostra a mesa comprida ao centro, cadeiras azuis dos dois lados, duas massas de estantes, equipamentos laterais, escada à esquerda e guarda-corpo na parte alta. O [percurso original](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Sword_and_Shield/Part_2) confirma que esse é o laboratório da primeira visita de Sonia. Nenhum frame, piso, sprite ou pixel de Sword/Shield foi copiado.

O salão é um **desenho novo de 32×22** só para a parte comprovada da cena, não uma planta 1:1. A porta sul e seu cap são a adaptação 2D coerente com a circulação do projeto (sem atribuir posição interna no jogo original). A escada e a parte superior são silhuetas sólidas: sem segundo andar, atalho ou corredor jogável inventado. As cadeiras, a mesa e os equipamentos são decoração bloqueada, sem evento. Não há NPC, inicial, cena com Sonia/Yamper/Hop, fala, flag, Pokédex, warp, viagem ou encontro. O lab **não** desbloqueia a Rota 2.

## Paleta e resultado

Usei `Interior general`, a paleta Kanto já adotada no jogo, SHA-256 `4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440`. A leitura apenas de referência confirmou as tabelas reais e que as **29** peças escolhidas aparecem no laboratório de Oak e/ou na casa do jogador da fonte Kanto (Map006/Map007 no arquivo original; IDs de referência do MapID Lab 277/278). A paleta tem cadeira azul, escada, livros e equipamento, portanto nenhum substituto desenhado ou sprite emprestado de NPC foi necessário.

A serialização em memória com o slot autenticado da fonte, 3, resultou em SHA-256 `428194e6fa9e4d6d5b38bece169f837c1f0adca7b2ee9c29a8a1e00845c42cde`. São **389 células caminháveis conexas**, **315 sólidas**, seis aproximações verificadas (vestíbulo, corredor, escada, duas estantes e janela) e **três limiares selados**. CI confere essa projeção numérica, não coleta/expõe o pacote ou a imagem. Código `qa/mapid_lab/galar_sonia_lab.py::stage` só prepara o mapa e recibo em scratch novo depois de autenticar os papéis Kanto montados, sem modificar índice/instalador.

**Aceitação:** terreno autoral estático, sem Windows, motor, instalação ou novas conexões. Próxima prova própria depende da porta real de ida e volta e da futura interação com Sonia sob ordem da campanha. Nem a orientação com Hop nem o portão R02 avançam por conta deste terreno.
