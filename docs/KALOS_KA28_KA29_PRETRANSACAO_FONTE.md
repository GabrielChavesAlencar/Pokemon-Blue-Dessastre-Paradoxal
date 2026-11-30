# KA28 / KA29 — pré-transação destacada das fontes Kalos

O [plano de montagem](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/eaa6c85f8720dbb9ffa02ea38a715d17461cb4a3/scripts/regions/kalos_opening_install_plan.py) já inspeciona o alvo quando é produzido e cria a proposta, não a instalação. O [verificador KA27](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/eaa6c85f8720dbb9ffa02ea38a715d17461cb4a3/scripts/regions/kalos_detached_map_evidence.py) trata mapas e índices, não PBS ou Ruby. Este consumidor, separado e sem ligação automática, confere a correspondência entre a proposta já preparada, o manifesto e os bytes das fontes não cartográficas. Antes de uma futura transação, ele também compara os destinos PBS propostos com um inventário fornecido separadamente pelo chamador.

## Contrato em memória

`verify_kalos_detached_sources` recebe só argumentos nomeados:

| Entrada | Papel |
| --- | --- |
| `channel` | Canal esperado, `windows` ou `android_by_source`. |
| `expected_stage_sha256` | SHA-256 da etapa de base já conhecida pelo chamador; só se comparam rótulos da etapa, não bytes de MapInfos. |
| `opening_manifest` | Rascunho Kalos confiável `RESERVED_IDS_DRAFT`, não instalável e sem execução automática. |
| `plan_bytes` | Bytes JSON de `kalos-opening-install-plan.json`. O hash deve coincidir com o do manifesto; chaves JSON repetidas são rejeitadas. |
| `fragments` | Dicionário dos nomes para bytes **apenas** dos PBS Kalos e das fontes Ruby ou JSON de revisão não montadas previstos, sem mapas, plano ou adicionais. |
| `pbs_snapshot` | Inventário fornecido da pasta PBS regular, completo no mesmo canal e etapa, sem utilizá-lo como caminho. |

O retrato `pbs_snapshot` contém `schema: 1`, `channel`, `base_mapinfos_sha256`, `pbs_directory: "regular_directory"`, `complete: true` e `entries: [{"name": "nome direto", "kind": "file|directory|symlink|other"}]`. `kind` deve ser exatamente um dos quatro valores. Uma pasta inexistente, symlink ou inventário incompleto não permite concluir ausência de destino. Nomes diretos são comparados sem distinguir maiúsculas e minúsculas nos dois canais: arquivo, pasta ou link existente com o mesmo nome bloqueia. Nomes de inventário ambíguos são recusados.

O PBS permitido permanece em seu mesmo destino `PBS/`, modo `create_only` com condição anterior nula. Não existe exceção para conteúdo idêntico nem proposta de atualização/substituição no escopo deste plano; uma futura atualização precisa de contrato próprio. Para Ruby e os dois JSON de revisão do Coastal Dex não há destino: são fontes ainda não montadas. Nomes alternativos, caminhos aninhados, colisões, destinos não previstos, dados extras ou divergência de bytes/hash resultam em erro. Os mapas e índices ficam excluídos e sem verificação nesta função.

O resultado é só um resumo `DETACHED_KALOS_SOURCE_PREFLIGHT_ONLY` com nomes conferidos e guardas de instalação desligados. Os hashes conferem consistência, não autenticam a procedência do manifesto ou do inventário. O chamador deve garantir que eles se referem ao mesmo snapshot revisado; isso não atesta a situação posterior da pasta nem evita mudanças entre observação e aplicação. O futuro instalador ainda precisa reler destinos, confirmar arquivos e permissões dentro da transação, compilar em staging separado, proteger os demais dados e lidar com rollback. Não há acesso ao filesystem, cópia, aplicação, código carregado, save, marcador de prontidão ou verificação em Windows/Android neste lote.

## Blobs de referência

- `scripts/regions/kalos_detached_map_evidence.py`: `ee1c50cfc36953f792b5ce33dc383f3efd76f0e3`
- `scripts/regions/kalos_opening_bundle.py`: `4c9c4084639cfedb802723152349ac0a9415de94`
- `scripts/regions/kalos_opening_install_plan.py`: `4ea00f0c439af5bbb9c7df5d5d6e7856af4c5183`
