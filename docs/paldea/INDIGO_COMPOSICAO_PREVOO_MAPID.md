# Indigo Disk — composição estática MapID, sem inicialização

A [verificação #49638745803](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49638745803) leu 14 arquivos ZIP com SHA-256 fixado e publicou somente [um JSON não inicializável](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49638745803/artifacts/16926731199), ZIP `dbad3a57859f9d13d1d69c6e0975ef7d638560a5ddaca8cbf4a677ee7d9558e4`. Nenhum arquivo de jogo, slot de save, EXE, título ou instalador foi criado.

## O que combina sem sobrescrever o restante

- Blueberry 8082/8083/8084/8085 tem quatro posições privadas distintas na tabela pinada (62, 63, 64, 65). A prova monta só em memória os três recortes locais, com 54 células na Savanna, 45 no Canyon e 9 no Polar, preservando os 339 quadrados de água de Coastal e os atores. Coastal mantém o quiz; Lacey ID 8 não inicia batalha. Sem transição entre biomas adicionada.
- Códigos e colisão do laboratório preservam cinco eventos do final base; a condição nova apenas precede o elevador original. A entrada E06 e seu retorno têm destinos existentes. A trilha local de E10 tem 27 células; não existe caminho nativo E06→E10, nem atalho para E07–E09. Glimmora e a luta final continuam sem montagem executável.

## Conflitos reais

| Origem | Posição que o mapa referencia | Ocupante dessa posição no outro ramo |
|---|---:|---|
| Laboratório (Map8056), gerado na linha mínima da Área Zero | 34 | Academia, `PaldeaApprovedGeometry8031`. O catálogo antigo de Área Zero não contém o registro do laboratório dessa linha. |
| Profundezas (Map8057), catálogo Área Zero | 29 | Poco Path, `PaldeaApprovedGeometry8028`. No catálogo antigo, a posição 29 pertence de fato a Map8057. |

A tabela do catálogo antigo tem 30 posições, a linha atual de Blueberry tem 81. A primeira pré-imagem de Coastal (mesmo corpo Map8083) tinha só 76 posições; a composição usa a assinatura correta da etapa posterior. Substituir o arquivo compartilhado ou aproveitar os números de posição entre as linhas quebraria mapas existentes.

Antes de montar um pacote executável, é necessário obter uma pré-imagem assinada do alvo final e dos arquivos associados a Map8056/8057, preservar os registros atuais e planejar os índices privados das duas paletas na tabela alvo. Depois, reconciliar Map8002, MapInfos, map_metadata.dat, map_connections.dat, encounters.dat e a ordem de Scripts/PluginScripts sem copiar tabelas inteiras. Os papéis de Academia e Central Plaza (8081/8086) e cavernas/interiores 8087–8091 ficaram fora deste pacote. Mídia original de Lacey e da câmara continua pendente. A verificação não abre nem testa o jogo.
