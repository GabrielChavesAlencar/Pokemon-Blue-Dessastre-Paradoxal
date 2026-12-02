# MapID Lab: remapeamento de Kanto

KR01 começa pelo [catálogo real de Kanto](../data/regions/kanto-source.json), não pelo nome ou número de um arquivo encontrado em uma instalação antiga. O censo usa o FRLG 1.1 fixado pelo SHA-256 do projeto e os 207 mapas originais da revisão Decades `ff6091b23603b3298ad72a7584b02a51e1d01c0e`. Não importa arquivos de jogo, saves ou assets.

A [tabela candidata](../qa/mapid_lab/kanto_remap_candidate.json) contém 178 identidades, incluindo 35 em prévia. A base original tem ID máximo 275. A proposta desta cópia isolada usa 276–451 e 596–597, sem usar 452–595 (Sinnoh), 600–699 (Johto) ou 700–999 (Hoenn). Exemplo: a Rota 9 da fonte 086 passa a candidata 347 e Lavender da fonte 093 a candidata 352. Pallet 276 **não** é uma substituição segura no jogo instalado: 276 já tem significados em perfis legados de Kanto/Unova. Migração exige recibo exato do perfil e não pode inferir identidade pelo número. Restam dois endereços no subconjunto provisório; não é o limite da faixa completa de Kanto.

KR01 reproduz a tabela nos mapas reais e inventaria índice, transferências, conexões, encontros, metadados e respawn. Referências que saem do catálogo e comandos não tipados entram no laudo; não são liberados nem descartados automaticamente. O laudo não inclui código de scripts autorais nem arquivos de jogo. Contagem de referência autoral não equivale à contagem no overlay sanitizado.

KR02: projetar os mapas sanitizados do overlay de Kanto em artefato separado: reescrever destinos tipados em eventos, PBS e índice; resolver distintamente pais meramente organizacionais, limites externos e constantes nos scripts do jogo. Bloquear montagem se alguma referência ativa ficar ambígua. Disponibilizar somente laudos; nenhuma gravação na instalação do jogador.

KR03: validar portas, conexões, entrada e retorno com o jogo em runner isolado, e migração de saves de teste com origem comprovada, recusando perfis misturados. Próximas regiões seguem o mesmo contrato em seus blocos, começando por Johto. Android e Blue-Story continuam fora desta fase; nenhuma faixa nova foi aprovada na versão publicada.

### KR02a: arquivos de geometria

Em um diretório descartável novo, KR02a gera 178 arquivos com os nomes de IDs candidatos e um novo MapInfos. A geometria e a referência de tileset do doador são conferidas após escrever e reler cada arquivo; eventos, encontros e áudio não são montados. O índice do segundo passo é autônomo: 70 parentes organizacionais de fora da escolha ficam explicitamente na raiz do índice *de geometria*, não no jogo. Nenhum arquivo Decades é reescrito e somente o recibo JSON vai para o GitHub. O próximo passo é compor com os tilesets e o overlay sanitizado Kanto, projetar e fechar referências ativas; esta prova de geometria não torna um mapa jogável.

### KR02b: índice e portas do overlay sanitizado

O runner recria apenas o piloto limpo de 178 mapas, pela receita normal do projeto, separado de Decades. KR02b vincula IDs legados do piloto, IDs de origem e IDs candidatos sem usar o número como identidade. Confere que o índice Decades e os arquivos esperados batem. Para comandos RGSS 201 diretos, produz o destino remapeado com as mesmas coordenadas, direção e transição. Comandos com variáveis, autoria não resolvida e callbacks entram na lista de revisão. A saída é somente um laudo com os endereços de referência, não um overlay que possa ser iniciado com referências incompletas. Os próximos passos incluem PBS, início regional, respawn e consumidores Ruby.

### KR02c: consumidores de IDs

Na mesma preparação do piloto de KR02b, o runner projeta cabeçalhos de encontros (preserva o sufixo), metadados, lados e offsets das conexões, HealingSpot/DiveMap quando houver, local inicial de System e do registro Kanto e destinos de viagem/Silph. A lista de assinaturas Ruby é pequena e explícita: apenas os argumentos de MapID de callbacks gerados e reconhecidos são projetados; não se troca números soltos. Outros scripts e arquivos ainda não auditados não são liberados para uso.

Controles mínimos do futuro ensaio de save: Celadon de um perfil legado com ID 276 deve continuar em Celadon, e a segunda execução não pode migrar o perfil novo de novo. O ID 604 só vira Rota 9/347 quando o recibo comprova a identidade Kanto. Perfis Johto ou não identificados devem ser recusados sem gravar. Conferir também self-switch de evento e retorno/respawn; não usar save de jogador.

### KR02d: conteúdo legado de Celadon fora do piloto de 178

A seção `supplements` da mesma tabela cadastra quatro interiores já existentes no K06: restaurante (fonte 125, legado 276, candidato 598), hotel (126, 277, 599), casa (127, 278, 74), mansão (128, 279, 75). Os endereços 74/75 são lacunas confirmadas do Decades **na revisão fixada**; não são seguros em um perfil desconhecido. Os outros dois eram as lacunas restantes no subconjunto provisório 276–451 e 596–599. Nenhum dos 178 destinos iniciais mudou. Confere as cinco portas originais em Celadon e pelo menos um retorno para cada interior usando os mapas reais. Não se presume que todo 276 legado seja o restaurante nem se monta conteúdo K06 neste ensaio. Censo candidato: 182, dos quais 35 em prévia; ainda não é contagem de mapas jogáveis.

### KR03a: migração sintética por dono

O modelo executa dois saves anônimos e inexistentes fora do teste. Com o recibo K06 exato, o restaurante legado 276 vai para 598 com coordenadas e self-switch preservados, sem virar Pallet. Com o recibo K04, Rota 9 antiga 604 vira 347. O ponto de cura 606 vira 349. Johto, recibo ausente ou incompatível preservam o slot byte a byte. Uma segunda execução não reaplica a troca; interrupções antes e depois da gravação permitem restaurar os bytes originais.

Isso não lê arquivos de save do jogo nem prova Continue no motor. Próximos controles: montar mapas com consumidores ativos completos, reabrir saves sintéticos reais no Windows e confirmar posição via leitura em disco.

### KR03b: um slot real e descartável, Restaurante de Celadon

Ensaio Windows de escopo reduzido. Usa terreno e tilesets originais de Pallet e do Restaurante de Celadon, sem os eventos originais. Quatro processos do executável criam um save antigo no restaurante 276, migram para o restaurante 598, reabrem 598 de disco quando 276 realmente contém Pallet e, após rollback, reabrem os bytes antigos no restaurante 276. O observador altera somente o slot descartável e acrescenta um evento-testemunha no arquivo 598 após gravar a primeira versão do save. O teste usa a rotina nativa de leitura, não o menu Continuar e não o overlay completo. Não redistribui mapas nem saves.

### KR04a: construir o piloto K05 no endereço candidato

Nesta fase o construtor sanitizado do Kanto recebe os novos endereços antes de gerar mapas, eventos e PBS. É uma opção exclusiva do processo Windows no laboratório: os defaults das ferramentas originais e o Kanto instalado não mudam. Valida os contratos dos construtores K04/K05, a inspeção estrutural completa do piloto, cada arquivo/identidade, o índice original de Decades e que nenhuma transferência literal ficou sem dono. Não é substituição global de números. Nada é lançado, e ainda não entra a extensão de quatro interiores K06 nesta construção.

### KR04b: compilação e travessia nativa no piloto reindexado

No mesmo processo de CI que monta os 178 mapas, a engine recompila o piloto com os IDs candidatos. O ensaio confere Pallet/casa inicial, Rota 9/10 e Lavender/Centro no registro nativo. Usa os controles nativos do ensaio K05 para cruzar e voltar pela divisa Rota 10 (348) ↔ Lavender (352) e passar pelas duas portas cidade ↔ Centro (353). Não valida o jogo inteiro, a extensão K06 ou o menu Continuar.

### KR04c: incorporar Celadon no candidato de 182

O construtor autorizado de K06 aplica os eventos originais à passagem já existente entre Lavender e Celadon, sem criar atalho para Saffron. O ensaio inspeciona os sete mapas do corredor, as duas conexões, e entrega a etapa seguinte ao construtor de interiores com os quatro novos IDs do cadastro único. Não se copia save real e o recibo de construção é exclusivo do laboratório. O teste exige 182 mapas no candidato estrutural, 207 mapas originais preservados e nenhuma transferência literal sem dono. Compilação, navegação nativa e menu de save ficam para os testes seguintes.

### KR04d: compilar os 182 e provar Celadon

O primeiro KR04c chegou à etapa de isolar o save e parou porque o construtor tinha colocado a identidade de save própria do piloto. A correção aceita **somente** a identidade desse piloto temporário e passa para o espaço descartável K06. Não altera diretamente jogos instalados. O ensaio usa o gate original de Kanto, com uma cópia de laboratório que exige todos os 182 pares do cadastro candidato, recibo de laboratório e ambiente descartável. A mesma sonda K06 original verifica portas, escadas, elevador, presentes e bloqueio de Saffron. Não publica installer, não usa PC nem save real.

### KR05a: Continuar em um save descartável no candidato de 182

Em dois processos novos, o primeiro cria `File A` no Restaurante de Celadon (598). Acrescenta, depois de gravar o save, um evento testemunha só no arquivo em disco. O segundo entra no menu de carregamento original do Windows e espera uma tecla Espaço física, dirigida exclusivamente à janela do executável de teste. A rotina original seleciona o slot, abre o mapa 598 e confirma a testemunha em disco sem modificar os bytes do save. Este teste começa no menu de carregamento (não verifica a animação de título nem a instalação pública). A migração dos bytes legados foi ensaiada separadamente em KR03b.
