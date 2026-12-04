# Galar GD06b | proposta de prova nativa de Postwick

**NÃO EXECUTADA.** O teste estático de GD06 continua sendo a única rodada de Actions aprovada/executada para este piloto. Este arquivo e o módulo Ruby de QA não disparam workflows, não integram o mapa e não anunciam compatibilidade do instalador.

## Hospedar a prova sem disputar o pipeline

1. Reusar, de preferência, o host de QA de Iki Town/Alola no mesmo esquema isolado e sequenciado. O host prepara a base **Kanto reindexada de 178 mapas** a partir dos downloads oficiais fixados, tal como `mapid-lab-kanto-reindexed-k06.yml` até o fechamento dessa base (sem K06 e sem instalar regiões que não sejam necessárias). Usar Decades no commit `ff6091b23603b3298ad72a7584b02a51e1d01c0e`, o arquivo FRLG com SHA-256 `48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683` e Mesa com o SHA-256 já fixado na prova de Kanto. Exigir o recibo de montagem Kanto, não aproximar com uma imagem não verificada.
2. Só em runner Windows hospedado, com diretório descartável verificado, chamar `galar_postwick_pilot.stage` com o jogo que contém Pallet/Map276 e uma nova pasta de saída. Só após receber o recibo e validar seu hash, criar **uma única entrada** Postwick no `MapInfos.rxdata` da cópia descartável e copiar `Map7000.rxdata` sem sobrescrever. Usar tipo nativo `RPG::MapInfo`, ordem após a maior existente, `parent_id=0`, nome `Postwick`, scroll zero. Preservar todos os registros preexistentes, o catálogo de paletas e os bytes de todos os demais mapas. Verificar que o mapa 7000 usa o mesmo slot que Pallet e não consta em conexões já existentes. Não inserir PBS, encounters, warps, módulo de progressão ou qualquer desenho copiado.
3. Compilar o jogo descartável pelo fluxo de Kanto **antes de contabilizar** o processo de caminhada. Reusar o ponto de injeção do teste Kanto já verificado, imediatamente antes do `Game.set_up_system` em Main depois de carregar os plugins. A injeção deve usar `load "Data/galar_postwick_native.rb"`, chamar `BlueMapIDGalarPostwickNative.run`, capturar a exceção com estágio e sair; nunca gravar esse Main de teste no produto. Garantir que a etapa de compilação não seja confundida com o teste. Se a compilação voltar antes de entrar no hook, a prova exige duas novas execuções verificadas, não contar o processo que apenas compilou.
4. Segregar `APPDATA`, `LOCALAPPDATA`, `USERPROFILE` e `saves` sob o perfil `blue-mapid-gd06-profile`. Não repassar tokens ou credenciais ao Game.exe. Enviar `BLUE_MAPID_GALAR_PROFILE`, `BLUE_MAPID_GALAR_NONCE` (24 caracteres hexadecimais) e `BLUE_MAPID_GALAR_PHASE` (`save` ou `reload`). A pasta começa vazia. Executar dois PIDs diferentes com timeout. Validar exit zero, recibo do PID atual e nonce idêntico. Em salva/reabre, exigir só `File A.rxdata`, hash igual entre a gravação confirmada e a reabertura, e ausência de novos saves. Reportar cópias verificadas sem anexar save, ativos, executáveis, log cru ou nonce.
5. Ao final, comparar hashes das paletas, arquivos originais de tiles e dos mapas fora de 7000; o índice da cópia deve diferir só pela entrada escopada. Armazenar somente recibo resumido: revisão, mapa, passos, duas barreiras, slot descartável reaberto, contadores de arquivos preservados, e o escopo de QA. Em falha, enviar apenas diagnóstico da etapa sem marcar ocupação ou integração.

## Caminhada esperada

| Trecho | Passos físicos |
|---|---:|
| Spawn (12,16) → casa do jogador (8,12) | 8 |
| Casa do jogador → aproximação oeste (1,18); não pisa em (0,18) | 15 |
| Oeste → casa de Hop (23,13) | 27 |
| Casa de Hop → aproximação norte (25,1); não pisa em (25,0) | 20 |
| Norte → quintal (27,19), salva como File A descartável | 22 |
| Novo processo reabre no quintal e retorna a pé ao spawn | 18 |

O módulo usa a movimentação nativa com animação e checa que os passos bloqueados não mudam a posição. Fora a colocação inicial, ele não reposiciona o jogador; a segunda posição inicial vem exclusivamente do save. Dados anônimos conferidos: Bulbasaur Nv. 20, duas poções e dinheiro 731. Recibo da fase `save`: `NONCE,MAPID_GALAR_GD06_WINDOWS_POSTWICK_LOAD_WALK_SEALED_EDGES_SAVE_OK,save,7000,27,19,92,2`. Recibo da fase `reload`: `NONCE,MAPID_GALAR_GD06_WINDOWS_POSTWICK_LOAD_WALK_SEALED_EDGES_SAVE_OK,reload,7000,12,16,18,0`.

Escopo quando passar: renderização inicial de um mapa e caminhada, duas bordas fechadas e save/reabertura de laboratório no Windows. Não prova a UI "Continuar", campanha D01, transições reais para os destinos, viagem regional, uso dos saves do Gabriel, Main, instalador ou JoiPlay. Não mexer no registro enquanto a montagem integrada não estiver aprovada.
