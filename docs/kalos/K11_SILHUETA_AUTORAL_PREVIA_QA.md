# K11 · prévia autoral da silhueta cenográfica

A [silhueta](../../qa/kalos_campaign/k11_original_silhouette.svg) é um vetor original deste lote QA, desenhado para o projeto conforme o [brief](K11_CAMARA_ARMA_FINAL_BRIEF_AUTORAL.md): três placas em leque, frisos sem símbolos de terceiros e pedestal escuro. Não foram extraídos pixels, imagens, sons nem geometrias de jogos, vídeos ou folhas externas. O cenário é imóvel, sem qualquer interação, mecanismo ou função de jogo.

O [teste](../../qa/kalos_campaign/k11_decor_preview.py) rasteriza em memória somente formas e cores literais do SVG 96 × 32. A cobertura deve caber exatamente nas três células bloqueadas do fundo (7,2), (8,2) e (9,2), mantendo todas as células de piso, o foco lendário, a aproximação e a soleira da prévia selada inalterados. O validador rejeita referências externas, handlers, recortes fora da área, deslocamento para o piso e uma receita já ligada a um portal.

**Não é arte aprovada, sprite de encontro, tileset nem arquivo do jogo.** Aprovação visual, identificação/arte do encontro, registro de MapID e comprovação física do evento ficam separados; a entrada pelo selo 4303 segue fechada. Não usar esta prévia em release ou instalador.
