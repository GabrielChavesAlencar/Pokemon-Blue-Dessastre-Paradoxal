# Alola — desenvolvimento da campanha unificada USUM

Base: [relatório consolidado](RELATORIO_CONSOLIDADO_ALOLA.md) e [roadmap AL00–AL09](../ALOLA_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md).
O trabalho deste ramo não instala nem libera a região. A evidência anterior de motor cobre recortes isolados, não um percurso jogável completo.

| Etapa | Fonte | Motor | Instalado |
| --- | --- | --- | --- |
| AL00 — base | Auditoria aprovada no [Actions 47819140747](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47819140747): 94 referências, posse, três papéis de entrada e pontos críticos | Evidência anterior do corredor R03–Meadow–Seaward; não é prova nova | Não |
| AL01 — Melemele | Primeiro recorte: construir casa/saída até a escolha física da Rota 1 com retorno, política Ruby da concessão única implementada em AL01a; ainda sem adaptador/evento em mapa | Pendente para esse fluxo | Não |
| AL02–AL09 | Etapas seguintes do roadmap após os respectivos gates | Pendente neste ramo | Não |

## Critério para AL01

A casa inicial (6027) e o ponto de escolha na Rota 1 (6010) não são o agente da viagem regional.
Provar escolha de Rowlet, Litten ou Popplio no mapa, preservar a party do visitante, testar cancelamento, entrega única e reabertura em slot descartável. Não inventar coordenadas do ledger. Depois percorrer Iki, Mahalo, escola, Ilima e Hala, com ida, volta, bloqueios e Tauros. Nenhum acesso a Akala antes de seu próprio teste.

Reutilizar apenas fontes verificadas e tiles/sprites já disponíveis de Kanto quando faltarem os definitivos. Não alterar o registro central, outras regiões, instalador, saves pessoais, main ou o site. Os IDs 6094–6097 continuam propostas; nenhum deles é autorizado por este lote.

### AL01a — contrato da escolha
A regra Ruby prepara uma operação com o Pokémon e um recibo vinculado ao dono/edição. Somente a ação da Rota 1 em novo jogo de Alola pode produzir a operação; visita, menu, casa, edição errada, party cheia e cancelamento não entregam nada. A persistência exercitada neste recorte é JSON de teste em memória, não um save do jogo. O próximo recorte deve identificar o ponto físico e o dono da campanha, ligar o adaptador nativo e provar entrega e recibo juntos, inclusive caso o armazenamento ou a entrega falhe. Casa e retorno, acesso em jogo, Mahalo, escola e provas seguem pendentes.

AL01a aprovado no [Actions 47819323036](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47819323036).
AL01b aprovado no [Actions 47819534213](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47819534213): recibo e grupo testados em objetos descartáveis, inclusive reabertura Marshal e erro após gravar recibo. Nenhum teste de SaveData do jogo.

### AL01c — planta da casa inicial
Planta navegável 22×16 da casa 6027: quarto do jogador, abertura para o ambiente familiar, cozinha e aproximação da porta sul. A abertura do quarto e o caminho de ida e volta são verificáveis sem introduzir segundo andar, tiles ou transferências de terceiros. Referência visual: [gravação de Ultra Moon, casa aos 6:04](https://www.youtube.com/watch?v=8-pxJ5JqBqw&t=364s). A planta é própria e não reproduz pixels da gravação.

Próximo: compilar com a paleta autenticada "Interior general" de Kanto (inventário anterior [47489733425](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47489733425), slot 3 da **fonte**; confirmar o slot remapeado na cópia de destino, os móveis e suas passabilidades). Compor a entrada de volta e a saída para a Rota 1 sem sobrescrever os outros recortes de 6010. Depois ligar a escolha ao evento e testar os três iniciais, visita, cancelamento e save em Windows descartável.

AL01c passou no [Actions 47819791663](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47819791663), só estrutura.

### AL01d — primeira compilação de colisão
O compositor usa apenas o acervo existente de Kanto, autentica a folha Interior general e extrai peças com passagem real de piso e bloqueio da casa de referência de Kanto. Produz bytes RPG Maker em memória; móveis nesta prova são silhuetas de bloqueio, não arte final. Nenhuma porta aberta, nenhum arquivo de jogo criado, nenhum asset externo republicado e nenhum teste de motor. Vinculação na instalação de QA, móveis corretos, a costura R01 e a persistência seguem pendentes.

AL01d passou no [Actions 47819976175](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47819976175), com 232 células secas, paleta Kanto autenticada e bytes em memória. A prova não escreveu mapa em instalação e não abriu a Rota 1.

### AL01e — ensaio Windows iniciado
Caminhada em ida e volta por quarto, sala, cozinha e porta fechada em uma cópia de QA. O harness recupera a paleta remapeada pelo mapa 278, verifica que os 385 mapas de base e o tileset ficam idênticos, e cerca qualquer tentativa de save. Rota 1, personagem do evento e save real serão provados em lote seguinte, não neste ensaio.

AL01e passou no [Actions 47822710467](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47822710467): Game.exe percorreu 62 passos na casa e verificou três bloqueios; paleta de Kanto remapeada para o slot 29, 385 mapas de base preservados e zero saves.

### AL01f — ida e volta casa ↔ Rota 1
Prova de duas transferências por toque no intérprete original, em cópia de Windows com dois mapas novos isolados. Reutiliza o terreno AP03b de Rota 1 em revisão fixa e sua aproximação Hau’oli Outskirts, sem abrir o limite norte de Iki ou a borda leste. As portas QA existem só na memória da sessão; escolha do inicial e SaveData permanecem para o lote seguinte. Instalação, publicação e mapa de produção não foram modificados.

Rodada inicial [47826335510](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47826335510): o teste nativo retornou as duas transferências e chegou à verificação final da base, porém o verificador falhou ao indexar um WindowsPath. Corrigida apenas a leitura de caminhos dos três arquivos protegidos; a comparação de hashes permanece obrigatória. A rodada requer recibo completo em reexecução antes de marcar AL01f como aprovada.

AL01f aprovada no [Actions 47832338273](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47832338273): duas transferências, três bloqueios, 385 mapas preservados e zero saves. A montagem das portas foi em memória de uma cópia isolada; não configura a campanha instalada.

### AL01g — ação do inicial e save
Preparado o evento de ação no local AP03b da Rota 1, com provisório de Kanto e opção Rowlet, Litten ou Popplio. O ensaio liga jogador, novo jogo e recibo, recusa visitante sem mexer na equipe, valida cancelamento e tentativa de repetir. São três perfis descartáveis: em cada um, um File A salvado pelo jogo e um processo Windows novo para reabrir o mesmo arquivo, sem alterar o hash. A seleção no diálogo é fornecida pelo observador, não por teclado real; o botão de ação e o intérprete são do motor. Sem menu público, novos IDs, Android ou publicação.

Rodada inicial AL01g [47834388492](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47834388492): o motor executou o controle de visitante, mas a tentativa de iniciar um novo jogo de Alola reutilizando o processo do visitante não satisfez o estado da casa/jornada. Nova rodada separa visitante, novo jogo e reabertura em processos próprios e distingue erro de mapa, party e autorização. Não abre o evento para visitantes e não avança a fase sem os três recibos.

A [segunda rodada 47842074015](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47842074015) confirmou que a base de QA escolhe Kanto (278) no próprio gancho de New Game. AL01g foi corrigida para compor o spawn descartável de Alola após a seleção original de Kanto e antes da criação do mapa. O gancho é restrito ao processo de novo jogo do teste; visitante e reabertura fria continuam independentes. Nenhum menu ou base de produção foi alterado.

O [workflow visual AL01g, tentativas 1 e 2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47846098514) recusou a fonte FRLG: os dois endpoints entregaram bytes diferentes do SHA-256 exigido pelo manifesto. O pacote e a referência de Kanto não foram trocados. Para seguir sem afrouxar a validação, AL01g-L separa o teste nativo de mecânica: dois mapas vazios de ensaio (sem pixels ou tiles dos acervos Kanto ou Blue), sprite transparente de teste, ação no evento, escolha real e SaveData. Não substitui a rodada visual na Rota 1 nem invalida a ida e volta com Kanto já aprovada em AL01f.

A [primeira rodada sem paleta 47860079011](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47860079011) passou pelo visitante, pela escolha de Rowlet, recusa de duplicação e criação do File A. Parou na abertura fria porque o mkxp-z não expôs Digest::SHA256 ao Ruby. O teste isolado agora compara os bytes diretamente no motor e mantém o SHA-256 independente no runner Python. Não avalia geometria ou arte.

AL01g-L passou no [Actions 47866488853](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47866488853): Rowlet, Litten e Popplio entregues por ação no motor Windows, com visitante preservado, cancelamento, bloqueio de repetição e três reaberturas em processos separados. Os três saves ficaram byte-idênticos após reabrir e os 207 mapas da base foram preservados. Isso testa a mecânica em mapas vazios. A composição com os mapas Kanto de AL01f ainda depende da fonte FRLG íntegra; não houve instalação.

### AL01h — primeiro Hau na Rota 1
A regra Ruby conecta o recibo de inicial ao time USUM do primeiro Hau, não ao Hau do festival. Aproximação AP06 em 6010 (7,5), virado para leste, com ator do evento. Recusa mantém o portão; aceitação exige observar a cura da mesma equipe. Vitória e derrota aceitas exigem a mesma batalha no callback e no retorno, sem blackout; resultados inconclusivos não emitem recibo. O [contrato AP06](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/ad7b5a2eb2cccd7641ed04c6a195df306768d265/qa/mapid_lab/alola_hau01_contract.json) fixa times e movimentos. A prova anterior AP06f cobriu Rowlet, mas não liga os três iniciais deste ramo à luta. O próximo lote precisa emitir este recibo via batalha nativa antes de abrir Iki; nenhum mapa ou portal foi ativado por AL01h.

AL01h aprovada no [Actions 47872506351](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47872506351) como regra em fonte, sem batalha.

### AL01i — batalha nativa do primeiro Hau
O runner cria o inicial por ação do motor em cada caso e usa o próprio recibo para escolher a equipe de Hau. Reaproveita a proteção de escalonamento limitada do AP06 e não desliga as regras de campanha globalmente. Programa seis sessões descartáveis: vitória e derrota em cada inicial, recusa sem cura, no-blackout, retorno e tentativa de repetição. As forças de jogador são fixtures; o rival nunca é ajustado. As batalhas são em mapas de ensaio neutros, sem demonstrar arte, geometria de produção, abertura de Iki ou gravação de save. Só abrir Iki depois do recibo nativo correspondente.

AL01i passou no [Actions 47882080718](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47882080718): seis batalhas reais do primeiro Hau no motor Windows, vitória e derrota por inicial; sem blackout, sem repetição, zero saves e 207 mapas preservados. Geometria de ensaio, não abertura na versão distribuída.

### AL01j — caminho Rota 1 ↔ Iki após Hau
A prova composta repete a batalha real na mesma sessão e só monta cada porta após ler o recibo daquela luta, vinculado ao inicial, dono, edição e resultado. Antes da luta, caminhar ao ponto de passagem não transfere; depois, o intérprete RPG cruza Rota 1–Iki nos dois sentidos. A receita usa coordenadas AP06g e mapas vazios, sem depender da fonte visual FRLG. Não atesta colisão visual, instalação, nem abre Mahalo/Castelo/eventos de outras regiões. Os controles e passagens são descartados.

O [primeiro teste AL01j](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47883945539) falhou na limpeza: após a transferência, o motor não garantia a mesma instância de Rota 1 que possuía o ator de Hau. A rodada revisada retira o ator na instância original antes de cruzar, mantendo o mesmo processo, grupo e recibo. Não recria o ator na volta, e cada porta continua sendo removida por identidade. A prova completa ainda precisa passar.

AL01j aprovada no [Actions 47894013618](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47894013618): seis batalhas, seis controles antes do resultado, doze transferências nativas, zero saves e 207 mapas preservados em **mapas vazios de ensaio**. O ator é retirado antes da viagem, na instância que o instalou. Isso não libera Iki na versão publicada.

### AL01k — caminho Iki ↔ Mahalo
Implementada a prova composta de um percurso representativo: primeiro Hau vencido com Rowlet; Rota 1, travessia a pé de Iki, chegada em Mahalo 6028, retorno a Iki e à Rota 1. São quatro transferências por eventos de toque autênticos, com o recibo do próprio processo. Usa as posições AP04/AP06 e pisos neutros em QA, não a geometria ou arte de produção. Não monta Ruins of Conflict 6029 nem a Plank Bridge, não cria IDs, não inicia resgate e não grava saves.

AL01k aprovada no [workflow Windows 47896500313](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47896500313). Uma batalha real do primeiro Hau (Rowlet, vitória), um controle negativo, quatro transferências nativas Rota 1 → Iki → Mahalo → Iki → Rota 1, 207 mapas-base preservados e zero saves. Mapas neutros de ensaio: o terreno não foi validado nesta rodada e a ponte continua fechada.

### AL01l — resgate de Nebby, regra isolada

Regra Ruby e testes de fonte para exigir recibo da primeira luta com Hau, cura pelo evento da Lillie, Spearow Lv. 4, vitória confirmada na mesma luta, três abalos em ordem, proteção de Nebby, colapso, resgate por Tapu Koko, pedra única e relato a Hala. Decisões negativas ou inconsistentes não liberam nada. A regra não instala os eventos nem concede o item: o próximo passo é observar a batalha nativa em QA isolado, sem atribuir MapID à ponte. A prova de fonte ainda depende da CI.

### Métrica da campanha

1 de 10 fases do roadmap fechada neste ramo (AL00, auditoria); faltam 9 (AL01–AL09). AL01, Melemele, está em andamento. Separe regra implementada, validação isolada no motor e integração à campanha distribuída. Não compute percentual de trabalho pela contagem de commits ou mapas de referência.

A primeira [rodada de fonte 47899681795](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47899681795) falhou na inicialização do GitHub Actions, sem criar jobs. O GitHub recusou a reexecução do ID original. A nova rodada mantém a mesma regra e acrescenta controles negativos de outro dono e de outra edição; nenhuma prova no motor foi iniciada.

AL01l: no computador de trabalho do Dot, Ruby 3.3 executou 4 testes e 146 verificações sem falhas, incluindo dono/edição incorretos e desfechos que não liberam a cena. A revisão `2af2f6b31266bcf286fafec02b76d12c0e48abb2` não teve execução de Actions registrada até esta checagem; a aprovação local é de fonte, não do motor.

### AL01m — tentativa nativa do Spearow (ponte fechada)

Workflow Windows isolado com verificação da regra antes do teste. Mantém a mesma sessão que concluiu o primeiro Hau, chega a Mahalo de ensaio, testa só o combate selvagem com um Spearow original e exige decisão nativa e o pássaro derrotado. O evento temporário é por ação em coordenada de **ensaio** fora da ponte; sem cena, pedra, Ruínas, novo MapID, sprites publicados ou saves. A travessia continua voltando pela rota já testada. Nenhum resultado de Game.exe foi obtido antes deste envio.

AL01l confirmada também no [Actions 47904451265](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47904451265). O [primeiro Windows AL01m, 47904451535](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47904451535), confirmou os 4 testes de fonte e chegou à cena da batalha nativa em Mahalo; a verificação agrupada do oponente interrompeu o ensaio na entrada. A revisão usa a classificação nativa de luta selvagem, verifica número de oponentes, posição e identidade individual separadamente e valida a derrota pelo exemplar da própria batalha. A validação exata de espécie, nível, habilidade, movimentos e item continua obrigatória; não há aprovação nativa ainda.

[Segunda rodada Windows 47914827852](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47914827852): o motor preservou a identidade, mas a escala geral de `Journey.rb / WildTeams` transformou o Spearow de nível 4 em nível 22 (45% de Rowlet 50) e reiniciou a lista de golpes. A revisão adapta apenas a cópia descartável de Journey, mediante uma âncora única do código, e requer aquele evento, posição, pássaro e batalha exatos. A variante não altera a escala comum, a luta de Hau, a ponte ou o jogo publicado. O nível 4 e Leer/Pursuit continuam obrigatórios antes de qualquer aprovação.

AL01m aprovada no [Windows #47916642554](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47916642554), revisão `f48e8db3424ab99fa56a4136a0914b569d53ecb9`: mesma sessão com Hau, quatro passagens nativas, um Spearow selvagem Lv. 4 realmente derrotado (Keen Eye, Leer/Pursuit), 207 mapas de base preservados e zero saves. Ensaio neutro: sem terreno final, ponte, cena de Nebby, pedra ou instalação.

### AL01n — desafio da escola, regra Ruby independente

Partindo do [contrato histórico da escola](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/faa3d921eb323b6420fa4e9b81ae5df12fb9d13b/qa/mapid_lab/alola_school_usum_contract.py), a nova política exige Hiromi, Joey e Mia antes de Joseph e os quatro antes de Emily. O contragolpe segue o inicial original registrado, não a equipe atual. Testes previstos: elenco original, forma Alola de Grimer, perdas, tentativas repetidas, identidade da luta e reabertura em memória. Não é teste de save no jogo. A escola 6030 é o pátio: o interior, as duas portas e os atores seguem desativados. Este trabalho não depende de abrir a ponte; o roteiro distribuído continua fechado.

AL01n passou no [Actions #47925226100](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47925226100), 3 testes Ruby e 176 verificações, incluindo ordem, as três variantes de Emily, reabertura em memória e rejeição de luta alheia.

### AL01o — primeiro desafio nativo completo em ambiente de ensaio

O teste Windows tenta o recorte inteiro de cinco batalhas nativas com Rowlet, verifica o elenco original dos alunos, o contragolpe Litten da professora, duas ações fora de ordem e uma tentativa duplicada. Os atores de ensaio usam tipo de treinador disponível e sprite transparente; Mia e Emily são exercitadas no mapa neutro 6030, **não** em um interior da escola. As duas portas permanecem fechadas e não há integração, viagem normal, total de três iniciais nem prêmio. A barreira de escala atua somente na dupla identidade ator/luta e na cópia do runner. Não há resultado no motor antes do workflow.

AL01o aprovada no [Windows #47931442817](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47931442817): cinco batalhas no Game.exe com Rowlet e o Litten de Emily, dois controles de ordem, um bloqueio de repetição, 207 mapas-base preservados e zero saves. Sem terreno, portas, prêmios ou integração.

### AL01p — Litten, Popplio e derrota/revanche, ensaio Windows

A próxima rodada usa duas sessões independentes, com Litten/Ultra Moon e Popplio/Ultra Sun, em ordem diferente entre os alunos iniciais. Em cada, tenta uma derrota real para Joey, exige zero vitórias e Joseph/Emily bloqueados após a derrota, e só então conclui as cinco lutas. O motor determina o desfecho; o ensaio varia apenas o Pokémon do jogador. Esse lote não implementa o interior real, as portas, a recompensa nem o fluxo da campanha.

AL01p aprovada no [Windows #47934782085](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47934782085): duas sessões descartáveis, 12 batalhas (10 vitórias e duas derrotas), quatro bloqueios antecipados e dois de repetição; Litten e Popplio completaram a escola após a derrota real contra Joey. Nenhum save ou prêmio. Junto de AL01o, há 17 batalhas da escola no motor, somando os três iniciais em terreno de ensaio.

### AL01q — Rota 1 e Arredores em um só Map6010

Os esboços AP06 e AL01aa descrevem **o mesmo MapID 6010**. A composição de fonte mantém as coordenadas originais do primeiro trecho, desloca o esboço dos Arredores como bloco e desenha uma passagem interna que só altera duas células de bordas internas. Escola (6030), Iki, antiga saída leste e Centro continuam selados; sem novo ID, porta, ator, pacote de arte ou instalação. O ensaio de fonte valida alcance e bytes serializados em memória. A próxima etapa depende dessa CI e de colisão com a paleta autenticada do Kanto antes de ensaiar a transição exterior da escola.

AL01q aprovada no [Actions #47939551708](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47939551708): composição 38×59, caminho interno com 30 células, duas bordas internas ajustadas, quatro saídas preservadas, 0 eventos e 0 MapIDs novos. A fonte não valida colisão nem caminho no motor.

### AL01r — colisão real Kanto no candidato 6010 e no pátio 6030

Workflow de fonte separado verifica o manifesto FRLG, o PNG Outside e autotile Sea, a tabela de atributos e cada célula dos dois mapas. Registra apenas hashes das duas serializações em memória. Não grava mapa, disponibiliza o arquivo doador, roda o motor ou abre o acesso à escola. Se o download FRLG integral voltar a falhar, não substituir a paleta e não liberar a etapa dependente.

A primeira [auditoria #47943935337](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47943935337) baixou e verificou o FRLG autêntico. Parou na célula (24,41), primeira peça do teto do Centro, por uma restrição da prova antiga que aceitava somente prioridade zero. A revisão lê a pilha de tiles e só admite prioridade elevada nas peças exatas da fachada; a máscara de colisão, os hashes e as portas fechadas continuam obrigatórios. A aprovação da colisão ainda depende da nova rodada.

AL01r aprovada no [Actions #47951056880](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47951056880): FRLG autenticado; 2.242 células na rota e 1.044 no pátio verificadas, cinco peças elevadas do teto e quatro saídas fechadas. Os dois candidatos foram serializados em memória. O mesmo head também passou no [controle de fonte #47951057744](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47951057744).

### AL01s — caminhada nativa com a Rota 1 composta

A CI Windows remonta somente o 6010 em uma cópia autenticada e tenta caminhar pelo corredor composto entre o ponto original da casa, a escada selada de Iki, o Centro e a aproximação oeste da escola. Requer quatro colisões reais, retorno pelo mesmo mapa, zero transferências e preservação do baseline de QA. Nenhuma porta, terreno do pátio no motor ou campanha é liberada por esta rodada.

AL01s aprovada no [Windows #47951761912](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47951761912): **222 passos**, quatro bloqueios reais (Iki, saída leste antiga, Centro e pátio), retorno pelo mesmo mapa, zero transferências e saves, 385 mapas-base preservados. Não abriu a escola.

### AL01t — trajeto exterior entre Rota 1 e pátio em QA

Próxima prova Windows altera só dois tiles de borda na cópia de teste (6010 e 6030), audita novamente a colisão de Kanto e tenta duas transferências reais com ação de toque, retorno pelo mesmo trajeto, e bloqueios da antiga saída e do prédio da escola. O pátio não equivale a um interior e a rodada não valida o portão da história, o acesso publicado, lutas nesse terreno ou prêmio. Sem ID novo, sem arquivo doador publicado e sem save.

AL01t aprovada no [Windows #47954136951](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47954136951): 146 passos, duas transferências nativas 6010 ↔ 6030, dois bloqueios, 385 mapas-base preservados, zero saves. O interior e a condição de história continuam fechados; o ensaio não integrou a escola à campanha.

### AL01u — plantas internas da escola, ainda sem MapID

Dois recortes autorais: 1F com acesso lateral e acesso principal distintos, sala oeste de Mia e escada sem atalho; 2F com patamar, aproximação de Emily e sala. A identidade dos espaços segue o [contrato USUM histórico](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/faa3d921eb323b6420fa4e9b81ae5df12fb9d13b/qa/mapid_lab/alola_school_usum_contract.py), não replica pixel a pixel o jogo original. Os pisos e bloqueadores provisórios vêm apenas da paleta Interior general de Kanto, autenticada. As duas plantas são bytes temporários, sem registro numérico para interiores, instalação, portas, NPCs ou prêmio. Testar alcance, bloqueio e serialização no Actions antes de considerar uma prova no motor.

AL01u aprovada no [Actions #47958171268](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47958171268): paleta Kanto autenticada, 197 células caminháveis no 1F e 117 no 2F; 35 posições de móveis provisórios, nenhum MapID interno, nenhum evento. É planta de fonte, não renderização nem motor.

### AL01v — saída da escola e chegada à cidade, regra de fonte

A regra usa a vitória sobre a própria Emily e verifica o recebimento único de cinco Great Balls, a apresentação de Ilima, a saída com Lillie e a passagem liberada quando Hala e Tauros concluem a sequência. Base: [roteiro USUM, escola e Tauros](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/trainers-school). Não inicia a prova de Verdant nem fornece Poké Ride. Os sinais e o inventário ainda são modelos sem ligação com o motor; nenhum portal ou save é gravado. Esta fatia não depende de aprovar ou alocar MapIDs internos.

AL01v aprovada no [Actions #47962858039](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47962858039): três testes Ruby, 55 verificações, ordem da apresentação/saída e recibo reaberto em memória. Não valida a bolsa do jogo nem a movimentação de Hala e Tauros.

### AL01w — cinco Great Balls na bolsa real em cópia de ensaio

Usa o mesmo evento temporário de Emily antes e depois das cinco batalhas reais com Rowlet. Testa entrega única pela API da bolsa nativa, com duas Great Balls já existentes e comparação de todos os itens antes/depois. A segunda interação deve ser recusada sem reescrever a bolsa. A cidade, a prova de Ilima, o interior real e os saves continuam fora do recorte.

AL01w aprovada no [Windows #47966632103](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47966632103): cinco batalhas nativas; a bolsa recebeu exatamente cinco Great Balls, preservando os outros itens. O controle antes da vitória e o controle de repetição foram negados; 207 mapas preservados, zero saves e Hau’oli não aberta.

### AL01x — primeiro trajeto na orla de Hau’oli

O candidato histórico [6001](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47473087517) já tinha prova de colisão de fonte com Kanto. O novo Windows verifica a orla, rampa, areia e volta no Game.exe, em cópia, preservando os limites com a Rota 1, parte comercial e mar. Não instala a cidade, não cria MapID, não valida a cena de Tauros, e não abre a ligação da escola. Essa etapa pode avançar sem MapID interno da escola.

AL01x aprovada no [Windows #47971594883](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47971594883): 128 passos pela orla, rampa e areia, três limites fechados, 385 mapas-base preservados e zero saves. Nenhuma abertura pela história.

### AL01y — ida e volta de Rota 1 a Hau’oli, só em ensaio

A rodada usa os candidatos 6010 e 6001, com dois tiles alterados apenas na cópia descartável. A saída provisória de Hau’oli na Rota 1 fica em ponto distinto da porta do pátio. O roteiro tenta duas transferências físicas, mantém pátio e mar bloqueados e não monta a escola, flag de história, atores, Rota 2 ou campanha. A porta definitiva depende de validação do roteiro e do avanço autorizado.

AL01y aprovada no [Windows #47976644933](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47976644933): **190 passos, duas transferências físicas** e retorno ao mesmo ponto. Pátio da escola e limite do mar permaneceram fechados. 385 mapas preservados; nenhum save, abertura de campanha ou condição de Hala/Tauros validada. [Controle de escopo #47976644694](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47976644694) aprovado no mesmo head.

### AL01z — orla e área comercial formam um único Hau’oli

Composição independente dos interiores da escola e da ponte de Mahalo. Une os dois desenhos de referência no **mesmo 6001**: mantém área comercial na origem e desloca a orla para alinhar as ruas. Só dois tiles internos deixam de ser selados; saídas externas, lojas, dois jardins e mar continuam bloqueados. O workflow compara toda a malha com a colisão autenticada do acervo provisório de Kanto e serializa em memória. Não agrega marina/via cívica, não roda o motor e não substitui o 6001 usado no ensaio AL01y. As coordenadas definitivas da ligação externa precisam ser revalidadas na geometria composta.

AL01z aprovada no [Actions #47979328102](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47979328102): **4.950 células auditadas** com a paleta autenticada de Kanto, 2.248 alcançáveis, cinco fachadas fechadas, 85 células de jardins cercados e duas células de costura interna. Nenhum MapID, porta exterior ou evento novo. [Controle de escopo #47979328054](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47979328054) aprovado.

### AL01aa — caminhada entre a orla e o comércio de Hau’oli

O ensaio nativo remonta o hash de AL01z com a paleta provisória de Kanto e exige a caminhada de ida e volta por ambas as células da ligação interna do 6001. Passa pelas cinco fachadas e na bifurcação comercial, retorna à orla e tenta entrar nas lojas, sair para a Rota 1 e atravessar a mureta do mar (sete controles negativos). Não usa warp, evento, interior, NPC, nova reserva ou save. Não prova a cena de Hala/Tauros, a saída de Hau’oli à Rota 2 ou a cidade completa.

O [Windows #47984561979](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47984561979) rejeitou na tentativa 1 um pacote Gen 9 com SHA-256 divergente; a tentativa 2 obteve o pacote verificado e chegou ao primeiro boot. Parou antes de montar 6001: o verificador confundia igualdade de bytes pré-boot com a propriedade de MapIDs. A revisão compara a cópia byte a byte **antes** do boot, exige o mesmo conjunto de 385 mapas **depois** do boot isolado, registra qualquer diferença de hash dessa inicialização e exige preservação byte a byte de todos os mapas já inicializados após o ensaio. A cópia original e seus índices/scripts continuam protegidos. Ainda não há resultado nativo da caminhada composta.

AL01aa aprovada no [Windows #47991689114](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47991689114): **244 passos**, duas passagens pela ligação interna do próprio Map6001 e sete colisões reais (cinco fachadas, saída para a Rota 1 e mureta). Zero transferências e saves. Os 385 mapas ficaram intactos depois do boot de referência; as mudanças feitas pelo boot em sua cópia foram registradas separadamente e o harness original ficou intacto. [Controle de escopo #47991689189](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47991689189) aprovado.

### AL01ab — ligar a via cívica ao comércio no mesmo Map6001

A composição monta a via cívica (Prefeitura, Malasada e delegacia) numa malha só de Hau’oli, sem alterar a relação entre a orla e o comércio já verificada. Encaixa a aproximação da praça pela bifurcação comercial em um corredor provisório com tiles de Kanto. A orientação é uma adaptação do desenho aprovado, não uma prova dos pontos cardeais do mapa original. Só abre a costura interna; marina, lojas, repartições e saídas continuam seladas. Sem novos MapIDs, arquivo doador publicado, eventos ou campanha. Se a auditoria passar, testar a ida e volta a pé no motor, antes de ligar a marina.

O [Actions #47996239927](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47996239927) autenticou e extraiu Kanto, passou pela verificação do trecho-base e montou a composição, mas a auditoria final recebeu um caminho relativo e rejeitou a leitura do MapInfos pela proteção de diretório. A revisão usa o mesmo caminho absoluto verificado nas duas auditorias, sem alterar colisão, mapas ou verificação da fonte. A aprovação da malha cívica segue pendente da nova rodada.

AL01ab aprovada no [Actions #47999819909](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47999819909): **7.480 células auditadas** em paleta Kanto autêntica, 3.431 alcançáveis, oito tiles no conector e 11 pontos selados. A marina continua inacessível; nenhum evento, reserva ou mapa instalado. [Controle de escopo #47999819999](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47999819999) aprovado.

### AL01ac — ida e volta pela via cívica no motor

Windows monta somente a geometria 6001 aprovada no ensaio, procura a Prefeitura, Malasada, delegacia e o limite selado da marina, e exige retorno pela mesma costura, com as três fachadas e a saída bloqueadas pelo motor. Não atravessa a marina, não usa teleporte, não mexe na progressão, não cria MapID e não salva nem publica.

AL01ac aprovada no [Windows #48001162885](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48001162885): **186 passos**, duas passagens internas, três fachadas fechadas e a saída da marina bloqueada. Zero transferências ou saves, 385 mapas preservados após o boot. A confirmação Ruby/Python exigiu quatro bloqueios; o JSON resumido conservava o número fixo 7 do ensaio comercial. O gerador foi corrigido para registrar a contagem realmente usada e será revalidado no mesmo caso. [Controle de escopo #48001162936](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48001162936) aprovado.

### AL01ad — integrar o exterior da marina ao 6001, sem embarque

Parte do mesmo trecho cívico aprovado e compõe o pátio do terminal e o cais no mesmo MapID. Um pequeno corredor provisório de Kanto liga os dois limites previamente selados. O teste mantém o terminal inacessível, as bordas fechadas, o mar isolado e a rampa como único acesso ao cais. Não monta barcos, interiores ou serviço entre ilhas, não aloca ID, não salva, não usa evento, não publica campanha nem substitui o teste no motor.

AL01ad aprovada no [Actions #48008796391](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48008796391): **10.324 células auditadas**, 4.252 alcançáveis, dez tiles no corredor, seis na rampa e 190 células de água isoladas. Nenhum embarque, mapa novo, evento ou instalação. O [Windows #48008796234](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48008796234) confirmou o recibo cívico corrigido: 186 passos e quatro bloqueios. [Controle de escopo #48008796709](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48008796709) aprovado.

### AL01ae — caminhar da via cívica ao cais e voltar no motor

Reconstrói o hash aprovado de 6001, atravessa o corredor, visita a fachada do terminal, passa pela rampa até o cais e volta pelo mesmo caminho. O ensaio exige bloqueios na fachada, na descida fora da rampa e na mureta do mar, além de preservar os mapas e a cópia de referência. Não ativa porta, barco, evento, transferência nem save. O teste desta rodada não reabre o acesso à Rota 1 no mapa composto nem valida os eventos de entrada em Hau’oli.

O primeiro [Windows #48013447361](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48013447361) não chegou à caminhada: o checkout da referência cívica pedia por engano os arquivos da marina. Corrigidos os dois nomes no bloco cívico, mantendo o SHA histórico, e adicionada uma conferência das quatro referências antes de preparar a base. Geometria, critérios, revisão autenticada de Kanto e bloqueios não mudaram. Aguardando somente a prova nativa refeita.

AL01ae aprovada no [Windows #48014544709](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48014544709): **110 passos**, ida e volta pelo corredor e pela rampa, três colisões (terminal, margem da rampa e mureta), zero transfers e saves, 385 mapas preservados. Nenhuma porta, embarque ou progressão liberada.

### AL01af — revalidar Rota 1 com a composição maior de Hau’oli

A rodada remonta o 6001 selado aprovado, agora com orla, comércio, via cívica e marina. Em cópia, troca apenas os dois tiles de borda do par 6010–6001 para demonstrar as transferências reais nos novos pontos, com caminhada até o comércio e volta à origem. Testa escola e mureta fechadas; mantém terminal e margem da marina selados na geometria. A condição de história continua ausente: isso não prova Ilima, Hala, Tauros ou acesso jogável no lançamento.

O [Windows #48022222117](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48022222117) chegou à orla do mapa composto. O contador nativo de passos tentou gravar `Auto 1` ao atingir 300 passos; o bloqueio de QA interceptou a tentativa antes de qualquer gravação. O teste revisto suspende somente o callback de autosave por passos durante o trajeto da cópia descartável e o restaura ao sair. O bloqueio de qualquer gravação inesperada segue obrigatório. Nenhuma configuração do jogo distribuído ou arquivo pessoal foi alterado; esta prova continua sem testar persistência.

AL01af aprovada no [Windows #48023517730](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48023517730): **386 passos e duas transferências nativas** entre 6010 e o 6001 de quatro setores. Chegou ao comércio, voltou ao ponto inicial e manteve pátio e mureta fechados. 385 mapas preservados, zero saves. [Controle #48023517869](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48023517869) aprovado. Não é liberação da história.

### AL01ag — fechar a sequência da escola até Tauros no motor, em mapa neutro

O Windows repete a cadeia real de cinco vitórias com Rowlet e a entrega única de cinco Great Balls. No mesmo ensaio, eventos distintos de Ilima, Lillie, Hala e Tauros ligam a regra AL01v ao intérprete do motor. Testa três interações recusadas e exige que Tauros bloqueie o caminho e então se mova, antes de caminhar por onde ele estava. Usa exclusivamente atores de ensaio e o mapa exterior neutro, sem City 6001, interiores, uso de Ride, escrita de save ou porta da campanha. Esta rodada não depende da alocação de MapIDs da escola.

AL01ag aprovada no [Windows #48031962451](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48031962451): cinco vitórias nativas, cinco Great Balls, quatro eventos em ordem, três interações recusadas e dois passos pelo lugar desocupado por Tauros. Sem Hau’oli montada, save, Ride ou terreno da escola. [Controle #48031962363](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48031962363) aprovado.

### AL01ah — uma transferência nativa condicionada à sequência da escola

O ensaio mantém a sequência aprovada, inclui 6001 neutro e usa a mesma porta de teste três vezes. A porta tem de negar a entrada antes do prêmio da escola e de novo depois do pedido de Hala, mas antes de Tauros ceder. Após a sequência e a caminhada pelo trecho desocupado, o comando nativo de transferência deve chegar ao 6001 na posição e direção previstas, sem alterar o inventário ou gravar save. Não é o portão definitivo no 6010 nem usa a geometria publicada. Sem promover MapIDs, liberar embarque ou conceder Poké Ride.

AL01ah aprovada no [Windows #48036900503](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48036900503): duas recusas na mesma porta, uma transferência nativa para 6001 neutro após Tauros, cinco batalhas, bolsa intacta após o prêmio, zero saves, 207 mapas preservados. Nenhum terreno ou porta da campanha liberado. [Controle #48036900100](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48036900100) aprovado.

### AL01ai — portão de ensaio com chegada na Hau’oli composta

Repete o portão condicionado com o terreno autêntico de Kanto no 6001 de quatro setores, não com um quadro vazio. Prova duas recusas, orientação e coordenada na chegada, borda externa fechada e o primeiro passo real em direção à cidade. Escola, casa e mapa do inicial permanecem cenários neutros para o ensaio; o portão definitivo ainda não está no 6010. Nenhuma mudança na campanha distribuída, alocação de ID, Ride, embarque, persistência ou escrita em saves.

O primeiro [Windows #48042459979](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48042459979) parou antes de montar Alola: a guarda do índice ainda esperava os 207 mapas da base neutra anterior, embora o novo ensaio use Decades + Kanto (385 mapas). A revisão usa a mesma contagem esperada na cópia e no índice, mantém os testes de pertencimento e de conflito de MapIDs separados, e não muda geometria ou condições de história. A chegada ao 6001 composto ainda depende da nova prova.

AL01ai aprovada no [Windows #48046573899](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48046573899): duas recusas antes de Tauros, uma chegada na Hau’oli de quatro setores e primeiro passo pela orla. Cinco batalhas, 385 mapas preservados, zero saves. A escola permaneceu neutra. [Controle #48046573901](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48046573901) aprovado.

### AL01aj — porta condicionada entre Rota 1 e Hau’oli com terreno nos dois lados

Repete a escolha, escola e Tauros do ensaio, agora com a Rota 1 composta e a porta de teste no limiar (0,52) do 6010. Caminha da aproximação da escola ao limiar em cada tentativa, nega antes do prêmio e depois do pedido de Hala, e só aceita a transferência para o terreno de Hau’oli após Tauros sair da passagem. Não abre o tile de borda da Rota 1, não ativa a saída escolar, nem monta o interior. A ida entre escola neutra e Rota 1 é posicionamento explícito de QA, não prova de conexão entre elas. Continua sem saves, campanha publicada ou alocação de IDs.

AL01aj aprovada no [Windows #48051506909](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48051506909): escolha de Rowlet com a Rota 1 composta, cinco vitórias, quatro atos da saída escolar, duas recusas na porta da Rota 1 e chegada ao setor leste de Hau’oli depois da sequência. 385 mapas-base preservados e zero saves. A ida da escola neutra à Rota 1 ainda foi posicionamento de QA. [Controle #48051506836](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48051506836) aprovado.

### AL01ak — saída física do pátio, Rota 1 e entrada em Hau’oli na mesma sessão

Usa os terrenos de Kanto verificados em 6030, 6010 e 6001. Os treinadores, Ilima e Tauros ainda são atores de ensaio colocados no pátio, não os eventos do interior final. As duas recusas continuam a usar posição de QA. Na prova positiva o protagonista, depois de Tauros, caminha até a porta fechada do prédio e ao limite sul do pátio, usa a transferência nativa pátio→Rota 1, caminha até o portão e atravessa para Hau’oli. As plantas internas sem IDs, saída inversa da escola, Ride, saves e campanha permanecem fechados ou fora do ensaio.

AL01ak aprovada no [Windows #48057650099](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48057650099): cinco vitórias e a recompensa, duas recusas antecipadas, duas transferências nativas na sequência positiva **pátio → Rota 1 → Hau’oli**, e primeiro passo na cidade. 385 mapas preservados e zero saves. Os atores ainda eram provisórios no pátio e o prédio escolar ficou fechado. [Controle #48057650094](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48057650094) aprovado.

### AL01al — amarrar o 1F, pátio e 2F da Escola sem reservar IDs

A regra de espaço usa o [contrato USUM já conferido](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/faa3d921eb323b6420fa4e9b81ae5df12fb9d13b/qa/mapid_lab/alola_school_usum_contract.py) e o progresso de batalhas já testado. Entrada lateral dá acesso a Mia no 1F; Joseph fica bloqueado no pátio até as três vitórias; somente o anúncio após os quatro alunos permite entrada frontal e escada ao 2F. Emily usa o contra-inicial correto das três opções. O retorno pelas escadas e frente, derrota/revanche, autoria de evento e porta duplicada são verificados em fonte. Não fixa lado cardeal do original, não monta os interiores nem cria MapIDs. Para ligar os andares ao jogo ainda é preciso resolver sua alocação e verificar portas físicas. A evolução de Nebby/Ilima que não depende dos andares continua elegível.

AL01al aprovada no [Actions #48067910861](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48067910861): **177 verificações** do contrato espacial dos três iniciais, incluindo acesso lateral, Mia no 1F, Joseph no pátio, anúncio, escada e Emily no 2F. Nenhuma montagem, reserva ou abertura no motor. Os MapIDs dos andares continuam sem aprovação; o trabalho independente segue em Mahalo.

### AL01am — coreografia do resgate de Nebby após batalha nativa em Mahalo neutra

Reusa Hau e o Spearow nível 4 do ramo. Depois da vitória, o ensaio tenta três ações de chacoalhar a tela pelo intérprete, o passo de proteção do jogador e os movimentos de posição dos atores neutros de Nebby e Tapu Koko. Exige identidade do evento, sequência, nega resgate antecipado ou repetido e verifica que a bolsa ficou intacta. Não é a animação final da ponte, não monta Plank Bridge, não entrega a pedra e não liga o relato de Iki nem salva.

AL01am aprovada no [Windows #48070797195](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48070797195): duas batalhas nativas (Hau e Spearow Lv. 4), seis ações da coreografia, três comandos de tremor e quatro travessias de ensaio. Sem pedra, ponte, save ou animação final. [Controle #48070797211](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48070797211) aprovado.

### AL01an — comprovar entrega única e relato a Hala em terreno neutro

Após as seis ações, Lillie tenta a entrega da Sparkling Stone pela bolsa do motor; a segunda interação é recusada. O teste atravessa de volta de Mahalo a Iki e exige um novo evento de Lillie diante de um ator Hala distinto. O relato repetido não conta. Se a pedra não existir na base compilada, a definição temporária é só em memória da cópia e registrada no recibo; nenhum PBS, catálogo publicado, ícone ou save é alterado. O trecho não monta a ponte, não prova a topologia final de Iki e não inicia o festival ou a Grande Prova.

AL01an aprovada no [Windows #48076199204](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48076199204) e no [controle #48076198907](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48076198907): duas batalhas nativas, seis ações, quatro transferências, entrega única e um relato a Hala. O recibo marca a Sparkling Stone como `memory_fixture`: não existia no catálogo compilado desse ensaio. 207 mapas-base preservados, nenhum save, sem ponte real ou instalação.

### AL01ao — ordem e recompensa da prova de Ilima em Verdant Cavern

O [contrato de fonte USUM #47504255876](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47504255876) fixa as duas versões Ultra e o MapID de referência 6032. A lógica de QA exige duas tocas, confronto com o recruta da Team Skull, toca final e Totem nessa ordem; valida espécie, forma e nível por versão, com aliado apenas no Totem. Derrota ou fuga preservam o estágio; resultados comuns, eventos fora de ordem e tentativas antigas não contam. A entrega simulada de Normalium Z é única e só após a vitória final com a interação correta. O teste não instala cavernas ou encontros, não abre a Rota 3, não compila nem entrega o item no motor. Continua sem escrita no registro e sem publicação. Próximo gate: conectar essa sequência a batalhas verificadas em cópia descartável do Game.exe.

AL01ao aprovada em [Actions #48080402343](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48080402343): 13 testes da suíte e, entre eles, os três testes dedicados a Verdant (titularidade do ID, versões e cadeia/refusas). Nenhuma execução de Ilima no Game.exe nessa rodada.

### AL01ap — primeira toca de Verdant em Game.exe, nas duas versões Ultra

Ensaio Windows descartável com controles de escopo, base original e perfis separados. Instancia somente uma Verdant neutra de QA com o ID de referência 6032; o deslocamento para ela é posicionamento explícito de ensaio. O intérprete de eventos e o combate selvagem do motor devem confirmar Yungoos forma 0 ou Rattata forma Alola, ambos nível 11, uma vitória por versão e recusa de início duplicado. A exceção de escala fica restrita à mesma instância de Pokémon, ator e cena de ensaio. Não abre rotas, não adiciona recompensa, não grava saves, não reserva IDs e não instala nem publica qualquer trecho. Não prova as demais tocas, Team Skull, aliado ou Totem.

[Windows #48088824866](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48088824866): os dois casos chegaram ao controle final, mas o verificador Python tentou indexar um `WindowsPath` como dicionário, interrompendo a checagem de hashes antes de gerar o recibo. Corrigida somente a composição do caminho; a comparação com o original continua obrigatória. Não marcar AL01ap aprovada sem nova execução verde.

AL01ap aprovada no [Windows #48094188180](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48094188180) e no [controle #48094188231](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48094188231): duas batalhas nativas, vitória sobre Yungoos forma 0 no Ultra Sun ou Rattata forma Alola no Ultra Moon, ambos nível 11; segunda interação recusada. 207 mapas originais preservados e zero saves. Terreno neutro, sem portas, prêmio ou instalação.

### AL01aq — duas tocas em ordem, na mesma sessão do motor

Cada toca tem uma identidade de evento diferente na mesma Verdant neutra. Nas duas versões, a segunda toca deve recusar antes da vitória na primeira, cada vitória precisa pertencer a uma batalha nativa separada, e repetir qualquer toca concluída não pode gerar outra batalha. Não prova derrota/revanche no motor, terreno, Team Skull, Totem ou prêmio. A transição entre as duas tocas é troca explícita de atores de ensaio; não é travessia espacial da caverna.

AL01aq aprovada no [Windows #48094713059](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48094713059) e no [controle #48094712934](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48094712934): quatro batalhas nativas, duas por versão; três recusas por versão (segunda toca antecipada e repetição das duas tocas). 207 mapas preservados, zero saves e sem prêmio ou abertura de rota.

### AL01ar — confronto da Team Skull após as duas tocas

Mantém as duas tocas e acrescenta o combate de treinador com Drowzee nível 11 nas duas versões. A classe visual do treinador e o ator são provisórios, não um recruta original. Duas interações antecipadas do recruta devem ser recusadas, antes de qualquer vitória e depois de apenas uma; repetir o confronto vencido não deve abrir outra batalha. O caso não prova a área física, toca final, Totem/aliado, derrota e revanche no motor, Normalium Z, saída ou campanha distribuída.

AL01ar aprovada no [Windows #48100536249](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48100536249) e no [controle #48100536296](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48100536296): seis batalhas nativas (duas tocas e batalha de treinador por versão), Drowzee nível 11 nas duas versões, doze recusas, 207 mapas preservados, zero saves, sem prêmio. A classe e o ator do recruta são provisórios.

### AL01as — toca final de Verdant depois da Team Skull

Acrescenta Gumshoos (Ultra Sun) ou Raticate de Alola (Ultra Moon), ambos nível 11, como uma batalha selvagem nativa distinta do recruta. Exige recusa antes da prova e após as duas tocas enquanto falta derrotar o recruta. Repetir a toca final vencida não deve iniciar nova luta. Sem Totem, aliado, Normalium Z, abertura de rota, prova de terreno, save ou publicação.

AL01as aprovada no [Windows #48106778126](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48106778126) e no [controle #48106778151](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48106778151): oito batalhas nativas e 18 recusas nas duas versões, com Gumshoos ou Raticate de Alola nível 11 na toca final. 207 mapas preservados, zero saves, sem Totem ou prêmio.

### AL01at — Totem e chegada nativa do aliado SOS

Usa as opções `totembattle` e `setsospokemon` do [plugin SOS fixado no Decades](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Plugins/%5BDBK_002%5D%20SOS%20Battles). Após a toca final, o teste exige Totem nível 12, ativação de uma aura de defesa no recorte de QA e chamada automática no fim do primeiro turno, sem inserir o aliado manualmente. Registra a chegada do aliado nível 10 com a forma da versão correta e a vitória sobre ambos. O jogador de QA usa um turno inofensivo e um golpe que atinge ambos; não fixa a dificuldade final, as artes ou a sequência de passos na caverna. Nenhum prêmio, save ou liberação de rota.

[Windows #48110414410](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48110414410) terminou por timeout no processo Ultra Sun; o controle de fonte passou. A saída anterior não revelou o último passo do motor, então o novo ensaio registra ator, abertura do combate, entrada SOS e comandos antes e depois da chamada, e inclui o final dos logs do perfil descartável em caso de falha. Aumentar o limite, simular vitória ou aceitar ausência do aliado não é correção; nenhum desses critérios foi alterado.

[Windows #48119701506](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48119701506) isolou o bloqueio: o aliado SOS entrou sozinho e o motor chegou à segunda seleção de golpe; não houve recibo de vitória. A interface do motor espera confirmação mesmo para golpes em todos os alvos. O ensaio agora confirma apenas a opção escolhida pelo próprio motor para o Swift no Totem, como já confirma os menus de ação. Nenhum aliado é injetado e a vitória ainda depende do resultado da batalha e da derrota dos dois adversários.

[Windows #48120975769](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48120975769) voltou a travar após a entrada SOS no Ultra Sun, sem chegar ao seletor de alvo instrumentado. Portanto a confirmação de alvo não explica sozinha a falha; a próxima execução registra os valores da aura/captura/aliado e qualquer exceção antes que uma janela modal do motor oculte o motivo. As quatro etapas anteriores continuam aprovadas; o Totem e o prêmio ainda não.

[Windows #48122395679](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48122395679) comprovou no Ultra Sun a aura, o bloqueio de fuga/captura, Yungoos nível 10 convocado pelo motor e a abertura do seletor Swift. A confirmação do alvo acontece dentro do bloco de seleção do golpe, antes de contar o comando corrente. A condição do teste agora reconhece esse ponto, mas continua restrita à batalha Totem, ao jogador, ao alvo de área e a um aliado já validado. A vitória não é presumida.

AL01at aprovada no [Windows #48127261292](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48127261292): dez batalhas nativas e 24 recusas nos dois perfis. Gumshoos/Raticate de Alola nível 12 chamaram Yungoos/Rattata de Alola nível 10; o jogador derrotou Totem e aliado em ambas as versões. 207 mapas preservados, zero saves, sem recompensa ou instalação.

### AL01au — Ilima entrega o Normalium Z compilado, sem duplicar

Exige o item real do catálogo, não cria uma definição em memória. Um ator provisório distinto deve recusar o prêmio antes da prova e após o recruta. Só a vitória contra Totem e aliado na mesma sessão autoriza a entrega de uma unidade; repetir a interação não altera o inventário. Compara todo o conteúdo da bolsa e preserva mapas, saves e portas da cópia de ensaio. Não instala a prova, não libera a Rota 3, não afirma persistência da entrega.

AL01au aprovada no [Windows #48128193106](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48128193106) e no [controle #48128193403](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48128193403): um Normalium Z compilado por versão após a vitória; a bolsa ficou idêntica nas duas recusas antecipadas e na repetição. Dez batalhas e zero saves. Ainda é Verdant neutra, sem abertura da Rota 3 ou instalação.

### AL01av — compor galeria e arena da Verdant com a paleta Caves de Kanto

Reaproveita só os componentes de fonte já conferidos na [galeria #47746587614](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746587614) e na [arena #47748921010](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47748921010). Alinha as duas entradas internas no único MapID de referência 6032; não reserva ID para a arena. O candidato deve preservar as três tocas e os marcos do recruta, Ilima e Totem, calcular o trajeto completo e a volta, confirmar que fechar a junção interrompe o acesso e manter toda borda e o acesso externo fechados. A auditoria verifica bytes, colisões e serialização na paleta original Caves sem ações nativas, eventos, warps, saves ou publicação.

AL01av aprovada no [Actions #48138232963](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48138232963) e no [controle #48138232914](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48138232914): galeria e arena compõem um candidato 44×58, com 2.552 células na paleta Caves de Kanto, 769 células secas e roteiro de 168 passos previsto pela geometria. Nenhuma porta externa, instalação ou execução no motor.

### AL01aw — caminhada no Verdant composto, ida e volta

Remonta exclusivamente a cópia de teste com o MapID de referência 6032, exigindo o mesmo SHA da geometria verificada e os bytes e máscaras da mesma paleta Caves no Kanto descartável. O Game.exe deve percorrer o roteiro físico dos 168 passos e cruzar a união galeria–arena nos dois sentidos, recusando caminhar contra a saída externa, a face da primeira toca e o pedestal. O teste mantém todos os eventos e warps fechados e não executa a prova nessa geometria; validação dos combates e da bolsa segue separada até integrar ambos os recortes.

[Windows #48140820601](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48140820601) falhou antes de abrir o motor: faltava incluir `qa/mapid_lab` para a biblioteca de montagem da cópia. O pacote existe no ramo e já é usado pelos outros ensaios Windows. Corrigido só o caminho de importação; a composição, as verificações de colisão e os passos esperados permanecem iguais.

AL01aw aprovada no [Windows #48149936283](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48149936283): 168 passos nativos no mapa composto, duas travessias na junção interna, três bloqueios e zero warps ou saves. 385 mapas-base preservados após montar a cópia de QA. O percurso ainda não tinha os atores da prova.

### AL01ax — caminhar até os atores e executar a prova no mesmo mapa

Posiciona os atores provisórios da prova nos marcos do Verdant 6032 já validado, preserva o trajeto sem reposicionar o jogador entre encontros e mantém a entrada externa selada. Executa duas tocas, recruta, toca final, Totem com SOS e entrega única de Normalium Z após regressar a Ilima. O ensaio deve percorrer 174 passos (168 do trajeto principal mais os seis de entrega e retorno), validar as cinco recusas de repetição dos combates e as duas da recompensa (antes e depois de receber) nas duas versões. Os atores continuam neutros, sem persistência ou publicação; não prova Rota 2/3, acesso a Hala ou derrota/revanche no motor.

AL01ax aprovada no [Windows #48150983625](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48150983625), no [controle #48150983689](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48150983689) e no [reteste de caminhada #48150983710](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48150983710). Cada versão percorreu **174 passos**, cinco batalhas, um SOS e um Normalium Z compilado na mesma sessão, com cinco recusas de combate e duas de entrega. Nenhum save ou warp. 385 mapas-base preservados. Os atores eram provisórios e os acessos externos continuaram fechados.

### AL01ay — duas transferências isoladas entre Rota 2 e Verdant

Monta só na cópia de QA o [recesso selado da Rota 2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47747892910) e a Verdant composta, usando as duas paletas originais de Kanto correspondentes. O protagonista precisa caminhar até o limite da Rota 3 e confirmar que ele continua bloqueado; depois chega à entrada da caverna. Um evento temporário de ação em cada face deve executar a transferência nativa e permitir ida e volta. As faces continuam sólidas à caminhada; não é saída livre nem ativação de campanha. Não usa batalhas ou prêmio nesse ensaio e não abre Rota 3, outros caminhos, saves ou slots.

AL01ay aprovada no [Windows #48152632176](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48152632176) e no [controle #48152632135](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48152632135): 116 passos na Rota 2, seis em Verdant, duas transferências nativas por ação, três bloqueios sólidos, nenhum save. A Rota 3 não foi montada e seu limite permaneceu fechado. 385 mapas-base preservados.

### AL01az — concluir a prova e voltar à Rota 2 com o cristal

Junta os recortes já provados. Nas duas versões Ultra, caminha pela Rota 2, testa seu limite fechado para a Rota 3, entra em Verdant por evento temporário, percorre os cinco encontros no terreno composto, recebe um Normalium Z na bolsa e volta fisicamente à Rota 2 com o cristal. Não cria slots ou MapIDs, não monta Rota 3, não promete uma campanha distribuída e não substitui a validação posterior de derrota e persistência.

AL01az aprovada no [Windows #48162065383](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48162065383) e no [controle #48162065597](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48162065597): por versão, 116 passos na Rota 2 e 174 em Verdant, duas transferências nativas, cinco batalhas e um Normalium Z mantido no retorno. 385 mapas-base preservados, zero saves, Rota 3 fechada.

### AL01ba — acesso de QA à Rota 3 condicionado à vitória de Verdant

Usa o limite norte distinto da entrada de Verdant. A passagem deve recusar antes da prova mesmo com a Rota 3 montada em QA e recusar um recibo estranho mesmo após o jogador receber o cristal. Só a mesma sessão que venceu a prova, recebeu o prêmio e voltou fisicamente ao posto pode criar a ação temporária para a Rota 3. Verifica a chegada e os oito primeiros passos até a bifurcação. O ensaio não instala o acesso na campanha, não abre Meadow, não inicia Hala, não faz retorno da Rota 3 nem grava save.

AL01ba aprovada no [Windows #48165448875](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48165448875) e [controle #48165449045](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48165449045). Por versão: 82 passos em Rota 2, 174 em Verdant, cinco batalhas, oito passos em Rota 3, três transferências por ação, três bloqueios sólidos e duas recusas da permissão de Rota 3. Um Normalium Z por variante, zero saves e 385 mapas-base preservados.

### AL01bb — bifurcação da Rota 3 até Meadow e Seaward, com retorno

Fatia de geometria nativa ainda sem cena. O início descartável é a mesma bifurcação alcançada por AL01ba em (6012, 9, 14). A partir daí, a sonda percorre o flanco norte, conecta-se aos quatro eventos nativos de ida e volta certificados pelo [ensaio histórico](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47643380939) em 6012/6036/6037 e percorre o caminho inverso até a bifurcação. O teste mantém o acesso externo à Rota 2, a ponte e o nível inferior da caverna fechados. A prova não repete Verdant na mesma sessão, não instala mapas nem altera saves. Próximo: colocar o reencontro com Lillie/Nebby em Meadow e confirmar o retorno elegível a Hala, sem confundir com o resgate de Mahalo. Métrica: 1/10 fases fechadas (AL00), AL01 em curso.

AL01bb aprovada no [Windows #48174263307](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48174263307) e [controle #48174263292](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48174263292). Foram 104 passos de Rota 3, 82 de Meadow, quatro passagens por ação, quatro bloqueios e retorno em (6012, 9, 14). 385 mapas preservados, nenhuma publicação ou gravação de save.

### AL01bc — contato Recon no interior de Seaward

Mantém o percurso AL01bb e acrescenta a caminhada física da entrada de Seaward até o ponto Recon e de volta. Prova a ação nativa em dois papéis em cada variante atribuída pelo material histórico ([posicionamento #47745503581](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47745503581)): Dulse/Zossie e Soliera/Phyco. São atores neutros temporários; o ensaio não troca a edição real do jogo entre as duas sondagens na mesma cópia, não inicia a batalha, não emite recibo de história, não usa prêmio e não ativa reencontro/retorno a Hala. Próximo: duelo nativo Furfrou (inclusive derrota/repetição) e só depois o reencontro condicionado em Meadow.

AL01bc aprovada no [Windows #48175052135](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48175052135) e [controle #48175052064](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48175052064): 58 passos internos, quatro ações Recon nativas, duas recusas de direção, quatro transferências e zero saves; 385 mapas-base preservados.

### AL01bd — Furfrou dos Recon em batalha real, derrota e revanche

O candidato acrescenta batalha de treinador nativa em Seaward. Com os contatos de AL01bc, exige Furfrou nível 13, Fur Coat, quatro movimentos de fonte verificada e gênero correspondente a cada dupla. A sonda exige derrota primeiro, vitória na revanche e recusa uma repetição após a vitória. O tipo Gentleman é substituto e o tratamento mantém os dois recortes na mesma cópia descartável; não ativa treinadores na campanha distribuída, não libera Lillie/Nebby, não dá prêmios e não grava saves. A prova depende dos marcadores do Windows para ser contada como aprovada.

Primeira execução AL01bd ([Windows #48184518497](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48184518497)): as rotinas nativas chegaram ao fim da cadeia, mas a rodada falhou no comparador final do arquivo PBS da cópia descartável. O compilador regravou o arquivo; a nova rodada separa a prova de que só quatro registros foram substituídos antes da compilação da prova de que os quatro movimentos realmente carregaram seus efeitos corretos no motor. Os dois hashes são registrados, sem confundir igualdade de arquivo com igualdade de comportamento. Ainda não conta como aprovada.

AL01bd aprovada no [Windows #48187731961](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48187731961): duas derrotas e duas vitórias nativas, recusa por variante após concluir, quatro movimentos confirmados no motor, retorno pelo corredor e nenhum save. O motor regravou o PBS descartável; os hashes são evidencia de entrada e saída, não critério de igualdade.

### AL01be — reencontro no Prado após vitória e retorno físico

O candidato liga um testemunho exclusivo de sessão, emitido após a revanche Recon nativa em cada variante, ao evento de ação de Lillie com Nebby presente no Prado (6036). Antes de Seaward, o mesmo contato deve recusar. Depois da travessia nativa de volta, deve recusar a cópia forjada e segunda interação de cada variante, registrar só um reencontro por testemunho e voltar à bifurcação da Rota 3. A arte neutra não é definitiva. Não altera bolsa, bandeiras, saves, progressão distribuída ou requisito de Hala. Próximo: retorno a Iki pela ligação R03–R01, com Hau/Kukui quando as fontes e a conexão permitirem.

AL01be aprovada no [Windows #48192967523](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48192967523): duas admissões no reencontro, uma recusa prematura, duas falsificações recusadas, duas duplicatas recusadas, duas recusas por direção e retorno à bifurcação. Sem saves, sem retorno nativo a Iki e sem integração distribuída.

### AL01bf — Hau da Rota 3, depois de Lillie e Nebby

O candidato usa o Hau distinto da Rota 3, depois de voltar do Prado. Partes de referência ([Serebii](https://www.serebii.net/ultrasunultramoon/hau.shtml) e [Gamer Guides](https://www.gamerguides.com/pokemon-ultra-sun-moon/guide/walkthrough/melemele-island/route-3-south/)): inicial adversário fraco ao inicial escolhido (nível 13, Sitrus Berry), Noibat 11 e Pikachu 12; o cenário não usa o Hau inicial ou do festival. A matriz cobre em fonte Rowlet→Popplio, Litten→Rowlet e Popplio→Litten; dois recortes em motor planejados para esta rodada (os dois testemunhos efetivos de AL01be). Os iniciais do jogador são preparados no QA, não vindos de uma jornada integral. A sonda deve negar contato precoce, testemunho copiado e repetição. Ainda não prova derrota/revanche de Hau, terceiro recorte nativo, golpes exatos, Kukui, ponte sul, Rota 1 ou Iki. Próximo passo: completar recortes ausentes e validar a saída sul antes de Hala.

Primeira execução de AL01bf ([Windows #48193977844](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48193977844)): falhou na espera da Ação de Hau apesar de manter a coordenada correta. A confirmação de batalha pode ocupar a atualização do mapa por mais tempo que os 12 s do observador de caminhada. A nova rodada usa uma janela específica para a batalha e exibe seu início/fim ou exceção, sem relaxar os controles de colisão, contato, vitórias ou saves.

AL01bf aprovada no [Windows #48197060251](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48197060251) e [controle #48197060307](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48197060307): duas batalhas nativas distintas de Hau na Rota 3 (Rowlet→Popplio; Litten→Rowlet), vitória após o reencontro, 5 recusas (precoce, copiada e repetida), 385 mapas-base e nenhum save. Popplio→Litten segue em fonte e ainda requer prova no motor.

### AL01bg — convite de Kukui e percurso pelo flanco sul da Rota 3

Acrescenta uma Ação física de Kukui em R03, com ator neutro. A interação só deve gerar um convite de QA para Iki depois do duelo de Hau, sem alterar bolso, bandeiras ou destinos. A sonda deve recusar contato precoce, recibo clonado e repetição, e caminhar da bifurcação (9,14) pelo flanco sul existente (19,22) até a junção (32,14), sem abrir a ponte, Rota 1 ou Iki. O convite é um recibo de QA e não conteúdo distribuído. Próximo: comprovar a boca sul e o lado R01 com a paleta Kanto, antes de ligar o caminho realmente a Iki.

AL01bg aprovada no [Windows #48202934769](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48202934769) e [controle #48202934732](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48202934732): dois convites descartáveis, cinco recusas, 39 passos no flanco sul e chegada à junção da Rota 3. Ponte e Iki continuam fechados. 385 mapas-base preservados e zero saves.

### AL01bh — geometria e transferências destacadas da saída sul para a Rota 1

Compara a Rota 3 do candidato com a Rota 1 composta. Reserva zero IDs: a boca sul existente (35,27) usa uma chegada provisória separada no platô norte da Rota 1 (16,1), a nove passos da boca já existente de Iki. Não reutiliza a porta de casa/arredores, não mexe no portão de Iki e não usa a ponte de tábuas de Mahalo. O ensaio de fonte deve provar os caminhos em terreno fechado e serializar apenas dois eventos recíprocos de Ação em mapas exclusivamente destacados; colisão e todos os demais detalhes ficam intactos. Não prova a travessia no motor ou acesso de campanha. Próximo: autenticar as paletas da montagem, atravessar a ponte no Windows e só depois juntar com Iki e Hala.

AL01bh aprovada em [Actions #48206650587](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48206650587). Prova de fonte: 16 passos candidatos no lado de Rota 3, nove no platô de Rota 1, dois eventos em bytes destacados e nenhuma mudança de terreno, dono ou mapa instalado.

### AL01bi — travessia nativa isolada da ponte sul, ida e volta

A prova usa os dois mapas e a paleta externa Kanto autenticada, na cópia descartável do motor. Parte da junção após o flanco sul, caminha até a face, testa suas colisões, cruza só com Ação, vai até a boca fechada de Iki (sem montar a cidade), refaz o caminho e cruza de volta até a mesma junção. Não repete Kukui nesta cópia e não abre o retorno na campanha. Só depois de aprovar este motor será elegível compor Kukui → ponte → Iki.

AL01bi aprovada no [Windows #48206869730](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48206869730): 50 passos, duas passagens nativas, três bloqueios, 385 mapas-base intactos e zero saves. Iki permaneceu fechado.

### AL01bj — ponte sul até a praça de Iki, ida e volta em uma sessão descartável

Acrescenta o mapa autoral de Iki (6000) com a paleta externa Kanto autenticada. A entrada deve aceitar só o testemunho daquela travessia de ponte e recusar cópia estranha e repetição. O jogador anda da chegada sul até a praça, retorna pelo mesmo caminho e volta pela ponte até a junção da Rota 3. Mahalo não abre; não há duelo, emblema, cristal, Tauros ou publicação. Esse recibo ainda não foi ligado ao convite emitido no ensaio de Kukui.

AL01bj aprovada no [Windows #48210945037](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48210945037): ida e volta da praça, 82 passos, quatro transferências reais, quatro bloqueios, duas recusas e nenhum save. 385 mapas-base preservados; Kukui ainda não foi repetido nessa sessão.

### AL01bk — continuidade de Meadow, Hau e Kukui até Iki na mesma sessão

Monta os cinco mapas somente na cópia do runner. Encadeia as provas nativas Recon, Meadow, Hau e Kukui com a caminhada sul, a ponte e a ida até a praça de Iki. O convite próprio da sessão deve aceitar só uma travessia de saída e recusar cópia e repetição. As quatro transferências adicionais são por Ação temporária, e o retorno conserva posição, mapas e bolsa. Por passar os 300 passos, somente o callback verificado de autosave por passo fica suspenso nessa cópia e é restaurado; a proteção contra gravações inesperadas segue ativa. Ainda não prova persistência normal, Hala, Tauros, integração ao início de Verdant ou publicação de campanha.

AL01bk aprovada no [Windows #48211886935](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48211886935) e [controle #48211886873](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48211886873): 371 passos, oito transferências nativas no total, cinco mapas na cópia, 385 mapas-base intactos e nenhum save. O autosave por passos ficou suspenso apenas nessa sonda; persistência normal continua pendente.

### AL01bl — Hala, derrota e revanche; Fightinium Z único

O candidato usa a chegada física a Iki e o reencontro de Meadow verificados em AL01bk. O estado de Verdant falta por padrão (o contato deve negar) e é representado explicitamente por um testemunho descartável em memória; a Rota 2/Verdant não foi jogada nessa mesma sessão. Hala deve recusar testemunho copiado, permitir revanche após derrota, dar um Fightinium Z compilado só na vitória e negar repetição, sem alterar os demais efeitos de progressão. Usa Gentleman de Kanto como provisório. Não concede carimbo, Ride Pager/Tauros ou TM54, não faz publicação.

AL01bl aprovada no [Windows #48215837251](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48215837251) e [controle #48215837343](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48215837343): derrota e revanche nativas, um Fightinium Z compilado, três recusas e nenhum save. O testemunho de Verdant usado aqui é simulado.

### AL01bm — carimbo, Ride Pager e registro de Tauros após Hala

O Ride Pager é um item-chave novo de QA, compilado apenas no PBS descartável e verificado na bolsa do motor. Carimbo de Melemele e registro de Tauros Charge são estados distintos da sessão, emitidos uma vez após a vitória nativa, sem mascarar o emblema de outra região. A derrota e o contato precoce não os concedem; a segunda solicitação não duplica. Ainda não monta Tauros, não quebra rochas e não entrega TM54 (separado, de Kukui). O runtime de campanha e a persistência continuam sem validação, e o requisito Verdant segue simulado.

AL01bm aprovada no [Windows #48222491072](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48222491072): um carimbo Melemele em sessão, um Ride Pager compilado na bolsa, um registro de Tauros Charge, nenhum save. O motor não montou Tauros nessa rodada.

### AL01bn — Ride Pager e colisão de Tauros Charge em QA

Acrescenta o uso de campo pelo despachante nativo de itens em Iki. O registro de Hala deve permitir montar/desmontar no estado descartável, sem ativar bicicleta. Um obstáculo neutro de teste deve bloquear passo a pé e só montado, e ceder depois do comando de carga autorizado pelo recibo real da sessão. A Ação deve abrir exatamente esse lugar e deixar o bloqueio adjacente intacto. Sem arte de montaria, interface definitiva, rocha canônica alterada, save, efeito permanente, acesso a Akala ou publicação. Verdant ainda foi simulado; depois é preciso juntar o pré-requisito real e provar persistência.

AL01bn aprovada no [Windows #48226468692](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48226468692) e [controle #48226468696](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48226468696): Ride Pager nativo, monta e desmonta em QA, uma colisão liberada exclusivamente por carga e controle adjacente preservado. Sem arte de montaria, save ou publicação.

### AL01bo — Verdant real até o Prado na mesma sessão

Retoma o corredor Rota 2 → Verdant → Rota 3 aprovado em AL01ba e estende sua mesma sessão até a entrada de Meadow (6036). A prova exige o Totem e aliado SOS vencidos, Normalium Z nativo, a travessia da Rota 3 e o passo a passo pelo flanco norte até o acesso do Prado. O acesso temporário deve recusar recibo falso e aceitar só o resultado do mesmo duelo/prova. Conserva equipe, bolsa e colisões. O autosave por passos fica suspenso apenas na extensão descartável. Não abre Seaward nem substitui ainda o pré-requisito simulado de Hala; o próximo passo depende de encadear o resultado real ao restante de AL01bk–bn.

AL01bo aprovada no [Windows #48230071976](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48230071976) e [controle #48230071833](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48230071833): vitória real em Verdant, Normalium Z mantido e travessia para Meadow nas duas versões Ultra, com recibo falso recusado. Nenhum save.

### AL01bp — Verdant real, Recon e retorno a Meadow em uma só sessão

Prossegue sem recriar o jogador após Verdant. A sonda deve caminhar do Prado a Seaward, encontrar Dulse ou Soliera conforme a edição, perder e vencer a revanche real do Furfrou e recusar repetição. Volta ao mesmo ponto de Meadow, mantendo o inicial e a bolsa de antes da caverna. As duas travessias dessa extensão são Ações temporárias; não abre o nível inferior da caverna, não joga Hala nessa rodada e não publica. O testemunho combinado prepara a retirada do Verdant simulado da prova de Hala.

AL01bp aprovada no [Windows #48234038502](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48234038502), com [regressão de casa #48234038554](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48234038554): em cada Ultra, Verdant real, duas lutas de Recon e retorno ao Prado, com 82 passos no Prado e 58 em Seaward, mesmos inicial e Normalium Z, zero saves.

### AL01bq — Verdant real até Hala e Tauros, na mesma sessão

A prova deve retomar o resultado nativo de AL01bp ainda no mesmo cenário, sem segundo início ou teleporte após chegar ao Prado. Lillie e Nebby, Hau da Rota 3 e o convite de Kukui devem levar fisicamente à ponte, à Rota 1 e à praça de Iki. Hala deve consumir o resultado que de fato venceu Verdant, não o testemunho simulado de AL01bl. O teste planejado inclui derrota e revanche, ambos cristais, Ride Pager e a rocha provisória de Tauros. Continua excluindo autosave normal, liberação de Akala, montagem em campanha distribuída e os trechos iniciais ainda não encadeados.

Primeira execução AL01bq ([Windows #48237688886](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48237688886)): Verdant e Recon chegaram ao Prado, mas a sonda do reencontro exigiu os IDs do piloto independente. As portas da sessão unificada são temporárias e devem estar ausentes nesse ponto. Corrigida a seleção da lista por modo, preservando a lista original no piloto antigo e a exigência de lista vazia na sessão real. O conflito também foi corrigido na ação de Hau na Rota 3. [Regressão de Tauros #48237688876](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48237688876) e [controle #48237688883](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48237688883) passaram.

A reexecução [Windows #48241593820](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48241593820) chegou a Iki em Ultra Sun e passou pelas verificações de Hala, mas o executor unificado não passou a variável de identificação exigida pelo comprovante da sonda da Rota 3. Isso interrompeu a extensão antes de Ride Pager/Tauros e da segunda edição. O executor de QA agora passa o mesmo identificador recém-gerado para ambas as sondas, sem mudar os critérios. [Escopo #48241593731](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48241593731) e [regressão #48241593801](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48241593801) passaram; AL01bq ainda precisa da nova execução integral.

AL01bq aprovada no [Windows #48245347328](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48245347328) e [controle #48245347346](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48245347346), em `c6cddf668236803d36d301cada643f31221fb283`. Ultra Sun e Ultra Moon reproduziram 20 batalhas nativas no total (10 por versão), incluindo derrota e revanche contra Recon e Hala. A sessão reteve o inicial e entregou o Normalium Z, o Fightinium Z e o Ride Pager; Tauros removeu apenas a colisão provisória. Os 385 mapas de base foram preservados e nenhum save foi escrito. Não fecha Melemele nem libera Akala.

### AL01br — SaveData descartável e reabertura em processo novo

Depois do percurso e das verificações sem save, a sonda prepara um registro versionado da jornada e salva no File A do perfil descartável. A segunda execução do Game.exe deve reabrir o mesmo arquivo em Iki e verificar dono/edição, inicial, progresso de Verdant, carimbo Melemele, registro Tauros e uma unidade de cada prêmio. Deve preservar os bytes do arquivo. Não valida autosave por passos, reativação das ações fora do QA, integração distribuída nem o encadeamento inicial da casa à Escola; nenhuma alteração em saves pessoais.

O [Windows #48249820174](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48249820174) gravou e verificou um File A válido em Ultra Sun. O segundo Game.exe abriu, mas a verificação parou **antes de carregar** o slot: o Ruby embutido não define `Digest::SHA256`. A sonda agora compara os bytes com `File.binread`; o Python mantém seu SHA-256 antes e depois do processo de reabertura. [Controle #48249820349](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48249820349) aprovado. Ainda sem comprovante de recarga.

AL01br aprovada no [Windows #48253668742](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48253668742) e no [controle #48253668874](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48253668874), commit `c3c7267109af4e54ad97b3175a4be2cc864832f1`. Os dois processos novos reabriram o File A de sua edição em Iki, sem modificar o arquivo nem duplicar prêmios. Comprovados o inicial, o progresso de Verdant, o carimbo Melemele, o registro de Tauros, os dois cristais e o Ride Pager. Não valida acionamento automático.

### AL01bs — limite do autosave nativo por passos

Depois de concluir Verdant e Hala, a prova mantém o callback original do jogo na cópia Windows e começa com o contador preparado em 298. O passo 299 não pode escrever; o passo 300 deve gravar só `Auto 1` com progresso e prêmios e zerar o contador. Mais dois passos não podem duplicar nem reescrever o arquivo. Novo Game.exe deve reabrir esse autosave sem tocar nos bytes. É uma prova do limite, não uma afirmação de ter caminhado 300 passos seguidos com autosave ligado; não verifica a rotação dos três slots. Nada é instalado ou distribuído.

AL01bs aprovada no [Windows #48258404501](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48258404501) e no [controle #48258404506](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48258404506), commit `7bf6b491afc82220c1c9ac7b3709357766d35017`. Nas duas edições, partindo do contador 298, o passo 299 não gravou e o passo 300 gravou somente Auto 1. Dois passos adicionais não regravaram, e o novo Game.exe reabriu o autosave em Iki com o inicial, os prêmios e o progresso intactos. Não prova 300 passos completos nem a rotação dos slots.

### AL01bt — começar no quarto, escolher o inicial e voltar caminhando

Combina a geometria destacada de AL01f e o evento de AL01g. A prova parte do hook nativo de novo jogo no quarto 6027, segue pela única saída, cruza a porta até a Rota 1 (6010) pelo toque e chega ao ator do inicial sem `moveto` nem `setup` depois do spawn. Para Rowlet, Litten e Popplio em sessões separadas, deve aceitar cancelamento e uma escolha, recusar repetição e voltar ao quarto com o mesmo Pokémon, sem saves. O piloto de ida e volta anterior é preservado como controle. O ator é temporário de QA; não ativa Iki, Mahalo, Escola, Akala ou publicação.

AL01bt aprovada no [Windows #48262853957](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48262853957) e no [controle #48262854005](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48262854005), commit `43de858266a64721348f6adc49d16935a0b5c678`. Rowlet, Litten e Popplio passaram em sessões separadas, com 84 passos e duas ações nativas de travessia por sessão, cancelamento, uma concessão, repetição recusada e volta ao quarto com o mesmo Pokémon. Os 385 mapas-base foram preservados, sem saves ou publicação.

### AL01bu — primeiro Hau sem interromper o início físico

Prova a casa, a escolha na Rota 1 e a caminhada até o primeiro Hau (não o festival de Iki) no mesmo processo. Liga a batalha ao comprovante do Pokémon escolhido na própria estrada, usando as artes de Hau e o tipo de treinador autenticados. Seis casos: os três iniciais com vitória ou derrota reconhecida pelo motor, recusa inicial sem efeito e nova tentativa após conclusão recusada. A prova ajusta a força do jogador apenas para provocar os dois resultados; não é teste de balanceamento. Volta à casa sem save e com Iki ainda fechado. Mahalo, escola, conexão até Verdant e campanha distribuída ainda não são cobertas.

O [Windows #48268001697](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48268001697) parou antes de abrir o mapa: a variável do diretório FRLG foi sobrescrita pelos bytes temporários do ajuste de escala de Hau. Corrigido para manter as duas origens separadas, sem alterar a paleta ou o combate. [Controle #48268001698](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48268001698) e [regressão isolada de Hau #48268001707](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48268001707) passaram. A prova conjunta segue pendente.

AL01bu aprovada no [Windows #48272823753](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48272823753), commit `1ade7624e14864f4af6d376f63a77bf8f07e4dc0`. Os três iniciais passaram com vitória e derrota reais do primeiro Hau (seis casos, 120 passos e duas travessias por caso). Em todas as sessões a mesma party voltou ao quarto, sem salvar e sem abrir Iki. Controle e regressão de Hau na rodada anterior, vinculados acima.

### AL01bv — da casa a Iki e à trilha de Mahalo no mesmo percurso

Acrescenta os exteriores autorais de Iki (6000) e Mahalo (6028) com a paleta Outside de Kanto auditada. A porta para Iki é testada sem evento antes da luta, e só a prova nativa da mesma sessão é candidata a abri-la. Os seis casos caminham até o norte de Iki e voltam; os três casos de vitória estendem o ensaio pelas duas escadas de Mahalo, até a borda fechada da Plank Bridge e de volta ao quarto. Os casos de derrota neste recorte só testam Iki; isso não define uma regra de acesso a Mahalo na campanha. Ponte, resgate, festival, escola, instalação e saves ficam fora da rodada.

O [Windows #48278417587](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48278417587) parou ao preparar Mahalo, antes da prova nativa: o módulo fixado de Mahalo herdou o diretório de um módulo Iki já carregado de outra revisão. A preparação agora carrega o par de módulos da revisão fixada e restaura o módulo anterior ao terminar. Nenhum mapa ou paleta mudou. [Controle #48278417495](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48278417495) e [regressão de Hau #48278417386](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48278417386) passaram.

AL01bv aprovada no [Windows #48283197593](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48283197593) e [controle #48283197543](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48283197543), commit `53fa1c84719476667812ba897e7bf3000f2e05a6`: os seis casos chegaram ao norte de Iki no motor; os três casos de vitória percorreram mais 88 passos pelas duas escadas e alcançaram o acesso fechado da ponte em Mahalo, com ida e volta. Nenhum save ou publicação.

### AL01bw — encontro provisório de Nebby após caminhar até Mahalo

Leva a prova antes isolada de Spearow, tremores, proteção, queda e resgate ao patamar autoral de Lillie (11,14) do próprio 6028, no mesmo processo que começou em casa. Os três casos de vitória do primeiro Hau devem usar o resultado daquela mesma batalha, manter o inicial, entregar exatamente uma Sparkling Stone e relatar a Hala ao voltar a Iki. Os três controles que terminam o trecho em Iki não devem produzir esse recibo. A ponte continua sem MapID e fechada. A parte visual usa atores provisórios só no QA, e a Sparkling Stone pode ser temporária em memória; isso não publica o resgate original nem valida gravação do item. Escola e Verdant continuam separados.

O [Windows #48288654088](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48288654088) chegou à trilha no primeiro caso, mas a divisão do itinerário parava na escada (10,16), antes do patamar de Lillie (11,14). Corrigido para dividir pelo ponto nomeado no mapa e verificar os destinos dos dois trechos. [Controle #48288654107](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48288654107), [regressão de Hau #48288654126](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48288654126) e [regressão isolada de Nebby #48288654238](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48288654238) passaram. Ainda sem aprovação da prova combinada.

AL01bw aprovada no [Windows #48293415980](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48293415980), commit `4e8715d9e9fc981ed5daab74eaaa69d85b29043f`. Nos três casos de vitória de Hau a sessão do quarto chegou ao patamar de Lillie, venceu Spearow, executou as seis ações da sequência, entregou uma pedra e voltou a Iki para um relato único. Três controles ficaram em Iki e não produziram esse recibo. O cenário usa o patamar provisório fora da ponte fechada, sem publicação ou alteração do catálogo de itens.

### AL01bx — contrato do festival, sem redesenhar o terreno

Enquanto as referências visuais da Rota 1 não chegam, este recorte independente não altera nenhum mapa. Separa o Hau do festival do primeiro combate na Rota 1 e do Hau da Rota 3. O contrato recebe o relato já autenticado, confere o empréstimo único da Sparkling Stone por Hala, exige a batalha correta com Pichu nível 6 e o inicial correspondente nível 7, e define a concessão única do Z-Power Ring após a vitória observada. Uma derrota é registrada à parte sem aplicar a regra de vitória; não é uma afirmação sobre o comportamento da história original após perder. Ainda é fonte, sem horário, mapa, ator, item compilado ou combate instalado. Referências: [captura de jogo do festival USUM](https://www.youtube.com/watch?v=VVTano7HByI) e [tabela de equipes e ordem](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_2#Iki_Town_Festival).
