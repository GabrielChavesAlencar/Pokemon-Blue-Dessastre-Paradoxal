# Johto: prova de status para J22/J23 (recorte independente)

O relatório diferencia infraestrutura que funciona no **MapID Lab** da campanha de **Johto**. A aceitação não muda: **0/13 fases jogáveis, 0/13 com QA nativo integral**. Isso não significa que New Bark não abra ou que não haja código: nenhuma das três evidências comprova uma fase de campanha inteira no mesmo perfil. Os 13 pertencem ao recorte histórico de conteúdo 04–16; não são a métrica das 22 fases de programação nem a barra do portal de mapas acessíveis.

| Evidência conferida | Mede | Não mede |
|---|---|---|
| [JR06B, Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46880453721/job/143457781433) | 74 carregamentos de terreno, 42 conexões compiladas, duas travessias | Eventos, combate ou progressão de campanha |
| [Viagem NPC, Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47191916158/job/144559431225) | Chegada real em New Bark 1002 e retorno pela rota do agente, sem depender de insígnias | Trilha da abertura (mãe, Elm, inicial, rival e saídas), publicação ou Johto inteiro |
| [J21, código hospedado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47310231864/job/144963405120) | 7 chaves, 11 métodos e 36 slots pretendidos pelo PBS | Compilação dos encontros ou ocorrência no jogo |

O [ledger](../../data/regions/johto-j22-portal-receipts.json) contém SHA do commit executado, run, job, tentativa, marcador e classificação. A primeira validação desses dados foi feita via GitHub Actions; o auditor em CI é **offline** e só recusa extrapolação dos recibos já revisados. Auditor e relatório não montam conteúdo nem alteram o portal.

## Divergência de apresentação e correção proposta

As rotas `/localizacoes?regiao=johto`, `/treinadores?regiao=johto` e `/chefes?regiao=johto` carregam [johto-pilot.json](../../site/public/data/johto-pilot.json) pelo [ramo de renderização](../../site/src/assets/app.js). Não carregam `johto-preview.json`, que é o recorte simbólico usado pelo teste legado. O [renderizador compartilhado](../../site/src/assets/regional-pilot.js) já usa a etiqueta **Em validação**, mas a nota efetiva só chama o trecho após Violet de “em preparação”; ela não distingue a lista estática da disponibilidade ou compilação no jogo. O campo sugerido abaixo é apenas para a próxima alteração autorizada no catálogo Johto:

> Catálogo de referência da prévia New Bark a Violet. Equipes e encontros exibem níveis-base do catálogo e não comprovam compilação ou campanha jogável. A chegada via NPC foi testada separadamente no MapID Lab Windows; ela não valida a campanha.

Não promover a região em `regions.json`; não contabilizar os 74 terrenos ou a viagem como fase de campanha. Analisar a diferença de apresentação no ramo de site responsável e confirmar o consumo da nota antes de qualquer produção. Aceitação J22/J23 completa ainda exige compilação e evidência pela plataforma e pelo dono do conteúdo, além de publicação autorizada separadamente.
