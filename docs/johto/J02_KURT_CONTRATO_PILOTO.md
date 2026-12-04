# Johto J02 — recibo de fonte do piloto Kurt

**04/12/2026 (BRT) • Johto isolado • fonte e teste estático, não jogável.**

- [Triagem dos 18 interiores](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47306740502): 11 são apenas diálogo; 5 são candidatos a loja/cura; Kurt é 1 candidato com missão/item; a casa associada a Silver fica em revisão.
- [Prova do produtor da prévia e do terreno original](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47307292084), job 144953426646, revisão `2269edd48cd3c8c714e0d61e616467759e942c2d`: 3 testes estáticos. O produtor real da prévia foi exercitado em objetos descartáveis em memória [pelo verificador](../../tests/check_johto_j02_kurt_preview_receipt.py); nenhum cenário de jogo ou arquivo de sala foi gerado.

| Camada | Identidade e resultado |
|---|---|
| Prévia legada do projeto | Proprietário lógico `JOHTO/AZALEA_KURT`. A porta no antigo Map603 (39,17) usa comando nativo 201 e chega ao antigo Map696 (7,8), voltada para baixo. A saída em (7,9) retorna a Map603 (39,18), voltada para baixo. As duas páginas são de toque. |
| Evento e progressão | `BlueJohtoAzalea.kurt` só aparece com a opção de história de Azalea. Sem ela, o produtor original deixa o residente genérico. Sala sem residente ou com dois residentes é recusada. A fonte da missão consulta insígnia/estado de Slowpoke Well e prepara Fast Ball uma única vez; o teste não concede item. |
| Terreno original de Azalea | Fonte do autor Map082, chave `johto:author:map_082`, existente no laboratório MapID como Map1005. Arquivo bruto SHA-256 `41e019a029e7620fd21edf6224c8d7642a3cab551426477bfce178947631faf6`; 58×54, **zero eventos**. Nas posições históricas (39,17) e (39,18), máscara do piso simples = 0 nos dois sentidos. Isso comprova compatibilidade geométrica local, não porta. |
| Identidade dos insumos | Índice e tileset do autor autenticados; arquivo de origem de AenaonDusky/AenaonDogsky, [link direto do autor](https://www.eeveeexpo.com/resources/828/), SHA-256 `0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2`. Os cinco blobs de fonte legada constam no recibo do workflow; alterações exigem revisão nova. |

**Permissões e escopo:** a auditoria baixa os bytes da fonte autorizada para leitura no runner e não os publica. Não há comprovação de direito de redistribuir mapas, gráficos ou índices do autor. O pacote de terreno não fornece o interior Kurt. O 696 acima é a identidade histórica da prévia, não ID autorizado no MapID; nenhum ID novo foi reservado. A fonte antiga v1 e a versão atual do autor não têm o mesmo hash. Nada mudou em `main`, no instalador, no registro central ou na instalação.

**Para promover candidato a piloto montado:** (1) fonte/autoria e permissão exatas da sala/materiais, (2) revisão da fachada, ator, saída e retorno sobre os bytes físicos selecionados, (3) recibo de proprietário exclusivo para a nova composição e ID, e (4) compilação nativa isolada com validação própria depois. Até lá, **0/1 pilotos nativos aceitos** neste recorte; J02 não está encerrada.
