# Porta de prontidão para teste nativo das três correções de Kanto

Ramo **QA descartável** baseado em `0a19ec9a493126ca04383e737c6b07fe7c96b350`. Esse ancestral já reúne as três correções de código sobre a receita física Windows `424a6226e14617e2dd89a07e9b03bf44ef75b9bf`. Este lote não cria instalador nem programa um novo teste pesado.

Antes de rodar prova nativa, chamar `qa.mapid_lab.kanto_playtest_runtime_inventory.verify(runtime, project)` sobre a **montagem candidata Windows compilada e descartável**, após `physical_prologue_release.prepare`, dentro da mesma sessão revisada que carrega o driver de gameplay. O verificador não abre saves; use apenas a pasta do runner. Ele recusa o cache que tenha voltado para qualquer arquivo anterior e o stage cujo original tenha sido trocado junto com o cache. Vincula seis fontes: `Economy.rb`, `RegionTravel.rb`, `RegionalPolicy.rb`, `RegionStart.rb` da receita física de 182 IDs, `BlueMusic.rb` e `KantoPilot.rb` com o diálogo de Flash exato de Rota 2. Também lê as tabelas reais produzidas pelo compilador e exige HMFLASH reutilizável, HM05 Cascata, TM70 TR e a compatibilidade de Voltorb.

O teste automatizado deste lote usa uma tabela Marshal sintética com os **arquivos reais da ferramenta**, para verificar tanto o aceite quanto recusas por cache antigo, script duplicado, bytecode alterado de mesma identidade, stream agregado e HM errado. Não considerar isso compilação Windows nem prova do jogo.

Próximas provas no runner pesado, com vaga autorizada:

1. Rodar o gate sobre o candidato compilado pela receita física; se o cache não atestar os scripts, examinar a montagem antes de abrir os casos ou gravar qualquer recibo.
2. Exercitar Potion/Super/Hyper em campo e batalha, incluindo HP faltante e quantidade consumida; provar Flash no bolso de máquinas, ensinar a Voltorb, Thunder sem ocupar golpe, negativo sem insígnia, Waterfall preservada e voltar da caverna.
3. Medir no mesmo host e na mesma execução A/B/A a travessia Rota 10 **348** ↔ Lavender **352**. Usar `KANTO_ROTA_TEMPO_NATIVO_RASCUNHO.md`, carga e mapas iguais e perfil vazio. Como B inclui outras correções, não atribuir a diferença especificamente a um hook sem teste diferencial.

Nenhuma mudança no produto, em IDs, site, instalador, perfil, ramo estável ou publicação neste lote.

## Driver nativo preparado, ainda sem workflow Windows

`qa/mapid_lab/kanto_playtest_native.py` + `kanto_playtest_native.rb` executam os casos acima quando forem **explicitamente chamados** num runner descartável. Não há workflow `windows-2022` ativo neste lote. O workflow Ubuntu atual valida formatos de recibo, guards e sintaxe, sem abrir Game.exe.

- Em ronda separada e com vaga confirmada, use um ramo QA `qa/mapid-kanto-route-load-native` baseado neste diff, confira A/B por SHA exato, instale os dois pelo fluxo da [receita física anterior](../../qa/mapid_lab/verify_mapid_physical_exe.py) adaptando o SHA da varredura A, e forneça o Mesa pinado em `RUNNER_TEMP`. A precisa ser `424a6226e14617e2dd89a07e9b03bf44ef75b9bf`; B é o SHA da **receita candidata**, não um alias flutuante. Verifique `state.json` e os dois manifestos (A anterior, B atual).
- Lance sob `GITHUB_ACTIONS=true`, host oficial Windows, com `BLUE_MAPID_KANTO_PLAYTEST_AUTHORIZED=1`, `BLUE_MAPID_KANTO_ROUTE_NATIVE_AUTHORIZED=1` e `BLUE_MAPID_KANTO_RUNTIME_REVISION` igual a B. Da raiz do checkout: `python -B -m qa.mapid_lab.kanto_playtest_native "<RUNNER_TEMP>" "<MESA_PINADA>" "<SHA_B>"`. Use `PYTHONPATH=qa/mapid_lab;scripts/regions;.` no Windows. Não habilite em PC do usuário, Codex ou runner permanente.
- A prova usa diretamente `Game.start_new` e a solicitação Kanto, não tenta testemunhar entradas de teclado/tela de título. Testa 36 casos de poções, usando o `Battle`, battler, registro/consumo/devolução e despacho do motor; apenas callbacks visuais são reduzidos. Voltorb ensina o item via menu de equipe nativo com confirmação da fixture, e outro Voltorb sem Flash usa o comando nativo apenas com Insígnia do Trovão. A iluminação, contagem do motor, movimentos não alterados e potes restantes são verificados. Não confundir com teste manual de todos os menus.
- Mede 16 travessias por processo com o observador existente. Geometria, engine, arquivos de áudio, configuração do áudio e a conexão compilada precisam coincidir nos três processos. O plano escolhe uma passagem seca recíproca e confirma a posição, música e direção nativas a cada cruzamento. Quando o arquivo de BGM não contém um override Kanto, exige evidência de autoplay do mapa compilado e um ativo de áudio físico inequívoco. Caso algum mapa esteja realmente silencioso ou sem faixa audível, abortar em vez de inventar amostra.
- Cada processo possui perfil vazio e nonce próprios; o Windows Job contém o processo e o driver restaura observadores/renderizador e revalida ambos os manifestos. Não anexar binários, mapas, logs com dados privados, sons ou saves a artefatos; o relatório JSON do ensaio basta.
