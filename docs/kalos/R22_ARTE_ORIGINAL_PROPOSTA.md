# R22: prova visual de dois tiles originais
Novos desenhos originais para o recorte R22, em pixel art 32×32 estática. O corpo mostra uma faixa de água em queda entre duas bordas de pedra. A crista começa com água calma ao norte, forma espuma no ressalto, estreita para o centro e termina exatamente no topo do corpo. Azuis, ciano e pedra em blocos, sem antialiasing, foram escolhidos para um visual GBA/Kanto. O corpo pode se repetir verticalmente sem ruptura entre os pixels da primeira e da última linha. Não depende de arquivo gráfico de jogo para desenhar e não usa pixels copiados, traçados ou extraídos da ROM, da paleta Dormant Decades ou do donor Kanto.

| Arte de QA | Nome do arquivo | SHA-256 |
| --- | --- | --- |
| Corpo | `qa/kalos_r22/artwork/waterfall-r22-body-proposal.png` | `2d6dc7cfadccf387f948e7872fbfe17ac640f101f6c6eed33ad1ef97b56eb0e8` |
| Crista voltada para a piscina | `qa/kalos_r22/artwork/waterfall-r22-crest-proposal.png` | `84ab1de9f17f4f6e652b871a489e93e53e0eeb36a7638ed892d064f0f13fa9ee` |

`qa/kalos_r22/authored_waterfall_art.py` contém os pixels desenhados por código e regenera os PNGs deterministicamente, byte a byte. `qa/kalos_r22/artwork/waterfall-r22-original-proposal.json` registra origem, estado `ART_PROPOSAL_REVIEW_PENDING`, dimensões e digests. Não é recibo de aceite. As imagens são arquivos novos de QA; nenhum asset oficial, entrada de paleta, autotile, ID, política de passe, warp ou launcher foi modificado.

## Inspeção offline, aceite e integração são coisas diferentes
1. A prova visual e os testes aqui permitem examinar proporção, direção da espuma, contorno, origem dos pixels e continuidade de borda. Não garantem uma aparência no zoom, tileset ou motor real. Não há animação nesta proposta.
2. Se a arte for aprovada **separadamente**, uma fonte autorizada pode emitir o recibo exigido por `detached_palette_clone`: schema 1, escopo exato `DETACHED_KALOS_R22_STATIC_ATLAS_QA`, decisão `OWNER_AUTHORED_REVIEWED` (ou autorização comprovada, quando de fonte externa), referência auditável e SHA dos **dois** arquivos acima. O manifesto desta alteração deliberadamente não tem essa forma. `bind_after_review` reusa o contrato, recebe o recibo externamente e recusa prosseguir sem ele ou com bytes trocados. Não escreve o jogo.
3. Mesmo aprovada e gerada a cópia destacada, a aceitação no jogo exige montar com a paleta **exclusiva de R22** sem alterar Kanto, validar os tiles e seu aspecto real no motor, observar subida e retorno com licença local, confirmar compatibilidade dos dois canais e passar pela autorização de lançamento. Até lá, mantém a cascata selada na versão jogável.

## Teste
`python -B -m unittest discover -s tests -p test_kalos_r22_authored_art.py -v` verifica formato, repetibilidade, hashes, encaixe dos pixels, bloqueio sem aceite e composição com paleta sintética destacada. O recibo artificial existe apenas dentro da fixture de teste, não é fornecido em arquivo. O código não chamou Game.exe, não usou assets de terceiros, não instalou nem publicou.
