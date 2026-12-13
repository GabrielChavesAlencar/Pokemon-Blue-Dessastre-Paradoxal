# Montagem dos 125 redesenhos de Unova

**Contagem inicial:** 78 fontes visuais no [catálogo](REDESENHOS_APROVADOS_202612.json), 0 mapas novos montados com arte aprovada, 0 novos testados no Game.exe, 78 ainda por montar. Não conte as provas anteriores da campanha como provas dos redesenhos.

## Rota 1 V5 (MapID 4004)

O compilador `qa/unova_campaign/mount_unova_r01_v5.py` cria um delta para uma pasta nova usando o mapa anterior de uma cópia QA de BW1 e o PNG bruto aprovado. Ele fatiará a arte original em tiles sem redimensionar, preservará os MapIDs e destinos de saída, trará o medidor do canal para o ponto aprovado e ajustará apenas as duas posições de chegada em 4004 (Nuvema 4002 e Accumula 4005). O acesso oeste para a Rota 17 continua fechado. Não instala ou altera saves; não substituir o Tilesets.rxdata de outra build.

**Entrada encontrada e confirmada:** PNG bruto da Rota 1 V5, com SHA-256 `17e7952dd09c224583e544c3e070e32fe5865b903fc5910b82929d32ebd96969`. O comparativo tem outra assinatura e não serve como mapa. O PNG bruto está no arquivo de artes fixado em `e0634cace8f5f201a2d0552fda00ac2b610820cf`; o SHA-256 foi recalculado a partir dos bytes. O teste com uma imagem sintética prova apenas a montagem do delta e as portas, não a aprovação da arte ou o motor.

Antes de marcar o mapa como montado, exigir a imagem aprovada, saída compilada em cópia QA com registro dos arquivos alterados e teste de consistência das duas idas e voltas. Depois, em rodada Windows autorizada, conferir travessia e retorno, medidor, bloqueio de credencial, encontro na grama e recarga. A montagem não promove o resultado à `main` ou ao Android. 

## Recebimento dos PNGs aprovados em lote

O [índice de assinaturas](FONTES_VISUAIS_PARA_MONTAGEM.json) lista candidatos de 75 desenhos. Nos outros três (Tubeline Bridge, exterior de Victory Road e pátio da Liga), a fonte não declara assinatura de PNG aproveitável: é necessária a fonte de edição ou nova comprovação. Não confundir um hash de composição, de uma variante alternativa ou de referência com o mapa bruto. Só a Rota 1 tem, no catálogo atual, a malha de caminhabilidade aprovada inteira já identificada.

A auditoria `python3 qa/unova_campaign/intake_approved_unova_art.py --folder <pasta-exportada>` encontra correspondências pelo conteúdo, independentemente do nome e de subpastas. Não altera nada, não lê saves e não envia arquivos. Mesmo uma correspondência não conta como montagem; cada mapa ainda precisa de camadas/passabilidade, donos e eventos preservados.

## Lote adicional

O arquivo visual de Unova soma 125 entradas aprovadas; os 47 interiores adicionais têm arte, mas nenhum MapID atribuído naquele índice. Verificar possíveis donos no registro central antes de mapear cada interior. O workflow `unova-r01-v5-static.yml` monta a primeira rota sobre o piloto UR03 em cópia temporária, sem liberar a campanha, rodar o motor ou publicar dados de jogo. O recibo é o critério da montagem estática.

## Ordem de execução (13/12/2026 às 19:03 BRT)

Montar os 125 primeiro. Conferir origem, dimensões, colisões, MapIDs, guardas e rotas de ida e volta durante a montagem; não executar novos testes no Game.exe/JoiPlay antes de fechar o lote. A Rota 1 V5 já tem o recibo nativo #49168462410 e não volta para zero. O workflow `unova-assembly-batch.yml` inventaria as entradas fixadas e fornece um recibo separado: uma imagem identificada não conta como mapa montado. Mantenha as contagens de montagem e testes separadas.
