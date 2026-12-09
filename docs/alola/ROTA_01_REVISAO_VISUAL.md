# Alola USUM — primeira revisão visual da Rota 1 (6010)

**Estado:** desenho separado para revisão. O roteiro Windows continua usando os mapas anteriores. Nenhuma alteração em conexões, eventos, outros mapas, registro central, instalador, saves ou distribuição.

## Referências

- [Guia de Gabriel](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/docs/mapid-referencias-visuais-pokeclicker/docs/MAPID_REFERENCIAS_VISUAIS_POKECLICKER.md).
- [Rota 1 em Melemele](https://wiki.pokeclicker.com/#!Routes/Alola_Route_1) e [Rota 3 para conferir o limite](https://wiki.pokeclicker.com/#!Routes/Alola_Route_3), consultadas em 09/12/2026. A imagem regional enviada por Gabriel permitiu recortar o caminho a leste da ilha, sem incluir a cidade ou o trecho norte da Rota 3. A imagem externa não está no repositório nem na distribuição.
- [Captura da Rota 1 no USUM](https://archives.bulbagarden.net/wiki/File:Alola_Route_1.png): confirma terra, vegetação, desnível, costa e um marco de orientação. O recorte regional é referência de forma e vizinhança, não uma planta de jogo tile por tile.

## Desenho e validação

As três camadas propostas estão em [alola_route01_visual_candidate.json](../../qa/regions/alola_campaign/alola_route01_visual_candidate.json), 34×29, com tiles Outside de Kanto/FRLG auditados. A baía vira uma costa que recua, o caminho contorna uma clareira, o mirante se abre para o mar e o relevo ganha dois níveis. A única fachada é a do início. Nenhum pixel da imagem da Wiki foi incorporado.

Permanecem as coordenadas de aproximação da casa, escolha do inicial, encontro com Hau e escada para Iki. Na bancada estática, 65 posições dos caminhos certificados e ações permaneceram transitáveis pela tabela real do tileset; os dois limites antigos continuaram fechados. Algumas áreas fora desses caminhos ganharam obstáculos, portanto isso não equivale a colisão integral testada no motor.

Depois da aprovação visual, a próxima etapa é compor só o setor principal da Rota 1 com a geometria compartilhada do 6010, sem redesenhar Hau’oli Outskirts, e retestar no Windows os dois sentidos das conexões e os eventos originais. A Rota 3 não foi alterada.

## V2 — traçado mais próximo do recorte de Melemele

A forma foi refeita, não apenas decorada: o caminho desce do quadrante norte/oeste, vira para leste, acompanha a enseada, contorna a ilha de vegetação e vira para sul junto à casa. Ao sul, os patamares baixos, tufos de relva e rochas acompanham a composição do recorte. As peças continuam sendo Kanto/FRLG; a árvore central não é uma palmeira copiada. Não há pixels da referência na candidata.

[Tilemap visual V2](../../qa/regions/alola_campaign/alola_route01_visual_v2.json) tem 36×20, com entrada da casa, Hau, inicial, mirante e aproximação a Iki indicados em coordenadas **propostas**, não reutilizados da V1. A bancada com as tabelas de passagem e prioridade de Kanto conectou os seis pontos em 350 tiles internos. A V2 não substitui a V1 nem o mapa testado; precisa de encaixe no 6010 composto, revalidação das primeiras ações e conexões em cópia do Game.exe antes de qualquer uso em campanha. Nenhuma mudança na Rota 3, Outskirts, IDs, saves ou instalação.

## V3 — morros, patamares e bordas reparados

Revisei todo o relevo do trecho: o morro a oeste e os dois patamares ao sul agora são linhas contínuas com as quinas nativas de Kanto voltadas no sentido correto, sem as barras de pedra soltas da V2. A enseada tem reentrâncias de areia, contorno de pedra ou grama conforme o trecho e uma faixa de terra visível entre a estrada e a água. Mantive a casa e os seis pontos propostos; a verificação estática aos seis pontos encontrou 347 células internas conectadas com as tabelas do tileset autenticado. O [tilemap V3](../../qa/regions/alola_campaign/alola_route01_visual_v3.json) não foi colocado no jogo; o encaixe, colisões e eventos de campanha dependem de aprovação e da futura rodada Windows.

## Aceite visual de Gabriel — 09/12/2026

A **V3** foi escolhida como base visual da Rota 1, com polimento fino ainda em aberto. A referência aprovada é [alola_route01_visual_v3.json no commit original](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/d9915132bd061d9d9f29d7ebe8b6adaa6a52f209/qa/regions/alola_campaign/alola_route01_visual_v3.json). Não equivale a aprovar a substituição do Map6010 composto ou publicar o instalador. O próximo desenho é a **Rota 2**, antes da Rota 3.
