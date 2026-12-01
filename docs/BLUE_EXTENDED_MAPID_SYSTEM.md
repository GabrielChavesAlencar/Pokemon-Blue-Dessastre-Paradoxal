# Blue Extended MapID System
## Pesquisa técnica e plano de expansão de 999 para 10.000 MapIDs

**Projeto:** Pokémon Blue: Dessastre Paradoxal  
**Data:** 01/12/2026  
**Base:** RPG Maker XP / Pokémon Essentials v21.1 / Blue Studio  
**Destinos:** Windows (Blue-Story.exe / Game.exe) e Android (JoiPlay / atualizador incremental)  
**Status:** pesquisa e proposta; implementação e homologação nativa pendentes.  
**Dificuldade geral revisada:** 6/10 — moderada, podendo aumentar se os testes revelarem restrições do runtime ou do formato compilado.

## 1. Resumo executivo

O teto de 999 mapas tradicionalmente associado ao RPG Maker XP é uma restrição do editor original. Isso não prova que o runtime RGSS, o MKXP-Z, o Pokémon Essentials ou o JoiPlay sejam limitados ao mesmo número. O código do Dessastre Paradoxal também contém restrições explícitas que impedem o uso de MapIDs maiores, independentemente da capacidade do motor.

A estratégia recomendada é manter a engine e a versão atual do Essentials, ampliar o espaço de identificadores e adaptar os consumidores do projeto que impõem limites ou assumem que uma região corresponde a uma faixa contígua. O Blue Studio e os scripts de importação existentes permitem reduzir a dependência do editor original.

**Meta proposta:** aceitar IDs inteiros de 1 a 10.000, inclusive, sem alterar nenhum MapID publicado. Esse teto é um limite administrativo inicial, não um limite comprovado do motor. Não criar 10.000 mapas vazios; alocar somente os mapas necessários e usar estruturas esparsas quando possível.

**Decisão central:** uma implementação de dados e lógica de jogo para Windows e Android. O Android não precisa de um segundo sistema de MapIDs; precisa executar os mesmos dados pelo JoiPlay e receber o mesmo conteúdo pelo atualizador. A compatibilidade real de ambos os runtimes deve ser testada antes da publicação.

## 2. Por que existe o limite de 999?

### 2.1 Editor, runtime e ferramentas são camadas diferentes

| Camada | Situação | Evidência / ação |
|---|---|---|
| Editor RPG Maker XP | Limite tradicional de 999 mapas | Relatos técnicos de edição externa; não depender dele para IDs maiores. |
| RGSS / MKXP-Z | Capacidade acima de 999 ainda não medida no build do Blue | Teste nativo mínimo antes de modificar a arquitetura. |
| Pokémon Essentials | Há código que monta nomes de arquivo por formatação decimal com largura mínima | Auditar versão instalada, compilador PBS, MapFactory, metadados e saves. |
| Scripts do Blue | Limites explícitos abaixo de 1000 e faixas fixas | Confirmados em arquivos da main consultados. |
| Blue Studio | Editor próprio, caminho viável para autoria externa | Auditar backend, frontend e persistência; não presumir suporte já implementado. |
| JoiPlay | Executa o conteúdo do jogo via plugin de RPG Maker | Validar versão instalada, leitura dos arquivos e comportamento nativo. |

### 2.2 A formatação `%03d` não é o teto

No Essentials e nos scripts do Blue há padrões como:

```ruby
sprintf("Data/Map%03d.rxdata", map_id)
```

```python
f"Data/Map{map_id:03d}.rxdata"
```

A largura 3 é **mínima**, não máxima. Não é necessário trocar todos os `%03d` para `%05d`; fazer isso indiscriminadamente quebraria a compatibilidade com nomes de arquivos já distribuídos.

| ID | Nome canônico esperado para novos arquivos |
|---:|---|
| 1 | Map001.rxdata |
| 999 | Map999.rxdata |
| 1000 | Map1000.rxdata |
| 1001 | Map1001.rxdata |
| 5000 | Map5000.rxdata |
| 10000 | Map10000.rxdata |

Arquivos legados como Map1.rxdata e Map001.rxdata devem ser reconhecidos como a mesma identidade numérica pelo inventário. Se coexistirem, não escolher silenciosamente um deles: sinalizar colisão e resolver com evidência de proveniência. Não renomear arquivos legados automaticamente. No Windows e Android, testar também capitalização de `Map` e extensão.

**Limite desta evidência:** gerar o nome correto não comprova que o jogo inteiro, a serialização RGSS, o compilador, o editor, o instalador ou o runtime Android suportem 10.000. Isso exige os testes abaixo.

## 3. O que a pesquisa externa mostrou

1. Há relatos de projetos RPG Maker XP com mapas acima de 999 criados por manipulação externa de MapInfos e arquivos RXDATA. São referências comunitárias, não prova de compatibilidade com o Dessastre Paradoxal. [Save-Point](https://www.save-point.org/thread-8090.html?highlight=map+limit) e [Project1](https://rpg.blue/thread-484746-1-1.html).
2. O código público do Essentials usa formatação decimal de largura mínima no carregamento e na inicialização de mapas. A referência pública principal deve ser comparada com a cópia efetivamente instalada do v21.1. [Scene_Map](https://github.com/Maruno17/pokemon-essentials/blob/master/Data/Scripts/003_Game%20processing/002_Scene_Map.rb), [StartGame](https://github.com/Maruno17/pokemon-essentials/blob/master/Data/Scripts/003_Game%20processing/001_StartGame.rb), [compilador de uma referência v21.1](https://github.com/silveredmeadow/pokemon-essentials-v21.1-github/blob/master/Data/Scripts/021_Compiler/002_Compiler_CompilePBS.rb).
3. Existem editores externos para RXDATA/PBS, incluindo projetos voltados ao Essentials v21.1. São referências de arquitetura, não dependências obrigatórias do Blue Studio. [Essentials Studio / rmxp-editor](https://github.com/doranteseduardo/rmxp-editor), [RPG Maker Pokémon Essentials MCP](https://github.com/nmccray01/rpgmaker-pkmn-essentials-mcp). Antes de reutilizar código, verificar licença, versão, qualidade do round-trip e compatibilidade com a base local.
4. O Multi-Disc Network / Disc Changer é outra abordagem: agrupa arquivos de mapas e dados compilados por disco. A versão encontrada é voltada ao Essentials v22, e envolve troca de MapInfos, encontros, metadados e conexões. Para um mundo multirregional com IDs globais persistentes, adiciona complexidade de estado e transição. Não é recomendada como primeira opção. [Eevee Expo](https://www.eeveeexpo.com/resources/2047/) e [PokéCommunity](https://www.pokecommunity.com/threads/multi-disc-network-999-maps-are-a-thing-of-the-past.544595/).
5. O MKXP-Z é um runtime aberto de compatibilidade com RPG Maker. O JoiPlay documenta suporte a jogos baseados no MKXP-Z e mudanças específicas para compatibilidade com Essentials. Isso favorece reutilizar os dados, mas não é garantia de suporte ao ID 10000. [MKXP-Z](https://github.com/mkxp-z/mkxp-z), [JoiPlay: suporte MKXP-Z/Ruby 3](https://www.patreon.com/joiplay/posts/joiplay-1-01-701-55240870), [JoiPlay: tilemap e Essentials](https://www.patreon.com/joiplay/posts/joiplay-1-11-006-69419140), [guia da comunidade](https://eeveeexpo.com/resources/1261/).

Não foi encontrada, nesta pesquisa, evidência direta suficiente para afirmar que a combinação exata de Game.exe, plugins, JoiPlay e atualizador incremental do Blue já suporta 10.000 MapIDs sem ajustes. A primeira etapa deve produzir essa evidência experimental.

## 4. Auditoria do próprio projeto

Repositório: https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal

A leitura dos arquivos da branch `main` confirmou o seguinte. As linhas são as observadas na consulta e podem se deslocar em novas revisões; o Codex deve congelar o SHA inicial antes da implementação.

| Arquivo | Linha observada | Evidência / impacto |
|---|---:|---|
| `scripts/regions/install_kanto.py` | 438, 501 | `not 0 < v < 1000` — rejeição explícita de IDs acima de 999. |
| `scripts/battle_polish/RegionStart.rb` | 60 | `(700..999).cover?(id)` — ownership de Hoenn por intervalo. |
| `scripts/battle_polish/RegionStart.rb` | 110 | Regex `/\A([1-9][0-9]*),([0-9]{3})\z/` — segundo campo com exatamente três algarismos; confirmar semântica do campo antes de mudar. |
| `scripts/battle_polish/RegionStart.rb` | 224 | `(600..999).include?(point[0])` — ponto regional limitado a intervalo. |
| `scripts/battle_polish/RegionStart.rb` | 356 | `id > 0 && id < 1000` — rejeição de destino ampliado. |
| `scripts/battle_polish/RegionStart.rb` | 442 | `(442..599).cover?(id)` — faixa fixa de Sinnoh. |
| `scripts/regions/audit_sinnoh_b05_mapid_planning.py` | 29, 67, 88, 122–124 | Há expansão com limite padrão 99999, mas auditorias e reservas históricas usam 999. Não reescrever fatos históricos; criar auditor atual separado. |
| `scripts/regions/pbs.py` | 309 | Formatação `:03d` em cabeçalho PBS; não é por si só uma falha. Validar leitores e compilador. |
| `scripts/regions/verify_pilot.py` | 84 | Nome de mapa por `:03d`; deve funcionar para quatro/cinco dígitos, sujeito à leitura real. |
| `scripts/android/verify_kanto_cerulean.py` | 118 | Caminho de mapa usando `:03d`; não é teto. Conferir empacotamento, manifesto e cache. |

Links diretos:
- [Instalador Kanto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/scripts/regions/install_kanto.py#L438)
- [RegionStart.rb](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/scripts/battle_polish/RegionStart.rb#L60)
- [Auditoria Sinnoh](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/scripts/regions/audit_sinnoh_b05_mapid_planning.py#L67)
- [PBS regional](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/scripts/regions/pbs.py#L309)
- [Verificador regional](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/scripts/regions/verify_pilot.py#L84)
- [Verificador Android](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/scripts/android/verify_kanto_cerulean.py#L118)
- [README e arquitetura](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/README.md)

Essa é uma auditoria direcionada, não uma varredura exaustiva de todos os arquivos do GitHub e da instalação local. Há componentes originais do jogo que são instalados separadamente. O M00 deverá cobrir scripts instalados, plugins, dados binários e ferramentas não inspecionadas.

### 4.1 Histórico de ocupação — não usar para alocação atual

O [inventário de 17/11/2026](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/MAPIDS_DECADES_SINNOH_UNOVA_2026-11-17.md) registrou 648 MapIDs físicos. Naquele snapshot: 207 da base/outros, 142 Kanto, 100 Johto e 199 Hoenn. Sinnoh tinha uma retenção administrativa de 76 IDs, Unova tinha candidatos sem alocação e `1000+` não estava homologado. A ocupação mudou com as integrações posteriores. Não utilizar esses números como inventário atual, nem presumir que qualquer intervalo continua livre.

O [roadmap de Johto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/JOHTO_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md#L105) pede a preservação de IDs existentes e revisão de intervalos fixos. O [roadmap de Hoenn](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/HOENN_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md#L89) já pede auditoria dos IDs >999. O [roadmap de Kalos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/KALOS_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md#L84) prevê testar esses IDs no motor, editor, scripts, manifestos, ZIP e JoiPlay. A proposta centraliza esses requisitos antes de novas reservas regionais.

## 5. Estimativa de dificuldade revisada

Escala subjetiva de 1 a 10: esforço e risco combinados. Não representa horas de trabalho nem resultados medidos.

| Componente | Dificuldade | Justificativa |
|---|---:|---|
| Carregamento de MapIDs | 3/10 | Formatação existente é favorável; verificar runtime real. |
| RXDATA / MapInfos | 3/10 | Inserção de chaves numéricas e round-trip; confirmar serialização. |
| PBS / dados compilados | 4/10 | Conferir validadores e tipos de campos. |
| Instaladores / manifests | 4/10 | Adaptar filtros, validações, pacote e migração. |
| Blue Studio | 6/10 | Editor, API, busca, árvore, conexões e transferências. |
| Registro global / ownership | 6/10 | Reservas, IDs imutáveis, conflitos e alocação. |
| Teste Windows | 3/10 | Executar dados compartilhados no Game.exe real. |
| Teste Android | 4/10 | Executar no JoiPlay e verificar entrega incremental; sem desenvolvimento duplicado. |
| Saves / eventos persistentes | 6/10 | Preservar identidade de mapas e eventos existentes. |
| Regressão multirregional | 7/10 | Maior volume de casos, conectividade e compatibilidade. |
| **Geral** | **6/10** | Moderada, condicionada ao resultado do piloto nativo. |

A estimativa anterior de 7/10 geral e 8/10 para Android superestimava a necessidade de desenvolvimento específico para mobile. Com a arquitetura JoiPlay já existente, a diferença é principalmente validação, não reimplementação. Se houver um limite incontornável no runtime, um problema de serialização ou uma incompatibilidade exclusiva do plugin, revisar a estimativa antes de ampliar o escopo.

## 6. Comparação de alternativas

| Estratégia | Estimativa | Decisão |
|---|---:|---|
| MapIDs nativos expandidos + registro global | 6/10 | Recomendada; melhor preservação da arquitetura. |
| Multi-Disc / Disc Changer | 8/10 | Plano alternativo, não primeira escolha; complexidade de metadados e saves. |
| Fundir mapas para economizar IDs | 7/10 | Evitar como solução global; muda geometria, eventos, encontros e conexões. |
| Modificar executável do editor RPG Maker XP | 9/10 | Não priorizar; dependência desnecessária e risco técnico/licenciamento. |
| Migrar tudo para Unity ou engine própria | 10/10 | Fora do escopo; exigiria reconstruir sistemas e compatibilidade. |

## 7. Arquitetura proposta

```mermaid
flowchart TD
    E[Blue Studio e importadores regionais] --> R[Registro global de MapIDs]
    R --> V[Validação de propriedade e referências]
    V --> B[Compilação compartilhada Essentials v21.1]
    B --> D[MapInfos, MapNNN.rxdata, Scripts, PBS compilado]
    D --> W[Windows: Blue-Story.exe / Game.exe]
    D --> A[Android: pacote incremental / JoiPlay]
    W --> Q[QA e recibos de release]
    A --> Q
```

### 7.1 Contrato de identidade

- ID inteiro positivo, 1–10000 inclusive, configurado em uma única especificação versionada e consumida por Ruby/Python/JS, sem duplicar a regra manualmente. Rejeitar booleanos, fracionários, strings ambíguas, zero, negativos e IDs acima do teto da versão.
- MapID publicado nunca será atribuído a outro mapa. Não renumerar, compactar, reciclar tombstones ou converter o ID para código regional concatenado.
- Identidade de origem `(região, fonte, source_map_id)` e destino global imutável; a mesma fonte importada novamente resolve o mesmo ID.
- Identidade regional explícita; não inferir região a partir de faixas numéricas em novos consumidores. Manter leitores de formatos legados quando necessário.
- Validação transacional antes da alocação: todos os MapInfos, arquivos físicos, manifestos, reservas, referências e divergências entre Windows e Android.
- Registro proposto (nome a confirmar com a estrutura existente): `data/regions/global-mapids.json`. Não manter registros concorrentes de ownership; integrar o registro existente se houver equivalente.
- Estados sugeridos: `reserved`, `installed`, `retired`. Status de mapa instalado não prova campanha jogável.

Exemplo meramente ilustrativo, sem reserva real:

```json
{
  "schema_version": 1,
  "max_map_id": 10000,
  "maps": {
    "1000": {
      "region": "qa",
      "source": "extended-mapid-fixture",
      "source_map_id": 1,
      "status": "installed"
    }
  }
}
```

IDs 1000, 1001, 5000 e 10000 usados em fixtures são temporários e devem ficar fora da versão pública. Não fixar novas faixas de Unova/Kalos sem inventário e reserva aprovados.

### 7.2 Uma implementação para as duas plataformas

| Compartilhado | Específico de plataforma |
|---|---|
| MapInfos.rxdata, mapas, eventos, scripts Ruby | Executável / runtime e versão do plugin |
| PBS, encontros, metadados, conexões e regras regionais | Instalação, permissões, sistema de arquivos e caminhos |
| Registro de IDs e regras de migração | Manifesto de entrega, ZIP, atualização incremental e cache |
| Fixtures e cenários de QA | Execução e coleta de logs na plataforma |

O pacote Android deve receber os mesmos arquivos de jogo compilados da mesma revisão, exceto diferenças de plataforma explícitas e auditadas. Não introduzir branch de lógica de MapID exclusiva do Android sem falha comprovada que a exija. Não exigir compilação no celular se a distribuição atual já entrega os dados compilados.

## 8. Plano de implementação otimizado para o Codex

Executar em PR de infraestrutura dedicado. Evitar modificar conteúdo narrativo ou avançar mapas de campanhas durante o piloto. Usar o pipeline existente, fixtures descartáveis, proveniência, testes negativos e relatórios legíveis. Os marcadores a seguir são **propostos**, não resultados já obtidos.

### M00 — Auditoria e baseline (3/10)

- [ ] Congelar SHA da main, versões do Game.exe, Essentials, MKXP-Z (se aplicável), Ruby, JoiPlay e plugin RPG Maker usados nas instalações QA.
- [ ] Inventariar MapInfos, System, Map*.rxdata, Tilesets, CommonEvents, scripts, plugins, PBS, manifestos, saves descartáveis, arquivos Android e políticas regionais.
- [ ] Buscar limites `999`, `1000`, regex de 3 dígitos, intervalos, formatos numéricos, casts, bitmasks, serialização de campos, `MapInfos`, `map_id`, `mapID`, `MapFactory`, `pbRgssExists?`, `load_data`, `File.glob`, caches, listas de QA e regras de ZIP/patch.
- [ ] Classificar ocorrências: limite real, ownership legado, formatação válida, dado histórico, número não relacionado. Não substituir todos os `999` automaticamente.
- [ ] Registrar hashes, ownership e baseline de regressão; reportar colisões, mapas órfãos e referências pendentes já existentes.

Comandos de busca inicial (Git Bash / runner compatível):

```sh
git rev-parse HEAD
git status --short
git grep -nE '999|1000|MapInfos|Map%03d|:03d|MapFactory|map_id|mapID' -- scripts tests data .github docs
git grep -nF '{3}' -- scripts tests
git grep -nE 'map_metadata|map_connections|encounters|town_map|self_switch|pokecenterMapId' -- scripts tests
```

Gate: `BLUE_MAPID_M00_BASELINE_OK` — inventário completo, SHA e relatório de restrições; nenhum save pessoal utilizado.

### M01 — Fixture nativa mínima (3/10)

- [ ] Criar em cópia isolada mapas pequenos, com tileset existente autorizado e eventos simples. Usar 999 como controle apenas se livre na cópia; caso ocupado, usar um mapa de controle separado sem sobrescrever o original. Provar 1000, 1001, 5000 e 10000.
- [ ] Inserir entradas MapInfos por mesclagem segura, não substituir arquivo global. Criar porta de entrada e saída, NPC, self-switch persistente e encontro de teste. Configurar um par de mapas conectados fisicamente cruzando a fronteira 999/1000 quando viável.
- [ ] Compilar metadados, encontros, conexões e destino Fly de fixture. Conferir estrutura e round-trip dos dados, incluindo referências de evento e campos compilados.
- [ ] Rejeitar 0, -1, 10001, ID duplicado, nome ambíguo e referência inexistente. Verificar também que nenhum código trunca `10000`.

Gate: `BLUE_MAPID_M01_FIXTURE_OK` — arquivos e referências verificados; ainda não significa execução nativa.

### M02 — Prova Windows (3/10)

- [ ] Executar o Game.exe realmente distribuído, sem depender de abrir o mapa no editor original.
- [ ] Carregar cada ID de fixture, transferir nos dois sentidos, andar, interagir, iniciar batalha, salvar e recarregar. Validar `map_id`, coordenadas, direção e self-switch.
- [ ] Exercitar compilador e MapFactory; testar também retorno ao mapa legado. Capturar logs reais e screenshots diagnósticos se disponíveis.
- [ ] Se falhar, localizar stack trace e camada exata antes de modificar qualquer código. Não trocar runtime preventivamente.

Gate: `BLUE_MAPID_M02_WINDOWS_NATIVE_OK`.

### M03 — Prova Android (4/10)

- [ ] Entregar a mesma fixture e dados compilados do M02 a uma instalação QA no JoiPlay com plugin compatível. Registrar versões e hashes dos arquivos compartilhados.
- [ ] Executar os mesmos cenários nativos: carregar 1000/1001/5000/10000, andar, eventos, encontro, transferência, save/reload e retorno ao ID legado.
- [ ] Validar atualização incremental de uma instalação anterior QA, incluindo arquivo de quatro/cinco dígitos, manifesto, cache e reexecução sem mudanças.
- [ ] Se não houver aparelho ou ambiente real acessível, emitir pacote QA e checklist, marcar `PENDING_DEVICE_QA`; testes de ZIP e Python não equivalem a execução JoiPlay. Não emitir marcador nativo até haver evidência.

Gate: `BLUE_MAPID_M03_ANDROID_NATIVE_OK`. **M02 e M03 são a decisão go/no-go da expansão.** Se um falhar por limite do runtime, abrir diagnóstico isolado e rever a arquitetura; não avançar como se estivesse aprovado.

### M04 — Registro global de MapIDs (6/10)

- [ ] Integrar fonte única de ownership, schema e teto configurável. Migrar registros legados sem mudar IDs; rejeitar sobreposição.
- [ ] Alocador determinístico e idempotente, com reserva explícita, controle de concorrência, conflito e rollback. Preferir IDs novos acima de 999 somente após homologação e inventário.
- [ ] Testar importação repetida, colisão entre regiões, ID reservado, mapa retirado, manifesto antigo e arquivo físico divergente.
- [ ] Vincular catálogo do Blue Studio e menus QA ao registro sem depender de blocos contíguos.

Gate: `BLUE_MAPID_M04_GLOBAL_REGISTRY_OK`.

### M05 — Adaptar compiladores e consumidores (4–7/10)

- [ ] Substituir validações artificiais nos instaladores por política central; converter ownership de `RegionStart.rb` para consulta explícita, preservando comportamento legado.
- [ ] Ajustar apenas regex/campos que realmente representem MapIDs; não alterar números de eventos, badges, itens ou outros domínios por engano.
- [ ] Auditar MapInfos, mapas conectados, portas, transferências por script, PBS `map_metadata`, `map_connections`, `encounters`, `town_map`, Fly, Dive, healing spots, blackout, eventos comuns, mapas visitados, menus, mapas de região e caches.
- [ ] Verificar representação inteira e serialização de cada campo. Um teto de 10000 cabe em uint16, mas isso não prova que todos os consumidores usem uint16 ou que o campo não tenha outro significado.
- [ ] Testar referências dinâmicas manualmente ou por instrumentação. Preservar dados de batalhas, Gary, regras regionais, insígnias, level cap, HMs e esmeraldas.

Gate: `BLUE_MAPID_M05_COMPILER_AND_CONSUMERS_OK`.

### M06 — Blue Studio (6/10)

- [ ] Atualizar API, árvore de mapas, inputs, validações, pesquisa, ordenação numérica, paginação, seleção de destino e editor de eventos/conexões.
- [ ] Criar, abrir, editar, salvar e reabrir Map1000 e Map10000 sem corromper MapInfos ou registros antigos. Validar leitura de nomes legados.
- [ ] Exibir região pelo ownership, ID real e estado; impedir edição concorrente conflitante e exclusão de mapas referenciados.
- [ ] Testar round-trip RXDATA preservando campos desconhecidos, dados de eventos, colisão, tiles e metadados. Confirmar fluxo independente do editor XP original.
- [ ] Se o Blue Studio ainda não possuir uma função de edição completa, implementar apenas o necessário com as ferramentas existentes; não declarar autoria visual completa sem testes.

Gate: `BLUE_MAPID_M06_BLUE_STUDIO_OK`.

### M07 — Saves e migração (6/10)

- [ ] Usar fixtures de saves reais autorizados e anonimizados ou gerados pela build anterior; jamais manipular o save pessoal do usuário diretamente.
- [ ] Testar save anterior em mapa legado, save novo em mapa expandido, reload em ambos, viagem regional, centro Pokémon, Fly/Surf e persistência de flags e self-switches `(map_id, event_id, switch)`.
- [ ] Confirmar que IDs publicados e chaves de eventos não mudaram. Manter compatibilidade de leitura das estruturas antigas quando aplicável; nenhuma migração de renumeração deve ser necessária.
- [ ] Backup, staging, validação de hashes, aplicação atômica e rollback em falha. Testar interrupção, instalação parcial, conflito, reexecução e arquivos ausentes.
- [ ] Distinguir rollback de dados do jogo e downgrade de save: save novo em ID >999 pode ser incompatível com uma build antiga que não contém esse mapa. Preservar cópia anterior ao upgrade; impedir downgrade destrutivo ou definir retorno seguro explicitamente testado.

Gate: `BLUE_MAPID_M07_SAVE_MIGRATION_ROLLBACK_OK`.

### M08 — Regressão regional e desempenho (7/10)

- [ ] Rodar todos os workflows existentes aplicáveis e os novos testes, sem desativar gates para obter aprovação.
- [ ] Testar Decades, Kanto, Johto, Hoenn e Sinnoh no nível efetivamente integrado no baseline; testar candidatos de Unova/Kalos apenas quando disponíveis. Não declarar regiões planejadas como jogáveis.
- [ ] Testar novo jogo por região, agente regional, retorno e estados isolados, HMs, insígnias/esmeraldas, blackout, level cap, Gary, NPCs, portas, encontros, música, mapas conectados e persistência.
- [ ] Comparar hashes de mapas intocados e semântica dos arquivos globais alterados. Inventário antes/depois sem perda de mapas, duplicação ou reatribuição.
- [ ] Medir boot, RAM e transições com baseline, poucos IDs altos e fixture escalonada representativa. Separar valor máximo do ID do número real de mapas; não usar fixture vazia como prova de performance de 10.000 mapas reais.

Gate: `BLUE_MAPID_M08_REGIONAL_REGRESSION_OK` e relatório de performance comparativo.

### M09 — Publicação e integração (4–5/10)

- [ ] Aprovação integral dos gates; sincronizar PR com main atual e repetir testes afetados. Fazer merge apenas com evidência de aprovação.
- [ ] Publicar Windows (`Blue-Story.exe`) e Android na mesma revisão funcional. Validar instalação limpa e patch incremental a partir das versões efetivamente suportadas; gerar release manifest, SHA-256, tamanho e lista de assets reais.
- [ ] Testar atualização sem perder saves; conferir que mapas QA não foram incluídos indevidamente no pacote público. Se os IDs altos forem liberados para alocação futura, homologar com recibos e política explícita.
- [ ] Atualizar README, documentação do sistema, roadmaps regionais e issue de acompanhamento apropriada. Informar o comando Termux real publicado, sem inventar URL/versão.
- [ ] Retomar expansão regional somente após a liberação do registro e da política de IDs.

Gate: `BLUE_MAPID_M09_RELEASE_WINDOWS_ANDROID_OK`.

## 9. Matriz mínima de testes

| Cenário | Windows | Android | Critério |
|---|---|---|---|
| Nome Map999/1000/1001/5000/10000 | Nativo | Nativo | Sem truncamento ou troca de mapa. |
| Transferência legado ↔ expandido | Nativo | Nativo | Coordenada, direção, saída válida, retorno. |
| Conexão física cruzando 999/1000 | Nativo | Nativo | Caminhada bidirecional, sem teleporte artificial. |
| Novo jogo e carregamento do mapa | Nativo | Nativo | Spawn correto e mapa carregado. |
| NPC / evento / self-switch | Nativo | Nativo | Estado persistente após reload. |
| Metadados / encontros / Fly / blackout | Nativo | Nativo | Região e destino corretos. |
| Save de build anterior | Nativo | Nativo | Sem perda de estado ou reatribuição. |
| Save em Map10000 | Nativo | Nativo | Fecha, abre e continua no mapa. |
| Instalador limpo | Pacote + execução | Pacote + execução | Hashes, arquivos e inicialização. |
| Incremental / repetição / cache | Conforme pipeline | Termux/QA | Arquivos novos reconhecidos; idempotência. |
| Colisão / ID fora da política | CI | CI compartilhada | Recusa com erro explícito; sem alteração parcial. |
| Rollback e interrupção | QA | QA | Restauração verificada; backup de save protegido. |
| Blue Studio round-trip | CI + editor | Não se aplica | Dados preservados e ID alto editável. |
| Regressão das regiões existentes | Nativo/CI | Nativo/CI | Não reduzir funcionalidade do baseline. |

Recibos devem registrar SHA da revisão, plataforma, versões, mapa, coordenadas, cenário, resultado, logs, hashes, duração e origem da evidência. Não gerar marcadores apenas por `print` sem asserções. Teste automatizado de pacote é distinto de teste nativo e de QA manual.

## 10. Riscos e desempenho

- O risco principal é alterar identidade persistente ou inferência regional, não o tamanho textual de um número. Preservar MapIDs e IDs de eventos publicados.
- Um ID alto em estrutura esparsa não exige carregar todos os IDs anteriores. Estruturas densas indexadas pelo maior ID, buscas lineares, mapas conectados e inicialização podem aumentar custo; medir e corrigir somente gargalos comprovados.
- Não carregar 10.000 mapas simultaneamente. Manter carregamento conforme necessidade, caches e descarte existentes; auditar MapFactory e componentes que listam todos os mapas.
- O número real de mapas e seus assets pode aumentar tamanho de download, disco e tempo de compilação. Isso é diferente de ampliar o espaço de IDs.
- O editor XP original pode ignorar ou modificar mapas fora do seu alcance. Trabalhar em cópias e usar Blue Studio/importadores para IDs expandidos; não salvar projeto de produção no editor original sem round-trip comprovado.
- Restrições históricas em auditorias devem permanecer reproduzíveis. Não modificar documentos ou testes de snapshots como se fossem políticas atuais.
- JoiPlay pode ter diferenças de runtime e filesystem; não presumir incompatibilidade e não presumir aprovação. Só criar adaptação específica mediante falha reproduzível.
- Não importar ou distribuir recursos de terceiros sem autorização. A expansão de MapID não exige ROMs, tilesets ou músicas adicionais; o piloto usa fixtures próprias.

## 11. Prompt pronto para o Codex

```text
Implemente o Blue Extended MapID System no repositório Pokemon-Blue-Dessastre-Paradoxal seguindo este MD. Meta: IDs globais 1..10000 inclusive, sem renumerar nenhum MapID publicado. Uma implementação única Essentials v21.1 para Windows e Android JoiPlay; não desenvolver um sistema mobile separado. Não trocar engine, não usar Disc Changer inicialmente, não modificar Gary, batalhas, balanceamento, HMs, esmeraldas, saves ou conteúdo regional além do estritamente necessário.

Comece exclusivamente M00–M03 em PR isolado: congele SHA e inventário real; audite limites 999/1000, regex, faixas regionais, MapInfos, PBS, serialização, MapFactory, editor, manifests, instaladores, Android/Termux e plugins instalados. Preserve fixtures e snapshots históricos. Crie mapas QA 1000, 1001, 5000 e 10000 com controle legado, sem sobrescrever mapas existentes. Compile e teste o Game.exe real e o JoiPlay real com os mesmos dados: ida/volta, conexão, encontro, evento, save/reload. Se o dispositivo Android não estiver disponível, forneça pacote QA e marque pendente; não invente teste nativo. Em falha, corrija a causa comprovada e repita; pare antes de promover se houver limite não resolvido.

Após aprovação nativa, execute M04–M09 na ordem: registro global de ownership com política central, consumidores e compiladores, Blue Studio, saves/rollback, regressão regional, publicação sincronizada. Não substituir todos os 999 ou %03d automaticamente. Não reservar novas faixas sem inventário; não reciclar IDs. Testar referências dinâmicas, colisões, idempotência, migração, rollback e atualização incremental. Use os workflows existentes, acrescente testes obrigatórios e publique recibos com SHA, versões, logs e hashes. Merge somente após aprovação integral. Entregue Blue-Story.exe e pacote Android da mesma revisão, comando Termux verificado, documentação e roadmaps atualizados. Reporte apenas resultados comprovados; minimize texto e oculte etapas já concluídas.
```

## 12. Critério final de aceite

O sistema só deve ser declarado homologado para 10.000 MapIDs quando os testes nativos carregarem e persistirem o ID 10000 em Windows e Android, os consumidores aceitarem o espaço expandido, o editor/instalador preservarem os IDs antigos, a regressão for aprovada, e a entrega sincronizada for verificada. Isso homologa o **espaço de identificadores**; não afirma que existam 10.000 mapas ou que a performance de uma campanha com 10.000 mapas reais já foi medida.

**Recomendação final:** priorizar M00–M03 antes de ampliar significativamente novas regiões. Aproveitar os importadores, auditorias, migrações, Blue Studio e pipeline existentes. Se a prova nativa passar, manter a solução mais simples e continuar a expansão sem trocar de engine.

**Limitações do relatório:** não houve alterações no repositório, execução nativa, inspeção integral do binário instalado ou confirmação de ocupação global atual. As fontes externas demonstram possibilidades técnicas e abordagens, não garantias para a instalação do Blue. Dificuldade, nomes de gates, schema do registro e teto de 10.000 são propostas para validar durante a implementação.
