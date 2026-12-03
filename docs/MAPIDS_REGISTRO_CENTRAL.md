# Registro central de IDs de mapa

**Revisão de 30/11/2026 (BRT).** Este é o ponto de entrada único para decisões sobre MapIDs no Dessastre Paradoxal. Os manifestos de instalação, relatórios de CI e auditorias antigas são evidências vinculadas aqui, não cadastros paralelos. Antes de usar um número, confira a revisão funcional mais recente, os manifestos das instalações de destino e PRs simultâneos. Em divergência, bloqueie a alocação e registre a evidência em vez de escolher uma versão por data ou por número.

## Contagem por região

O [censo histórico da instalação oficial](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46178720402) fixado em `2299b47c5b28459b3b793eda9e29fc727915f7da` encontrou **592 mapas físicos e indexados**, sem órfãos. Os números abaixo não são somáveis entre colunas. Um traço em uso significa **não comprovado nessa instalação**, não significa inexistência em outro canal, prévia ou save.

| Região | Em uso no exemplar oficial | Mapeamento, faixa ou status fora do exemplar | Casas/interiores dispensáveis com contagem verificada |
| --- | ---: | --- | --- |
| Decades (base) | 207 | Exemplar limpo KA00 e parcela sem marcadores de Kanto/Hoenn no censo. | Não auditada |
| Kanto | 182 | Inclui Celadon 276–279 e Lavender/Torre 609–621. Proteja também o contrato K04 604–608; isso não prova ocupação de Kanto em cada instalação. Preserve IDs já publicados. A meta de 207 mapas na fonte de Kanto não é a contagem publicada. | Não auditada |
| Hoenn | 203 | Instalador compartilhado protege 700–999. A receita Android histórica de Celadon preservou 199 do seu antecessor; não somar ou misturar os dois canais. | Não auditada |
| Johto | — | Prévia privada: 100 IDs (600–699), 82 no pacote de entrada (600–681). A prova posterior do Windows confirma Johto no 604 da instalação afetada, não uma região instalada no censo histórico nem em todos os canais. | Não auditada |
| Sinnoh | — | 144 destinos no mapa compartilhado (452–595); faixa administrativa de 76 (442–517). As faixas se sobrepõem e não dão 220. | Não auditada |
| Unova | 0 alocados | Proposta histórica 518–599, não reservada. Piloto 276–282 exclusivamente em QA; 276–279 conflitam com Kanto na campanha. | Não auditada |
| Kalos | 0 alocados | Desenho simbólico; 297–299 foram usados apenas no piloto descartável KA02. Não são reserva nem publicação. | Não auditada |
| Alola | 0 alocados | Planejamento. | Não auditada |
| Galar | 0 alocados | Planejamento. | Não auditada |
| Paldea | 0 alocados | Planejamento. | Não auditada |
| Hisui | 0 alocados | Planejado no catálogo; sem faixa verificada. | Não auditada |
| Ilhas Sevii | 0 alocados | Conteúdo opcional separado de Kanto; fora da meta atual de 207. Sem faixa ou total aprovado. | Não auditada |

**Não auditada** significa que ainda não existe um inventário confirmado de casas removíveis naquela região. Não significa que o total é zero. Não contabilizar casas, cidades, eventos, entradas ausentes ou mapas sem nome como vagas.

## Conflitos e proteções

| Caso | Evidência e decisão |
| --- | --- |
| Kanto × Johto | **18 IDs em conflito de contrato**, 604–621: 5 do [K04, Rock Tunnel](../scripts/regions/k04_corridor.py) (604–608) + 13 do [K05, Lavender/Torre](../scripts/regions/k05_contract.py) (609–621), todos dentro da prévia Johto 600–699. Isso não é prova de ocupação simultânea. O [caso Windows #463](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/463) confirmou o **604 ocupado por Johto** naquela instalação. Preservar os dois lados; não sobrescrever ou renumerar automaticamente. |
| Kanto × piloto Unova | **4 IDs**, 276–279, dos 7 usados na [prévia isolada de Unova](../scripts/regions/unova_opening_stage.py). Na campanha, correspondem ao Kanto K06 (Celadon). Não promover a faixa de QA nem transferir saves do piloto automaticamente. |
| Sinnoh × proposta de Unova | **78 IDs**, 518–595, aparecem tanto no [mapeamento compartilhado Sinnoh](../data/regions/sinnoh-shared-mapids.json) quanto na [proposta histórica de Unova](../data/regions/unova-a05-mapid-candidates.json). 596–599 não foram liberados só por estarem fora dessa interseção. A evidência de Sinnoh de 648 mapas em 17/11 não comprova disponibilidade hoje. |
| Destino legado ID 3 | O exemplar atual vê transferências tipadas do Map001 para o ID 3, ausente tanto no índice como em disco. No Decades original, ocorrem nos eventos 1 e 2, página 1. Não corrigir por adivinhação nem reutilizar o ID sem prova de intenção e do runtime. |
| Referências dinâmicas | 16 posições no exemplar coincidem byte a byte com entradas do Decades original. Isso comprova origem, não os destinos possíveis nem ausência de conflito. Plugins, composições Johto/Sinnoh e JoiPlay físico não foram provados nesse censo. |
| Quatro dígitos | 999 é o teto operacional do editor padrão do RPG Maker XP. ID 1000+ só deve virar opção após teste em cópia isolada do projeto, com editor, índice, carregamento, ida/volta, save/reabertura, atualizador e regressão nas duas plataformas. A triagem reproduzível em `.github/workflows/kalos-ka02-mapid-width.yml` usa arquivos sintéticos: os validadores de contratos de Johto e Sinnoh aceitam 999 e recusam 1000; a verificação de mapas externos do atualizador Kanto pela fonte reconhece o arquivo de 999, mas não o de 1000. Isso não testa o motor, o editor nem o JoiPlay e não define um teto universal. Hoje não há faixa 1000+ aprovada. |

### Caso Windows: de quem é o 604?

| ID ou faixa | Kanto | Johto | Regra para a campanha compartilhada |
| --- | --- | --- | --- |
| 604 | Destino contratado de Rota 9 (K04) | Ocupado no exemplar afetado: índice, arquivo e recibo de Johto concordam | Bloquear a instalação compartilhada de Kanto sobre esse exemplar; não sobrescrever o arquivo. |
| 605–608 | Rota 10, Centro do Rock Tunnel, 1F e B1F (K04) | A faixa está no contrato da prévia; o caso 604 não mede a ocupação de cada um | Conferir individualmente no perfil alvo; não liberar pelo número nem pelo nome do mapa. |
| 609–621 | Lavender e Pokémon Tower (K05) | A faixa está no contrato da prévia | Proteger os destinos de Kanto; não tratar o desvio de K04 como verificação de toda esta faixa. |
| 600–603 e 622–699 | Sem sobreposição com K04/K05 por estes contratos | Faixa da prévia Johto; 600–681 são do pacote de entrada, 682–699 da prévia | Não assumir vaga: ainda depende do índice, arquivos, referências e reservas do alvo. |

O [instalador Windows](../scripts/windows/region_profiles.py) usa perfil separado para Kanto quando comprova que Johto ocupa um destino de **K04 ainda não registrado como Kanto**. O jogo compartilhado fica com o status `separate_profile_required`; a instalação não mescla as regiões, não transfere o save, e esse detector não certifica o bloco K05. Se o dono não puder ser comprovado, registre como **conflito sem titularidade confirmada**; não renomeie o arquivo, não copie `MapInfos.rxdata` de outro perfil e não force a atualização.

**Outros números a não reaproveitar:** 297–299 do [piloto Kalos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46267052330) foram usados só no GitHub Actions; 600–673 do [ensaio Johto sobre Decades limpo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/465) são números temporários, não reservas para produção. A faixa 800–805 do [piloto isolado de Sinnoh](../scripts/regions/sinnoh_map_id_guard.py) não é uma faixa de Sinnoh no jogo compartilhado, onde Hoenn protege 700–999.

## Casas e interiores

- **Regra obrigatória para todas as regiões, antes de criar ou importar um mapa e antes de propor ou reservar seu ID:** não criar nem reservar ID para casa de NPC que não tenha função no jogo. Casa sem papel na história, no progresso ou em evento relevante, e que não ofereça item, serviço, encontro ou transporte, fica só como fachada, sem interior acessível e sem MapID próprio. Isso também vale para casas que existam no jogo de referência. Diálogo apenas decorativo não justifica um interior; diálogo útil que não dependa dele pode ser colocado na rua ou em mapa existente.
- Se o interior for necessário, informe no PR qual função justifica o mapa. Na dúvida, mantenha-o como candidato sem ID até confirmar a função. Quando unir ambientes em um mapa necessário, preserve as portas de volta e as transições corretas.
- Em conteúdo publicado, confirmar referências de entrada e saída, eventos e scripts (inclusive dinâmicos), itens e serviços, NPCs/flags e onde saves antigos podem reabrir. Não excluir, renumerar ou reciclar um ID publicado por economia, salvo plano de migração aprovado, com teste e rollback.
- O censo de casas deve contar **interiores físicos**, um por ID de destino, não fachadas ou portas. Marcar cada um como necessário, fachada possível, fusão possível ou incerto. Só contar uma economia confirmada depois de passar pelos checks acima.

## Como manter este registro

1. **Antes de criar ou importar um mapa ou reservar seu ID**, aplique primeiro a regra de casas e interiores acima. Se o mapa for necessário, confira a versão do registro na `main` e os PRs ativos. Identifique primeiro o alvo exato: Windows compartilhado, perfil Windows separado, receita Android ou cópia de QA, e anote a revisão. Compare o índice `Data/MapInfos.rxdata`, os arquivos físicos e os recibos e manifestos de titularidade desse alvo. Confira reservas, metadados e conexões PBS, transferências, scripts e onde os saves podem reabrir. Arquivo sem índice, índice sem arquivo ou recibo divergente é bloqueio, não vaga. Um número ausente nesta página não está automaticamente livre.
2. **Enquanto o mapa estiver em preparação**, indique no PR o ID, a região, o nome do mapa e o canal de destino. Registre separadamente **ID de origem** (no pacote doador) e **ID de destino** (no jogo). Use os estados **proposto**, **somente QA**, **reservado**, **em conflito**, **ocupado** e **publicado**. Uma reserva não conta como mapa em uso. Experimentos descartáveis não criam reservas.
3. **Quando o mapa for criado ou importado**, marque o ID como **ocupado** neste documento no mesmo PR do mapa. Registre uma entrada por ID com região, nome/símbolo, canal, revisão ou PR e evidência de que o mapa está no índice e em disco. Ajuste a contagem da região se o mapa for novo no recorte contado; uma renumeração ou o mesmo mapa em dois canais não soma outro mapa. A contagem do censo histórico acima permanece vinculada à sua revisão. Marque **publicado** só depois de comprovar a entrega no canal indicado.
4. **Antes do merge**, releia a `main` e confira se algum PR paralelo reservou ou ocupou o mesmo ID. Não integre sem atualizar o registro, ou se houver colisão, referência relevante sem resolução ou save que exigiria migração ainda não validada. Antes de mover um ID publicado, prove a ida e volta, o retorno/cura e a reabertura de saves sintéticos na cópia isolada, com migração reversível. Alterar esta página não realoca nenhum ID. Remoções e renumerações também exigem atualização no mesmo PR. Não copie arquivos, saves, RARs ou trechos de scripts para cá.

### Ocupações após o censo

Registre aqui os novos mapas validados e os conflitos físicos confirmados, com canal/perfil, revisão e evidência do índice, arquivo e recibo. Não duplique os 592 mapas do censo nem transforme o planejamento em ocupação.

| MapID | Região | Mapa | Canal | Status | PR/revisão e evidência |
| --- | --- | --- | --- | --- | --- |
| 604 | Johto | Mapa da prévia privada (não é a Rota 9 de Kanto) | Windows compartilhado, exemplar afetado pelo #463 | Ocupado por Johto naquele exemplar, em conflito com o destino K04 | [#463](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/463): MapInfos, arquivo e hash do recibo confirmam o dono. Não generalizar para Android, perfis separados ou outros IDs. |
| 903 | Hoenn | Rota 115 (MapKey 129) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H09 | Catálogo Hoenn 4. A migração conferiu o índice e os arquivos físicos, preservou os 203 IDs anteriores e incluiu a Rota 115 como 204º mapa. Outros exemplares usam o primeiro ID disponível da faixa protegida. |
| 904 | Hoenn | Scorched Slab (MapKey 196) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H11 | Catálogo Hoenn 5. O interior oferece a TM Sunny Day e retorno à Rota 120. A migração conferiu o índice e os arquivos físicos e preservou os 204 IDs anteriores. Outros exemplares usam o primeiro ID disponível da faixa protegida. |
| 905 | Hoenn | Recepção da Safari Zone (MapKey 140) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H12 | Catálogo Hoenn 6. Balcão e retorno à Rota 121. A simulação de captura da Safari Zone pertence ao H19. |
| 906 | Hoenn | Rota 123 (MapKey 142) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H12 | Catálogo Hoenn 6. Liga as Rotas 118 e 122, com encontros, treinadores e coleta. A migração preservou os 205 IDs anteriores. Outros exemplares usam os primeiros IDs disponíveis da faixa protegida. |
| 907 | Hoenn | Rota 105 Submersa (MapKey 256) | Campanha compartilhada | Ocupado na cópia de referência H14 | Catálogo Hoenn 7. Galeria de Dive que liga os dois pontos da Rota 105. A migração confere índice e arquivos antes de alocar e preserva os 207 IDs anteriores. Instalações com outra ocupação usam o primeiro ID livre da faixa protegida. |
| 908 | Hoenn | Navio Abandonado (MapKey 164) | Campanha compartilhada | Ocupado na cópia de referência H14 | Catálogo Hoenn 8. Entrada pela escada no casco da Rota 108. O convés liga o depósito e o porão alagado. A migração preservou os 208 IDs anteriores e aloca os primeiros IDs livres da faixa protegida. |
| 909 | Hoenn | Compartimento Submerso do Navio Abandonado (MapKey 264) | Campanha compartilhada | Ocupado na cópia de referência H14 | Catálogo Hoenn 8. Compartimento com piso de chegada sob as 12 células de água funda do porão. O retorno usa Dive nas mesmas coordenadas. |
| 910 | Hoenn | Rota 124 Submersa (MapKey 257) | Windows e atualização Android pelas fontes | Ocupado na cópia de referência H14 | Catálogo Hoenn 9. A migração preservou os 210 IDs anteriores e atribuiu o próximo ID livre. O MapID da superfície continua 818 na referência. O mapa submerso é obtido localmente na fonte fixada. |

**Evidências:** [KA00](kalos/KA00_BASELINE_EXECUCAO.md) · [KA02 histórico](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/410) · [KA02 atual](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/416) · [Sinnoh/Unova histórico](MAPIDS_DECADES_SINNOH_UNOVA_2026-11-17.md) · [Contrato Johto](../data/regions/johto-stage12-package-contract.json) · [Roadmap Kanto e Sevii](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md).

## MapID Lab: proposta isolada de Kanto

Consulte o [remapeamento de Kanto](BLUE_MAPID_KANTO_REMAP.md) e sua tabela candidata. Ela é uma projeção do laboratório, não uma segunda fonte de IDs legados, não coloca novos IDs em produção e não muda a tabela acima. Não usar esses números para resolver donos de saves legados.

## Johto no ramo isolado MapID Lab

O [cadastro do laboratório](../qa/mapid_lab/extended_registry.json) destina **1000–1073** aos 74 terrenos de Johto confirmados no [censo JR03](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46874283069). **Goldenrod 1000 ↔ Rota 34 1001** passou [no motor Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46872090203); os outros 72 destinos estão reservados para a montagem experimental, não jogáveis por esse recibo. A [tabela por fonte e hash](../qa/mapid_lab/johto_lab_candidate.json) pertence só ao arquivo 7z fixado. Os 82 mapas da etapa privada e os 100 mapas da prévia instalada são inventários distintos. Nenhum alias para o 604 legado foi criado e nenhuma faixa nova está liberada no jogo público.

O [ensaio JR06b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46880453721) carregou os 74 terrenos e compilou as 42 conexões no Windows, com duas travessias verificadas nos dois sentidos. Não migre o pacote privado de 82 mapas nem a prévia de 100 por numeração ou por título: são composições com interiores e eventos, e este ensaio não usou seus bytes e recibos. Um save novo no bloco 1000–1073 é um teste diferente de migrar um save antigo. O 604 continua sem alias neste candidato.

O [save descartável JR07](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46884363696) foi reaberto em Goldenrod 1000 sem alterar seu arquivo. Isso não é migração de save legado.

## Hoenn no ramo isolado MapID Lab

Reservas do [cadastro](../qa/mapid_lab/extended_registry.json): **2000 Littleroot** (fonte 007), **2001 Rota 101** (101), **2002 Rota 124 superfície** (144), **2003 Rota 124 submersa** (257). Reserva não significa mapa montado. O [inventário HR01](../.github/workflows/mapid-lab-hoenn-inventory.yml) trata os 373 registros do índice do autor, os 205 arquivos de mapas permitidos na árvore de instalação e a contagem instalada de cada perfil como conjuntos distintos. 818 e 910 descrevem apenas o perfil legado de referência; não inferir uma migração por esses números.

A [tabela candidata de Hoenn](../qa/mapid_lab/hoenn_lab_candidate.json) separa **205 mapas da fonte fixa** e **6 gerados pelo jogo** no bloco 2000–2210. Os IDs 2000–2003 mantêm o [ensaio nativo com Dive da Rota 124](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46890414826). A reserva dos demais ainda não prova instalação, cobertura de eventos, migração de saves ou jogabilidade.

O [ensaio HR05b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46896059728) montou os **211 terrenos** em diretório descartável, usando 205 originais e 6 gerados pelos construtores fixados. Os 207 mapas originais da base permaneceram intactos; os eventos dos construtores e da fonte não foram importados. Este resultado não comprova a campanha, os vínculos de Dive fora do ensaio HR03 ou a migração de saves reais.

O [ensaio nativo HR06](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46897579392) carregou os 211 terrenos no motor Windows, com dimensão, identidade e tileset correspondentes aos arquivos montados. A execução não criou saves e preservou os 207 mapas da base. A campanha não foi validada por esse lote.

## Sinnoh no ramo isolado MapID Lab

A [tabela candidata](../qa/mapid_lab/sinnoh_lab_candidate.json) reserva **3000–3143** para os 144 símbolos do [mapeamento compartilhado documentado](../data/regions/sinnoh-shared-mapids.json). Os números 452–595 identificam entradas naquele documento, não um save ou instalação do usuário. Nenhuma migração numérica foi criada; 518–595 também constam de uma proposta antiga de Unova. Pendem conferência dos bytes e fontes do candidato real, montagem e teste no motor.

A [auditoria SR01 das reservas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46900363713) passou junto com as regressões do cadastro e de Johto. Isso ancora a tabela documental, não um mapa executado.

A [auditoria SR02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46902621014) verificou o arquivo original fixado: **128 mapas vêm dele**; **16 são autorais** (quatro interiores iniciais, oito ginásios e quatro andares do prédio de Eterna). Uma prova de procedência não equivale a montagem ou execução.

O [ensaio SR03](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46904772038) montou os 128 terrenos originais com a paleta compactada, preservando as células, colisões, prioridades e tipos de terreno. O stock de 207 mapas foi preservado e nenhum evento foi portado por esse teste.

A [montagem SR04](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46906656010) acrescentou os 16 terrenos autorais e manteve os 128 originais. São **144 terrenos montados** no total, com eventos, conexões e migração de save fora do escopo desse ensaio.

O [ensaio nativo SR05](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46908928894) carregou os 144 terrenos no Windows e preservou os 207 mapas da base. O teste abriu os mapas sem eventos e não migrava saves.

## Unova no ramo isolado MapID Lab

A [tabela candidata](../qa/mapid_lab/unova_lab_candidate.json) separa **7 mapas autorais da abertura** (4000–4006) de **71 referências sem arquivo confirmado** (4007–4077). O ensaio nativo anterior usou 276–282 apenas num ambiente descartável e não autoriza aliases para esses números. A faixa histórica 518–599 também não é alias nem autorização de instalação.

A [auditoria UR01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46910283011) confirmou as 78 reservas e executou o gerador dos sete mapas da abertura sem montá-los. A [prova anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46086512056) foi em outro perfil, com IDs 276–282; não é prova do remapeamento.

O [ensaio UR02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46911902556) andou 249 passos nas 12 transferências de ida e volta da abertura, efetivamente usando os MapIDs 4000–4006. A missão, encontros e save ainda não fazem parte desse recibo.

O [ensaio UR03d no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46920805860) validou os sete mapas e as 12 passagens, o bloqueio antes de receber o parceiro, a missão do canal, as duas opções do encontro nativo da Rota 1 e a reabertura do save descartável do Centro de Accumula (4006) no mesmo processo. O teste não migrou save legado, não instalou em produção e não montou as outras 71 referências.

## Kalos no ramo isolado MapID Lab

O [inventário KLR01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46922742248) contou **165 mapas com geometria autoral** e estilos dos tilesets de Kanto (papéis 5, 7 e 36) na fonte imutável `20205a1ef79766b783b72add9989741ad46c3888`. A [tabela candidata](../qa/mapid_lab/kalos_lab_candidate.json) reserva **5000–5164**, começando pelos 11 mapas da abertura (5000–5010, do quarto ao ginásio de Santalune). As reservas não são instalação. Ao fim do inventário, nenhum mapa de Kalos estava montado neste perfil. Não há aliases dos antigos IDs de prévia, lançamento ou migração de saves.

O [ensaio KLR03b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46926923283) carregou no Game.exe os 11 terrenos da abertura (5000–5010), incluindo Santalune na geometria registrada. Os 207 mapas da base ficaram intactos. O recibo é apenas de montagem e carregamento: sem travessias, campanha ou save.

O [ensaio KLR04b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46929352403) percorreu **338 passos e 20 passagens nativas** entre os 11 mapas, do quarto ao Centro Pokémon e ao ginásio de Santalune, e voltou ao quarto. O teste isolou a conectividade, sem validar condições de campanha, save manual ou migração.

O [ensaio KLR05 no Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46930896865) carregou os **165/165 terrenos** candidatos, com zero pendentes e 207 mapas da base intactos. Esse lote não testou travessias; o recibo separado KLR04b prova apenas as 20 da abertura. Não há validação integral de campanha, instalador ou Android.

## Alola no ramo isolado MapID Lab

O [cadastro candidato AP01](../qa/mapid_lab/alola_lab_candidate.json) separa **94 referências** em 6000–6093: 10 cidades/vilas, 17 rotas e 67 áreas/interiores documentados a partir do [plano USUM](ALOLA_AD02_INVENTARIO_E_PROGRESSAO.md). São reservas sem geometria homologada ou montada, não mapas jogáveis. Donos dos pacotes, terreno e posições ainda requerem evidências; as fontes bloqueadas de [AD01](ALOLA_AD01_FONTES_E_DIREITOS.md) não foram importadas.

A casa inicial e Iki são mapas distintos. Os arredores de Hau'oli (Rota 1) podem usar a mesma identidade para visita regional e escolha de inicial, mas com posições e eventos distintos a verificar. Docas e estações de Mantine Surf são papéis locais; chegar pelo agente não autoriza o percurso das ilhas. O futuro teste deve conferir ida e volta do visitante sem reiniciar a introdução e os bloqueios na primeira tentativa de transporte local.

A auditoria [AP01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46932806171) confirmou as 94 reservas e os 9 papéis, ainda sem posições nem mapas carregados.

## Galar e Paldea no ramo isolado MapID Lab

O [cadastro candidato de Galar](../qa/mapid_lab/galar_lab_candidate.json) registra **98 referências** em 7000–7097: 11 núcleos urbanos, 10 rotas e 77 áreas nomeadas, incluindo âncoras das expansões conforme [GD02](GALAR_GD02_INVENTARIO_E_PROGRESSAO.md). Rose Tower/Battle Tower é uma identidade em fases diferentes. Postwick, início da história, trem e transporte regional têm papéis separados sem coordenadas presumidas.

O [cadastro candidato de Paldea](../qa/mapid_lab/paldea_lab_candidate.json) registra **88 referências** em 8000–8087: 12 cidades/vilas, 15 áreas de províncias e 61 áreas nomeadas, incluindo as expansões de [PD02](PALDEA_PD02_INVENTARIO_E_PROGRESSAO.md). Não são rotas numeradas fictícias. O acesso regional não abre a Área Zero nem as chegadas aos DLCs. A academia tem uma identidade, não uma cópia por edição.

Em ambas: **zero terreno montado**, sem aliases, sem alegação de campanha ou migração testada. A geometria original segue separada, no estilo dos tilesets de Kanto; nenhum candidato externo bloqueado foi importado.

Os dois catálogos passaram na [auditoria conjunta GR01/PR01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46933381502). A [regressão geral W03](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46933381453) confirmou que não sobrepõem IDs já cadastrados.

## Resumo do remapeamento isolado (02/12/2026)

| Região | Identidades remapeadas no laboratório | Apenas referência (sem terreno montado) | Evidência |
|---|---:|---:|---|
| Kanto | 182 | 0 | [KR04d](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46866022833): candidato compilado, com 35 de prévia; travessias selecionadas e menu Continuar testados separadamente. |
| Johto | 74 | 0 | [JR06b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46880453721): terrenos carregados; 42 conexões compiladas, duas divisas testadas. Não inclui todo o pacote privado. |
| Hoenn | 211 | 0 | [HR06](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46897579392): todos carregados; Dive da Rota 124 em ensaio separado. |
| Sinnoh | 144 | 0 | [SR05](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46908928894): todos carregados; sem campanha ou travessias nesse teste. |
| Unova | 7 | 71 | [UR03d](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46920805860): passagens e missão de abertura, duas opções de encontro e reabertura de save descartável. |
| Kalos | 165 | 0 | [KLR05](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46930896865): todos carregados; 20 passagens da abertura em KLR04b. |
| Alola | 0 | 94 | AP01: plano verificado, sem terreno montado. |
| Galar | 0 | 98 | GR01: plano verificado, sem terreno montado. |
| Paldea | 0 | 88 | PR01: plano verificado, sem terreno montado. |
| **Total** | **783** | **351** | **1.134 identidades de laboratório**, não são 1.134 mapas jogáveis. |

Kanto mantém seus candidatos no arquivo de projeção específico ligado acima; as outras oito regiões compartilham o cadastro esparso. A tabela resume provas **isoladas por região**, não uma montagem conjunta. O resultado não autoriza mudanças no instalador, Android, saves existentes ou publicação. As referências sem geometria exigem arquivos de fonte verificada ou mapas autorais. Carregar um terreno não equivale a validar suas conexões, eventos ou campanha.

Próximas fases: [roteiro de execução no Codex para Windows](BLUE_MAPID_ROTEIRO_CODEX_WINDOWS.md), com integração das seis regiões, migração de saves descartáveis e instalador experimental separado.

## Projeção de Decades para o MapID Lab Windows

O [inventário da instalação de referência](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47144235222) confirmou o conjunto de 207 mapas do doador `ff6091b23603b3298ad72a7584b02a51e1d01c0e`, 203 pais não nulos e 783 mapas de outras regiões. A [relação fixada por blob](../qa/mapid_lab/decades_9000_source.json) calcula os IDs experimentais como `9000 + ID do doador`, sem preencher os buracos. Exemplos: introdução `9001`, aeroporto `9032`, Cherryhill `9077`. Kanto continua no bloco 1–999. Esta projeção é exclusiva do ramo QA Windows.

O runtime de referência mantinha o início do piloto Kanto (278, 25, 7). O projetor usa o início nativo de Decades (9001, 9, 7), com editor em 9033. A rota do aeroporto, evento 3, chega a Cherryhill em (19, 17). O Agente Regional de Pallet usa a chegada distinta em (24, 23).

Os dois comandos antigos dos eventos 1 e 2 da introdução continuam apontando para o 003 ausente. A montagem recusa esses comandos se mudarem ou se o 003 ganhar dono. Os 19 encontros órfãos, incluindo `75_0` de Decades que colidia com Kanto, são excluídos da compilação ativa com registro de origem. Os destinos ausentes dos modelos antigos de Pokémon errantes também são conferidos antes da montagem. O canal público e a migração de saves legados ficam fora desta prova.
