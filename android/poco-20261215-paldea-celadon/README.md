# MapID Android / POCO — atualização validada em 15/12/2026

Este diretório arquiva as correções aplicadas no jogo principal do JoiPlay, sobre a base Android Kanto v6 (`dd189222d8495457a0a7b667a89eac5fcce8792e`). Não é o instalador de Windows nem uma cópia completa do jogo.

- **Celadon:** música de cidade e estabelecimentos, tema original de líder para Erika, conexão de ida e volta com a Rota 16, guarita e casa do Fly (MapIDs 653–655).
- **Paldea:** os 11 mapas da abertura aprovados, integração no menu e no Agente Regional, seleção de música por mapa, batalha e vitória, restrita ao conjunto de Paldea instalado. A campanha completa, Kitakami e Blueberry não fazem parte desta atualização.
- **Verificação:** a cópia sem save confirmou 11/11 músicas de mapa, seleção de seis trilhas de batalha/vitória e reprodução de seis faixas de amostra. O jogo principal abriu até o menu com o áudio da abertura registrado. No principal não foi jogada a campanha nem carregado um save.

## Arquivos e montagem

Dentro do arquivo [`poco-20261215-public-source.zip`](poco-20261215-public-source.zip), `overlay/` contém exatamente os 288 arquivos de jogo não musicais conferidos localmente. O manifesto vincula esses arquivos e lista as 18 faixas originais instaladas (15 de Paldea e três de Celadon/Rota 16). As faixas comerciais não são redistribuídas aqui; monte com os seus próprios arquivos correspondentes aos SHA-256. Preserve também as faixas Kanto 21, 27 e 32 que já pertencem à base.

No ZIP, `boot/kalos-android-boot.rb.template` é a inicialização da instalação principal com **somente** o selo do recibo substituído por um marcador. O recibo local depende do caminho real, tamanho, timestamps e amostras do áudio no destino final. Emita um recibo novo com o coletor nesta pasta (ou com o [formatador e testes originais do commit d52dedcc](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/d52dedcc9e50b5d50ff3b7c8c9f7c4504a52569a/qa/paldea_opening_audio)). O coletor é somente de leitura no Android. Substitua a única ocorrência de `__PALDEA_AUDIO_RECEIPT_SHA256__` pelo SHA-256 do recibo antes de ativar o boot; instale o recibo em `Data/blue-paldea-opening/AudioReceipt.tsv`. Valide primeiro em cópia isolada e preserve a possibilidade de retornar ao boot anterior. Não copie tabelas globais de outra versão e não sobrescreva saves.

O recibo de um dispositivo não serve em outro. Nenhum save, identificador, log ou configuração pessoal do aparelho foi incluído.

SHA-256 do ZIP: `3db667e85dc52cbbedb27a0e756e95ef27bfee0bb1d5d91456bdb39a3425303a`.
