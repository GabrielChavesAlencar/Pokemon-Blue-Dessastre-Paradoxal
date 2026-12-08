# Porta de prontidão para teste nativo das três correções de Kanto

Ramo **QA descartável** baseado em `0a19ec9a493126ca04383e737c6b07fe7c96b350`. Esse ancestral já reúne as três correções de código sobre a receita física Windows `424a6226e14617e2dd89a07e9b03bf44ef75b9bf`. Este lote não cria instalador nem programa um novo teste pesado.

Antes de rodar prova nativa, chamar `qa.mapid_lab.kanto_playtest_runtime_inventory.verify(runtime, project)` sobre a **montagem candidata Windows compilada e descartável**, após `physical_prologue_release.prepare`, dentro da mesma sessão revisada que carrega o driver de gameplay. O verificador não abre saves; use apenas a pasta do runner. Ele recusa o cache que tenha voltado para qualquer arquivo anterior e o stage cujo original tenha sido trocado junto com o cache. Vincula seis fontes: `Economy.rb`, `RegionTravel.rb`, `RegionalPolicy.rb`, `RegionStart.rb` da receita física de 182 IDs, `BlueMusic.rb` e `KantoPilot.rb` com o diálogo de Flash exato de Rota 2. Também lê as tabelas reais produzidas pelo compilador e exige HMFLASH reutilizável, HM05 Cascata, TM70 TR e a compatibilidade de Voltorb.

O teste automatizado deste lote usa uma tabela Marshal sintética com os **arquivos reais da ferramenta**, para verificar tanto o aceite quanto recusas por cache antigo, script duplicado, bytecode alterado de mesma identidade, stream agregado e HM errado. Não considerar isso compilação Windows nem prova do jogo.

Próximas provas no runner pesado, com vaga autorizada:

1. Rodar o gate sobre o candidato compilado pela receita física; se o cache não atestar os scripts, examinar a montagem antes de abrir os casos ou gravar qualquer recibo.
2. Exercitar Potion/Super/Hyper em campo e batalha, incluindo HP faltante e quantidade consumida; provar Flash no bolso de máquinas, ensinar a Voltorb, Thunder sem ocupar golpe, negativo sem insígnia, Waterfall preservada e voltar da caverna.
3. Medir no mesmo host e na mesma execução A/B/A a travessia Rota 10 **348** ↔ Lavender **352**. Usar `KANTO_ROTA_TEMPO_NATIVO_RASCUNHO.md`, carga e mapas iguais e perfil vazio. Como B inclui outras correções, não atribuir a diferença especificamente a um hook sem teste diferencial.

Nenhuma mudança no produto, em IDs, site, instalador, perfil, ramo estável ou publicação neste lote.
