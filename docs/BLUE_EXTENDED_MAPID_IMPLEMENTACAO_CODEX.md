# Blue Extended MapID System — implementação executável pelo Codex

**Projeto:** Pokémon Blue: Dessastre Paradoxal  
**Data:** 01/12/2026  
**Revisão consultada:** [6dad3b76508fb873633082b244002ef033d6899b](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/6dad3b76508fb873633082b244002ef033d6899b)  
**Pesquisa de referência:** [BLUE_EXTENDED_MAPID_SYSTEM.md](BLUE_EXTENDED_MAPID_SYSTEM.md)  
**Status:** especificação de implementação, ainda não executada. Dificuldade estimada: 6/10, sujeita ao piloto nativo.

## 0. Objetivo e decisões obrigatórias

Homologar o espaço global de MapIDs inteiros de 1 a 10000, inclusive, sem alterar nenhuma identidade já publicada. ID 10000 não significa 10000 mapas instalados. A alocação deve ser esparsa, incremental e determinística; não criar mapas vazios para preencher lacunas.

- Manter Pokémon Essentials v21.1 e o runtime atual; não trocar engine nem usar Disc Changer como primeira solução.
- Uma implementação de jogo, um contrato de dados e um registro de ownership. Windows e Android executam os mesmos dados e regras; adaptar runtime/plataforma apenas mediante erro reproduzível.
- Não renumerar mapas, eventos ou chaves persistentes; não reciclar IDs removidos. Preservar mapas e saves de Decades, Kanto, Johto, Hoenn e Sinnoh, no estado em que estiverem na revisão inicial; não declarar regiões incompletas como completas.
- Preservar Gary, batalhas, times, dificuldade, esmeraldas/insígnias, level cap, HMs, viagem regional, Box, músicas e regras existentes.
- Não sobrescrever MapInfos, Tilesets, Scripts, System, CommonEvents ou PBS globais com arquivos de doadores. Usar material autorizado, fixtures autorais e instalações descartáveis.
- Não modificar o teto em produção antes da prova nativa e da auditoria; não substituir cegamente ocorrências de 999/1000/%03d. Não relaxar validações de segurança, hashes, ownership, snapshots ou gates históricos.
- Não distribuir ROM, mapas, músicas ou outros arquivos de jogo de terceiros sem autorização. O fluxo Android atual usa receita de fonte local; manter essa política.

A documentação anterior descreve uma proposta geral de publicação. **Para a execução, prevalece o fluxo atual da [documentação de publicação Kanto](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md#22-publicação-workflows-e-evidências-obrigatórias): Android por receita de fonte verificada e compilação local, sem anexar ZIPs/patches binários de novos lotes.** O canal binário histórico permanece somente como baseline compatível.

## 1. Auditoria estática realizada nesta revisão

Linhas são referências da revisão consultada, não offsets permanentes. A primeira tarefa do Codex é refazer a auditoria no HEAD real. A base do jogo instalada não faz parte da auditoria remota; não há recibo nativo acima de 999.

| Arquivo | Constatação | Alteração requerida após prova |
|---|---|---|
| [scripts/regions/audit.py](../scripts/regions/audit.py), 108–119 | inventory lê MapInfos e arquivos, detecta duplicidade numérica | Reusar como ponto de entrada; auditar regex, aliases, caixa, órfãos e ownership. |
| audit.py, 187–226 | allocate_kanto_ids valida n < 1000, protege Sinnoh 452–595, slots fixos K04/K05, procura a partir do maior ID ocupado, termina em 1000 | Preservar pares existentes e slots publicados; substituir política de nova alocação por registro global; não elevar apenas o stop de range. |
| [scripts/regions/install_kanto.py](../scripts/regions/install_kanto.py), 435–445 e 490–523 | broken_current_cerulean e legacy_proof rejeitam IDs >=1000 | Validador central para manifestos novos e leitores compatíveis; conservar proveniência e hashes dos predecessores. |
| [scripts/battle_polish/RegionStart.rb](../scripts/battle_polish/RegionStart.rb), 60,110,224,356,442 | Hoenn por faixa, regex compacta de 3 dígitos, Johto/Sinnoh por faixa, Kanto <1000 | Registro explícito de região, leitura legada e v2; evitar tratar qualquer ID alto como mapa de qualquer região. |
| [scripts/battle_polish/RegionTravel.rb](../scripts/battle_polish/RegionTravel.rb) | Resolução de cidades, agentes, destino, viagem, anexação de NPCs | Testar lookup e retorno por identidade; preservar fluxo de itens, Pokémon e estados regionais. |
| [scripts/battle_polish/Regions.rb](../scripts/battle_polish/Regions.rb) | Estado e regras regionais | Regressão obrigatória; alterar apenas dependências de MapID comprovadas. |
| [scripts/regions/pilot.py](../scripts/regions/pilot.py) e [verify_pilot.py](../scripts/regions/verify_pilot.py) | Autoria, serialização, verificação de mapas e eventos | Reusar geração nativa e verificação de geometria; incluir IDs altos, portas, conexões e metadados. |
| [scripts/regions/pbs.py](../scripts/regions/pbs.py), 309 | Cabeçalho de encontros formatado com largura mínima 3 | Não mudar formatação sem necessidade; validar compilador instalado e cabeçalhos acima de 999. |
| [server/ruby_marshal.py](../server/ruby_marshal.py) | Reader inerte, inteiros variáveis, escritor dumps_simple limitado a tipos simples | Testar inteiros e leitura de chaves; NÃO usar dumps_simple para regravar MapInfos/RPG::Map completos. Reusar serializador de stage já existente e validar round-trip. |
| [scripts/regions/native_check.py](../scripts/regions/native_check.py) | Infra de preparação de checks nativos K03E–K06 | Reusar isolamento e injeção QA; adicionar check específico sem acoplar à história Kanto. |
| [scripts/regions/qa_k03e_migration.py](../scripts/regions/qa_k03e_migration.py) | Snapshots, comparação semântica e fixtures de migração | Reusar abordagem, não executar uma migração de renumeração. |
| [scripts/install_game.py](../scripts/install_game.py), 65–145 | prepare_game, launch_game --prepare-only, integração regional automática, recompilação após alterações | Instalar política/registro antes dos consumidores; manter ordem de compilação e integração, falhar fechado. |
| [scripts/regions/auto_integrate_kanto.py](../scripts/regions/auto_integrate_kanto.py) | Orquestra importadores e lotes incluindo K06 | Integrar contrato global sem repetir instalação ou rebaixar versão; outros auto_integrate devem ser auditados. |
| [scripts/android/update_client.py](../scripts/android/update_client.py), 238,599–601 | Proteção Sinnoh por range e diagnóstico Cerulean rejeita >=1000 | Generalizar proteção por ownership para instalações novas; manter verificação legada. Limites de tamanho/quantidade do ZIP não são limites de MapID. |
| [scripts/android/package.py](../scripts/android/package.py) | Validação de regiões e conteúdo compilado | Auditar caminhos, manifestos e IDs altos; manter canal histórico, sem novo empacotamento binário não autorizado. |
| [scripts/android/publish_updates.py](../scripts/android/publish_updates.py) | Publicação de atualizações | Preservar contratos históricos, verificar cadeia suportada, usar receita atual para lotes novos. |
| [scripts/android/verify_kanto_cerulean.py](../scripts/android/verify_kanto_cerulean.py) | Verifica ZIP e dados nativos a partir de mapa fonte/destino | Testar IDs altos sem remover validações antigas. |
| [scripts/regions/audit_sinnoh_b05_mapid_planning.py](../scripts/regions/audit_sinnoh_b05_mapid_planning.py) | Auditoria de snapshot histórico, limite 999 | Preservar snapshot reproduzível; criar auditor atual separado. |
| [README.md](../README.md) e [docs/PLANO_EDITOR_EMERALD_BLUE.md](PLANO_EDITOR_EMERALD_BLUE.md) | Blue Studio próprio, servidor Python, testes API/UI; documentação não comprova edição visual completa | Descobrir endpoints e editor de mapas reais; implementar suporte mínimo de autoria/inspeção necessário, não supor que todos os recursos existam. |

### 1.1 O problema do maior ID ocupado

O alocador existente usa início max(300, max(occupied)+1). Se um mapa QA ou de outra região ocupar 10000, essa estratégia deixa de encontrar novos IDs, mesmo havendo milhares de posições vagas. Solução: preservar slots explícitos e a ordem histórica, e buscar novos IDs dentro de pools aprovados, sem depender do maior ID global. Toda reserva deve ter dono, chave fonte e origem verificada. Uma lacuna não é automaticamente livre.

Não alterar slots publicados de K04/K05/K06 nem assumir que 600–699 ou 700–999 estejam livres. Os roadmaps e inventários históricos não representam ocupação atual. Conflitos entre manifestos/arquivos bloqueiam o commit, não são corrigidos por renumeração automática.

## 2. Organização do desenvolvimento

| PR proposto | Fases | Entrega | Condição de avanço |
|---|---|---|---|
| P1 | M00–M03 | Inventário + piloto nativo isolado | ID 10000 carregado/salvo nos dois runtimes, ou bloqueio documentado |
| P2 | M04 | Registro global, política e adaptadores | Identidades e reservas antigas congeladas; alocação determinística |
| P3 | M05 | Compilação, importadores, runtime e viagem | Referências corretas e compiladas; nenhum mapa antigo perdido |
| P4 | M06 | Blue Studio e validação de autoria | Round-trip de ID alto sem corrupção |
| P5 | M07–M08 | Migração, rollback, regressões e performance | Todos os gates e evidências de gameplay exigidos |
| P6 | M09 | Liberação sincronizada e documentação | Windows e Android mesma revisão funcional, entrega verificada |

PRs devem ser pequenos e revisáveis. P1 não libera nenhum ID alto em produção. P2–P5 devem ficar atrás de política/capability gate desabilitado até M09; se isso não puder ser garantido, integrar em branch de trabalho única e fazer PR final, sem publicar estado parcial. Rebase/sincronização com main após mudanças concorrentes exige novo inventário e revalidação. Não interromper nem cancelar publicações Kanto em andamento. Não assumir aprovação de workflows não inspecionados.

## 3. M00 — Congelar baseline e auditar

1. No clone limpo, verificar revisão e estado: 
```bash
git status --short
git rev-parse HEAD
git log -1 --format='%H %s'
git ls-files 'scripts/regions/*' 'scripts/android/*' 'server/*' '.github/workflows/*'
git grep -n -E '999|1000|MapInfos|Map%03d|MapMetadata|MapConnections|map_id|mapId' -- scripts server tests site .github/workflows
git grep -n -F '{3}' -- scripts server tests site
git grep -n -F ':03d' -- scripts server tests site
git grep -n -E '700\.\.999|600\.\.999|442\.\.599|452, 596|allocate_kanto_ids' -- scripts server tests
```
2. Classificar cada ocorrência: política global, slot/ID legítimo, snapshot histórico, formatação mínima, regex, contagem, limite não relacionado a mapa ou referência dinâmica. Não aplicar substituição global.
3. Preparar cópia local autorizada com versões/hashes do runtime, plugins, fonte, compilador e manifestos reais; use scripts/install_game.py e parâmetros existentes conforme documentação. A instalação de QA fica em .blue-work, com perfil de save exclusivo. Não executar sobre game/ de uso pessoal.
4. Inventariar union(MapInfos, arquivos, manifestos instalados, reservas, referências). Registrar nome físico, ID, classe, origem, identidade fonte, eventos, parent MapInfo, hash e estado. Separar registros de árvore sem conteúdo, órfãos, arquivos faltantes e recuperação legada provada.
5. Enumerar mapas relacionados em PBS (metadata, encounters, connections), System/start, eventos/comandos, CommonEvents, scripts/plugins, música, respawn/Fly, teleporte QA e portal.
6. Registrar baseline Windows e Android separadamente: build, canal, revision, versão do runtime e manifests. Se fontes ou instalação real não estiverem disponíveis, declarar bloqueio; nenhum inventário fictício vale.
7. Produzir relatórios propostos .blue-work/mapid/baseline.json, consumer-audit.json e baseline-hashes.json; incluir SHA do repo, proveniência e divergências. Não publicar saves, dados privados ou arquivos do jogo.

**Gate M00:** BLUE_MAPID_M00_BASELINE_AUDIT_OK somente se baseline e ownership forem verificáveis. O relatório estático remoto sozinho não satisfaz este gate.

## 4. M01 — Prova mínima de serialização e autoria

Antes de alterar arquitetura:

1. Testar Reader.number/loads e integer com 1, 999, 1000, 1001, 5000, 10000; rejeitar 0, negativos, floats, booleanos, strings no contrato canônico. Verificar Ruby Marshal nativo vs leitura Python. Confirmar formato de chaves no MapInfos e dados compilados. Se algum campo real for de largura limitada, registrar nome/tipo, stack e valor exato; não confundir Table de tiles com armazenamento de MapID.
2. Verificar nomes canônicos de arquivos: Map001, Map999, Map1000, Map1001, Map5000, Map10000. %03d e :03d permanecem corretos. Inventário reconhece aliases legados sem renomear; duplicidade por zeros à esquerda e caixa bloqueia.
3. Gerar mapas pequenos autorais por meio do pipeline existente de stage/pilot. Não serializar MapInfos inteiro com dumps_simple. Mesclar somente novas chaves MapInfo, preservando parent/order, classes, atributos, tilesets e eventos anteriores. Confirmar leitura com runtime nativo.
4. Reservar IDs 999,1000,1001,5000,10000 apenas no namespace QA. Se ID 999 estiver ocupado, usar o mapa legado como controle sem sobrescrevê-lo, ou criar fixture isolada não derivada da produção; nenhum ID ocupado pode ser substituído.
5. Criar sala de teste identificável por ID com terreno caminhável, NPC, self-switch A, encontro controlado, metadados, porta de ida/volta e dois exteriores conectados fisicamente através da fronteira 999/1000 quando a fixture permitir. Utilizar tiles próprios/autorizados já disponíveis. Não modificar eventos de campanha.
6. Montar PBS mínimo de QA, incluindo encontros com versão, metadados, conexão bidirecional, Fly/respawn quando compatíveis. Usar IDs fonte e destino separados; inspecionar arquivo compilado, não só texto.
7. Registrar hashes de todos os arquivos da fixture e assert de mapas legados intocados; rodar comparação semântica MapInfos e round-trip de objetos.

**Gate M01:** BLUE_MAPID_M01_NATIVE_FIXTURE_STRUCTURE_OK. Nenhum marcador de estrutura comprova execução Game.exe/JoiPlay.

## 5. M02/M03 — Primeiro teste real em Windows e Android

### M02 Windows

- Iniciar Game.exe da cópia QA preparada pelo pipeline normal; reutilizar native_check.py e os checks Ruby existentes como padrão de harness, sem alterar a campanha.
- No runtime registrar o ID efetivo de $game_map após setup, nome de MapInfo, x/y/direção, metadata e versão de encounters. Confirmar que não houve truncamento/modulo ou fallback.
- Executar viagem legado → 1000 → 1001 → 5000 → 10000 → legado; entrada e saída de portas; caminhar fisicamente em conexão 999/1000; encontro, NPC, self-switch, Fly e blackout em mapas QA quando configurados.
- Salvar no ID 10000, fechar processo, reabrir e carregar. Checar mapa, posição, self-switch e estado. Testar também save criado pela build antiga.
- Verificar compilador real: reconstruir cache quando requerido e comparar metadados, encounters e conexões carregados. Não aprovar usando só stub/mock.
- Se falhar, capturar stack, binário e versão, isolando camada: path, MapInfos, Marshal, compilador, MapFactory, evento, plugin, save. Corrigir somente o bloqueio demonstrado e repetir a matriz inteira.

**Gate M02:** BLUE_MAPID_M02_WINDOWS_NATIVE_OK.

### M03 Android (mesmo sistema)

- Não criar engine ou plugin de MapID exclusivamente mobile. Usar os mesmos arquivos de teste e scripts da revisão validada no Windows.
- Preparar instalação QA Android pela receita de fonte e caminho documentado, com hashes do conteúdo de entrada e output; não tocar na pasta do jogo pessoal. Registrar versão real do JoiPlay e plugin RPG Maker, arquitetura e revisão.
- Executar no JoiPlay exatamente a mesma matriz M02, incluindo fechar o app, abrir novamente e continuar no Map10000.
- Testar caminho Map1000.rxdata com case exato, leituras/compilação do cache e preservação de arquivo após atualização. Se a execução exigir diferença de runtime, explicar erro e adaptar apenas o ponto necessário, mantendo contrato comum.
- Sem aparelho/runner Android com execução real: gerar instruções e receita QA autorizada, marcar MOBILE_NATIVE_PENDING. CI Windows que compila dados Android não substitui JoiPlay. Não gerar gate falso.

**Gate M03:** BLUE_MAPID_M03_JOIPLAY_NATIVE_OK. Somente M02+M03 aprovados permitem liberar a política expandida em fases seguintes. Uma falha não prova limite de toda a engine: investigar causa; se existir teto real incontornável, interromper esta estratégia e documentar alternativas sem migrar por conta própria.

## 6. M04 — Registro global e alocação determinística

Criar módulos novos propostos, nomes sujeitos à estrutura descoberta em M00: scripts/regions/mapid_registry.py, data/regions/mapid-policy.json, scripts/battle_polish/MapIDRegistry.rb e Data/blue-mapids.json (gerado na instalação, não fonte de mapas do repositório). Reutilizar módulo equivalente se já existir. Manter uma fonte de política versionada, gerar artefato Ruby/JSON consistente; não duplicar números magicamente.

### 6.1 Contrato de dados sugerido
```json
{
  "schema": 1,
  "revision": "<git-sha>",
  "policy": {"min_id": 1, "max_id": 10000, "extended_enabled": false},
  "entries": {
    "1000": {
      "region": "KANTO",
      "source_namespace": "FRLG_21_1",
      "source_id": 123,
      "stable_key": "KANTO:FRLG_21_1:123",
      "state": "reserved",
      "file": "Data/Map1000.rxdata"
    }
  },
  "retired_ids": []
}
```
Exemplo ilustrativo, NÃO é reserva real de 1000 para Kanto. O registro instalado deve ser derivado de evidência verificável, sem inventar dono para mapas desconhecidos. States sugeridos: reserved, installed, retired, unresolved; unresolved bloqueia uso. Registro publicado inclui hashes/proveniência em estrutura versionada ou recibo associado. Chaves JSON são texto por natureza; parser converte e valida representação canônica e rejeita duplicatas antes de materializar dict.

### 6.2 API e invariantes

- validate_id(value, policy): inteiro estrito, 1..999 antes da ativação e 1..10000 depois; bool não é inteiro válido. Distinguir parser de texto/arquivo da API numérica.
- canonical_filename(id): largura mínima três, sem modificar nomes legados.
- inventory(game): união de MapInfos/arquivos e relatórios de alias/ausência; não aceitar symlinks ou paths fora do root.
- owner_of(id), resolve(region, namespace, source_id): lookup explícito, sem inferência por faixa após migração do consumidor.
- allocate(keys, occupied, reservations, existing): preservar pares conhecidos/pinned, validar identidade e hash; separar pools legados e novos, ordenar por chave estável; não alocar ocupado, retired, reserved de outro dono, ou unresolved; retornar plano imutável antes de escrever.
- O algoritmo novo usa pools autorizados e busca a primeira vaga elegível na ordem da política; jamais depende exclusivamente do máximo global. A estratégia antiga de alocação deve ser reproduzida para baselines históricos ainda suportados, sem mudança de pares já distribuídos.
- Se não houver slot ou houver conflito, erro explícito e zero mutação. A mesma solicitação duas vezes gera mesmo plano. Duas regiões nunca recebem mesmo ID. Reutilizar reservation para o mesmo stable_key é idempotente; retirar um mapa mantém tombstone.
- Persistir atomicamente com lock/checagem SHA do baseline. Registro é reconciliado com manifestos e dados reais, não os substitui cegamente. Runtime lê versão consistente com a instalação; cache invalidado após atualização.

### 6.3 Compatibilidade

Manter readers V1 dos manifestos e compact markers. Criar V2 somente onde necessário (por exemplo mudança semântica de ownership), escrever versão explícita e usar lookup central, não interpretar formatos desconhecidos como V1. Reconciliar reservas de Sinnoh, Hoenn, Johto, Kanto incluindo slots K04/K05/K06 e Decades pelos dados atuais. Faixas históricas continuam reconhecidas, não são liberadas automaticamente. Todos os IDs altos ficam indisponíveis ao alocador de produção até gate final.

### 6.4 Testes unitários mínimos

- 1/999/1000/10000 válidos conforme capability; 0/-1/10001, bool, float, string rejeitados.
- Alias Map1 + Map001, Map01000 + Map1000, colisão de case, ID em MapInfos sem arquivo e vice-versa, manifesto adulterado, reserva de outra região, ID retired, identidade duplicada, slot pinned e conflito de SHA.
- Alocar com 10000 ocupado e vagas abaixo; mesmo pedido em ordem embaralhada; mapa legado em lacuna; rollback do registro; leitura de formato futuro deve falhar.
- Provar que mudança de política não modifica os pares de instalação antiga.

**Gate M04:** BLUE_MAPID_M04_GLOBAL_REGISTRY_OK.

## 7. M05 — Adaptar consumidores, compiladores e runtime

Executar em ordem de dependência; após cada grupo, rodar testes direcionados e registrar diff. Não editar dezenas de arquivos antes de conhecer a falha.

| Grupo | Procedimento | Aceite |
|---|---|---|
| 1. Inventário e serialização | audit.py, stage, serializers, plugins de autoria; validar nomes e IDs com registro, preservar Marshal e classes | Round-trip e hashes de mapas intocados |
| 2. Alocadores | migrate allocate_kanto_ids; auditar pilot_hoenn, Johto, Sinnoh, Unova, Kalos e demais candidatos; usar resolve/allocate comum e slots antigos | Sem colisão, alocação reexecutável |
| 3. Instaladores | install_kanto.py, auto_integrate, instaladores regionais, install_game.py e launch_game.py; preservar legacy_proof, locks, backups e ordem | Instalação limpa/upgrade/repair idempotentes |
| 4. Referências nativas | pilot.py, verify_pilot.py, stage, scripts de eventos; remapear apenas referências tipadas em novos mapas | Sem porta inexistente, órfão ou destino errado |
| 5. PBS e cache | pbs.py, compilador instalado, map metadata, connections, encounters, música, portal; testar cabeçalhos 10000 | Dados compilados coerentes, sem clamp/truncamento |
| 6. Boot e gameplay | RegionStart.rb, RegionTravel.rb, Regions.rb e consumidores detectados; leitores V1/V2, ownership, destino por manifesto | Novo jogo/continuar/viagem/retorno corretos |
| 7. Android | update_client.py, package.py, verify_kanto_cerulean.py, receitas e verificadores reais | Mesmos dados lógicos, atualização preservada |
| 8. Site e QA | export_kanto e exports de outras regiões, teleporte QA, listas e filtros | IDs inteiros altos exibidos, sem truncar/ordenar por texto |

### Referências críticas a auditar no jogo instalado
- MapFactory e cache: métodos de setup/getMap, conexões e descarte; avaliar arrays densos ou limites explícitos. Mudar apenas se teste falhar.
- MapInfos: chaves/parent/order; System.start_map_id, destinos de novo jogo e pontos de respawn.
- RPG::EventCommand 201 (transferência): tratar modo direto e variáveis de forma distinta. Comandos de script 355/655 e CommonEvents: inventariar destinos dinâmicos e revisar manualmente; nunca regex-replace de todos os números. Verificar códigos e campos pela versão RGSS efetiva.
- Fly, blackout, teleporte de QA, transição de região, self-switches (map_id,event_id,switch), flags, mapas conectados, encounter version, metadados, posições e música.
- Registro de fonte→destino deve ficar separado de ID de tileset, event_id, switch_id, variable_id e IDs de treinador. Não remapear números de outros domínios.
- Não alterar limites de segurança de arquivos, quantidade de membros, tamanho total, validação de checksum ou caminhos apenas porque o número 100000 aparece no updater.

Comandos de regressão existentes verificados na documentação:
```bash
ruby -c scripts/battle_polish/RegionStart.rb
ruby tests/region_start_runtime.rb scripts/battle_polish/RegionStart.rb
ruby tests/region_travel_runtime.rb tests/regions_data_fixture.rb scripts/battle_polish/Regions.rb scripts/battle_polish/RegionTravel.rb
python -m unittest discover -s tests -v
```
Adequar argumentos ao HEAD, não inventar opções para scripts existentes. Testes novos propostos: tests/test_mapid_registry.py, tests/test_mapid_migration.py, tests/mapid_runtime.rb e tests/test_android_extended_mapids.py.

**Gate M05:** BLUE_MAPID_M05_CONSUMERS_COMPILED_OK.

## 8. M06 — Blue Studio

O editor original XP não é caminho seguro para produção acima de 999. Blue Studio já oferece infraestrutura Python/API/UI, mas a extensão completa da autoria visual deve ser comprovada. O README não garante editor visual completo; começar pelo mínimo de que o projeto precisa.

1. Identificar em M00 rotas backend, carregadores Marshal, frontend, editor de árvore e validadores atuais; listar arquivos reais em relatório, não criar endpoints duplicados.
2. Acrescentar leitura/pesquisa/seleção de IDs de 1 a 10000; ordem numérica, filtro por região/ownership, mapa instalado versus reservado. Não criar todas as opções de 1 a 10000 automaticamente.
3. Alocar/criar/duplicar mapa somente pelo registro, com preflight de referências e backup; bloquear substituição de ID publicado. Exibir ID real e fonte separadamente.
4. Editar metadados, portas e conexões em cópia com validação; garantir que campo inteiro aceita 10000; exportar e reabrir. Se edição visual ainda não existir, entregar inicialmente autoria por importador e editor de dados/inspeção suficiente; definir o que falta sem anunciar editor completo.
5. Gravar por meio do serializador nativo apropriado, preservando campos desconhecidos, encoding, classes e referências. Editor XP não deve salvar a cópia de produção sem prova de round-trip.
6. Testes API + Chromium/Playwright: listar, procurar, selecionar, salvar e reabrir 999,1000,10000; erro para 10001, colisões, arquivos ausentes; comparação semântica do mapa e MapInfos, sem modificar mapas não editados.

**Gate M06:** BLUE_MAPID_M06_STUDIO_ROUNDTRIP_OK.

## 9. M07 — Migração transacional e proteção dos saves

Nenhum save deve ser renumerado ou editado por padrão. A migração muda a infraestrutura, preserva identidades.

1. Preparar fixtures de versões realmente suportadas, com mapas de cada região instalada, posição, flags, insígnias, itens, equipe e self-switches. Usar perfil descartável e saves gerados em QA; não copiar saves pessoais para o GitHub.
2. Preflight lê versão, hashes, registro e existência dos mapas; falhar antes de escrever se divergências não explicadas. Criar plano de arquivos tocados e snapshot dos arquivos relevantes, não fazer backup completo automático do jogo.
3. Staging no mesmo volume quando possível; preparar todos os RXDATA/PBS/manifestos, validar integridade e compilar na cópia. Commit transacional com journal e replace atômico por arquivo, lock, checagem concorrente e marcador de prontidão escrito por último. Atomicidade de um arquivo não prova atomicidade do conjunto: journal deve recuperar interrupção.
4. Verificar hashes e integridade após commit; em erro, restaurar arquivos alterados e remover somente arquivos novos pertencentes ao plano; preservar qualquer arquivo alheio e o save original. Reexecução não deve repetir mudanças.
5. Executar upgrade de cada baseline suportada, instalação parcial, missing file com prova, hash conflitante, interrupção antes/depois do marcador, falta de espaço, repetição e rollback.
6. Abrir save legado no jogo atualizado, viajar para Map10000, salvar e reabrir; confirmar flags regionais/itens/Box/posições. Não forçar downgrade de save criado em mapa novo: build antiga não contém esse mapa. Definir política de aviso/bloqueio ou retorno seguro previamente validado, preservando cópia anterior de QA.
7. Android: JoiPlay fechado durante update, mesma revisão funcional, verificar cache compilado e atualização local pela fonte. Guardar somente arquivos autorizados e recibos, nunca anexar conteúdo de jogo não licenciado.

**Gate M07:** BLUE_MAPID_M07_SAVE_MIGRATION_ROLLBACK_OK.

## 10. M08 — Matriz de regressão e desempenho

| Caso | Prova necessária |
|---|---|
| IDs 999,1000,1001,5000,10000 | Game.exe e JoiPlay; mapa efetivo, posição e retorno |
| Limites 0, negativos, 10001 | Rejeição no contrato e ferramentas, sem side effects |
| Duplicidade, slot reservado, mapa ausente | Falha fechada e rollback |
| Conexão física cruzando 999/1000 | Caminhada ida/volta e passabilidade nativas |
| Eventos, encontro, metadata e música | Executar no ID alto, cache compilado correto |
| Save/reload | Save legado e save em 10000, fechar/reabrir |
| Fly, blackout, agente regional e menu | Mesma semântica de jogo antes/depois |
| Decades/Kanto/Johto/Hoenn/Sinnoh | Cobertura do baseline efetivamente integrado, não alegar campanha 100% pronta |
| Gary/insígnias/esmeraldas/level cap/HMs | Nenhuma regressão de regras |
| Atualização de fonte e diagnóstico Android | Cadeia real suportada, repetição, cache, hashes |
| Blue Studio | API, UI e round-trip |
| Performance | Boot, RAM, compilação, transição; relatório com hardware e runtime |

Medir baseline A, baseline B com cinco mapas altos e fixture C com quantidade crescente de mapas próprios (por exemplo 100/1000, se viável). Repetir cenários em condições semelhantes e registrar mediana/variação. Separar maior ID do número de mapas; investigar regressões relevantes, não prometer tempo/consumo sem medida. Não criar 10000 mapas no produto para provar espaço de IDs. Definir orçamento de performance após baseline; não reduzir cobertura para atingir métricas.

**Gate M08:** BLUE_MAPID_M08_REGIONAL_REGRESSION_OK + relatório comparativo. Cada gate deve depender de asserções, logs e artefatos; um print isolado não é aprovação.

## 11. CI, recibos e publicação M09

### 11.1 Workflows

Reusar [regression.yml](../.github/workflows/regression.yml) (Python, Ruby, API/UI, Chromium), [kanto-pilot-check.yml](../.github/workflows/kanto-pilot-check.yml) (Windows e verificação nativa), [battle-hub-release.yml](../.github/workflows/battle-hub-release.yml), [blue-story-windows.yml](../.github/workflows/blue-story-windows.yml) quando aplicável, e [android-k06-source-release.yml](../.github/workflows/android-k06-source-release.yml) como referência de receita Android. Não disparar publicação de produto apenas por um documento novo. Não usar Hub Decades como prova do produto multirregional.

Propor .github/workflows/blue-mapid-check.yml com jobs:
- audit-contract (Linux, sem base privada): testes de política, aliases, registry, fixtures e regressão de leitor;
- native-windows (runner autorizado): gerar fixture própria, preparar cópia, compilar, executar Game.exe, validar logs/saves;
- android-source-contract: validar recipe, hashes, idempotência, compilação local automatizada e ausência de arquivos de terceiros publicados;
- release-readiness: agregar recibos anteriores e evidência do JoiPlay real, checar revisões/hashes e status; falhar se falta prova exigida.

Não adicionar workflow com segredos públicos, nem permitir artefatos de doadores. Ajustar paths/paths-ignore para incluir arquivos da política/registry e consumidores novos nos workflows pertinentes, pois filtros antigos podem ignorá-los. Não desativar testes de regressão. Usar permissões mínimas; publicação apenas no fluxo aprovado. Se um runner nativo não estiver disponível, declarar bloqueio real. Não confundir compilação Android em Windows com execução física.

### 11.2 Recibo obrigatório por cenário
```json
{
  "gate": "BLUE_MAPID_M02_WINDOWS_NATIVE_OK",
  "status": "pass|fail|pending",
  "product_revision": "<sha>",
  "platform": "windows|android",
  "runtime_version": "<real>",
  "input_hashes": {},
  "output_hashes": {},
  "scenario": "save_reload_10000",
  "observed_map_id": 10000,
  "assertions": [],
  "log_reference": "<real>",
  "workflow_run": "<real or null>",
  "native_execution": false
}
```
Exemplo de schema, não recibo aprovado. Preencher com fatos; native_execution=true somente se executado no runtime correspondente. Recibos agregados devem identificar revisão de produto, revisão de receita quando diferente, pré-requisito, data/hora e origem. Armazenar dados não sensíveis e logs sem paths pessoais/segredos.

### 11.3 Liberação

1. Confirmar todos os M00–M08 gates e ausência de conflitos com main atual; revalidar a revisão candidata.
2. Ativar capability somente se todos os consumers aprovados. Não incluir mapas QA em produção. Nenhuma nova faixa real sem registro aprovado.
3. Fazer merge mediante aprovação integral. Publicar Windows Blue-Story.exe por workflow oficial com revisão funcional S, asset uploaded, tamanho e SHA-256. Testar instalação e reabertura do produto real; não confundir ZIP/EXE de Hub com Blue-Story instalado.
4. Android: publicar receita de fonte imutável e compatível com revisão S, pré-requisito real, fontes autorizadas e hashes; sem novos ZIPs/patches binários de jogo anexados. Testar execução do atualizador a partir da baseline suportada, recompilação local, idempotência e log. O fluxo atual exemplifica:
```bash
python scripts/android/update_client.py --game-dir <qa-game> --source --source-stage k06 --source-work-dir <qa-work> --update
```
Esse é exemplo existente de K06, NÃO é o comando de distribuição do sistema MapID. Descobrir/implementar a receita aprovada para o novo estágio, validar argumentos e pré-requisitos, publicar o comando Termux real somente após release. Não forçar patch de canal diferente, não fazer fallback para download completo sem consentimento.
5. Validar versão/data/hora/SHA exibidos in-game, status do updater, comprovantes de paridade lógica (scripts/dados), manifesto local, regressão pós-merge. Diferenças legítimas de controles/runtime devem ser registradas.
6. Atualizar README, roadmaps de regiões e issue de acompanhamento apropriada (issue #342 para dependência Kanto, se ainda aplicável). Registrar capacidade homologada e política de futuras alocações; não declarar 10000 mapas físicos nem progressão regional que não foi testada.

**Gate M09:** BLUE_MAPID_M09_RELEASE_WINDOWS_ANDROID_OK. Sem aprovação JoiPlay real, status geral permanece pendente. Se houver decisão explícita posterior de liberar somente preview, rotular como não homologado, não sobrescrever releases estáveis.

## 12. Checklists de progresso

- [ ] M00 — baseline real, inventário e auditoria
- [ ] M01 — fixture e serialização
- [ ] M02 — Game.exe nativo
- [ ] M03 — JoiPlay nativo
- [ ] M04 — registro e alocação global
- [ ] M05 — consumidores, compiladores e runtime
- [ ] M06 — Blue Studio
- [ ] M07 — saves/migração/rollback
- [ ] M08 — regressão e performance
- [ ] M09 — publicação e documentação

0/10 concluídas nesta especificação. Os documentos publicados não contam como implementação. Atualizar checklist apenas com recibos reais.

## 13. Prompts de continuidade para o Codex

### Primeiro prompt — executar piloto, não alterar produção

```text
Leia docs/BLUE_EXTENDED_MAPID_SYSTEM.md e docs/BLUE_EXTENDED_MAPID_IMPLEMENTACAO_CODEX.md. Trabalhe exclusivamente em M00–M03, PR isolado baseado na main atual. Congele SHA e inventário real, preserve MapIDs, eventos, saves, Gary, balanceamento e regiões. Reuse audit.py, stage/pilot, native_check.py e infra de migração. Crie fixture autoral para 999/1000/1001/5000/10000 sem sobrescrever nenhum mapa ocupado; compile e teste Game.exe e JoiPlay reais com mesmas regras/dados. Teste porta, conexão física, encontros, metadata, self-switch, save/reload e cache. Não altere teto de produção, não faça merge/publicação, não invente QA física. Se faltar aparelho/fonte, registre pendência e gere receita QA local autorizada. Corrija falhas comprovadas, publique recibos e gates. Minimize texto e atualize somente fases verificadas.
```

### Segundo prompt — após M02/M03 comprovados

```text
Continue exclusivamente após comprovar BLUE_MAPID_M00_BASELINE_AUDIT_OK, M01, M02 e M03 na revisão candidata. Implemente M04–M06 conforme o MD, registro global esparso, propriedade explícita, alocação determinística sem depender do maior ID, slots publicados preservados, readers legados, consumidores/PBS/RegionStart e Blue Studio. Não fazer substituição global de 999/%03d; conservar snapshots históricos e hashes. Capability expandida desativada em produção até release. Teste colisões, aliases, limites, compilação nativa, round-trip e regressões. Não avance com falhas.
```

### Terceiro prompt — migração e release

```text
Após M00–M06 aprovados, execute M07–M09. Teste upgrade das baselines reais, saves, interrupção, rollback, cache, viagens, todas as regiões existentes e desempenho. Valide todos os workflows pertinentes e a execução nativa Windows/Android na mesma revisão funcional. Não desative testes. Merge só após aprovação integral. Publique Blue-Story.exe oficial e receita Android de fonte verificada, sem novos binários de jogo anexados; confirme hashes, instalação, versão in-game e comando Termux real. Atualize documentação/roadmaps/issue, preserve identidade de mapas e eventos. Informe resultados comprovados e bloqueios, nunca invente QA. Retome expansão regional após gate M09.
```

## 14. Fontes e limites

- [Pesquisa técnica completa](BLUE_EXTENDED_MAPID_SYSTEM.md): referências externas, alternativas e fundamentos.
- [Essentials upstream](https://github.com/Maruno17/pokemon-essentials), [MKXP-Z](https://github.com/mkxp-z/mkxp-z): conferir versão instalada, não assumir master equivalente a v21.1.
- [Instalação Windows](INSTALACAO.md), [Novo jogo por região](NOVO_JOGO_SELECAO_REGIONAL.md), [Roadmap de publicação](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md), [Histórico de IDs](MAPIDS_DECADES_SINNOH_UNOVA_2026-11-17.md).
- [Roadmap Johto](JOHTO_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md), [Hoenn](HOENN_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md), [Unova](UNOVA_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md), [Kalos](KALOS_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md).

A leitura direta do código confirmou barreiras em audit.py, install_kanto.py, RegionStart.rb e update_client.py, além da dependência histórica de faixas. Não foi realizada auditoria integral de todos os arquivos nem execução do binário/compilador instalado; M00–M03 existem para resolver essas incertezas. Nomes de novos módulos, schema, PRs, workflows e gates são propostas implementáveis, não arquivos existentes. O teto administrativo de 10000 só será declarado homologado após as evidências descritas. Este commit é exclusivamente documental.
