# Unova • execução isolada por workflows

Complementa o [roteiro White BW de 32 fases](../UNOVA_PLANO_IMPORTACAO_REGIAO_32_FASES.md) e o [roteiro operacional](../UNOVA_ROTEIRO_IMPLEMENTACAO_OPERACIONAL_SP05_U32.md); não os substitui nem altera as barras públicas. Contexto técnico inicial: `b6315916340adb316231dd5329596bcc50d4bfe5`, mesma receita experimental Windows entregue; rota Unova pelo agente realmente provada. Ramo próprio `qa/mapid-unova-campaign-unified`, nenhuma alteração em `main`, no instalador entregue, no registro global ou em saves do usuário.

## Linha de base e como medir

| Grandeza | Evidência inicial | Não significa |
|---|---|---|
| Reservas de referência | 78 chaves estáveis 4000–4077, dentro do bloco Unova 4000–4999. 71 sem geometria verificada. | 78 mapas instalados, novas reservas ou liberação para editar IDs. |
| Abertura original | 7/78 mapas com geometria autoral em fonte: quarto, casa, Nuvema, laboratório, Rota 1, Accumula e Centro. 12 portas recíprocas. | Starter, Juniper, Bianca, Cheren ou campanha inteira montados. |
| Windows nativo no piloto | [UR02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46911902556): 7 mapas, 12 portas, 249 passos; [UR03](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46920805860): 1 missão Canal, 2 encontros e save descartável em reabertura. | A missão original Canal não substitui os eventos White BW. Nenhum sprite de campanha é aprovado por esses testes. |
| Viagem no MapID Lab entregue | [Agente Unova](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47225980790): chega a Nuvema 4002, equipe preservada, Continue e retorno no perfil QA. [Instalador](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47244814393) incorpora a ligação. | Não é integração de uma campanha, da Liga ou do Castelo. |
| Programação | Medir componentes fonte concluídos por fase (código + teste no SHA), sem somar catálogo, direitos ou referência. O plano novo começa sem fases de campanha fechadas. | Percentual de jogabilidade. |
| Jogabilidade de campanha | Nenhuma nova fase nativa completa comprovada neste recorte. A barra histórica U01–U32 continua separada; não reestimar ou somar os 7 mapas a ela. | Mapa walkable ou viagem equivalerem a capítulo aceito. |

## Black + White na mesma aventura (regra de versão unificada)

- Conservar White BW como trilha cronológica do projeto, com escolhas Snivy/Tepig/Oshawott e correspondências já declaradas de Bianca/Cheren. [Nintendo confirma Reshiram no Black e Zekrom no White](https://www.nintendo.com/en-za/News/2011/Pokemon-Black-Version-and-Pokemon-White-Version-arrive-in-Europe-March-4th--253463.html). [Black 2/White 2 são outros títulos, com Black Kyurem e White Kyurem](https://www.nintendo.com/en-gb/News/2012/Pokemon-Black-Version-2-Pokemon-White-Version-2-announced-for-Europe-253466.html). Não misturar as duas campanhas nem tratar “versão unificada” como DNA Splicers ou captura de Kyurem.
- O [contrato G02.3](../../data/regions/unova-g02-elite-finale-contracts.json) só tem o Zekrom simbólico de White no Castelo de N. Na adaptação, a **escolha explícita por save** é entre Reshiram e Zekrom no clímax; o rival usa a alternativa no confronto, mantendo o encadeamento N → Ghetsis → créditos. O segundo fica no **mesmo ponto de encontro**, para retorno **depois de concluir a Liga local**, com Elite + Alder no pós-jogo segundo as regras já registradas. Elite isolada, créditos do Castelo ou título de outra região não são prova da Liga de Unova.
- O Castelo de N **4040** é candidato comum já reservado, não um mapa colocado, e o retorno reaberto é **adaptação nova**, não afirmação sobre o cartucho. Sem coordenadas, sprite de campo, ponto de chegada, callback, direitos ou persistência comprovados, não montar o Castelo nem apontar teleporte. Voltar ao mesmo mapa não substitui voltar ao mesmo ponto de encontro.
- Captura tem de comprovar a instância exata no time ou Box; fuga/KO/time e Boxes cheios/cancelamento devem manter o encontro disponível e não liberar próximo estado. Sem troca de escolha depois de válida; sem conceder a primeira ou segunda captura duas vezes; títulos, save e tentativa de outra região não contam. Sem migrar escolhas antigas por suposição; fixture em memória não é prova em save.

## Ordem, critérios e fila

| Gate | Entrega e critério mínimo de aceite para a próxima dependente |
|---|---|
| UN00 | Conferir propriedade/78 reservas, 7 terrenos gerados e 12 portas; distinguir o clímax G02.3 e os requisitos do retorno. CI leve, não libera campanha. |
| UN01 | Conservar o piloto e conciliar entrada Nuvema 4002, NPC, casa/laboratório, arquivos-base e saída de retorno. Confirmar os sprites e cenários originais com fonte exata e direito, incluindo Cheren/Bianca no escopo. Sem redistribuição de pacotes de referência. |
| UN02 | Abertura White: escolha + primeira dupla de rivais + mãe/Xtransceiver; laboratório/Pokédex, mapa, Rota 1 e Accumula/N. Testar priorização de eventos, perdas aceitas quando originais, visita sem reset, nunca duplicar iniciais/itens, passagem sem softlock. A missão Canal permanece distinta. |
| UN03 | Rota 2, Striaton e Dreamyard (candidatos 4047, 4066, 4067, 4018), rival/primeiro ginásio e C-Gear. Aprovar origens/ordem/saída antes de montar. |
| UN04 | Nacrene/Lenora, Pinwheel, Castelia/Burgh. Cada percurso precisa de entrada e volta, dono de evento, equipe e insígnia locais, resgate/Plasma no lugar correto. |
| UN05 | Nimbasa/Elesa → Driftveil/Clay, com cenas do arco Team Plasma e progressão regional. |
| UN06 | Mistralton/Skyla → Icirrus/Brycen, separando voo/capacidades, atalhos opcionais e progresso. |
| UN07 | Opelucid/8ª insígnia White, Rota 10 e Victory Road até a Liga. Montar só travessias com ida/volta e reconciliar mapa/RXDATA, equipes/PBS e flags. |
| UN08 | Elite livre (4 vitórias locais, uma por membro por tentativa), acesso ao Castelo de N. Perder ou sair limpa só a tentativa relevante. Nenhum Alder antes do pós-jogo. |
| UN09 | Castelo comum, duas escolhas legais, um único clímax com N/Ghetsis e créditos, captura verificada e retorno previsto. Aceite inclui ambos os ramos, KO/fuga/Box cheio, interação fora do ponto, saídas revisadas e Continue em save descartável de rodada autorizada. |
| UN10 | Liga de Unova concluída no pós-jogo (4 membros + Alder), depois retorno ao mesmo ponto no Castelo e captura única do outro dragão. Rejeitar prova de outra Liga, tentativa sem Alder e troca de save. O outro não vira Kyurem. |
| UN11 | Pós-jogo independente: Looker/seis sábios, rotas tardias, opcionais, outros lendários e revanche sem duplicações. Só publicar/mesclar com autorização própria, regressões da instalação e compatibilidade de saves aprovadas; Android/JoiPlay não implícito. |

Rode uma etapa dependente só depois do log e SHA certos. Se falhar, mantenha a saída fechada, corrija somente o recorte afetado e refaça; use trabalho independente se faltar fonte. Priorize GitHub Actions leves; Windows pesado tem vaga coordenada e só perfil descartável, Android/deploy/instalador/registro compartilhado ficam fora. Não usar Codex nem PC do usuário. Não criar interiores de NPCs sem evento, item, história ou serviço. Sem provedores de geometria e direitos verificáveis, não importar arquivos/arte nem redesenhar como “fiel”; use plano documentado e peça comprovante quando esse for o único bloqueio.

## Evidência desta rodada

- UN00 passou em [47327521024](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47327521024) (7 terrenos, 12 portas, 78 reservas, 71 só referência; seis testes).
- [Matriz QA independente dos dois dragões](RESHIRAM_ZEKROM_CONTRATO_QA.md): não fecha UN09/10 nem substitui UN01+; não há instalação, sprite ou nova travessia.

- UN01 (auditoria de fonte): [47328850741](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47328850741), commit `5a4c95bddb0fe4f646c8a573411450e9d6c60572`, 19 testes. Quatro PNGs BW1 e dois tipos identificados; os PNGs históricos seguem fora da distribuição. [Provisórios originais](UN01_SPRITES_PROVISORIOS_ORIGINAIS.md) já passaram no motor Windows no candidato de QA; a [paleta da casa](UN01_UN03_GATES_E_EVIDENCIA_QA.md) é uma decisão separada.
- UN02: [pré-validação independente em memória](UN02_PREFLIGHT_PROLOGO_WHITE.md), sem criar eventos nem abrir UN03.

- Decisão de aquisição para Unova: buscar/validar diretamente na fonte fixada, sem redistribuir arquivos do doador. Essa decisão não altera a evidência de motor nem habilita eventos ou MapIDs.

- **06/12/2026: UN00, UN01 e UN02 aceitas no recorte de QA (3/12).** [Windows 47652623964](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47652623964), `ca2e8372fef2c153efc9f80358039cf62cdf6b61`, certifica casa Kanto de fonte direta e prólogo BW1 até a Rota 2, derrotas/revanche e Continue com Oshawott. Os recibos prévios de Snivy e Tepig e a resolução dos dez sprites originais estão na [matriz](UN01_UN03_GATES_E_EVIDENCIA_QA.md). Nada publicado. UN03 começa com [identidade das paletas Kanto](UN03_PALETAS_KANTO_DIRETO_DA_FONTE.md), sem ativar Striaton.

- **UN03, 06/12/2026:** circuito mecânico de Accumula ao C-Gear e retorno passou em [Windows 47685023288](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47685023288), `445cc7497852953e90654c5d52431cbe57c6ca6a`. Dez transferências, cinco mapas descartáveis. [Matriz de gates](UN01_UN03_GATES_E_EVIDENCIA_QA.md) separa a aprovação de motor do aceite completo e do perfil distribuído. Próxima ação: proposta Kanto de saída a oeste de Striaton e Rota 3, ainda sem montar ou ligar a campanha. [Pré-auditoria Nacrene/Castelia](UN04_NACRENE_CASTELIA_PREFLIGHT.md) independente passou, sem abrir UN04.

## 06/12/2026: UN03 aceita tecnicamente em QA Windows (4/12)

O [circuito 47685023288](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47685023288) comprovou N, Bianca, Trio, esmeralda, Cut, resgate e C-Gear até o retorno a Accumula. A [saída oeste 47687841978](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47687841978) comprovou bloqueios, ida/volta segura e as saídas futuras de Rota 3 ainda fechadas. A [auditoria 47687995501](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47687995501), job 146203810441, `aa1fbdb342b47fccf6c90be00e75625ca73d82ae`, compôs seis quadros na memória, todos 100% opacos e com pixels apenas de Kanto FRLG fixado; não exportou imagens nem certifica acabamento estético. A ordem autoral dos dois recrutas é a ordem das equipes na fonte consultada; não afirmamos que foi lida do script original.

O aceite técnico não libera campanha, não muda o candidato distribuído, não certifica Android nem altera o registro. O Castelo 4040 continua só reserva. O acabamento visual segue separado. UN04 entra em trabalho de fonte e geometria, sem ativar acesso.

## 06/12/2026: UN04 aceita tecnicamente em QA Windows (5/12)

Os [três recortes compostos da UN04](UN04_COMPOSED_QA_PLAN.md) passaram: [Rota 3–Wellspring–Hawes](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704096698), [Lenora–Pinwheel–caveira](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704499176) e [Skyarrow–Castelia–Burgh](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47705058474). São 18 lutas vencidas e 18 travessias reais distribuídas em três sessões descartáveis, com os antecedentes de cada recorte registrados; BASIC, INSECT e as duas esmeraldas regionais foram conferidas. As TMs reutilizáveis de QA não trocam os itens do jogo original. Zero testes manuais do Gabriel agora; Android, instalação, campanha publicada e aceite visual continuam fora desse aceite. [UN05 inicia com 11 referências já reservadas](UN05_NIMBASA_DRIFTVEIL_PREFLIGHT.md), com portas da campanha fechadas e o Castelo 4040 ainda reserva.

## 06/12/2026: UN05 aceita tecnicamente em QA Windows (6/12)

Os [portões compostos A–E](UN05_COMPOSED_QA_PLAN.md) passaram: [Castelia a Nimbasa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47711895910), [Nimbasa e Elesa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712749750), [Rota 5 e ponte](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712381128), [Cold Storage e Ghetsis](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712902378) e [Clay e contato posterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47713028296). Uma Bolt e uma Quake, ambas com esmeralda única; Bulldoze vem na Rota 6, não na vitória sobre Clay, sem abrir a caverna. Total: 16 vitórias e 33 transferências nativas, em cinco sessões isoladas sem saves escritos. O trabalho preservou as fronteiras de escopo e não publicou campanha, Android, instalador ou ativos do doador. Zero testes manuais do Gabriel neste aceite. [UN06 inicia pelo preflight BW1 das referências](UN06_MISTRALTON_ICIRRUS_PREFLIGHT.md), sem mudar o estado reservado de 4014 ou 4040.

## Aceite técnico UN06 e início UN07

Os [recortes compostos A1/A2/A3/B2/C/D](UN06_COMPOSED_QA_PLAN.md) passaram no motor Windows descartável: Bianca e Fly, abertura/escadas de Chargestone e N, Mistralton e convite até Jet, Cheren/Alder e a travessia de Twist nas duas geometrias, Icirrus e Freeze. Curva e rampa também passaram em provas isoladas. Sem saves gravados pelos seis recortes, calendário, liberação pública, campanha instalada ou Android validados. A contagem técnica passa a **7/12**, sem teste pessoal exigido.
UN07 inicia pelo [gate de referências para White, Opelucid e Liga](UN07_WHITE_OPELUCID_LEAGUE_PREFLIGHT.md), sem montar mapas ou habilitar 4040.

## Aceite técnico UN07 e início UN08

[As costuras White A1–D](UN07_COMPOSED_QA_PLAN.md) passaram em sessões descartáveis do Windows. [Os recibos](UN07_ROUTE_GATES_QA.md) confirmam Dragonspiral e Relic Castle, Lenora e o voo nativo conservando a origem neutra, Ghetsis/Tubeline, Opelucid/Iris com os oito treinadores, a Master Ball de Juniper, Cheren e Bianca da Rota 10, oito portões e Victory Road até o pátio da Liga. O último retorno repõe no motor apenas os portões já comprovados no estado regional. Sem Elite, Alder, 4040 ou captura. Contagem técnica **8/12**, quatro faltam, nenhum teste manual de Gabriel.
O [preflight UN08](UN08_WHITE_FIRST_ELITE_PREFLIGHT.md) inicia pelo registro da primeira Elite; não monta 4040 nem concede conclusão da Liga.

## Aceite técnico UN08 e início UN09

[Quatro câmaras em ordem livre e batalhas iniciais](UN08_FIRST_ELITE_QA.md) passaram em perfis descartáveis no Windows. A aprovação registra as quatro vitórias com isolamento por tentativa, sem Alder e sem conclusão da Liga. Contagem técnica **9/12**, três fases faltam; nenhum teste manual de Gabriel. UN09 começou em [referências somente de leitura](UN09_CASTLE_WHITE_PREFLIGHT.md): 4040 segue reserva neste preflight. Mapa, acesso e evento devem ser provados antes de montar captura; segundo dragão só em UN10 após a primeira captura e Elite 4 + Alder.

## Aceite técnico UN09 e início UN10

[UN09: Castelo, escolhas, N/Ghetsis e Continuar](UN09_CASTLE_GATES_QA.md) passou no motor Windows em perfis descartáveis: clímax nos dois ramos e créditos/Continuar nativos. **10/12 etapas validadas em QA; faltam UN10 e UN11; zero testes manuais de Gabriel.** Sem integração no jogo principal. O [preflight UN10](UN10_POSTGAME_ALDER_PREFLIGHT.md) é somente de leitura; comprovar uma nova tentativa de Elite 4, Alder, mesma aventura e volta ao ponto original antes de qualquer segunda captura.

## Aceite técnico UN10 e início UN11

A [Liga pós-jogo e o segundo dragão](UN10_POSTGAME_ALDER_PREFLIGHT.md) passaram nas duas escolhas no motor Windows: mesma tentativa de Elite 4 + Alder, mesma aventura, mesma âncora do Castelo e reabertura sem duplicação. **11/12 fases aceitas em QA; falta UN11. Zero testes manuais de Gabriel.** Sem integração ou publicação. A [UN11](UN11_WHITE_POSTGAME_PREFLIGHT.md) começa pela conferência de fontes e IDs reservados, sem alterar Nuvema ou instalar mapas/eventos.

## Aceite técnico UN11

[Recibos de Unova White BW1](UN11_WHITE_POSTGAME_QA.md): **12/12 fases validadas no motor Windows em QA**. Os seis sábios, rotas tardias, batalhas/encontros opcionais, visitas e serviços selecionados do pós-jogo e duas revanches extras foram verificados separadamente, com os limites de cada prova descritos nos recibos. Nenhum teste manual de Gabriel é necessário para o aceite desta etapa. Estado do jogo principal: não instalado, não mesclado, não publicado; sem validação Android/JoiPlay ou estética.
