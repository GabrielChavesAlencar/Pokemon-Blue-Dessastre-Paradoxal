# Montagem dos 78 redesenhos de Unova

**Contagem inicial:** 78 fontes visuais no [catálogo](REDESENHOS_APROVADOS_202612.json), 0 mapas novos montados com arte aprovada, 0 novos testados no Game.exe, 78 ainda por montar. Não conte as provas anteriores da campanha como provas dos redesenhos.

## Rota 1 V5 (MapID 4004)

O compilador `qa/unova_campaign/mount_unova_r01_v5.py` cria um delta para uma pasta nova usando o mapa anterior de uma cópia QA de BW1 e o PNG bruto aprovado. Ele fatiará a arte original em tiles sem redimensionar, preservará os MapIDs e destinos de saída, trará o medidor do canal para o ponto aprovado e ajustará apenas as duas posições de chegada em 4004 (Nuvema 4002 e Accumula 4005). O acesso oeste para a Rota 17 continua fechado. Não instala ou altera saves; não substituir o Tilesets.rxdata de outra build.

**Entrada pendente:** PNG bruto da Rota 1 V5, com SHA-256 `17e7952dd09c224583e544c3e070e32fe5865b903fc5910b82929d32ebd96969`. O comparativo tem outra assinatura e não serve como mapa. O ramo original de aprovação arquivou a malha e um verificador, não o PNG ou o projeto editável. O teste com uma imagem sintética prova apenas a montagem do delta e as portas, não a aprovação da arte ou o motor.

Antes de marcar o mapa como montado, exigir a imagem aprovada, saída compilada em cópia QA com registro dos arquivos alterados e teste de consistência das duas idas e voltas. Depois, em rodada Windows autorizada, conferir travessia e retorno, medidor, bloqueio de credencial, encontro na grama e recarga. A montagem não promove o resultado à `main` ou ao Android. 
