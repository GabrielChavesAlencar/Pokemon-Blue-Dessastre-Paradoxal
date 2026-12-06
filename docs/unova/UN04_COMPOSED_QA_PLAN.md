# UN04: prova composta por recortes descartáveis

Objetivo: conectar eventos já provados isoladamente sem instalar campanha, alterar o perfil de 990 mapas ou publicar. Não repetir check verde apenas por mudança documental. Use os MapIDs já reservados em `qa/mapid_lab/extended_registry.json`; preserve os sete mapas históricos, Nuvema 4002, NPC de viagem e doze portas. Só Windows hospedado, perfil temporário e assets Kanto fixados.

## A. Rota 3 até o museu

Scratch: Rota 3 (4048), Wellspring (4076), Nacrene (4035), museu (4037). Entrada do ginásio (4036) só se o recorte precisar provar a última travessia. Semeie somente o estado anterior a UN04 (Trio, resgate de Munna do Dreamyard, C-Gear e escolha de inicial). Vencer Cheren de Rota 3, andar a Wellspring, vencer Plasma solo e em dupla, voltar e receber 3 Heal Balls originais. Só então a saída oeste estende a viagem a Nacrene. Derrota/retry já exercitados individualmente; na prova composta, use vitórias legítimas no motor e não atribua as flags posteriores por QA. A saída de volta fica sempre disponível. Reusar depois o estado da vitória sobre N, a entrada no museu e o tour Hawes, sem dar a segunda insígnia.

## B. Lenora até a devolução da caveira

Scratch: museu (4037), ginásio (4036), Nacrene (4035), Pinwheel (4044); monte Skyarrow (4065) só se o retorno for medido. O primeiro estado permitido é um equivalente verificado do final de A. Aplique as cinco leituras/treinadores reais, abra uma única célula e teste a luta de Lenora com a insígnia BASIC e uma esmeralda. A máquina regional de QA precisa ensinar Retaliate (não use os IDs de estoque TM67 e TM067). A vitrine deve desaparecer apenas após a cena de roubo, que dá caminho para Burgh, não antes. A área externa de Pinwheel não exige BASIC; o interior da perseguição exige BASIC e os fatos do roubo/plano na mesma região. Os quatro Grunts, obtenção da caveira, Gorm e devolução são marcas separadas. A devolução remove exatamente o alias QA e dá uma Moon Stone nativa. Só depois permita o avanço a Skyarrow. Não use chaves de capítulo globais.

## C. Skyarrow até Burgh

Scratch: Skyarrow (4065), Castelia externo e recinto interno (4010), ginásio (4011); Pinwheel (4044) somente se for útil para o segmento de devolução e porta. Preencha somente o ponto de partida verificado do segmento B. A fachada e Prime Pier devem dirigir o viajante a uma única luta contra dois Sandile Nv. 17. O esconderijo continua no 4010 e é acessível pela entrada guardada, com retorno livre. Recuperação de Munna é diálogo de Bianca, sem transferência ao time do jogador. Smoke Ball no chão e Yache de Iris são entregas distintas sem duplicar. Somente após a marca de resgate o ginásio abre, as 12 chaves e arlequins entraram em jogo e a última barreira permite enfrentar Burgh. INSECT e esmeralda uma vez; TM regional de QA ensinando Struggle Bug sem consumo; TM015 de estoque ensina o golpe mas é TR, e nenhum dos IDs de estoque deve ser regravado. Route 4 permanece fechada até o aceite.

## Evidências obrigatórias

- Extrair decisões de luta do motor e os IDs exatos; não registrar derrotas a partir de estado fabricado.
- Se uma rodada longa tiver autosave, aceite apenas o descarte comprovado dentro do perfil do runner e registre se chegou a reabrir do disco. Marshal em memória não é o mesmo que Continue.
- Conferir antes/depois a preservação dos 207 arquivos originais na cópia, referências de MapID e nenhuma edição persistente de catálogo ou de saves pessoais.
- Reconciliar os três handoffs com os recibos isolados já nos documentos de Unova. Não chamar de 100% jogável, integrado ou publicado. Somente após os gates de UN04, registrar decisão do aceite técnico e abrir a fase UN05 no ramo de QA.

## Recibos já confirmados

- Recorte A: [Windows 47704096698](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704096698), job 146254553918, `528560a`: de Cheren a Hawes na mesma sessão, quatro vitórias, seis transferências reais, três Heal Balls e seis novas marcas. Somente requisitos anteriores à UN04 preparados; 207 mapas originais preservados, zero saves.
- Burgh isolado: [Windows 47704479709](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704479709), job 146255749787, `56eda17`: derrota/revanche reais, INSECT, uma esmeralda regional e uma TM reutilizável de Struggle Bug, sem anular o catálogo original. Instalação em campanha não feita; o teste usou portões e resgate preparados.

- Recorte B: [Windows 47704499176](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704499176), tentativa 1, job 146255808076, `84b911f9ba6f811fd477ba2e42305d29bce2de8d`: oito vitórias, seis travessias, 19 marcos, BASIC e uma esmeralda, biblioteca, roubo e devolução reais. Somente N/Hawes/Trio anteriores preparados. Houve um único autosave dentro do perfil descartável, validado e removido junto dele; não houve Continue de disco nessa prova.
- Recorte C: [Windows 47705058474](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47705058474), tentativa 1, job 146257586069, `e5c030fb75239879649a6998d7808850cbb700bd`: seis vitórias e seis travessias, resgate, itens, chaves e arlequins efetivos, 24 novas marcas, INSECT e esmeralda. Apenas Pinwheel anterior preparado. Um autosave no perfil descartável, sem teste Continue de disco e sem tocar saves pessoais. O primeiro circuito C teve a soleira do esconderijo corrigida, sem alterar o fluxo isolado.
- Escopo: [Ubuntu 47704806865](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704806865), `918b720`, mais comparação final do ramo em `e5c030f`: 148 caminhos alterados, todos no escopo Unova docs/QA/workflows. Nada no instalador, site, registro central, dados globais da campanha ou saves pessoais.

**Aceite técnico da UN04 em QA Windows.** Três sessões compostas ligam eventos reais por recortes com os antecedentes declarados. Não são uma sessão única, publicação, instalação de campanha nem aprovação de Android/JoiPlay. Não mexe nos 990 mapas da versão integrada nem abre Rota 4. A [UN05](UN05_NIMBASA_DRIFTVEIL_PREFLIGHT.md) inicia em fonte.
