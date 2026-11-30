# KA27 — conferência destacada da composição de mapas Kalos

O [compositor compartilhado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/754a8137cfc34622ec9f238f6e16cc94b06a1436/scripts/regions/kalos_johto_production_maps.py) já produz a reserva lida e o recibo ordenado do índice, preservando mapas estrangeiros. O [plano de abertura](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/754a8137cfc34622ec9f238f6e16cc94b06a1436/scripts/regions/kalos_opening_install_plan.py) já enumera destinos planejados na origem. O novo leitor não repete a montagem, não autentica a reserva, não aloca ou publica MapIDs e não é um leitor de instalação. Sua função é conferir se as saídas Kalos de uma composição destacada correspondem a esses dois insumos revisados, inclusive quando outra região foi adicionada antes ou depois.

## Contrato isolado, apenas memória

`verify_kalos_detached_maps` recebe somente argumentos nomeados:

| Entrada | Origem e papel |
| --- | --- |
| `channel` | Canal esperado por quem chamou: `windows` ou `android_by_source`. Não deduz do recibo. |
| `approved_claim` | `Claim` Kalos já revisado, lido da exportação central autorizada por outro componente. Seu ponto inicial é `QUARTO`. |
| `composition_receipt` | Resultado confiável do `compose` existente, `SOURCE_COMPOSITION_ONLY` e `ready: false`. A procedência desse recibo não pode ser substituída por uma afirmação do manifesto ou pelos próprios arquivos. |
| `opening_manifest` | Rascunho `RESERVED_IDS_DRAFT` de `kalos-opening.json`, explicitamente não instalável e sem runtime automático. |
| `prior_index` | Bytes do MapInfos imediatamente antes da etapa Kalos, não necessariamente o primeiro índice da cadeia. |
| `final_index` | Bytes do último MapInfos da cadeia compartilhada. Pode ser o mesmo índice produzido por Kalos se for a etapa final. |
| `fragments` | Mapeamento em memória com apenas `MapInfos.rxdata` da etapa Kalos e todos os mapas Kalos destacados; nomes canônicos do rascunho, sem prefixo `Data/`. |

A função rejeita canal, escopo, revisão ou vínculos incoerentes; etapa repetida ou cadeia descontínua; nomes de fragmentos extras/ausentes; bytes que não correspondam aos SHA-256 do rascunho, do recibo e da etapa esperada; mapas Kalos que já existiam antes ou não preservados no índice final; e ponto inicial inconsistente. Usa o leitor de MapInfos já empregado em `compose`; não lê jogo, disco ou save e não executa o motor. A validação do ponto inicial aqui é de **consistência entre evidências**; passabilidade, registro central e autenticidade do exame anterior continuam fora da função.

Resultado: resumo `DETACHED_KALOS_MAP_EVIDENCE_ONLY` com símbolos revisados, hashes dos dois índices e quatro guardas falsos: `ready`, `installed`, `can_install`, `runtime_auto_enabled`. Não emite novo vínculo físico, autorização, marcador, fallback ou saída de execução. Se o responsável não trouxer uma reserva revisada e um recibo confiável de forma independente, não há prova. O rascunho simbólico do lote anterior não satisfaz esses requisitos.

Antes de qualquer adoção, ainda faltam transação de instalação real, leitura confiável de identidade e propriedade em runtime, validação de pontos no motor e preservação dos dados do jogador. Não vincular ao leitor regional nem à política de retorno a partir deste resultado.

## Blobs de referência

- `docs/KALOS_JOHTO_COMPOSICAO_MAPAS.md`: `cfdedf53e177d6d398a00eb318b838848247d512`
- `scripts/battle_polish/RegionStart.rb`: `54df93e33dfe83aef9074647f303fb2e48aa2df9`
- `scripts/battle_polish/RegionalRespawn.rb`: `a14d9ae972f0931c4e83ded2b786c155632485ed`
- `scripts/regions/kalos_johto_production_maps.py`: `783acdc05cae91f0fe3124366c00722353dd7749`
- `scripts/regions/kalos_opening_bundle.py`: `4c9c4084639cfedb802723152349ac0a9415de94`
- `scripts/regions/kalos_opening_install_plan.py`: `4ea00f0c439af5bbb9c7df5d5d6e7856af4c5183`
- `scripts/regions/kalos_symbolic_center_returns.py`: `ec8fcefd6adad378c2a292adcb16ff275e84aa73`
