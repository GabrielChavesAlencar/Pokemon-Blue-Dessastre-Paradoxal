# HS06 — montagem isolada do prólogo e dos mapas de Hisui

**Estado:** código preparado e publicado somente na branch de Hisui; nenhuma montagem executada, nenhum MapID atribuído, nenhum arquivo nativo, teste, workflow, save ou instalação tocados.

## Lote de montagem

- `staging_catalog.json` classifica **43/43 artes aprovadas** em 7 exteriores e 36 plantas internas. I12 e I13 são apenas modelos de tenda; ficam sem MapID independente. Salas de serviço e pedidos só entram numa etapa após provar a função. A arena de Arceus continua à parte, em revisão visual.
- O primeiro pacote cobre **3 plantas**: Jubilife com Praia, campo de treino e vila; alojamento (I01); Galaxy Hall 1F (I02). A entrada da praia usa a aproximação seca como referência, não o marcador original na água. Nenhuma coordenada gráfica conta como spawn do jogo.
- `approved_map_payloads.py` lê PNGs e matrizes pelos hashes aprovados, preserva as 3 camadas e a escala de 32 px, e exige uma tabela revisada de tradução do tileset. O código 48 da arte, que representa água composta, não pode virar autotile por coincidência numérica.
- `stage_qa_geometry.py` prepara blobs de geometria desconectada na memória com nomes simbólicos, usando o serializador de mapas já empregado pelo projeto. Não escreve `MapInfos.rxdata`, `Tilesets.rxdata`, `Scripts.rxdata` ou Map###.rxdata instalado. Não acrescenta eventos, encontros ou áudio. Preparar um blob não prova colisão, spawn ou jogabilidade.
- `opening_native_port.rb` prepara a entrada dos eventos do prólogo. As capturas de treino não entram no time ou na mochila; a escolha permanente do inicial exige recibo único do jogo para a mesma espécie. A progressão local continua condicionada aos eventos auditados no mapa.

## Bloqueio verificado: titularidade de MapIDs

Na revisão de `main` `f78be1bce7665c6f54378b069742817769b25baf`, o [registro central](../MAPIDS_REGISTRO_CENTRAL.md) ainda indica zero IDs de Hisui. O [alocador atual](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/f78be1bce7665c6f54378b069742817769b25baf/qa/mapid_lab/registry.py) enumera dez donos e **não reconhece Hisui**. O bloco 9000–9999 é de `base` pela regra do alocador, mesmo que esteja vazio nesse snapshot. Não é um bloco livre de Hisui.

`qa_reservations.py` recusa uma montagem sem decisão central e sem censo completo da mesma cópia descartável Windows: índice, arquivos físicos, transferências, metadados, ligações, referências de script/save e PRs concorrentes. Não sugere número e não muda o alocador. Uma extensão do registro ou outro espaço aprovado exige revisão explícita da política e da instalação-alvo.

## Próxima frente sem depender da reserva

A próxima parte programável é a ligação dos eventos em Praia → Campo → Portão → Alojamento → Galaxy Hall (ações locais, recibos e retorno), e a montagem neutra por símbolos para censo de terreno. Para vincular fisicamente as três primeiras plantas, será necessário o proprietário Hisui e um alvo QA com índice, arquivos e hashes verificados. Não começar testes nesta fase.
