# G02 | Laboratório de Wedgehurst e portas em pré-montagem

**Não é atualização do instalador.** O arquivo do laboratório está em formato RGSS no diretório temporário de QA, sem eventos ativos. O candidato de porta recíproca foi serializado separadamente; ele não foi instalado em Wedgehurst nem no laboratório. Nenhuma etapa de Sonia ou Pokédex é iniciada.

## Identidade e arte

- O registro central e o candidato Galar no commit `878d6bba27127e119054fc80df615c26bb2dec18` confirmam a reserva única `galar:swsh:sonia_lab` → **7024** (reference_only no candidato). O visual aprovado [03 · laboratório V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/03-laboratorio-v1.png) é 30×18 e corresponde ao salão em que Sonia apresenta a Pokédex. A ficha visual não atribui IDs por conta própria: a reserva vem exclusivamente do registro.
- O visual [04 · Centro Pokémon V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/04-centro-pokemon-v1.png) é outro mapa (28×17), **sem ID** na mesma revisão do registro/candidato. O valor 7998 do teste antigo é só dado de fixture e não foi alocado. Nenhum `Map` do Centro foi gerado. O levantamento conecta 230 pontos públicos; três pontos isolados (9,3), (9,4), (9,5) atrás do balcão continuam fechados. Propostas para a próxima fase: frente do Hop (14,10), Cura (14,7), Rotomi (10,8) e Poké Mart (22,7).
- O laboratório tem três camadas autorais: piso/paredes, revestimentos e objetos. Os 16 objetos do atlas autenticado **Interior general.png** (SHA256 `4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440`) batem nos 28.408 pixels opacos do desenho aprovado; a textura e linhas de ambientes foram reconstruídas, não se fatiou a imagem aprovada em tiles nem se reutilizaram pixels das capturas. Quatro centros do mapa visual cobertos por janela, planta e terminal foram explicitamente bloqueados: (1,3), (2,3), (3,3), (22,6). Restam 300 células caminháveis conectadas, sem etiqueta de encontro. Ponto seco da conversa com Sonia: posição proposta do ator (15,8), jogador (15,9) olhando norte, oito passos da chegada. Busca por nome na árvore do Decades base não encontrou sprite de Sonia; fica pendente, sem colocar outro NPC no lugar.

## Par de portas, ainda desativado

| Fonte | Soleira sólida | Jogador / direção | Chegada |
|---|---|---|---|
| Wedgehurst 7001, exterior aprovado V1 | (45,35) | (45,36), norte | Lab 7024 (14,16), norte |
| Laboratório 7024 V1 | (14,17) | (14,16), sul | Wedgehurst 7001 (45,36), sul |
| Centro 04 visual, não alocado | interior sul (14,16); exterior (38,21) | interior (14,15) sul; exterior (38,22) norte | nenhum destino ativo |

Da chegada sul de Wedgehurst (16,45), são 38 passos até o laboratório e 45 até o Centro no corredor aprovado. As sondas antigas (10,11) e (7,8) continuam indisponíveis no exterior compilado para o trio de abertura. Nos interiores, os limiares visuais de três células permanecem todos sólidos; apenas a célula central receberia interação Action. Sem alterações em Rota 2: o lado leste de Wedgehurst continua selado no seu próprio contrato.

O arquivo `unmounted-action-blueprint.rxdata` fora de Data contém os dois eventos locais candidatos 7241 e 7242, sem colisão passageira e sem conexão cardinal. Ele usa nomes compatíveis com o contrato existente (`GALAR_G01I_TO_LAB` e `GALAR_G01I_FROM_LAB`), condições fechadas sem binder, comando nativo 201 e verificação de chegada posterior proposta. A revisão atual não implementa `BlueGalarG02LabAccess` nem marca progresso. O integrador deverá conferir ocupação de IDs e hash dos mapas carregados, permitir ida somente após o percurso legítimo anterior, autenticar página/interpretador e verificar retorno em processos Windows com save descartável. A Pokédex regional, a Poção do NPC exterior e a visita ao Centro devem manter condições próprias. Não assinar o contrato de todas as rotas de Wedgehurst enquanto o Centro não tiver reserva e prova próprias.

## Prova local/CI

`qa/mapid_lab/galar_g02_wedgehurst_lab_stage.py` gera apenas o estágio separado e seus recibos. Map7024: SHA256 `ac0364595786d9a76eaf530f7fc0d54ef264ad7f587788f4348e0ce4144d5320`; páginas separadas: `26c9ab6e954cffbeb76d6aefbdddea4b4a2c4e48635f398efcd349873e5a9c62`. A workflow desta branch Ubuntu verifica só arquivos assinados/doador e sobe **apenas recibo JSON**. Não roda Game.exe, não altera o Android, não baixa nada no computador do usuário e não cria lançamento.
