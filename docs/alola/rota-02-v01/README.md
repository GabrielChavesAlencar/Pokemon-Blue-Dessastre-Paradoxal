# Rota 2 de Melemele — MapID 6011 — v01 USUM aprovada

- Base do projeto: `qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4`.
- 40 × 36 tiles, ao norte para cima. PNG limpo: 1.280 × 1.152 px (32 px/tile). Comparação usa a prévia a 16 px/tile, sem suavização; a referência é um esquema sem escala, não uma captura do motor.
- Matriz repintada em três camadas, com IDs do atlas Kanto FRLG Outside autenticado. A referência não fornece pixels ao mapa novo. Folha Outside SHA-256: `269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650`. PNG limpo SHA-256: `fa6fa5fe2a6cf37781429fbf29169a92db0e02bbc3882339cbe1778f1d2102a8`.
- A rampa 3D foi interpretada como caminho em diagonal, com encostas separadas pelo terreno, o laço superior contorna um rebaixo, e árvores inteiras fecham a mata. A casa de Guzma, o motel e o Centro Pokémon são referências visuais; não se adicionaram interiores, eventos ou MapIDs. O desenho prioriza a posição relativa do original. O maciço externo e a pequena indicação de água a oeste são margens ilustrativas.
- Caminho autoral verificado em 2D por contiguidade ortogonal; as passabilidades direcionais, colisões, scripts e saves ainda precisam de testes de integração após o aceite. Nenhum workflow desta revisão foi executado.

## Aceite e reprodução

- Gabriel aprovou a v01 exata em **10/12/2026**. O aceite é visual. A matriz aprovada é [`map6011_usum_v01.json`](./map6011_usum_v01.json), SHA-256 `0df35de44ea794ea8c6bf4c64d74a957a67b4377b42a59775344af7a1b22591a`.
- O [renderizador](./render_approved.py) reconstruiu o PNG aprovado byte a byte com as folhas já usadas no projeto. Nenhuma folha de tiles nem imagem de referência é redistribuída aqui.
- Prévia versionada neste ramo; **não** substitui o mapa atual. O desenho tem peças de árvore em (22,0) e (22,1), no lugar do limiar selado da Rota 3, e não tem uma porta funcional em (36,2). Integrar sem migração alteraria esses pontos de acesso. Não exportar por cima do Map6011 de QA até decidir o encaixe e validar as duas pontas. Não criar um acesso adicional nem abrir a Rota 3.
- Reproduzir localmente com Pillow: `python render_approved.py map6011_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota02.png`.

## Referências consultadas
- [Guia Koro: Rota 2 em USUM](https://pente.koro-pokemon.com/usum/map-route-2.shtml) · esquema reproduzido no painel esquerdo para comparação, com motel, casa de Guzma, Centro Pokémon, seis passagens e o circuito alto.
- [Guia Game-e: Rota 2 em USUM](https://game-e.com/pokemon-usum/map-road-meremere/02.php) · segundo esquema consultado para confirmar a posição relativa dos acessos.
- [Mapa de Sun/Moon no Bulbagarden Archives](https://archives.bulbagarden.net/wiki/File:Alola_Route_2_SM.png) · identificado como SM, não é a fonte da geometria entregue. [Rota 2 por versão e conexões](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_2): Big Wave Beach é o ramal de USUM, não se misturou com a rota de SM.

## Passagens e compatibilidade

O estudo provisório anterior de 35 × 25 não é o baseline executável de QA. O plano de QA tem 40 × 36 e nascia com zero eventos; o recorte nativo para Verdant encena uma transição de ida e volta em ambiente descartável. Preservar MapID e tamanho não significa preservar posição de evento, transfer ou compatibilidade de saves: **as coordenadas de desenho abaixo não são propostas aplicadas ao motor**. Antes de integrar, resolver as diferenças com o baseline sem abrir passagens só porque aparecem na arte.

| Passagem no guia USUM | MapID alvo | Tile visual v01 | Baseline QA/observação |
|---|---:|---|---|
| Hau’oli (sul) | 6001 | (13,35) | Aproximação (13,34); transferência ausente no plano selado. |
| Big Wave Beach (oeste) | 6035 | (0,19) | Aproximação (1,17); transferência ausente no plano selado. |
| Cemitério de Hau’oli (leste baixo) | 6033 | (23,28) | Aproximação (38,27); transferência ausente no plano selado. |
| Campos de Frutas (leste, junto ao motel) | 6034 | (15,16) | Aproximação (38,7); transferência ausente no plano selado. |
| Verdant Cavern (ramal nordeste) | 6032 | (37,9) | Existente no recorte nativo de QA: face (36,2), aproximação (36,3). Preservar essa lógica e tratar a divergência visual antes de aplicar. |
| Rota 3 (nordeste) | 6012 | (39,3) | Limiar QA em (22,0), aproximação (22,1), selado. Não abrir nem remover o controle de história. |
| Motel / Casa de Guzma / Centro Pokémon | — | — | Visual; nenhuma nova porta ou transferência na matriz. |

Fontes do baseline: `qa/mapid_lab/extended_registry.json`, `qa/mapid_lab/alola_route02_layout.json`, `qa/mapid_lab/alola_route02_route03_boundary.py` e `qa/regions/alola_campaign/alola_route02_verdant_native.py`.
