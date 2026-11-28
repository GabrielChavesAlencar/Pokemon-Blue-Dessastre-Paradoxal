# Registro central de IDs de mapa

**Revisão de 28/11/2026.** Este é o ponto de entrada único para decisões sobre MapIDs no Dessastre Paradoxal. Os manifestos de instalação, relatórios de CI e auditorias antigas são evidências vinculadas aqui, não cadastros paralelos. Antes de usar um número, confira a revisão funcional mais recente, os manifestos das instalações de destino e PRs simultâneos. Em divergência, bloqueie a alocação e registre a evidência em vez de escolher uma versão por data ou por número.

## Contagem por região

O [censo da instalação oficial](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46178720402) fixado em `2299b47c5b28459b3b793eda9e29fc727915f7da` encontrou **592 mapas físicos e indexados**, sem órfãos. Os números abaixo não são somáveis entre colunas. Um traço em uso significa **não comprovado nessa instalação**, não significa inexistência em outro canal, prévia ou save.

| Região | Em uso no exemplar oficial | Mapeamento, faixa ou status fora do exemplar | Casas/interiores dispensáveis com contagem verificada |
| --- | ---: | --- | --- |
| Decades (base) | 207 | Exemplar limpo KA00 e parcela sem marcadores de Kanto/Hoenn no censo. | Não auditada |
| Kanto | 182 | Inclui Celadon 276–279 e Lavender/Torre 609–621. Preserve IDs já publicados. A meta de 207 mapas na fonte de Kanto não é a contagem publicada. | Não auditada |
| Hoenn | 203 | Instalador compartilhado protege 700–999. A receita Android histórica de Celadon preservou 199 do seu antecessor; não somar ou misturar os dois canais. | Não auditada |
| Johto | — | Prévia prevê 100 IDs (600–699), 82 no pacote de entrada (600–681), ainda sem titularidade física confirmada neste exemplar. | Não auditada |
| Sinnoh | — | 144 destinos no mapa compartilhado (452–595); faixa administrativa de 76 (442–517). As faixas se sobrepõem e não dão 220. | Não auditada |
| Unova | 0 alocados | Proposta histórica de 82 (518–599), não uma reserva válida. Sobrepõe Sinnoh. | Não auditada |
| Kalos | 0 alocados | Desenho simbólico; KA02 sem aprovação para ocupar IDs. | Não auditada |
| Alola | 0 alocados | Planejamento. | Não auditada |
| Galar | 0 alocados | Planejamento. | Não auditada |
| Paldea | 0 alocados | Planejamento. | Não auditada |
| Hisui | 0 alocados | Planejado no catálogo; sem faixa verificada. | Não auditada |
| Ilhas Sevii | 0 alocados | Conteúdo opcional separado de Kanto; fora da meta atual de 207. Sem faixa ou total aprovado. | Não auditada |

**Não auditada** significa que ainda não existe um inventário confirmado de casas removíveis naquela região. Não significa que o total é zero. Não contabilizar casas, cidades, eventos, entradas ausentes ou mapas sem nome como vagas.

## Conflitos e proteções

| Caso | Evidência e decisão |
| --- | --- |
| Kanto × Johto | **13 IDs**, 609–621. Kanto já os usa. O pacote de Johto `STAGED_IDS` e a prévia `PREVIEW_IDS` incluem a mesma faixa, e o instalador recusa qualquer ID já indexado ou físico; não é prova de que os dois mapas coexistam na mesma instalação. Não renumerar automaticamente. [Contratos K06/KA02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/419). |
| Sinnoh × proposta de Unova | **78 IDs**, 518–595, aparecem tanto no [mapeamento compartilhado Sinnoh](../data/regions/sinnoh-shared-mapids.json) quanto na [proposta histórica de Unova](../data/regions/unova-a05-mapid-candidates.json). 596–599 não foram liberados só por estarem fora dessa interseção. A evidência de Sinnoh de 648 mapas em 17/11 não comprova disponibilidade hoje. |
| Destino legado ID 3 | O exemplar atual vê transferências tipadas do Map001 para o ID 3, ausente tanto no índice como em disco. No Decades original, ocorrem nos eventos 1 e 2, página 1. Não corrigir por adivinhação nem reutilizar o ID sem prova de intenção e do runtime. |
| Referências dinâmicas | 16 posições no exemplar coincidem byte a byte com entradas do Decades original. Isso comprova origem, não os destinos possíveis nem ausência de conflito. Plugins, composições Johto/Sinnoh e JoiPlay físico não foram provados nesse censo. |
| Quatro dígitos | 999 é o teto operacional do editor padrão do RPG Maker XP. ID 1000+ só deve virar opção após teste em cópia isolada do projeto, com editor, índice, carregamento, ida/volta, save/reabertura, atualizador e regressão nas duas plataformas. Hoje não há faixa 1000+ aprovada. |

## Casas e interiores

- Para conteúdo novo, manter interiores de história, serviços, itens, encontros, transporte ou progresso. Casas só decorativas podem virar fachada. Diálogo realmente útil pode ir para a rua sem criar mapa. Quando fizer sentido unir ambientes, preserve as portas de volta e as transições corretas.
- Em conteúdo publicado, confirmar referências de entrada e saída, eventos e scripts (inclusive dinâmicos), itens e serviços, NPCs/flags e onde saves antigos podem reabrir. Não excluir, renumerar ou reciclar um ID publicado por economia, salvo plano de migração aprovado, com teste e rollback.
- O censo de casas deve contar **interiores físicos**, um por ID de destino, não fachadas ou portas. Marcar cada um como necessário, fachada possível, fusão possível ou incerto. Só contar uma economia confirmada depois de passar pelos checks acima.

## Como manter este registro

1. Leia este documento antes de propor, reservar, importar, renumerar, eliminar ou reutilizar qualquer MapID. Compare índice `Data/MapInfos.rxdata`, mapas físicos, manifestos por região, conexões PBS, transferências e saves. Verifique também instalações/receitas publicadas, PRs ativos e faixas administrativas.
2. Diferencie **observado**, **proposto**, **reservado**, **em conflito** e **publicado** no registro, sem dupla contagem. Anote revisão funcional, plataforma/canal, evidência, alterações esperadas e PR responsável. Se a cobertura for parcial, escreva o que falta. Não copie dados do jogo, saves, RARs ou trechos de scripts para o registro.
3. Atualize este documento no mesmo PR de qualquer mudança de MapID ou faixa, inclusive remoções. Para um experimento descartável, anote que não cria reserva. Não iniciar integração se houver sobreposição, destino não resolvido relevante ou um save sem caminho de migração. Veja a proposta e os testes de cada região nos links abaixo.

**Evidências:** [KA00](kalos/KA00_BASELINE_EXECUCAO.md) · [KA02 histórico](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/410) · [KA02 atual](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/416) · [Sinnoh/Unova histórico](MAPIDS_DECADES_SINNOH_UNOVA_2026-11-17.md) · [Contrato Johto](../data/regions/johto-stage12-package-contract.json) · [Roadmap Kanto e Sevii](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md).
