# Alola — integração dos mapas principais e conteúdo USUM (v01)

As referências visualmente aprovadas são prioritárias: **17 rotas, 61 exteriores e 26 conjuntos internos**, listados no catálogo de integração. São 104 entradas visuais, não 104 arquivos de mapa jogável. Setores só podem ser ligados ao dono correto depois de verificar as coordenadas no motor, as travas e a recuperação de save. Sete entradas internas ainda não têm MapID próprio confirmado: manter sem ID até revisar donos e registros, sem improvisar números. Áreas opcionais não viram requisitos da Liga só por terem arte principal.

## Etapa inicial: Casa → Rota 1A/1B (Map6027 e Map6010)

Em uma fonte Kanto auditada e numa montagem descartável:

- A casa usa as três camadas exatas da v01 aprovada, preservando o MapID, o tamanho 22×16 e a ida e volta pela porta já existente entre (11,14) e (42,36). O novo spawn proposto (17,4) é só para começo de campanha; entrada regional e migração de saves não são alteradas.
- A candidata inclui Mãe e Meowth, livro de regras e bolsa/chapéu. Os sprites são da fonte Kanto auditada, e o da Mãe é provisório. Não há encontro selvagem dentro da casa.
- A Rota 1 mantém os eventos já serializados de inicial e primeiro Hau. A Poção e o Antiparalítico usam a API nativa de item: a página vazia é condicional à aceitação pelo inventário, sem gravar estado global compartilhado.
- Foram montados dois `.rxdata` descartáveis em fonte, com round-trip Marshal e prova estática das posições e do contrato da porta. **Isso não é teste no Game.exe**, não valida a execução dos scripts de evento e não altera campanha/instalador.
- [Windows #48760467542](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48760467542) comprovou no Game.exe 15 passos do quarto até a porta, dois sentidos de travessia, quatro eventos internos, os dois pickups montados e 385 mapas de base preservados. Nenhum save foi escrito. Não exercitou a coleta ou uma batalha selvagem.
- A segunda prova Windows executa a mesma abertura e testa a aceitação de ambos os itens pela ação do motor. Para o caso de bolsa cheia, limita apenas um bolso descartável e o enche pela API real. Um segundo processo reabre o File A descartável e confere as quantidades e os switches sem reescrever o save. O censo do capim do Map6010 serve para encaixar as zonas de encontro sem alterar a arte. [O Windows #48770379315](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48770379315) aprovou as duas coletas, bolsa cheia e reabertura.
- O arquivo de encontros USUM separa seis zonas: primeiras gramas do leste, mirante, caminho oeste e Iki, faixa de Tauros, Arredores e água. Dia/noite, Rattata de Alola e faixas de nível são preservados. Há 1.200 rolagens exercitadas em fonte. O CSV do Windows registra 169 tiles de grama e bate com a matriz compilada. A próxima rodada de QA liga 78 dessas posições ao sorteio nativo: zona oeste perto de Iki e Arredores. A área leste, o mirante, Tauros e Surf continuam sem encontro ativo até confirmar suas posições e acessos. Sorteio e geração respeitam contratos distintos: a tabela mantém os níveis-base USUM, o Pokémon gerado mantém a regra original de BlueCampaign. [Windows #48778998563](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48778998563) confirmou seleção/forma de 960 Pokémon e as duas regras de nível. A prova seguinte verifica passos físicos e uma captura nativa com Quick Ball consumível de teste, no primeiro turno. A Master Ball da base Decades é reutilizável por definição da fonte; por isso não serve para provar consumo. Nenhuma bola de teste é concedida na campanha e não se altera a progressão.
- A cena de primeiro Grubbin e o primeiro inicial não são entradas aleatórias. O prólogo completo de mãe/bolsa, a confirmação nativa de pickup, os treinadores de caminho e o tutorial de captura ainda têm provas pendentes. O evento de porta de QA não foi reescrito para impor a nova regra antes da prova do fluxo e da compatibilidade.

## Sequência para montar o restante

O arquivo `story_outline.json` registra os 11 blocos em ordem do detonado: Casa/Rota 1, Iki/Mahalo, escola/Hau’oli, Ilima/Hala, provas de Akala, Olivia, Hokulani, Acerola/Po Town, Aether, Poni/Necrozma e Mina/Liga. Ele separa NPCs, recompensas, travas, batalhas roteirizadas e encontros aleatórios; não inventa novos serviços ou eventos em casas opcionais.

1. Provar Map6027/6010 em Windows descartável: sprites, acesso ao quarto, ida e volta, itens com bolsa cheia e após save/reabertura. Comparar dados antes e depois, sem mexer nos mapas de outras regiões.
2. Vincular a classificação de zonas ao terreno da Rota 1A/1B e testar encontros naturais no motor, sem usar uma tabela única para o Map6010.
3. Reaplicar os papéis e contratos já existentes para Iki/Mahalo/Escola e avançar por arcos. Em escolas, ruínas, Megamart, cânion, Aether e Liga, a geometria aprovada não autoriza portas extras. Só abrir o interior quando houver dono, coordenadas e evento de retorno verificados.
4. Antes de qualquer instalação, medir save/reload/rollback na base de destino atual, Windows e Android. Não alterar main, instaladores ou saves pessoais neste ramo.

[Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon) · [Encontros da Rota 1 USUM](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_1#Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon).

### Iki e Mahalo (segunda etapa, QA)

- [Windows #48788387072](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48788387072) confirmou a captura em campo: Caterpie nível 2, Quick Ball consumida, decisão 4 e captura registrada na equipe, sem encontros antes do inicial ou em caminho seco. A bola só existe no perfil de teste; não é recompensa.
- Candidatos novos: Iki 6000 (40×38) e Mahalo 6028 (55×39), arte v01 aprovada e verificada por hash. A entrada de Iki em 6010 usa evento 4 sem sobrepor Hau, inicial ou itens. Há seis passagens: Rota 1 ↔ Iki, Iki ↔ Mahalo, trilha ↔ ponte. Ruins 6029 não é montado. A fonte confirma 288 passos e seis destinos; a passagem no Game.exe ainda precisa passar no workflow.
- O teste reutiliza a validação original do recibo de Hau, rejeita ausência e dono errado e usa um recibo de vitória de teste para provar apenas as passagens. A luta e os eventos de Lillie/Nebby, retorno a Hala e festival não são certificados para a nova geometria por esta rodada. Sem distribuição, sem alteração de saves reais.

### Hau e entrada de Iki (prova de história)

- [Windows #48798802576](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48798802576) validou 288 passos e seis passagens, negou acesso sem recibo e com recibo de outro dono e não montou as Ruínas. Preservou a base e o save descartável da abertura.
- A próxima rodada roda Hau real com Rowlet: recusa, derrota sem avanço, revanche, vitória única, ida e volta a Iki com o recibo real e reabertura a frio. O perfil do CI fornece entradas de menu e condições da equipe para os casos de derrota e vitória, não o resultado. O adaptador seletivo AP06 de roster é aplicado só na cópia do runner e restaurado. Nebby, Hala e festival continuam pendentes na arte nova.

### Lillie e Spearow na ponte de Mahalo

- [Windows #48809567936](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48809567936) confirmou Hau nativo: recusa, derrota sem liberar Iki, revanche e vitória real, acesso autenticado e reabertura do save descartável.
- A rodada seguinte monta só o NPC Lillie na arte de Mahalo no evento 4, com sprite provisório de Kanto, e espera confirmar cura, Spearow fixo nível 4, derrota, nova tentativa e vitória. Usa o recibo real de Hau do teste anterior e não começa com um save do usuário. Não entrega a Sparkling Stone, não executa ainda o resgate e não abre as Ruínas. A vitória de Spearow, nesta etapa, fica em memória até a sequência do resgate.

### Resgate de Nebby e Sparkling Stone

- [Windows #48818059119](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48818059119) confirmou a cura de Lillie e a luta nativa contra Spearow: recusa sem efeitos, derrota sem avanço, revanche e vitória sem repetir batalhas nem adiantar a recompensa. A falta de recibo de Hau também bloqueou o evento.
- A rodada seguinte prova os seis sinais do resgate, o retorno ao mesmo local, a entrega única da Sparkling Stone e sua persistência após reabrir a cópia descartável do save de Hau. O catálogo do jogo-base não tem esse item: a definição de item-chave desta prova existe só no processo de teste. As Ruínas continuam fechadas e festival/Hala ficam para a próxima etapa.

### Retorno a Iki e convite do festival

- [Windows #48820692042](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48820692042) confirmou no Game.exe os seis sinais do resgate, uma Sparkling Stone de teste e persistência após reabrir a cópia do save, sem abrir as Ruínas.
- A nova rodada volta a pé de Mahalo até Iki, conversa com Hala no mapa aprovado, verifica negativa sem recibo do resgate, relato, convite e reabertura a frio sem duplicar as falas ou o item. Não disputa a batalha do festival, não entrega Anel Z e não libera a campanha distribuída.

### Festival de Iki

- O retorno a Hala e o convite passaram no [Game.exe #48827566516](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48827566516).
- Esta rodada coloca Hau do festival no mapa aprovado de Iki, 12 passos a partir de Hala. Testa bloqueio antes do empréstimo, recusa, consumo único da Pedra Cintilante, batalha contra Pichu e o inicial de Hau, derrota sem recompensa, revanche, Anel Z único e reabertura num Game.exe de perfil descartável. Não abre Ruins nem muda instalador, saves pessoais ou a campanha distribuída. A prova de motor depende do workflow desta revisão.

### Tutorial de captura de Kukui

- [Game.exe #48842984503](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48842984503) confirmou empréstimo da Pedra Cintilante, derrota/revanche, Anel Z único e reabertura de perfil descartável.
- No [roteiro de USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_2#Route_1), o tutorial de Rockruff na Rota 1 acontece depois do convite e antes do festival. Esta prova parte de uma cópia do save ainda sem festival, monta Kukui na grama leste, demonstra a captura sem registrar Grubbin na equipe real do jogador e tenta conceder 10 Poké Bolas e 5 Poções uma vez, inclusive com falha/rollback e reabertura. Não certifica a ordem integrada, o primeiro Grubbin jogável nem Rotom Dex ainda.

### Sequência de Iki validada e Pokédex nativo

- [Game.exe #48849816182](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48849816182) confirmou a demonstração de Kukui, o rollback com bolsa cheia, a entrega única de 10 Poké Bolas e 5 Poções e a reabertura do save de QA. A demonstração não capturou um Pokémon para o jogador.
- [Game.exe #48855114217](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48855114217) confirmou a ordem empréstimo da Pedra Cintilante → aula → batalha contra Hau → Anel Z. Um recibo ausente ou de outro treinador não abriu a batalha. Em USUM, Hala pede a pedra no retorno a Iki, antes da aula no dia seguinte; o evento do festival é que depende da aula.
- [Game.exe #48857191374](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48857191374) confirmou o Pokédex nativo de Iki: não aparece no menu antes do relato, é liberado pela conversa com Kukui antes do convite de Hala e não se duplica após reabrir. O histórico do Pokédex, a equipe e a bolsa foram mantidos. Esta rodada não implementa o Passaporte nem o primeiro encontro de **Grubbin nível 4** controlado pelo jogador.

### Laboratório do Professor Kukui (Map6031)

A montagem usa a [matriz aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/9ff1b388dd3d7870a96fe30ce67738455e38c780/docs/alola/interiores-lote-v01/02-kukui-lab.json), 20 × 16, Kanto Interior general, três camadas preservadas. Lillie explica a visita na Rota 1B após o festival. A porta exige Anel Z, Pokédex comprovado e a conversa com Lillie. O evento do Rotom registra a atualização de história sem trocar o objeto do Pokédex, dar um Pokémon ou recriar a interface do jogo de 3DS. O mapa não abre a Escola/Centro e não modifica a campanha distribuída.

- [Game.exe #48861631205](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48861631205) confirmou a visita, a travessia, a atualização de história do Rotom e a reabertura em perfil descartável. Cinco entradas aprovadas foram montadas e verificadas por etapa (Casa 6027, Rota 1 6010, Iki 6000, Mahalo 6028 e Laboratório 6031); 99 das 104 entradas visuais ainda não foram montadas. Nenhuma publicação na campanha ou instalador.

### Eclipse, treinadores e Centro Pokémon dos Arredores

- [Game.exe #48864059523](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48864059523) comprovou o eclipse após a saída do laboratório e a atualização do Rotom, com persistência e sem repetição.
- [Game.exe #48869412308](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48869412308) comprovou Kevin, Madison e Natasha, a revanche de Kevin e a coleta única do Despertar. Com bolsa cheia o item permaneceu no chão; depois de recolhido não reapareceu após reabrir. São eventos do Map6010, sem alteração no balanceamento.
- [Game.exe #48878622263](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48878622263) confirmou o Centro com a matriz aprovada e o tileset Kanto autenticado. Negou a porta sem eclipse, fez ida e volta à Rota 1B, registrou Lillie uma vez, respeitou recusa da cura, restaurou HP, status e PP com a enfermagem e preservou o ponto de retorno ao reabrir a cópia de teste. O ID 6094 é reservado apenas no perfil de QA; ainda não há serviços PC, Mart ou Café testados aqui, nem prova de blackout. Nenhum arquivo de main, instalador ou save pessoal foi alterado.

### Pátio da Escola de Treinadores (Map6030)

Em preparação para o primeiro teste no Game.exe: matriz aprovada Kanto de 36 × 29, no dono existente do registro. A passagem física de ida e volta exige a visita de Lillie ao Centro. As portas do prédio e a saída para Hau’oli permanecem fechadas nesta rodada; interiores, recursos e batalhas serão etapas próprias. Seis das 104 entradas visuais já foram verificadas em QA e o pátio é a sétima candidata. Não há distribuição na campanha principal.

[Game.exe #48881424820](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48881424820) confirmou Rota 1B ↔ pátio e reabertura no pátio após visitar Lillie no Centro; não abriu prédio ou Hau’oli. Nova etapa prepara a entrada lateral e dois andares de arte aprovada em ID 6095 **exclusivo do perfil de QA**. Testará apresentação da Escola, uma Poção, seleção nativa dos quatro selvagens em 48 células e restrição do segundo andar antes de completar as batalhas; as lutas, recompensas de treinador e obtenção do roteiro de Ilima não estão certificadas por esta rodada. A cidade permanece fechada. Sete entradas com prova nativa parcial ou completa, sem campanha publicada.

[Game.exe #48884459734](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48884459734) confirmou apresentação da Escola, liberação da entrada lateral, coleta da Poção, uso da tabela nativa com os quatro selvagens e bloqueio das escadas antes das vitórias. A presença dos quatro selvagens na seleção nativa não é prova de suas capturas. Validou a reabertura no térreo e a saída sem alterar o ponto de retorno do Centro. O plano aprovado está montado em dois níveis selados, mas o segundo nível ainda precisa de prova de acesso pela história. Oito entradas têm ao menos uma verificação no motor; nada publicado.

A rodada seguinte prova as cinco batalhas e os quatro prêmios de roteiro da Escola, anunciou-se só após quatro vitórias, e reabertura no segundo andar. Work Up usa a máquina nativa correspondente no catálogo de Blue (TM10 nessa fonte), sem renumerar itens. Exp. Share usa o item segurado do catálogo, sem mudar a regra global de XP. A saída para Hau’oli e o diálogo com Ilima ainda não estão liberados por esta rodada.

[Game.exe #48887553225](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48887553225) comprovou Hiromi, Joey, Mia, Joseph e Emily (cinco vitórias, mais a derrota/revanche de Hiromi na prova), os prêmios e a passagem da Escola ao segundo andar após o anúncio. Após reabrir, os registros das lutas e recompensas foram preservados sem repetir o prêmio e o jogador pôde regressar ao pátio. Hau’oli continuou fechada.

### Saída da Escola e Tauros

A próxima rodada verifica a saída de USUM na sequência Ilima → Lillie → Hala → Tauros, usando a vitória e o recebimento verificáveis do prêmio de Emily. Posição, recusa e movimento real de Tauros são testados junto da reabertura. A passagem local pode desobstruir, mas a entrada final de Hau’oli continua selada até a rodada do Map6001. Esta etapa não adiciona outra entrada aos 8/104 blocos com prova nativa; nada publicado.

[Game.exe #48894163539](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48894163539) confirmou os quatro eventos na ordem de USUM: Ilima validou a vitória/recompensa real de Emily, Lillie acompanhou a saída, Hala fez o pedido e Tauros saiu da passagem depois do carinho. Uma recusa ou ação antes de Hala não removeu o bloqueio. A passagem local continuou livre após reabrir, e a cidade não chegou a ser instalada nessa rodada.

### Hau’oli: primeira passagem (Map6001)

A rodada seguinte monta a arte aprovada de 86 × 51 tiles do Map6001 sob seu dono do registro. Verifica negativa sem recibo, ida até a praia e volta aos Arredores após reabertura, com o limite da Rota 2 fechado. Não monta o Centro Turístico, comércio, mercado de malasadas, Photo Club nem Marina em separado. Enquanto o workflow não passar, a contagem permanece 8/104 com testes, sem distribuição.

[Game.exe #48898233889](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48898233889) confirmou a chegada autenticada à cidade, a caminhada até a praia e o limite norte sem abrir a Rota 2, a reabertura na praia e o retorno aos Arredores com o ponto do Centro preservado. Nove das 104 entradas têm ao menos uma prova no motor; isso não certifica toda a cidade nem publica a campanha.

### Centro Turístico e primeiro registro do Poké Finder

Em teste: saguão aprovado de 24 × 15 no perfil de QA, com ID 6096 somente na cópia descartável, a entrada depois da saudação de Lillie, visita com Hau e atendente. A adaptação do ponto do muro registra Pikachu como visto no Pokédex nativo após consentimento, sem captura e sem simular a interface de câmera do Nintendo 3DS. A prova deve recusar cadastro antes das cenas, verificar bolsa/Pokédex, impedir duplicidade ao reabrir e manter a Rota 2 fechada.

[Game.exe #48901426241](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48901426241) confirmou as boas-vindas de Lillie, a visita com Hau ao Centro Turístico, o atendente e o registro de Pikachu como visto no Pokédex após consentimento, sem captura. Preservou o registro ao reabrir e a rota seguinte fechada. O 6096 é apenas candidato descartável, não registro permanente; a proposta histórica do Lab A de Aether também menciona esse ID, então a titularidade precisa ser reconciliada antes de empacotar ou criar saves duráveis. Dez das 104 entradas têm prova nativa parcial ou completa, sem publicação.

### Comércio de Hau’oli: boutique, adesivo e Malasadas

Em teste: Lillie na boutique após o Poké Finder, a introdução de Ilima aos adesivos, coleta local única pelo registro regional e chegada de Hau à loja de Malasadas. Não distribui itens de moda não verificados no catálogo, não altera arte nem abre a Rota 2. As batalhas de Team Skull e Ilima aguardam os marcadores desta rodada.

[Game.exe #48904767162](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48904767162) comprovou os diálogos da boutique e de Ilima, adesivo único liberado só após Ilima, encontro de Hau e persistência após reabrir. Ainda sem distribuição na campanha principal.

### Batalhas perto da loja de Malasadas

Candidata no Map6001, a partir do save real da etapa anterior: recruta da Team Skull (Zubat L9), cura única da equipe e desafio de Ilima (Yungoos L10, Smeargle L11 com ataque de acordo com o inicial), na ordem de [Ultra Sun/Ultra Moon](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_2#VS_Team_Skull). A batalha de Hau com o segundo recruta é narrada; Ilima usa arte provisória em QA. O equilíbrio nativo de Blue é mantido. A prova exige abordagens físicas, recusa, derrota/revanche, vitórias sem repetição e reabertura. Ainda sem declarar vitória em Game.exe, sem novo MapID e sem abrir a Rota 2.

[Game.exe #48910857478](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48910857478) comprovou derrota/revanche do recruta, vitórias sobre Team Skull e Ilima, cura de Ilima uma vez e reabertura sem repetir nem perder o adesivo. A checagem exige Pursuit no time autoral antes do motor, e Payback na projeção nativa observada neste fixture; o balanceamento de Blue não foi alterado.

### Saída norte, Lillie e segundo Tauros

A próxima rodada usa o save descartável das batalhas nativas. Lillie encontra o jogador após Ilima e entrega 3 Revives, com direito a tentar de novo se a bolsa estiver cheia; isso não deve travar a história. Hala vem antes da tentativa com Tauros, e a escolha dos chifres precisa liberar fisicamente o caminho. A prova mantém o Map6011 ausente: chega-se ao limite norte, mas não se cruza ainda. Fonte: [roteiro de Ultra Sun na saída de Hau’oli](https://gamefaqs.gamespot.com/3ds/210930-pokemon-ultra-sun/faqs/75677/hauoli-city-marina). Ainda não é publicação nem validação nativa desta cena.

[Game.exe #48919109051](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48919109051) comprovou a entrega única dos 3 Revives (mantida após bolsa cheia e reabertura), a escolha correta e a saída física de Tauros. O limite norte permaneceu bloqueado sem instalar a Rota 2. O bloqueio usa um evento local invisível em (11,0), pois a passabilidade direcional do motor nessa borda não coincide com o cálculo visual.

### Rota 2 candidatada como mapa principal de Alola (Map6011)

Usa a [matriz v01 aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/62b134e0dd52f92fa0ce39bc4316b7f5435a2ce1/docs/alola/rota-02-v01/map6011_usum_v01.json) USUM e o dono reservado no registro central. A guarda do norte de Hau’oli (11,0) vira a transferência após Ilima, Lillie, Hala e Tauros; a chegada na Rota 2 fica em (13,34) com saída para Hau’oli pela borda sul. O teste nega a transferência sem o recibo, verifica os dois sentidos e o retorno após reabrir. O censo nativo deve confirmar os 26 tiles com grama do desenho, sem ativar encontros por enquanto. Praia, cemitério, Campos de Frutas, Verdant Cavern e Rota 3 continuam selados. Em teste: nenhuma nova publicação.

[Game.exe #48924645152](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48924645152) comprovou o bloqueio sem Tauros, a ida e volta Hau’oli ↔ Rota 2, o retorno a Hau’oli após reabrir e o censo de 26 tiles de grama no motor. Os acessos laterais permanecem fechados. O contador de passos foi reiniciado somente entre percursos do perfil descartável, preservando o autosave e o balanceamento de Blue. Onze das 104 entradas têm teste nativo parcial ou completo, sem distribuição.

### Rota 2: selvagens comuns de dia e de noite

Candidata com seis tabelas diurnas/noturnas em três zonas da [referência de USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3#Route_2), com 15 tiles acessíveis e 11 inativos. A prova parte do save de travessia e verifica geração, formas e nível de origem separado do balanceamento nativo. Não traz captura jogada, Ekans roteirizado, Crabrawler de pilha, Island Scan ou acesso aos mapas laterais. Ainda em teste.

[Game.exe #48930616004](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48930616004) comprovou as seis tabelas em 15 tiles e 1.080 gerações nativas, com as espécies, formas e níveis de origem conferidos separadamente da projeção de força de Blue. [Verificação de código #48930616054](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48930616054) passou. Sem alteração de balanceamento nem novas saídas.

### Rota 2: caminhada, batalha comum e captura

Candidata de teste, sem mudar a arte ou as tabelas. Do save descartável obtido na entrada por Hau’oli, o jogo percorre 11 passos secos até a grama sul. A prova só passa se uma batalha comum nascer de um passo no terreno, a escolha de uma Quick Ball passar pelo menu e pela validação do motor, e o mesmo Pokémon capturado passar à equipe, consumindo a bola sem alterar o save original. Não representa a emboscada roteirizada de Ekans nem abre a praia. Ainda aguardando Game.exe e sem publicação na campanha principal.

[Game.exe #48943179086](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48943179086) comprovou caminhada → batalha selvagem → consumo de Quick Ball → registro e tela nativa de Pokédex → Lillipup Lv. 8 adicionado à equipe, com o mesmo identificador individual e sem mudar o save-base. Slot autoral: Furfrou Lv. 7, projetado pelo balanceamento de Blue. O teste anterior só travava na confirmação da tela da Pokédex; o ajuste envia Voltar na tela verdadeira. O código passou no [#48943179115](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48943179115).

### Rota 2: primeira emboscada roteirizada

Candidata distinta das tabelas comuns. A primeira entrada a pé na grama sul dispara Ekans Lv. 10, com Intimidate, Leer, Wrap, Poison Sting, Bite e sem item, conforme o [detonado de USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3#Route_2). Virar no caminho seco não inicia a cena, e o encontro não deve repetir após a resolução e a reabertura. O ajuste para manter o Pokémon fixo se limita ao encontro roteirizado; as tabelas comuns e o balanceamento global são preservados. Ainda aguardando Game.exe. A Praia Big Wave e a passagem do Crabrawler continuam fora desta rodada.

[Game.exe #48952169860](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48952169860) confirmou a emboscada em campo, a captura e o estado persistente após reabrir e voltar à grama, sem repetir o evento.

### Rota 2: Crabrawler e ligação com a Praia Big Wave

Candidata em QA com a [matriz de Big Wave Beach aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/f7f5ab54eaaa35393007615a3fa363d655097898/docs/alola/big-wave-beach-v01/map6035_usum_v01.json), MapID 6035, e encaixe 6011↔6035. O Crabrawler fica no ponto estreito do caminho ao norte. O teste de colisão pergunta ao motor se há desvios, percorre a praia até os quiosques e o acesso de Sandy Cave ainda selado, e confere o retorno após reabrir. Nesta rodada não há confronto com os recrutas, entrega de Fresh Water, destrave do norte ou Mantine Surf. Ainda não é parte distribuída da campanha.

[Game.exe #48955376098](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48955376098) comprovou ida e volta, reabertura e bloqueio do norte sem desvio, com sprite nativo de Crabrawler e Sandy Cave não ativada neste candidato. Doze das 104 entradas têm prova nativa parcial ou completa. Não houve distribuição.

### Praia Big Wave: Team Skull e Fresh Water

Candidata de QA posterior à prova de geometria: dois recrutas e um atendente, primeiro retorno interceptado por batalha contra Drowzee, desbloqueio do retorno e do norte somente após vitória nativa, recompensa única que pode ficar pendente se a bolsa estiver cheia. A prova em Game.exe deve demonstrar derrota e revanche, travessia do antigo bloqueio, entrega e reabertura. Mantine Surf e Sandy Cave não são ativados por esta mudança.

[Game.exe #48959015933](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48959015933) confirmou perda, revanche contra Drowzee, travessia do norte após vitória, Fresh Water única e reabertura. O código passou no [#48959015948](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48959015948). Não foi uma nova área para a contagem.

### Campos de Frutas: passagem, Delibird e idoso

Candidata em QA usando a [matriz aprovada de cinco canteiros](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/a274e07c7cf61814e9e2b45ac2852445966ba8fe/docs/alola/berry-fields-v01/map6034_usum_v01.json). A porta entre os Campos e a Rota 2 exige o resultado oficial da praia. O idoso oferece Oran Berry uma vez e Sitrus Berry ao mostrar Persim Berry, sem consumir esta última, conforme [detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-2#berry-fields). O interior e os outros itens dos Campos continuam pendentes. Prova do motor ainda em andamento, sem publicação.

[Game.exe #48966313079](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48966313079) confirmou a entrada bloqueada sem o resultado da praia, ida e volta, Oran/Sitrus únicas, Persim não consumida e reabertura. O código passou no [#48966313075](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48966313075). Treze das 104 áreas têm prova parcial ou completa; nada distribuído.

### Campos de Frutas: itens e adesivo exteriores

Candidata baseada no [detonado de Ultra Sun/Ultra Moon](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3#Berry_Fields): Silver Powder atrás da casa, Big Mushroom no sudoeste, Paralyze Heal e Repel ocultos nos marcos do canteiro e registro separado do adesivo na parede sul. O interior não foi montado. A conferência offline montou as páginas sem alterar os três eventos anteriores, a casa, os cinco canteiros ou os tiles e encontrou caminhos secos aos cinco pontos. Prova do motor ainda não confirmada. Sem publicação.

[Game.exe #48970117885](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48970117885) confirmou as quatro coletas, bolsa cheia, adesivo único e reabertura. A área já estava na contagem. A casa continua fechada; catálogo global de adesivos não é parte desta prova.

### Rota 2 norte: primeira cena da Ultra Recon Squad na rota

Candidata em QA baseada na [cronologia de Ultra Sun/Ultra Moon](https://www.serebii.net/ultrasunultramoon/ultrareconsquad.shtml). Caminhar até a faixa norte depois da vitória na praia inicia só a conversa (Dulse e Zossie em Ultra Sun; Phyco e Soliera em Ultra Moon). A visita aos Campos de Frutas não é necessária. Sprites provisórios de Kanto; a primeira batalha da equipe fica para Seaward Cave. O teste nativo usa a edição do save autenticado e exige reabertura sem repetir a cena ou liberar Verdant/Rota 3. Sem publicação.

[Game.exe #48976505339](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48976505339) comprovou a conversa nativa disparada por caminhada, a ausência de batalha, a persistência, os bloqueios e a reabertura. O caso nativo cobre o save Ultra Sun; os nomes de Ultra Moon estão definidos no código, mas não foram validados em uma campanha nativa separada. A medida permanece 13 áreas com prova parcial ou completa.

### Verdant Cavern: entrada QA da galeria aprovada

Candidata apenas para testar a geometria antes da prova de Ilima. Usa a [matriz aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/9ff1b388dd3d7870a96fe30ce67738455e38c780/docs/alola/interiores-lote-v01/06-verdant-cavern.json), sem editar tiles ou reutilizar a geometria provisória 44×58. MapID 6032 único, setor galeria 36×29. Ainda não inclui aceite de Ilima, batalhas, saída bloqueada durante o desafio, câmara do Totem, captura ou liberação da Rota 3. O acesso por enquanto serve exclusivamente ao ensaio físico em QA. O Centro da Rota 2 tem fluxo separado; não usar o MapID do Centro dos Arredores.

[Validação de código #48984939970](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48984939970) e [Game.exe #48984940073](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48984940073) passaram. A galeria permite ida, retorno pela Rota 2 e reabertura do save descartável, mantendo o Totem fechado. Quatorze de 104 áreas têm evidência no motor; nada foi distribuído na campanha.

### Rota 2: Hau em frente ao Centro Pokémon

Conforme o [detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-2#route-2-pokemon-center), Hau entrega três Revives e apresenta o Roto Loto na aproximação do Centro. Ator QA 26 em (33,5), interação a partir de (33,6), após a cena da Ultra Recon Squad. O caminho seco de seis passos a partir do retorno de Verdant foi conferido offline com o Outside usado pelo jogo. A recompensa é independente dos Revives de Lillie, deve ficar pendente com a bolsa cheia e não se repetir após reabrir. A etapa ainda não ativa o minijogo do Roto Loto nem seus poderes, não abre o interior nem a Rota 3 e não cria um MapID. Validação no motor a confirmar.

[Game.exe #48989542447](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48989542447) confirmou o diálogo, o presente único de três Revives, a bolsa cheia e a persistência após reabrir. [Código #48989542413](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48989542413) passou. A Rota 2 já compõe a contagem e nada foi distribuído.

### Verdant: oferta de Ilima e bloqueio de entrada/saída

Candidata conforme o [detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/verdant-cavern). Ilima permanece na Rota 2 junto à entrada. Recusar mantém entrada fechada; aceitar registra a escolha e permite a passagem para a galeria já provada. A saída continua fechada durante a prova, inclusive após reabrir o save de teste. Só os dois condicionais de passagem validados são trocados, sem alterar a geometria, a câmara do Totem, as batalhas, os encontros ou a Rota 3. Ainda não distribuído nem confirmado no Game.exe.

[Game.exe #48994318995](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48994318995) confirmou recusa, aceite único, entrada, saída bloqueada e permanência do bloqueio ao carregar. [Código #48994319027](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48994319027) passou. Sem área nova nem publicação.

### Verdant: primeira toca e batalha de prova

O marcador existente (7,8) recebe uma ação a partir de (7,9), depois do aceite de Ilima. Yungoos nível 11 em Ultra Sun e Rattata de Alola nível 11 em Ultra Moon; sem captura ou fuga. O ensaio nativo planejado cobre Ultra Sun: derrota, revanche, vitória única, sem repetição após reabrir e sem acesso à câmara do Totem ou à Rota 3. Ultra Moon está programada; não está comprovada separadamente.

[Game.exe #49003474462](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49003474462) confirmou a reabertura da cena anterior do Recon e as duas lutas nativas da primeira toca em Ultra Sun, incluindo a vitória que permanece depois de reabrir. [Código #49003474538](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49003474538) passou.

### Verdant: segunda toca ativada por aproximação

O segundo marcador da planta (23,5) não possui ação de batalha. Em QA, caminhar do sul para (23,6) dispara a batalha somente se a primeira vitória já estiver registrada. São conservadas as variantes de edição e as restrições de captura/fuga da prova. Estão previstos testes no motor de sequência, derrota, revanche e persistência. A ponte, Team Skull, última toca, câmara e Rota 3 ainda não foram ativados nesta rodada. Nada publicado.

[Game.exe #49008206399](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49008206399) confirmou a ordem, a caminhada, a revanche e a reabertura em Ultra Sun. [Código #49008206508](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49008206508) passou. Ultra Moon continua programada, não validada separadamente.

### Verdant: medição nativa da ponte

Ensaio de base antes da cena do Team Skull. O desenho tem 14 tiles de ponte na linha 15 (x=6–19), entre (5,15) e (20,15). O ensaio preserva todos os tiles, usa as funções nativas de altura apenas no teste, mede se a entrada é passável sem altura e quais saídas laterais o motor permite, e atravessa nas duas direções com altura ativa. Salva somente na margem descartável, confirma reabertura com altura zerada e não ativa Team Skull, Totem ou Rota 3. Não equivale à ponte final na campanha.

[Game.exe #49012991125](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49012991125) confirma 14 tiles percorridos nos dois sentidos com altura ativa. Com as regras originais, as duas margens permitiam entrar com altura zero; a lateral norte podia ser acessada em x=6/17/18/19 e a sul em x=6/18/19. Código [#49012991094](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49012991094) passou.

### Verdant: travessia com altura e laterais restritas

Candidata QA: o módulo só opera na galeria 6032 com os 14 tiles provados. Entrar por uma das duas margens sobe à altura de ponte; no tabuleiro só se anda para oeste ou leste e não se entra pela lateral. Ao chegar em terra, altura volta a zero. O ensaio caminha sem chamar manualmente as funções de altura; tenta sair pelos lados, salva no meio da ponte e verifica altura e chegada em terra depois de reabrir. Nenhuma edição de tiles, mapa ou batalha de Team Skull. Ainda sem prova de motor para esta candidata ou publicação na campanha.


### Verdant Cavern: ponte comprovada e recrutas da Equipe Skull

A ponte passou no [Game.exe #49017232742](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49017232742) e na [validação de fonte #49017232771](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49017232771): 14 células, dois sentidos, laterais bloqueadas e reabertura de um save de QA a meio caminho.

O próximo candidato coloca dois recrutas nos pontos secos (20,14) e (21,14) da galeria 6032. O combate é com Drowzee macho, Lv.11 de origem, sem item, não o Drowzee Lv.9 de Big Wave Beach. Após as duas vitórias nos esconderijos, a cena acontece na segunda travessia para leste, como no [detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/verdant-cavern). Os desvios pelas tocas vazias do original não estão reproduzidos nesta etapa. O teste de compilação local conservou a matriz, os três eventos anteriores e a circulação ao redor dos NPCs. A derrota, revanche pela tecla de ação, pagamento nativo único e reabertura ainda aguardam Game.exe. Último esconderijo, câmara do Totem e Rota 3 continuam fechados; nenhum MapID novo ou alteração em campanha publicada.

A rodada Windows #49022008740 parou na revanche de teste de Hiromi, antes da cena de Verdant: o Rowlet descartável perdeu para o Bonsly nativo. A revanche de QA agora usa uma cópia mais forte do atacante, restaurada antes de gravar; a derrota intencional, o Bonsly, a campanha e o balanceamento não mudaram. Na mesma rodada de Verdant, o Drowzee passa a ter Insomnia e só Pound, conforme o [detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3). Ainda sem confirmação no motor para esta cena.

Na rodada #49024596974 o motor passou pela revanche de Hiromi, pela ponte e pela luta inicial de Verdant, mas a checagem conjunta após a derrota não passou. A prova agora distingue avanço de história, chegada dos NPCs, bolsa e saldo. Para não confundir uma eventual perda nativa de dinheiro com prêmio, a verificação usa o saldo após a derrota para calcular o pagamento da revanche e exige que a derrota não pague nem avance. Sem mudança no dinheiro ou no balanço da campanha; validação completa ainda pendente.

### Verdant Cavern: Equipe Skull comprovada e último esconderijo em preparação

[Game.exe #49029402618](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49029402618) e [fonte #49029402604](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49029402604) passaram. A segunda travessia ativa a luta. Uma derrota não concede prêmio nem encerra a cena, a revanche pela tecla de ação paga uma só vez e a vitória persiste com o save reaberto. A câmara do Totem permanece fechada.

O candidato do último esconderijo reutiliza a abertura da geometria aprovada em (29,21), interação a partir de (29,22), com o avanço condicionado à vitória real sobre a Equipe Skull. O [detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3) indica Gumshoos Lv.11 no Ultra Sun e Raticate de Alola Lv.11 no Ultra Moon. A primeira rodada testará o Ultra Sun no motor, sem abrir a câmara do Totem nem a Rota 3. Ambos os elencos estão definidos, mas o Ultra Moon ainda requer prova separada. Nenhuma mudança na arte, nos MapIDs, nem na campanha publicada.

### Verdant Cavern: último esconderijo comprovado e câmara em QA

O [Game.exe #49034102080](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49034102080) e a [fonte #49034102077](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49034102077) comprovaram no Ultra Sun que a vitória da Equipe Skull libera Gumshoos Lv.11, com derrota/revanche e reabertura sem repetir o evento. Ultra Moon permanece programado, ainda sem essa prova.

A próxima rodada usa a câmara de 22×19 da planta aprovada, depois do último esconderijo. O candidato **6097** é uma reserva temporária de execução, não publicação nem reserva permanente. O registro é copiado e validado, preservando as três alocações temporárias anteriores (6094 Centro, 6095 Escola, 6096 Centro Turístico). O cenário recusa montagem se colidir no registro, índice ou arquivo. A galeria 6032 e a arte mantêm as dimensões e os tiles originais; a entrada exige a vitória anterior. A rodada verifica ida e volta, acesso antes/depois da vitória e reabertura na câmara. O pedestal e a Rota 3 ainda não ativam eventos. Nada muda em saves pessoais ou na campanha publicada.

### Verdant Cavern: câmara validada; batalha do Totem em QA

[Game.exe #49038853841](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49038853841) e [fonte #49038853941](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49038853941) passaram: entrada condicionada, câmara 6097, ida/volta e reabertura no local. É o segundo setor do mesmo interior aprovado, não nova entrada na métrica de 104 áreas.

O novo candidato monta só a interação física no pedestal. Conforme o [detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3), Totem Gumshoos (Ultra Sun) ou Raticate de Alola (Ultra Moon) é macho, Lv.12, com Pecha Berry e aura de Defesa +1. O aliado do primeiro turno é Yungoos ou Rattata de Alola Lv.10, respectivamente. O catálogo preserva Pursuit quando disponível ou usa o substituto Payback no Blue, como registrado no teste de Hau'oli. A rodada testa Ultra Sun, derrota/revanche e chamada nativa sem captura/fuga, ponto de retorno e persistência. Ultra Moon, Normalium Z, Great Balls, cura, Recon e Rota 3 ainda não são parte desta execução. Sem alteração em mapa publicado.

O Windows #49043574807 parou antes do Totem: o Bonsly da Escola escalou até Lv.24 e venceu novamente a revanche descartável. A prova da revanche agora usa um Lucario temporário com Double Kick, dois golpes para não depender de derrubar um possível Sturdy em um golpe só. A derrota intencional, o Bonsly e o time real do save não mudam; o Rowlet volta imediatamente após o teste. O log da revanche agora discrimina resultado, HP e equipe nativa. A rodada do Totem permanece sem resultado.

**12/12/2026, 22:17 BRT — reteste do Totem.** O Game.exe [#49046050047](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49046050047) passou pela Escola, pelos esconderijos, pela Equipe Skull e pela ida/volta da câmara, mas parou na entrada da primeira luta com um diagnóstico combinado de elenco e regras. A trava de Poké Bolas agora é explícita somente na instância autenticada do Totem, como no último esconderijo. A regra nativa que impede fuga continua obrigatória. O teste distingue identidade, elenco e regras para apontar qualquer divergência restante; derrota, revanche, SOS nativo e reabertura continuam obrigatórios. Sem recompensa ou Rota 3 nesta rodada.

**12/12/2026, 23:07 BRT — Totem de Ultra Sun aprovado em Game.exe.** [Código #49050321570](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49050321570) e [Game.exe #49050321610](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49050321610) passaram no commit `c32823faebd8e5fef6614c3b60feb96c32c87fd0`. O motor confirmou derrota e revanche, aura de Defesa +1, um aliado Yungoos via SOS nativo, ausência de captura/fuga, vitória única e reabertura com retorno à galeria. Ultra Moon ainda não tem prova nativa desta fase. Não houve publicação nem abertura da Rota 3.

**Recompensa de Ilima (programada; validação pendente).** O NPC interativo usa provisoriamente o mesmo sprite de Kanto do Ilima na entrada. Sua entrega em (12,8), com interação real de (12,9), exige a vitória autenticada, usa o item compilado Normalium Z e entrega 10 Great Balls, faz uma cura nativa e guarda o recibo único. A explicação de Breakneck Blitz não equivale à demonstração de Z-Move do Kukui, que continua pendente. A rodada testa bolsa cheia sem perda, ausência de duplicação de itens e cura, reabertura e retorno; nenhuma abertura da Rota 3. Ordem baseada no [detonado de USUM, parte 3](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3).

**12/12/2026, 23:56 BRT — recompensa confirmada no motor.** Código #49054874542 e [Game.exe #49054874549](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49054874549), HEAD `7fc51954dace255deff4b064c1f63f8961bc7673`: Normalium Z verdadeiro e dez Great Balls uma vez, cura de HP/status/PP, bolsa cheia sem consumir o progresso, reabertura e retorno. A Rota 3 continuou fechada. A explicação textual não é demonstração de Z-Move.

**Ultra Recon Squad na galeria pós-prova (programada; validação pendente).** No retorno da câmara, o primeiro passo próximo da escada aciona Dulse/Zossie (US) ou Phyco/Soliera (UM), com sprites provisórios de Kanto e falas adaptadas sobre cristais, aura e Poké Bolas. A conversa não é a da Rota 2 e não é a batalha de Seaward Cave. A saída da galeria volta para a Rota 2 apenas após o recibo de Ilima e a conversa; a saída para a Rota 3 e os encontros selvagens continuam fechados. Referências: [Verdant Cavern no detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/verdant-cavern) e [Ultra Recon Squad](https://bulbapedia.bulbagarden.net/wiki/Ultra_Recon_Squad).

**13/12/2026, 00:49 BRT — correção na fala do bloqueio da galeria.** No [Game.exe #49059186158](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49059186158), a recompensa e o Totem passaram de novo, mas o motor tentou editar a mensagem de saída antes da prova (“A prova ainda não terminou.”) e recebeu um texto congelado. O roteiro e a condição de saída permanecem iguais. As falas nas interfaces de Ilima em Verdant passam uma cópia editável ao motor, inclusive o diálogo da recompensa que usa o mesmo adaptador. A rodada pós-prova será repetida com o teste de bloqueio intacto; nenhum selvagem ou acesso à Rota 3 foi ativado.

**13/12/2026, 01:40 BRT — entrada de diálogo do teste.** A checagem de código #49063483094 passou. O [Game.exe #49063483088](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49063483088) passou de novo até a recompensa e ficou sem concluir a fase pós-prova no prazo (320 s). Após a correção explícita do texto congelado, a testemunha agora confirma as falas pelo botão de ação apenas dentro da janela de diálogo, com prazo curto. O motor ainda renderiza a mensagem real; não são pulados o bloqueio, a conversa, os passos, as transferências nem a reabertura.

**13/12/2026, 02:27 BRT — Ultra Recon pós-prova confirmada em Ultra Sun.** Código #49067785675 e [Game.exe #49067785684](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49067785684), HEAD `7540ec8b337fe31a3a538e0032da6727da8fbb78`, passaram: saída bloqueada sem prêmio, conversa de Dulse/Zossie sem batalha, retorno à Rota 2, reentrada e reabertura sem repetição, Rota 3 fechada. Ultra Moon ainda não tem prova no motor.

**Selvagens da galeria (programados; validação pendente).** Tabela nativa Cave com Zubat 35%, Diglett de Alola (forma 1) 35%, Noibat 30%, faixa fonte Nv.8–11, conforme [detonado USUM Parte 3](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3). Só no piso livre homologado da galeria após prêmio e Recon; escadas, ponte, atores, gatilhos, câmara do Totem e mapas de fora não entram. O projeto preserva substituição de espécie por cap e escala de nível de Blue. A rodada valida seleção e geração nativas por 600 amostras, não comprova ainda captura, nem ativa os encontros das nuvens de poeira ou a Rota 3.

**13/12/2026, 03:22 BRT — tabela de Verdant validada no motor.** Código #49071952331 e [Game.exe #49071952309](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49071952309), HEAD `1a981836d9908db8098cc70dda40753bec0e06e4`: 600 sorteios nativos com pesos 35/35/30, Diglett de Alola, fonte Nv. 8–11 e projeções normais do Blue. Sem encontros quando a prova não consta como concluída, nos pontos de passagem ou após sair da galeria; teste somente qualificou seleção e geração, sem captura.

**Captura nativa de Verdant (testemunha preparada; validação pendente).** O perfil de prova descartável entra pela Rota 2 e caminha no piso elegível, sem forçar espécie ou captura. O motor decide o combate e usa uma Quick Ball pela interface comum de batalha. A verificação exige consumo único da bola, Pokémon na equipe e registrado na Pokédex, salvamento real e reabertura com o mesmo Pokémon. A Rota 3 não é instalada nesta etapa.

**13/12/2026, 04:18 BRT — limite do censo na rodada de captura.** O código passou (#49076428629). O [Game.exe #49076428648](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49076428648) repetiu com sucesso o Totem, recompensa e cena da Ultra Recon Squad, mas atingiu 300 s durante o censo de 600 sorteios já comprovado na rodada anterior. Não chegou à captura. O prazo desse censo passou para 480 s, com a amostra, condições, testes de distribuição e código de batalha intactos. Sem abrir a Rota 3.
 
### Verdant — captura real e permissão de saída
- O Windows Game.exe [#49085953223](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49085953223) confirmou encontro por passo, captura nativa de Zubat nv. 8 com Quick Ball, consumo da bola, Pokédex, equipe, save e reabertura. O registro de teste usa CSV, sem depender de biblioteca externa no Ruby do motor.
- Candidato seguinte: Ilima no evento 27 da Rota 2 (6011) concede a permissão de avançar após a recompensa da prova e a cena do Esquadrão de Reconhecimento Ultra. A captura não é requisito da história. Este teste usa uma cópia do save nativo anterior à captura, verifica negativa sem a cena, autorização única, revisita e reabertura, sem alterar equipe, bolsa ou saves anteriores.
- A permissão é separada da travessia física: Map6012 permanece desmontado até provar a entrada aprovada e a passagem recíproca. Nenhuma instalação ou campanha principal foi publicada. Referência: [detonado USUM — Verdant](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3).

### Rota 2 — permissão de Ilima e demonstração de Kukui
- [Game.exe #49091401850](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49091401850) comprovou a negativa antes da cena Recon, a permissão pela conversa com Ilima, a não repetição e a reabertura. A captura não é pré-requisito.
- Candidato seguinte: Kukui (evento 28, 38,7) usa o Rockruff macho nv. 19 do detonado com Normalium Z. O menu de batalha nativo converte Tackle em Breakneck Blitz; o teste procura o gatilho do motor, o consumo único do poder e a derrota do oponente. Spearow nv. 7, um selvagem da Rota 2, é uma adaptação para a demonstração, não uma afirmação sobre o oponente do USUM.
- A cena usa equipe, Pokédex, estatísticas e bolsa temporários; deve preservar dinheiro e objetos de campanha e não se repetir no save. Kukui pede para procurar Lillie somente após a demonstração. Não abre a travessia para Map6012 nem modifica o desenho aprovado. [Fonte USUM](https://bulbapedia.bulbagarden.net/wiki/Professor_Kukui).

### Integração em duas passagens — 13/12/2026
Por decisão de Gabriel, primeiro concluir a programação, mantendo as checagens rápidas de fonte e de propriedade de MapIDs. Depois executar a bateria integrada de Game.exe no Windows. O gatilho nativo agora é manual (`workflow_dispatch`) nesta branch de QA; nenhum teste ou requisito de aceite foi removido. A rodada já iniciada de Kukui (#49108178285) segue separadamente.

**Rota 3 v02 — entrada oeste programada, não validada no motor.** Matriz aprovada de 43×44, Kanto FRLG Outside, MapID 6012 já reservado, importada sem redesenho. Passagem recíproca entre Rota 2 (39,3) e Rota 3 (0,13), com chegadas nos tiles internos e confirmação do evento real de Kukui antes de entrar. A testemunha integrada verifica negativa antes da cena, continuidade da entrada de Verdant, caminhada, ida/volta e reabertura. A Rota 3 ainda não tem o restante do conteúdo nem abre o Prado, a ponte ou o retorno sul à Rota 1.

Checagem de partida: 104 entradas aprovadas visualmente; 14 têm alguma prova de Game.exe, faltam 90 para esse mesmo critério. Isso não é porcentagem de roteiro implementado. Nenhuma área avançou para a distribuição principal neste commit.

### Rota 3 → Prado de Melemele → Seaward Cave (programação)
- Matrizes aprovadas **6036** (48×36, Kanto Outside) e **6037** (34×27, Caves), sem novo ID. Portas recíprocas Rota 3 (21,18) ↔ Prado (47,10), Prado (9,30) ↔ caverna (1,8). Nenhum atalho para Kala’e.
- Lillie pede que procure Nebby no Prado. Até a conversa, a toca não libera a caverna; a volta é preservada. Corda de Fuga no interior tem página de coleta única; não é o gatilho do resgate.
- Próximos eventos desse trecho: Dulse/Soliera e Furfrou, resgate de Nebby, cura de Lillie e batalha de Hau. Encontros e demais itens ainda não estão completos. Só fonte e caminhabilidade calculada até aqui; os roteiros nativos aguardam a bateria integrada.
- Referências: [detonado USUM Rota 3](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-3) e [Parte 4](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_4).

A contagem revisada está em [integration_progress.json](../../qa/regions/alola_campaign/primary_v01/integration_progress.json). Conta-se 17/104 áreas com programação iniciada e 14/104 com ao menos um teste no motor. O checklist integral ainda não certificou nenhuma entrada como completa; não é uma invalidação dos testes individuais já feitos. As 104 aprovações visuais não entram em nenhum dos dois numeradores.

**Seaward — história do resgate programada, sem prova de motor.** Dulse/Zossie em Ultra Sun e Soliera/Phyco em Ultra Moon; desafiante com Furfrou Nv. 13, Fur Coat, Growl, Sand Attack, Baby-Doll Eyes e Headbutt, sem item, gênero por edição. Usa a API nativa de treinador, derrota sem avançar, retirada da dupla após vitória, Nebby só depois e cura de Lillie uma vez. Se faltar espécie, habilidade ou golpe no catálogo não há troca silenciosa. A arte de batalha de Kanto é provisória; os atores não cortam os acessos e a baía continua fechada. Em fonte foram conferidos preservação dos tiles e 35 passos em cada sentido; derrota, revanche, Furfrou e reabertura ainda dependem da bateria Windows. Pendentes encontros, demais itens, Hau e a próxima etapa de Hala. [Fonte USUM — Seaward Cave](https://bulbapedia.bulbagarden.net/wiki/Seaward_Cave#Trainers).

**Conferência das bocas desenhadas.** A entrada visível da Rota 3 fica em (21,17) e a boca pequena do Prado em (8,29), identificadas no PNG aprovado e pelo tile de porta 1182. A ação agora é nas próprias portas, olhando para o norte a partir de (21,18) e (8,30). O (9,30) do catálogo é só a aproximação visual do Prado. Nenhum pixel das matrizes aprovadas foi alterado.

**Selvagens terrestres programados nos três mapas.** Norte da Rota 3: Spearow 30%, Mankey 30%, Hawlucha 10%, Cutiefly 30% (Nv. 9–12). Bagon 1% pertence só à grama sul do USUM; seu perfil e as sombras por edição estão registrados, mas ainda inativos. Prado: apenas os tiles de flores, Nv. 9–12 no Ultra Sun e 10–12 no Ultra Moon, Cottonee/Petilil por edição, Flabébé amarelo e Oricorio Pom-Pom. Seaward: no piso seco, Zubat 20%, Psyduck 30%, Delibird 20%, Smoochum 30% (Nv. 9–12). As faixas são as do sorteio de fonte; não alteram a projeção normal de níveis do Blue. Roteiros, portais e degraus selecionados não geram encontro. A testemunha escrita faz 240 sorteios nativos por zona, mas não foi executada nem comprova captura.

**Hau da Rota 3 e objetivo de Hala programados.** Hau reaparece a três passos da saída do Prado após resgatar Nebby. Usa o tipo nativo, o inicial Nv. 13 com Sitrus Berry conforme a escolha do jogador (três equipes), Noibat Nv. 11 e Pikachu Nv. 12. A derrota não avança; só a vitória revela Kukui, que indica o grande desafio de Iki. A travessia da ponte e o confronto de Hala seguem separados. Compilação offline preservou arte, portas e caminhabilidade; a execução nativa desta equipe e da reabertura depende da bateria Windows. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_4#Route_3_2).

**Kukui, resultado da rodada anterior.** [Game.exe #49108178285](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49108178285) repetiu Verdant e a autorização de Ilima, mas parou na comparação integral de estatísticas durante a interação negativa, ainda antes da demonstração. A testemunha agora separa unicamente o relógio normal de jogo dos contadores: valida o tempo dentro do intervalo transcorrido, mantém comparação exata de todos os outros campos e identifica qualquer contador divergente. Sem alterar o evento nem iniciar outra rodada completa durante a programação. A confirmação no motor continua pendente.
O [Decades fixado](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e) confirma que `Game_Map` consulta `$stats.play_time` durante a atualização normal e essa leitura acumula tempo. Os arquivos PBS dessa mesma revisão confirmam Furfrou, Fur Coat, Baby-Doll Eyes, Play Nice, Flabébé amarelo (forma 1) e Oricorio Pom-Pom (forma 1). Isso é evidência de código/dados, não prova de comportamento do jogo montado.

**Ponte de madeira na Rota 3 — programada.** Os 18 tiles aprovados de tablado, nas três colunas 29–31 e entre as margens em y24/y31, têm a tag nativa de ponte. O código mantém a altura só no tablado e nos pés da ponte após Hau/Kukui, sem permitir atalhos laterais sobre a água. Prova futura inclui negativa sem orientação de Kukui, margens, retorno e reabertura no meio do tablado. São 17 passos do Prado ao pé norte e 14 do pé sul ao limite, conferidos em fonte com as máscaras do tileset. A saída sul ainda não foi conectada. Na entrada oeste, a testemunha respeita a regra nativa de que um evento transparente de ação pode ser pisado sem disparar transferência.

**Retorno a Iki programado.** Rota 3 (33,43) ↔ ponta do caminho aprovado em Rota 1A (19,2, já aplicados os offsets da matriz composta). Depois são 12 passos calculados até o portal existente de Iki, sem novo mapa nem nova porta de Iki. As duas passagens exigem o recado de Kukui; a testemunha parte de um save descartável no meio da ponte e cobre negativa, transição, retorno e reabertura. Não abre o grande desafio de Hala por si só. Sem prova de Game.exe ainda.

**Grande Desafio de Hala programado.** Palco aprovado de Iki com Machop Nv. 15, Makuhita Nv. 15 e Crabrawler Nv. 16 com Fightinium Z. Reutiliza o sistema nativo de Z-Moves e não força decisão de batalha. Vitória fica registrada mesmo com bolsa cheia, sem exigir revanche para resgatar Fightinium Z e Ride Pager; selo de Melemele e registro regional de Tauros separados das insígnias globais. Kukui entrega TM54 (False Swipe) em seguida, sem mudar a definição do item no jogo-base. A montaria física e o uso para quebrar pedras são fases seguintes. A cena prévia de Iki preserva as páginas originais; só esconde os atores antigos após o retorno com o recado de Kukui. Fonte: [USUM Parte 5](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_5#Melemele_Grand_Trial). Não executado no motor nesta revisão.

**Ride Pager e Tauros em Iki programados.** O item só funciona após o registro de Hala. Monta e desmonta sem usar a flag de bicicleta, muda a velocidade só em Iki/Rota 1 e cancela em terreno ou mapa não elegível. Segurar o botão de correr ao avançar rompe só a rocha registrada do lado leste da casa ocidental de Iki. O adesivo atrás dela é um registro único, separado da bolsa. O sprite do Tauros já existente é provisório, ainda sem desenho do jogador montado. A prova da fonte encontrou 13 passos até a rocha; colisão, carga, adesivo e reabertura ainda não executados no Game.exe. A caverna de Ten Carat e as rochas das outras áreas não são abertas por este commit.

**Alola Photo Club de Hau’oli — programação em QA.** O detonado USUM coloca a primeira visita entre Hala e Mantine Surf. Essa função de história justifica o interior aprovado; não é uma casa decorativa. MapID **6098 reservado só neste ramo**, sem ocupação distribuída: registro da main, registro de QA, PRs ativos e proposta histórica de Aether foram conferidos; 6094–6097 ficaram fora para não colidir com Aether ou perfis descartáveis. Durante a montagem o índice e o arquivo físico também precisam estar livres, senão o runner para. A fonte visual continua com ID de origem nulo. Entrada usa a porta desenhada (35,21) de Hau’oli, com ida/volta real, recepção, primeira foto simplificada com um Pokémon da equipe renderizada pelo jogo e convite de Hau ao sair. Nenhum arquivo de foto, álbum avançado ou transporte liberado neste passo. [Detonado USUM Parte 5](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_5#Hau'oli_City) · [Introdução ao Photo Club](https://www.gamerguides.com/pokemon-ultra-sun-moon/guide/mini-games/alola-photo-club/introduction).

**Primeira travessia de Mantine e chegada a Akala programadas.** Depois da primeira foto e da indicação de Hau, o instrutor de Big Wave ensina o minijogo 2D: três faixas, ondas, obstáculos, salto e manobras. Só o percurso terminado registra chegada e converte a pontuação em PB pelo saldo nativo; recusar ou cancelar não paga nem transfere. O percurso e a conversão de PB são uma adaptação 2D do jogo-base, ainda sem ranking ou curso reverso. Destino Heahea Beach 6041 e via sul para Heahea City 6002 com arte aprovada intacta; a escada leste segue fechada por Pyukumuku e não há passagem informal. Próximos: encontro do porto, variantes Dexio/Sina e acesso à Rota 4. Compilação local conferiu 40 passos ao instrutor, 16 até Mantine e 31 entre a areia e a saída sul. Nenhuma prova Game.exe ainda. [Big Wave e partida](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_5#Big_Wave_Beach) · [Chegada em Akala](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_7).

**Chegada a Heahea e batalha de Kalos programadas.** Hau cumprimenta na praia; carta/Heart Scale e Soda Pop têm coleta nativa única. No porto, Kukui, Olivia e Mallow dão as boas-vindas. Lillie indica o hotel, depois a batalha usa Dexio (Mime Jr./Espeon) no Ultra Sun ou Sina (Smoochum/Glaceon) no Ultra Moon, ambos Nv. 15, conforme o detonado. Vitória cura uma vez e dá Full Restore; bolsa cheia retém o direito, não repete a batalha. A fala seguinte aponta Paniola pela Rota 4, ainda fechada nesta revisão. Nenhum Cubo Zygarde adiantado; não é a cena de Sun/Moon original. [Detonado USUM Parte 7](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_7) · [Heahea City](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/heahea-city). Checagens offline e prova de motor ainda separadas.

**Corredor terrestre de Akala programado.** Sob as matrizes aprovadas, Rota 4 6013 conecta Heahea 6002 a Paniola 6003 e permite o ramal recíproco do Vale Pikachu 6042. A cancela desenhada na entrada sul de Paniola é originalmente uma cerca sólida: somente o tile central em (26,38) vira evento. Fechado, o evento reproduz o tile de cerca original; depois da chegada autenticada pode abrir com A e o caminho fica atravessável, sem teleporte através da cerca ou alteração do restante da arte. Checagem local: 28 passos de Heahea à saída, 48 e 38 nos dois trechos da Rota 4, passagem de 35 passos ao norte de Paniola. Faltam encontros, itens, treinadores, serviços e Rancho; não executado no Game.exe. [Referência de percurso USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-4).

**Paniola e Rancho: revanche de Hau e cadastro de Stoutland programados.** Hau cura antes da luta, leva Z-Ring e o inicial evoluído Nv. 16 conforme a escolha do jogador, com Normalium Z; Pikachu, Noibat e Eevee seguem a variante registrada no detonado. Só a vitória concede Dire Hit e libera a cancela do Rancho (ida e volta reais). Mallow registra Stoutland no Ride Pager e aponta Lana em Brooklet Hill; o farejo ainda não foi implementado. Terreno do Map6043 preservado, com 35 passos calculados entre a saída do povoado e Hau e 31 desde a chegada ao Rancho até Mallow. Nenhuma prova no Game.exe. [Paniola e Rancho em USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/paniola-town).

**Stoutland Search programado no Rancho.** O Ride Pager usa Stoutland no Map6043 após Mallow, sem alterar Tauros em Iki/Rota 1. Segurar o botão de correr faz a indicação azul/vermelha; agir no ponto próximo rende Repel, Moomoo Milk ou Fresh Water uma vez, pelo inventário nativo. A bolsa cheia conserva o ponto até recolher. Usa o sprite existente de Stoutland como montagem provisória. Localização guiada pelo detonado e pela arte aprovada; 2, 8 e 16 passos entre as abordagens conferidos em fonte. Sem prova Game.exe, sem ativar a saída para a Rota 5 neste commit.

**Rota 5 e entrada de Brooklet Hill programadas.** O Rancho sai ao norte para o trecho sul da Rota 5. Gladion usa Zorua Lv17 com Illusion no começo, Type: Null Lv18 e Zubat Lv17 por último, na ordem do detonado USUM. Vencê-lo abre Brooklet; Hau entrega três Revives em separado, sem travar a passagem se a bolsa estiver cheia. Preserva os mapas 6014/6045 aprovados, a conexão recíproca de entrada e os limites de Rota 8/Lush Jungle fechados. Falta a prova da Lana e as demais ações desta rota. Checagem local de trajetos: 64 passos até a saída do Rancho, 40 até a passagem oeste da Rota 5, 18 até Gladion e 19 do reencontro ao oeste. Sem validação Game.exe. [Detonado USUM Parte 8](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_8).

### Brooklet Hill: Lana e Lapras

No mesmo MapID 6045, Lana orienta o jogador após a primeira ponte e registra Lapras no próximo lago. Os dois pontos de embarque apontam para água navegável do tileset; o retorno para a Rota 5 e todas as camadas aprovadas foram preservados. A autorização vale apenas nesses eventos de Brooklet e não desbloqueia HM ou Surf regional. A prova futura no Game.exe usa somente save descartável: negar embarque antes do registro, remar, voltar ao píer e preservar o registro ao reabrir. Checagem leve das posições e caminhos feita; prova nativa ainda não rodada. Wishiwashi, a câmara do Totem e a recompensa continuam pendentes nesta revisão.

### Brooklet Hill: prova de Lana

Candidata USUM: os Wishiwashi dos lagos 2 e 3 têm níveis 17 e 18; os dois Dewpider são independentes. Os dois cardumes são obrigatórios, sem captura ou fuga no evento. Após o segundo cardume vem a chuva e o acesso recíproco ao setor isolado do mesmo MapID 6045, sem novo ID nem abertura na falésia. Araquanid Lv. 20 usa Water Bubble, Wacan Berry, aura de Speed +1 e as regras SOS do motor com Dewpider e Masquerain. Lana entrega Waterium Z, uma vara de pesca (ID do catálogo Blue: `SUPERROD`) e 10 Dive Balls em transação única. Como referência de ordem e eventos, [Thonky, capítulo Brooklet Hill](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/brooklet-hill). A rota de retorno ainda é a física via Rota 5; a ida opcional ao Centro da Rota 5, pesca em pontos específicos, encontros comuns, treinadores e itens de chão ainda não foram montados. O roteiro de Game.exe e o de reabertura foram programados, não executados.

### Rancho, Rota 6 e Royal Avenue

Nas matrizes aprovadas, a saída sul do Rancho abre quando os dois Sudowoodo reconhecem o marco de Lana. A partir do norte de 6015, o encontro de Hapu/Drifloon e o Drowzee Lv. 17 do recruta liberam a entrada recíproca de Royal Avenue (6004). A fachada do Domo foi ligada à praça; seu interior e a Rota 7 continuam fechados. Esta rodada não entrega ainda a luta opcional da Ultra Recon, os acessos laterais a Paniola/Heahea, os treinadores regulares, serviços/itens ou encontros de grama. Roteiro e ordem: [Thonky, Rota 6](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-6). Prova Game.exe de recusa, derrota, revanche, ida e volta e reabertura escrita para o lote final.

### Battle Royal Dome: saguão e arena

Os dois setores aprovados foram mantidos sem alterar suas matrizes. Ambos usam o dono existente MapID 6056, separados por parede e por uma transferência explícita de ida e volta. A porta exterior é o tile real de entrada na fachada, não o marcador da praça. O acesso à arena exige a apresentação do Mascarado (sprite provisório de Kanto), após a vitória autêntica sobre Skull na Rota 6. A batalha de quatro lados, Kiawe e a Rota 7 continuam fechados. Roteiro de Game.exe para percorrer e reabrir os setores foi escrito, não executado.

### Battle Royal: demonstração jogável candidata

A demonstração é um duelo de quatro lados com Rockruff (Mascarado), Type: Null (Gladion), a evolução correta do inicial de Hau e um Pokémon do jogador. Os três oponentes podem se enfrentar; a rodada termina no primeiro desmaio, mesmo que o jogador perca, e só então registra o resultado. Cancelar não avança. Usa tipos e estatísticas do jogo sem gastar os PP, PS, XP e itens da equipe real. Como o combate padrão organiza dois lados, o simulador é separado: o protótipo tem ataques, precisão, prioridade, Protect e Normalium Z, mas não pretende implementar todos os efeitos, habilidades, itens ou apresentação visual do combate nativo. Ainda falta prova em Game.exe, ligar Kiawe e a Rota 7 e programar a modalidade repetível. [Referência USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_9).

### Kiawe, Rota 7 e entrada de Wela

O capitão só convida o jogador após concluir a demonstração Royal, sem exigir vencer a demonstração. O convite dá acesso físico ao norte da avenida, à Rota 7 e ao sopé de Wela usando matrizes aprovadas. Retornos são recíprocos. Dividing Peak Tunnel segue fechado; o topo do vulcão permanece um patamar separado. Só posições, caminhos e fontes checadas nesta rodada; caminhada e reabertura guardadas para o Game.exe futuro.

### Wela: trilhas entre os patamares e guia

As conexões A, B e C usam os marcos aprovados sem modificar um tile nem juntar os três patamares pelo chão. A passagem C usa o desvio leste, enquanto B leva ao topo, com Kiawe e os Marowak de Alola. Foram montados o guia de cura, uma Hyper Potion e um Antidote com coleta única. A prova, os outros NPCs/itens e a abertura do túnel seguem para as etapas seguintes. A prova em Game.exe de subir, passar por C e voltar ao topo ao reabrir foi apenas escrita.

### Wela: as três danças de Kiawe

A candidata apresenta três comparações de dança no topo. Só acerto mais vitória avança: Marowak de Alola Lv.18, o caminhante David com Magmar, e então **Marowak de Alola Totem** Lv.22 com Speed +2, Thick Club e Salazzle como aliado SOS (não Salazzle Totem de Sun/Moon). Recompensa atômica: Firium Z e dez Quick Balls, com registro do direito a Charizard Glide. O registro ainda não implementa a viagem; o Túnel Dividing Peak continua fechado. Os guardas de escalonamento de Brooklet e Wela pertencem apenas às batalhas roteirizadas na cópia do motor de QA. Provas de recusas, tentativa errada, derrota, três vitórias, Salazzle e persistência foram escritas; nenhum Game.exe executado. Referência: [Pokémon USUM, Part 9](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_9).

### Mohn, Dividing Peak Tunnel e Rota 8

O diálogo de Mohn após a recompensa de Kiawe precede a liberação pela guia. O corredor usa o setor de caverna aprovado 6047 e chega à Rota 8 (6017). O diálogo da dupla Ultra Recon, sem batalha, libera a saída norte. O marcador de história do Poké Pelago não implementa o próprio minigame. Kecleon, Wimpod, itens e os serviços e eventos de Rota 8 ainda precisam ser ligados. A geometria dos acessos e o vínculo com o registro central foram conferidos; Game.exe não disparado.

### Colress, Rota 5 alta e Lush Jungle

Colress entrega um TM43 regional único para Flame Charge. O TM43 padrão de Blue continua ensinando Volt Switch: não houve mudança da base nem de outras regiões. Montadas as passagens recíprocas da Rota 8 para a **parte alta** da Rota 5 e desta para a entrada da floresta, com Mallow na chegada. O lado de Rancho/Brooklet continua separado por desnível; o bolsão de Machamp na Rota 8 não vira atalho. A etapa não implementa ainda a prova de Mallow, o salto de descida, interiores, fósseis ou encontros comuns. Caminhos e geometria foram checados em fonte; Game.exe fica para o lote final.

### Mallow: Bolsa de Coleta e receita

A prova USUM usa Mago Berry, mel e Big Root, nessa ordem. A placa A leva às árvores, B aos arbustos e D às raízes. As transferências ligam somente os marcos aprovados e não conectam artificialmente os setores pelo chão. Mallow oferece uma Bolsa de Coleta regional; o que foi escolhido fica registrado na receita, não vira item regular na mochila. Cozinhar só ocorre depois das três escolhas, e reabrir não as apaga. As batalhas causadas por escolhas erradas e o Totem ainda não foram ligados. Pequena correção de encadeamento: os atores de fases anteriores continuam funcionando antes de suas rotinas subsequentes serem montadas. Verificação de caminhos e fonte, sem Game.exe.

### Mallow: Lurantis e chamada ao laboratório

As escolhas erradas na receita puxam apenas os Pokémon correspondentes; depois da receita vem Lurantis Totem Nv. 24, Speed +2, Power Herb, apoiado por Kecleon e Comfey. O adaptador de encontros usa batalhas reais do motor, com identidade do ator, resultado e SOS verificados, sem alterar encontros comuns; derrota permite nova tentativa sem refazer as etapas vencidas. A recompensa é Grassium Z e dez Nest Balls, sem entrega duplicada. Kukui entrega o TM67 regional Smart Strike (o TM67 original de Blue continua Recycle) e pede a visita ao Laboratório Dimensional; a porta do laboratório ainda não foi montada. Roteiro e rosters: [USUM Parte 10](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_10). Código e mapas apenas em QA, sem Game.exe nesta rodada.

### Heahea leste e Laboratório de Pesquisa Dimensional

Rota 6 e Heahea agora possuem caminho recíproco por marcos aprovados. O retorno da parte alta da Rota 5 usa o degrau de descida já desenhado no tileset, sem abrir subida nem reescrever arte. Os setores do Laboratório Dimensional mantêm as matrizes aprovadas no mesmo MapID 6099, reservado **apenas neste ramo QA** depois de conferir o registro, as revisões em andamento e a ausência do ID no fixture; recepção e sala de pesquisa são separadas pelo elevador. A porta fica na fachada, não no marcador da praça. Burnet, Kukui, Lillie e Hau registram a explicação após a prova de Mallow. Túnel do Diglett continua fechado nesta etapa. Fontes e geometria verificadas; prova de salto, sala/elevador, reencontro e reabertura escrita para o Game.exe posterior.

### Túnel do Diglett e início da Rota 9

Burnet libera a etapa do Túnel do Diglett, onde Olivia orienta o jogador. Hau atua como parceiro provisório da dupla nativa contra Ekans e Salandit, com seu próprio grupo USUM e Z-Crystal da evolução de inicial correta; sua presença é retirada ao sair da luta. Vitória abre a passagem, sem depender de espaço para Max Ether. Looker recebe o jogador na Rota 9 e entrega Thunder Stone uma vez. Konikoni, Memorial Hill e o posto permanecem sem vínculo nesta etapa. A prova de quatro treinadores reais no motor, recebimentos e reabertura está programada, não executada. [USUM Parte 11](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_11).

### Konikoni: joalheria e carta de Olivia

A rua sul de Konikoni recebe quem vem pela Rota 9 depois de Looker. O desenho aprovado tem árvores decorativas diante da porta exata da fachada, então o acesso desta candidata é mediado por um atendente na calçada contígua; não foi cortada nenhuma árvore nem foi inventada uma porta invisível. A joalheria aprovada usa 6100 somente no ramo QA, após conferir o registro e a vaga na fixture. Probopass dá a carta de Olivia e uma Max Potion única; mochila cheia não apaga a carta. Comércio e acesso a Memorial Hill ainda pendentes. [Guia USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/konikoni-city).

### Memorial Hill, Akala Outskirts e Ruínas da Vida

A carta de Olivia autoriza Memorial Hill. O representante Aether pede ajuda com Slowpoke; a vitória sobre o recruta abre Akala Outskirts. Plumeria, com Golbat Nv.26 e Salandit Nv.27, bloqueia a passagem ao exterior das Ruínas da Vida até a vitória. Lillie cura uma vez antes de Olivia. O interior da ruína continua fechado; a grande prova de Olivia e o caminho a Hano são etapas separadas. Sprites alternativos de Aether e Plumeria são provisórios. Geometria e donos foram auditados; a prova física foi escrita, não executada.

### Grande prova de Olivia

A batalha ocorre no exterior das Ruínas da Vida após a cura de Lillie. O time USUM é Anorith e Lileep Nv.27 e Lycanroc Noturno Nv.28 com Rockium Z. A derrota preserva a revanche; a vitória libera a entrega única do Rockium Z, registra o selo de Akala no estado regional e gera a indicação para Hano. Não foram alteradas insígnias/caps globais nem antecipado o acesso ao interior da ruína ou ao resort. A prova Game.exe foi escrita, ainda não executada. [Time USUM de Olivia](https://bulbapedia.bulbagarden.net/wiki/Olivia).

### Charizard Glide regional

O Ride Pager oferece Charizard após o registro autêntico de Kiawe. A candidata usa a transferência/animação de voo do motor sem inserir Charizard na equipe, limita destino a exteriores já visitados, checa a vaga física de pouso, não atravessa regiões e conserva as opções de Tauros/Stoutland onde elas já existiam. O roteiro de QA cobre recusa de interiores/IDs externos, cancelar e pousar em Heahea depois de Olivia, sem tocar em saves reais. Voo ainda não testado no Game.exe; destinos adicionais não foram habilitados automaticamente.

### Hano Grand Resort, praia e convite de Faba

A ponte usa o acesso leste já desenhado de Heahea e funciona após a vitória e recompensa de Olivia. O resort e a praia usam seus próprios MapIDs aprovados; o salão aprovado, que referenciava o dono 6054, tem uma reserva filha 6101 só na candidata QA, porque usa o tileset Mansion interior e não substitui o exterior. Hau e Faba ficam no salão, com o convite inicial sem embarque prematuro. Serviços da praia, itens e barco ficam pendentes. A prova física de Heahea, praia, saguão, convite e volta ainda não rodou no Game.exe. [USUM parte 13](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_13).

### Primeira visita ao Paraíso Aether

Faba pede confirmação para embarcar em Hano. A balsa leva às docas aprovadas 6088; a recepção e o jardim coberto só se conectam pelo elevador do MapID 6089. A conversa com Faba/Wicke precede a apresentação de Lusamine. Nesta rodada a visita termina antes de Nihilego; laboratórios 6090, mansão 6091 e exterior continuam fora da fase. Os três rostos da Fundação usam sprites provisórios. O roteiro para Game.exe confirma recusa, balsa, elevadores e reabertura, mas não foi disparado.

### Nihilego e despedida do Paraíso Aether

A primeira Ultra Beast aparece como “???” no jardim, com o time USUM Lv.27, Beast Boost, Defesa +2 e sem captura, fuga ou registro prematuro de espécie. A configuração é restrita ao encontro roteirizado e não muda Nihilego de outras áreas. A vitória apresenta a dupla correta da Ultra Recon e encaminha às docas. Wicke entrega o TM29 regional reutilizável Psychic; o item de Blue conserva seu formato e seus dados. Embarque para Ula'ula fica para a próxima etapa. Prova de Game.exe escrita mas não executada. [USUM Parte 14](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_14).

### Chegada a Ula'ula: Malie, Hau e jardim

Wicke oferece o barco de Ula'ula depois do encontro de Nihilego e da entrega de Psychic. Malie usa o cais aprovado. Hau tem o time USUM com evolução do inicial e Eevee corretas, Noibat, Tauros e Raichu de Alola; seu Lycanium Z não se duplica e a mochila cheia não apaga o acesso ao jardim depois da vitória. Kukui indica o ônibus de Hokulani. Outer Cape é um desvio acessível pela conexão noroeste aprovada. A biblioteca, ônibus e as demais interações entram nas próximas etapas. Game.exe não disparado. [Guia USUM de Malie](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/malie-city).

### Biblioteca de Malie

Depois de falar com Kukui no jardim, Lillie apresenta a ida à biblioteca. Os dois andares aprovados foram montados juntos na reserva 6102 só do QA, com a escada separando os andares. A porta segue a fachada existente. Acerola encontra A Luz de Alola e a conversa registra o passo para a Rota 10. Os outros eventos/itens da biblioteca e os acessos à Rota 10 continuam pendentes. A prova física e de reabertura foi escrita, não executada.

### Rota 10 e ônibus para o Monte Hokulani

Após a leitura em Malie, Rota 10 e o Monte Hokulani usam as matrizes aprovadas. Houndour e Golbat dos recrutas são batalhas distintas, em ordem, antes de Kukui liberar o ponto. O ônibus pede confirmação; as paradas do cume e da base retornam pela estrada autorizada. No cume Kukui comenta a futura Liga, e Molayne dá Steelium Z somente uma vez. A entrada do observatório e os Charjabug continuam para a próxima etapa. Roteiro Game.exe e reabertura foram escritos, não executados. [Detonado USUM do monte](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/mount-hokulani).

### Observatório: antes da prova de Sophocles

Os quatro setores aprovados (saguão, corredor, sala de instrumentos e sala da grade) usam o MapID canônico 6060 e não se conectam por cortes de terreno. Sophocles pede a procura de três Charjabug; dois aparecem perto do centro, e o terceiro só se revela ao lado do ônibus depois dos dois primeiros. As coletas são marcadas na história, não capturas ou itens da mochila. A porta colorida só abre depois de voltar a Sophocles. Grade e batalhas ainda não implementadas nesta revisão. Prova Game.exe preparada, ainda sem executar.

### Prova de Sophocles

Os três circuitos têm grade 3×3, quatro rotações anti-horárias, reinício e opção de sair sem perder a montagem. A apresentação da grade foi adaptada a uma interface de opções 2D. A verificação leve confirma as sequências do detonado e a reversibilidade de quatro giros no mesmo canto. As linhas corretas chamam Elekid Nv.29, Electabuzz Nv.30 e Totem Togedemaru Nv.33 (Defesa +2, Sitrus Berry, Skarmory e Dedenne). Ninguém pode capturar durante a prova. Sophocles entrega Electrium Z, e Molayne entrega a Máscara do Professor só depois. A entrega a Kukui e o encontro com Guzma não foram antecipados. Sem Game.exe. [USUM Parte 16](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pokémon_Ultra_Sun_and_Ultra_Moon/Part_16).

### Retorno ao Jardim de Malie (USUM)
Depois de Sophocles, o ônibus volta pela Rota 10. Kukui recebe a máscara de Molayne uma vez e apresenta Guzma, com Golisopod e Masquerain no nível 34. Após derrota há nova tentativa; a vitória habilita o próximo trecho. Kukui entrega o cristal da evolução do inicial sem duplicar ou bloquear o corredor se a bolsa lotar. A matriz aprovada não muda e nenhum MapID novo é usado. Rota 11 não montada nesta rodada. [Detonado USUM, parte 17](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_17). Provas de motor preparadas, não executadas.

### Rota 11 (6020, USUM)
A matriz Kanto aprovada foi ligada a Malie pelo sul, com volta pelo mesmo acesso. Foram programados cura pelo guia, quatro batalhas (Alyssa e Sho em dupla), oito itens no mapa, TM66 de Alvaro e encontros diurnos/noturnos nas 92 células de grama alcançáveis verificadas na compilação local. Rota 12 ficou fechada até a montagem separada. Ainda pendem Roto Prize Money, SOS/Island Scan e verificação no motor. [Fonte visual aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/alola/redesign-route-11/docs/alola/rota-11-v01).

### Rota 12: Electrium Z, Hapu e Galope de Mudsdale (6021, USUM)
A saída leste da Rota 11 verifica Electrium Z e o estágio anterior. Hapu registra o galope no Ride Pager existente, sem dar outro item nem mudar o sistema de bicicleta. A colisão exige Mudsdale montado em quatro células de passagem comprovadas na matriz aprovada; o trajeto de volta usa a mesma superfície. Blush, praia e Rota 13 seguem fechados até suas próprias etapas. Sem Game.exe nesta rodada.

### Rota 13 (6022, USUM)
O oásis conecta à parte baixa da Rota 12. O primeiro passo pela entrada aciona o aviso de Gladion sobre Cosmog e entrega a Max Potion de Hau, com retirada posterior se a bolsa estiver cheia. Moon Stone, Rare Candy e Guard Spec. têm eventos sem duplicação. Haina continua com guia e bloqueio até a prova de Acerola. Tapu Village/ramais, pesca, motel e adesivos são etapas separadas. [Detonado USUM, parte 17](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_17).

### Tapu Village (6007, USUM)
Entrada e saída reais pela Rota 13. Hau e a dupla Ultra Recon da edição falam de Lanakila e Necrozma; o alto de Lanakila fica fechado. Angus enfrenta o jogador com Shelgon, Sliggoo e Gabite (Lv. 36) e entrega Choice Specs uma só vez. 86 células de grama acessíveis; tabelas por edição e horário, incluindo Vulpix de Alola em Ultra Sun e Sandshrew de Alola em Ultra Moon. Rotas 14/15, Centro e outros serviços ficam para suas etapas. [Detonado USUM, parte 18](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_18).

O desafio opcional de Angus exige 160 lutas contra treinadores e a ativação de uma habilidade do próprio time. O monitor de habilidade em Alola deve iniciar junto com a campanha na integração final; a futura prova de elegibilidade usa apenas o perfil descartável, restaurando seus contadores. [Referência do requisito](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/tapu-village).

### Rota 15 e pátio da Aether House (6024 e 6067, USUM)
Tapu Village conecta-se ao trecho seco da Rota 15; a rota leva ao pátio da Aether House pelo ponto confirmado (43,29). O caminho por terra não alcança a praia alta nem a Rota 16. A porta frontal conserva a arte aprovada e fica fechada até a integração do vestíbulo. A prova futura percorre as duas costuras nos dois sentidos com a visita a Tapu Village já registrada.

### Interior da Aether House (6103, filho QA de 6067)
O MapID 6067 mantém pátio e fachada; 6103, reservado no registro antes de usar, contém vestíbulo e brinquedoteca separados com o atlas aprovado General. Hau acompanha a entrada; Hunter usa Elekid Lv. 32 e permite revanche. Após a vitória, Acerola se apresenta e indica a Rota 14. Oranguru está na recepção. A Rota 14 não é aberta por essa visita: falta a cena externa de Lillie e do recruta Skull. Provas de derrota, vitória, vínculos entre salas e persistência só preparadas para a rodada futura no Game.exe.

### Lillie e Team Skull no pátio da Aether House
A estreia da cena depende de Acerola, no interior, indicar a prova. O recruta de Drowzee Lv. 33 aceita revanche e só sai após vitória. As cinco Luxury Balls de Lillie podem ser retiradas depois se a bolsa estiver cheia, sem travar a história ou duplicar o prêmio. A Rota 14 ainda não é compilada nesta rodada. [Roteiro USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/tapu-village).

### Rota 14 e pátio do Megamart (6023 e 6066, USUM)
A vitória em defesa de Lillie libera a Rota 14 pelo sul de Tapu. Acerola explica o Poké Finder; o litoral oferece uma Max Potion e acesso pelas escadas até a fachada do Megamart. O setor marítimo permanece separado do caminho de terra, e a porta interna fica fechada até instalar a prova. Pendem Frillish, demais itens/treinadores e a validação nativa em lote.

### Interior do Megamart abandonado (6104, filho QA de 6066)
Salão e sala escura preservam o atlas Mansion interior. A adaptação 2D do Poké Finder exige a instalação anterior no Rotom Dex; cada uma das três fotos inicia o combate da área (Gastly, Haunter e Gengar Lv. 30 nessa ordem). A falsa Acerola abre a sala do fundo só depois da foto correta. O Totem Mimikyu e os prêmios serão implementados na próxima etapa; todo teste de motor fica para o lote combinado. [Detonado USUM, parte 18](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_18).

### Totem Mimikyu e encerramento da prova de Acerola
Mimikyu Nv. 35 usa Disguise, Lum Berry e a aura nativa de +1 nos cinco atributos de combate. Banette e Jellicent são aliados distintos; o primeiro depende do HP de Mimikyu, e nenhum volta após cair. A vitória retorna à porta real, onde Acerola dá Ghostium Z e dez Dusk Balls (com retirada posterior se lotar). Aisles passam a ter encontros pós-prova. Mimikium pós-Nanu e a montagem de Haina ficam separados. A prova Game.exe foi preparada e não executada.

### Segunda visita à Aether House e Grimsley
Após Ghostium Z, a volta ao pátio aciona a revanche de Plumeria (Golbat Lv. 37 e Salazzle Lv. 38). A criança na recepção pede o resgate de Yungoos em Po Town. Grimsley registra Sharpedo Jet junto à praia, depois do jogo de moeda, sem duplicar o Ride Pager. O registro não abre por si só a água nem a Rota 16: a travessia nativa e as rochas são a próxima fase. [Detonado USUM, parte 19](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_19).

### Sharpedo Jet e Rota 16 (6025)
Com a licença de Grimsley, o Ride Pager inicia o Surf nativo no ponto de embarque da Rota 15. O caminho costeiro usa água real da matriz e não permite subir a pé; há uma rocha quebrável ao acelerar. Desembarcar na praia norte libera a passagem para a Rota 16. A volta e a persistência da rocha e do desbloqueio foram incluídas na prova futura. Centro, base Æther e Ula’ula Meadow ainda não começam nesta rodada.

### Prado de Ula'ula e Rota 17 (6068 e 6026)
Faba avisa da Team Skull ao entrar pelo caminho de madeira. O prado conecta Rota 16 e Rota 17 e tem Repeat Ball, Adrenaline Orb e encontros limitados aos 14 grupos de flores identificados na matriz. A Rota 17 ganhou grama comum, posto visível e trilha até a entrada de Po Town. O portão continua fechado até a batalha em dupla e a entrada com Nanu; o Lago não abre por esse trabalho. [Roteiro USUM, parte 19](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_19).

### Portão de Po Town (Rota 17 → 6008)
A batalha do portão usa dois adversários nativos, Pawniard e Scraggy Lv. 36. A derrota permite revanche; uma vitória não abre por si só a cidade. Nanu aparece após a dupla e autoriza a entrada. A faixa aprovada de Po Town liga a entrada à fachada de Shady House, fechada até sua etapa. Guardas da própria vila, Centro, itens, cercas, interior e Game.exe seguem pendentes. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_20).

### Shady House (6070): andares e senhas de USUM
Os três setores aprovados usam Mansion interior, com térreo e andar de pistas ligados pela escada. As respostas de Ultra Sun/Ultra Moon são Poison Jab, Bounsweet, Tapu Cocoa e **Não**. A versão Sun/Moon não libera a porta. O pacote aprovado não contém a varanda/telhado: a sala de Guzma fica isolada até ligar a passagem correspondente, sem atalho. [Detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/shady-house).

### Varanda e telhado de Shady House (6105, filho QA de 6070)
O setor novo usa somente os tiles de Kanto já presentes no projeto. O desenho segue a varanda curvada de pedra e o trecho para leste sobre tábuas; a janela real leva ao quarto já aprovado. [Captura de USUM, só como referência](https://www.gamerguides.com/assets/media/17/134/pokemon_usum_totem_sticker_084.jpg) e [trajeto no detonado](https://www.gamerguides.com/pokemon-ultra-sun-moon/guide/walkthrough/ulaula-island/shady-house). O mapa regenera de forma idêntica; sem as duas células centrais da ponte não há caminho à janela. Guardas na antessala não lutam. A recruta do telhado e Escape Rope já estão programados, mas o duelo de Guzma e o resgate são separados.

### Guzma e Yungoos na Shady House
O duelo de USUM tem Golisopod, Masquerain e Pinsir, todos no nível 41. A derrota não solta Yungoos; a vitória libera o Pokémon da criança sem adicioná-lo ao grupo. Buginium Z fica separado no baú. Na saída, Nanu cura o grupo e Acerola leva Yungoos à Aether House. Próxima etapa: a volta à casa, o sequestro de Lillie/Nebby e Gladion. [Roteiro da parte 20](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_20).

### Volta a Aether House e convite à grande prova
A missão de Yungoos era uma distração: Hau relata que Plumeria levou Lillie e Nebby. Gladion desafia o jogador com Golbat e Zoroark no nível 42 e Type: Null no nível 43; o roteiro preserva a revanche. Nanu aguarda do lado de fora, revela ser kahuna de Ula'ula e pede que o jogador vá a Malie. Ainda não dispara a grande prova. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_20).

### Grande prova de Nanu, no cais de Malie
Malie se torna destino de Charizard só depois de uma visita real; o pátio da Aether House é um ponto de partida, sem alterar o Ride Pager de Mudsdale ou Sharpedo. Nanu traz Sableye e Krokorok Lv. 43 e Persian de Alola Lv. 44 com Darkinium Z e o anel de Z válido para o motor. A vitória cura a equipe e permite recolher Darkinium Z e o selo de Ula'ula uma vez. Gladion pede o resgate em Aether Paradise; o barco ainda não sai nesta etapa. A prova futura checa a elegibilidade Z de Persian, sem afirmar que ela já foi exercitada no motor.

### Segunda visita a Aether Paradise: balsa e docas
Após Nanu e a solicitação de resgate, Gladion oferece a travessia com Hau. A recusa mantém o jogador em Malie. O barco desembarca no mesmo MapID 6088; os funcionários substituem a recepção da primeira viagem por seis duelos. As vitórias ficam registradas separadamente; o elevador só volta a mover para 1F após as seis, e o jardim não vira um atalho. O ramo ainda não contém os itens de B1F, o duelo de Faba nem os laboratórios; o teste real de barco e duelos está preparado, não executado. [Detonado USUM, parte 21](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_21).

### Itens do cais e primeira luta contra Faba (1F)
Rare Candy, X Sp. Atk e o TM06 regional de Toxic ficam no mesmo cais e não se perdem com a bolsa cheia. O TM06 global não é modificado. Faba usa Hypno Lv. 43; derrota não libera o elevador de B2F. Este trecho prepara o sinal de vitória, não abre B2F por atalho. O retrato de batalha e sprite de campo são provisoriamente os de funcionário Aether já existentes no projeto. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_21).

### Laboratórios B2F (6090): acesso e recepção de Hau
Após vencer Faba, o mesmo elevador usado para conservação durante a primeira visita passa a descer ao B2F. Corredor e salas A/B são setores fisicamente separados da arte aprovada, sem outro MapID. Hau entrega um Max Revive após dividir a investigação com Gladion; bolsa cheia adia só o item, não a conversa. As duas salas ainda ficam fechadas até receberem seus bloqueios, batalhas e pistas. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_21).

### Investigação dos laboratórios
Muk de Alola, Magneton e Porygon2 (Lv. 41) bloqueiam o avanço até o Laboratório B. Lá, Hau e seu Raichu de Alola Lv. 42 ajudam contra Huntail e Gorebyss. Sem vencer a dupla não há acesso aos documentos que ligam Cosmog às passagens. O computador tem notas opcionais, e o Full Restore fica no Laboratório A, que só abre depois da descoberta sobre Cosmog. O efeito do aliado se limita à batalha. [Detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/aether-paradise).

### Contra-ataque em 1F: Hau, Gladion e Faba
O regresso com as anotações de Cosmog inicia três duplas: Hau contra Lileep/Anorith; Gladion contra Magmar/Houndoom e Electabuzz/Manectric; Hau contra Faba (Claydol, Bruxish e Hypno) e seu reforço (Ledian e Pupitar). Wicke cura uma vez após a primeira rodada. O estado registra a autorização da porta norte apenas após a terceira vitória, ainda sem transferir aos jardins. Em Type: Null e Tauros, Pursuit usa Payback somente quando o catálogo do Blue não possui o golpe original, sem modificar o catálogo. [Detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/aether-paradise).

### Jardins de Aether Paradise (6091)
O portão norte da recepção só conecta aos jardins após as três duplas. A arte exterior aprovada não foi redesenhada: jardim e plataforma sul continuam separados. O norte já tem encontro com Hau, retorno à recepção e dois Full Heal, um de cada lado. A mansão permanece fechada e a plataforma sul ainda não recebe acesso. [Referência visual arquivada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/9ff1b388dd3d7870a96fe30ce67738455e38c780/docs/alola/exteriores-lote-v01/23-aether-paradise.json).

### Equipe Skull e Guzma diante da mansão
Golbat e Raticate de Alola (Lv. 42) abrem a sequência; o terceiro recruta só avisa que Gladion perdeu. Aqui Guzma usa quatro Pokémon Lv. 45, incluindo Vikavolt, sem reutilizar o time de três da Shady House. A derrota permite revanche; apenas a vitória marca autorização da mansão, ainda sem montar seus interiores. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_21).

### Mansão: dois setores aprovados e o último guarda Ultra Recon
O exterior mantém o proprietário 6091. Os dois interiores usam tilesets diferentes; os filhos técnicos 6106 (vestíbulo) e 6107 (câmara) foram registrados após checar o registro central, main, ramos Aether/Alola e a lista de mapas da fixture. A porta real do jardim exige vencer Guzma. Dulse em Ultra Sun ou Soliera em Ultra Moon usa Poipole Lv. 47 no vestíbulo. Uma derrota não abre a câmara; a vitória abre ida e volta. Os sprites de campo do Recon ainda são os provisórios já usados na campanha de QA. Lusamine e a cena de Nebby vêm na etapa seguinte.

### Lusamine, a passagem e Nebby
Após Lillie confrontar Lusamine, a batalha usa seus cinco Pokémon de USUM no Lv. 47. Derrota não dispara a passagem. Vitória inicia a cena de fuga de Lusamine e Guzma e muda a página visual de Nebby de Cosmog para Cosmoem, sem capturá-lo nem modificar a Pokédex. Dulse/Soliera explica o papel de Necrozma e de Solgaleo/Lunala conforme a edição. A fenda não é um teleporte para o jogador nesta etapa. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_21).

### Amanhecer em Aether e primeira chegada a Poni (6009)
Lillie encerra a noite; Gladion indica o cais e entrega uma única Master Ball. Se a bolsa estiver cheia, o item pode ser buscado depois sem travar a viagem. A balsa parte das docas de Aether e chega ao píer sul aprovado de Seafolk Village, com volta pelo mesmo circuito. Lillie e Mina encaminham ao interior para buscar Hapu, mas a saída norte não transfere antes da montagem de Poni Wilds. Mina usa sprite provisório já disponível. Pescaria, barcos de comércio e outros serviços ainda não foram ligados. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_22).

### Primeiras travessias de Poni: Wilds (6074) e Beach (6073)
A indicação da Mina libera a saída norte de Seafolk. A praia fica como desvio e tem volta física, sem obrigar o jogador a ir até lá. Onde a borda desenhada é sólida, a passagem fica no último tile seco dentro da saída aprovada; nenhuma camada de arte foi alterada. Ancient Poni Path continua fechado até sua própria montagem. Encontros, treinadores e itens vêm na etapa seguinte. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_22).

### Fauna de grama em Poni Wilds
A tabela de USUM usa Lv. 41–44 com Granbull 20%, Pelipper 30%, Gastrodon East 10%, Furfrou 20% e Inkay 20%. O código só habilita o encontro nas células de grama verificadas, não em passagens, praia ou trilha. O Crabrawler das frutíferas e Greninja de Island Scan não foram misturados na tabela regular. A amostra nativa permanece preparada para o lote final. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_22).

### Poni Wilds: treinadores e prêmio de Julia
Elwood, Cara/Douglas, Lindsey, Kekoa e Fil usam as equipes de USUM; a dupla precisa de dois Pokémon aptos e não concede um parceiro inventado. Lindsey tem Toxapex com Poisonium Z. Julia só luta depois dos cinco desafios e usa as quatro formas de Oricorio Lv. 46 com Focus Sash; entrega uma Focus Sash, com resgate posterior se faltar espaço. Cara e Julia usam sprites provisórios já presentes no jogo. Os encontros selvagens e os mapas não foram trocados para montar os treinadores. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_22).

### Objetos de Poni Wilds e Poni Beach
Rare Candy oculta, Max Potion, Dusk Stone e adesivo no muro foram posicionados na versão de USUM, e Poni Beach recebeu Max Repel. Um item que não cabe na bolsa fica onde estava; o adesivo salva separadamente. Pérolas regeneráveis, minigame de Mantine e os montes de frutas não foram tratados como itens de coleta única. [Poni Wilds, itens de USUM](https://www.serebii.net/pokearth/alola/poniwilds.shtml).

### Três montes de frutas em Poni Wilds
Os três grupos usam os itens de USUM, podendo começar com Salac, Petaya ou Liechi no monte grande. Crabrawler Lv. 41–44 fica separado da tabela de grama e a batalha permite captura. A coleta só é registrada após todos os itens caberem; a vitória não é repetida no mesmo dia. O próximo dia regenera a pilha; voltar o relógio não entrega outra coleta. A frequência de pilhas grandes é adaptação (não afirma chances extraídas da ROM); este estágio protege os três montes com Crabrawler. [Frutíferas de Poni Wilds](https://bulbapedia.bulbagarden.net/wiki/Poni_Wilds#Berry_piles).

### Ancient Poni Path (6075) e encontro com Hapu
A ligação com Poni Wilds usa os últimos tiles secos na divisa compartilhada do desenho aprovado. Hapu conta que Poni ainda não tem kahuna e sai com Mudsdale. Sua avó aponta o caminho às Ruínas da Esperança; Machamp Shove e a ligação à costa ainda não são concedidos por esta etapa. Os acessos norte e leste continuam fechados. [Detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/ancient-poni-path).

### Ride Pager: registro de Machamp
A avó de Hapu registra Machamp após indicar as Ruínas da Esperança. O Ride Pager monta/desmonta em 6075 e a licença persiste sem persistir a montaria. Não foi criada uma pedra só para a demonstração: o botão de empurrar fica reservado ao quebra-cabeça real das ruínas, a ser montado no setor próprio. A escolha de Tauros, Charizard, Sharpedo, Mudsdale e Stoutland não muda nos mapas anteriores.

### Costa e aproximação às Ruínas da Esperança (6076/6077)
A passagem sul de Ancient Poni Path leva à costa quando Machamp já está registrado. O último tile seco a leste da costa conecta ao corredor exterior das ruínas, com retornos em ambos os trajetos. Lillie e Mudsdale aguardam do lado de fora; a porta interna não pode ser usada até montar o quebra-cabeça. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_23).

### Quebra-cabeça de Machamp nas Ruínas da Esperança
O registro mantém 6077 no exterior e prova a reserva do filho 6108 para os dois setores internos. O tileset compartilhado bloqueava até o piso; um alias exclusivo abre só o tile de piso 384 sem tocar na paleta original. Dois desenhos de pedra viram blocos móveis e um encaixe foi ajustado à coluna já transitável. Machamp precisa empurrar o primeiro bloco ao norte, o próximo a leste e depois ao norte até o encaixe. A câmara exige as duas etapas e guarda o estado ao salvar. Hapu, os eventos da cerimônia e a balsa seguinte ainda não foram ligados nesta rodada. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_23).

### Cerimônia de Hapu e retorno a Seafolk
Tapu Fini reconhece Hapu após o puzzle. A Pedra Cintilante fica com ela; não há captura de Tapu Fini nem item indevido no inventário. O diálogo distingue a flauta que Lillie já tem e a que falta conforme Ultra Sun ou Ultra Moon. Após sair das ruínas, Charizard pode levar o jogador ao píer já visitado de Seafolk, sem criar um atalho a Exeggutor. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_23).

### S.S. Magikarp e Exeggutor Island
Depois da cerimônia, o chefe de Seafolk leva o jogador à ilha aprovada 6078. A balsa atraca no píer oriental e pode voltar ao mesmo ponto de Seafolk. Lillie apresenta o problema dos Exeggutor; os três confrontos de Pinsir, a subida pelo Exeggutor e a flauta ainda são etapas separadas. O sprite provisório do chefe usa o treinador veterano já disponível. [Detonado USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/exeggutor-island).

### Três resgates de Exeggutor
Cada Exeggutor aciona um Pinsir selvagem próprio (dois Lv. 42, um Lv. 43). Fuga/derrota não contam; vencer ou capturar libera apenas o Exeggutor correspondente. Após os três, Lillie orienta a procurar o que consegue erguer o jogador. O teste de captura nativa está preparado, não executado. [Eventos selvagens de USUM](https://bulbapedia.bulbagarden.net/wiki/List_of_in-game_event_Pok%C3%A9mon_in_Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon).

### Flauta de Exeggutor Island
Após os três resgates, um Exeggutor transporta o jogador entre pé e topo do patamar. A flauta do pedestal requer confirmar a retirada: Sun Flute em Ultra Sun, Moon Flute em Ultra Moon. A outra fica com Lillie. Os itens usam IDs regionais e não substituem as flautas normais do Blue. Se a bolsa estiver cheia, a flauta fica no lugar. A saída retorna a Seafolk de barco, sem liberar o cânion antes de sua ligação.

### Retorno de Exeggutor e bloqueio Skull em Ancient Poni Path
Os recrutas usam as equipes de **USUM**: Ekans Lv. 45, depois Fomantis, Mareanie, Houndour, Golbat e Raticate de Alola, todos Lv. 45 (não as equipes de Sun/Moon). Plumeria pede o resgate de Guzma, oferece um Poisonium Z, e Lillie cura uma vez. O prêmio pode ser retirado depois se a bolsa estiver cheia. O mapa do cânion ainda é uma etapa separada. [Tabela de USUM](https://bulbapedia.bulbagarden.net/wiki/Ancient_Poni_Path#Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon_2), [golpes](https://www.serebii.net/pokearth/alola/ancientponipath.shtml).

### Entrada de Vast Poni Canyon (6079)
A saída norte exige a flauta e a sequência de recrutas/Plumeria/Lillie. No setor baixo do cânion, Hapu leva ao último duelo de Dulse ou Soliera, com Poipole Lv. 49. Lillie cura e oferece um Max Revive com resgate posterior se faltar espaço. Cavernas, pontes, trial e altar continuam selados até seus setores próprios. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_24).

### Galerias aprovadas de Vast Poni Canyon (filho 6109)
A passagem baixa sai no patamar intermediário, que tem só dois tiles secos e é separado do caminho externo. Dali entra-se na segunda galeria e sai-se no nível superior. As três matrizes aprovadas compartilham o filho técnico 6109, mas não se tocam: o setor de Dragon’s Den fica selado. A arte aprovada não traz uma terceira galeria geral distinta; o roteiro e a conexão da terceira travessia não estão certificados por este commit.

### Terceira galeria de Vast Poni, adaptação funcional de QA
O desenho de USUM mostra a entrada curva, o salão de blocos, a escada e o lago subterrâneo ao norte. Essa passagem recebeu um setor autoral separado (filho 6110), usando as tiles existentes, sem copiar pixels da referência nem substituir os setores já aprovados. No ramo de QA, Machamp empurra o bloco antes de a escada ligar os dois níveis. Não há cenário de surfe ou atalhos do lago ativados nesta rodada. [Mapa de USUM usado como referência](https://pente.koro-pokemon.com/usum/map-poni-no-daikyoukoku.shtml).

### Treinadores do vale final
Hiroshi, Heather e Eric marcam três vitórias separadas depois de atravessar a terceira galeria. A cura de Lillie acontece depois dos três confrontos e marca a entrada futura da prova sem capitão, ainda sem desviar ao altar. [Sequência de USUM](https://pente.koro-pokemon.com/usum/map-poni-no-daikyoukoku.shtml).

### Revisão dos roteiros Game.exe: escadas, portas e portais
Os portais invisíveis existentes são eventos de **Ação**, não de contato. Antes da rodada de Game.exe, os roteiros de Aether e Poni passaram a caminhar até a casa de entrada, virar para o portal, acionar o evento registrado e só então verificar destino e direção. Os passos normais e a movimentação real de Machamp continuam usando movimento. Não houve alteração de mapas/campanha nem execução de Game.exe nesta correção.

### Prova sem Capitão: Dragon’s Den
A inscrição abre a prova mediante escolha. Jangmo-o Lv. 42 e Hakamo-o Lv. 44 são emboscadas de contato no corredor. Kommo-o Lv. 49 traz Roseli Berry, aura de +1 em cinco atributos e SOS Noivern/Scizor adaptativos pelo HP. Capturas durante a prova ficam desativadas. A vitória e o recebimento de Dragonium Z são separados para que uma bolsa cheia não perca o cristal. A condição de saída é verdadeira só com o cristal, mas o altar ainda não foi conectado nesta revisão. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_24).

### Altar da edição (6080) e primeira luta com Necrozma
Dragonium Z libera a escadaria, e Lillie toca a flauta oposta à do jogador. Nebby evolui para Solgaleo em Ultra Sun ou Lunala em Ultra Moon. A fusão usa Dusk Mane/Dawn Wings Lv. 50 conforme a edição, sem captura. Tanto a vitória quanto a derrota legítimas levam à partida de Necrozma e à fala do Esquadrão Ultra. Os dois caminhos de resultado têm roteiros separados para o Game.exe; a viagem por Ultra Warp Ride é a próxima fase. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_25).

### Primeira Ultra Warp Ride e Ultra Megalopolis
A viagem de história usa a montaria emprestada da edição oposta. A adaptação de QA usa setas no teclado, três faixas, orbes de energia, obstáculos e fendas brancas. Perder a fenda ou cancelar mantém o jogador no altar, sem conceder montaria. As fendas brancas da primeira viagem chegam à mesma Ultra Megalopolis (6092) e ao encontro na praça. A física tem teste leve de código; a tela e o fluxo do Game.exe foram preparados, ainda não executados. A torre permanece fechada. [Ultra Warp Ride de USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_25#Ultra_Warp_Ride).

### Megalo Tower (6093)
A praça de Ultra Megalopolis conecta ao saguão aprovado. O elevador chega à plataforma em um setor separado do mesmo MapID, com ida e volta e sem passagem por fora. O ponto de aproximação ao chefe ainda não inicia combate; Ultra Necrozma e restauração da luz são a próxima etapa.

### Ultra Necrozma na plataforma
O confronto utiliza a forma Ultra no nível 60, Neuroforce, seus quatro golpes e aura de +1 em cinco atributos, sem SOS, fuga ou captura. O perfil Psíquico/Dragão só vale para o inimigo deste evento: nem o catálogo do Blue nem seus outros encontros mudam. Derrota permite nova tentativa; só a vitória encerra o evento e restaura a luz. O sprite de campo é a base já disponível, provisória. O roteiro futuro de Game.exe cobre derrota, revanche, tipagem efetiva, vitória e reabertura. Poipole e o retorno ainda não estão nesta rodada. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_25#VS_Necrozma_2).

### Retorno da Ultra Megalopolis
Depois da vitória, Phyco (US) ou Zossie (UM) oferece Poipole Lv. 40 uma vez, sem obrigar aceitação. O acompanhante abre o retorno ao altar; Lusamine entrega três Beast Balls uma única vez e mantém a entrega disponível se a bolsa estiver cheia. Lillie se despede para acompanhar o tratamento de Nebby. O Esquadrão conserva a revisita por fenda branca com escolha de montaria, sem mudar o destino da primeira viagem. Outros mundos das fendas não estão incluídos. A geometria da torre, da praça e do altar foi checada em fixture, sem Game.exe; o roteiro futuro cobre recepção opcional, retorno, bolsa cheia, entrega e reabertura.

### Casa-barco de Mina (6111)
O interior aprovado nº 23 não tinha ID. A reserva técnica é filha de Seafolk Village (6009) e não toca a travessia do S.S. Magikarp. A saída leva ao mesmo cais leste; a entrada só abre após voltar e receber a recompensa no altar. O Ride Pager permite o voo ao píer já visitado, não diretamente ao interior. Próximos eventos: batalha com Mina, sete pétalas e Totem Ribombee. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_26#Mina's_trial).

### Início da prova de Mina
Mina começa na casa-barco com Mawile, Granbull e Ribombee, nível 51, habilidades, golpes e Fairium Z do detonado de USUM. Derrota permite revanche; vitória e entrega da Pétala Rosa são passos separados para preservar a entrega com bolsa cheia. O retrato provisório usa o sprite Kanto permitido; os próximos eventos são os capitães, não atalhos para Hapu. O percurso interno passou na checagem de geometria; o Game.exe correspondente ainda não rodou.

### Cemitério de Hau’oli e Pétala Laranja (6033)
A entrada é um desvio de Rota 2 e não depende de Big Wave Beach. Mantém a âncora do desenho; o retorno usa o primeiro piso caminhável (uma casa para dentro do limite). Depois da Pétala Rosa aparecem Hau com Max Elixir e Ilima com Gumshoos, Smeargle e Komala Lv. 51. Derrota não avança; a bolsa cheia não obriga repetir a batalha para receber a Pétala Laranja. Outros encontros/itens do cemitério são um bloco separado. Checagem de geometria passou, prova Game.exe não rodada. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_26#Hau'oli_Cemetery).

### Lush Jungle: Pétalas Verde e Azul
Depois da Pétala Laranja, Ilima pode acompanhar o jogador até a entrada já visitada de Lush Jungle. A etapa chama Mallow em Ultra Sun e Lana em Ultra Moon. Mallow entrega a Pétala Verde; Lana entrega a Azul. O registro só libera Kiawe quando ambas estiverem na bolsa. Os retratos de batalha são provisórios. Não muda a antiga prova dos ingredientes nem o combate de Lurantis. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_26#Lush_Jungle).

### Wela Volcano Park: Pétala Vermelha
David convida o jogador a enfrentar Kiawe, depois luta com seu Magmar Lv. 48. A recompensa de Kiawe exige as duas vitórias. O jogador pode repetir a derrota, e o prêmio pendente é preservado com bolsa cheia. O Magmar usa os golpes nativos do Blue no nível 48 até os seus golpes originais serem conferidos. As danças e o Totem anterior não mudam. Roteiro de Game.exe da revisita ainda a preparar.

### Hokulani e Aether House: últimas pétalas
Sophocles batalha em Ultra Sun e entrega a Pétala Amarela sem luta em Ultra Moon. Nanu substitui Acerola em Aether House e só batalha em Ultra Moon antes da Pétala Roxa. Guzma pode entregar Grip Claw uma vez no pátio, com Hau ao lado. Pendem os roteiros de Game.exe dessas revisitas. Com as sete pétalas, a próxima etapa é a Flor Arco-íris e o Totem Ribombee em Seafolk.

### Totem Ribombee e conclusão da prova de Mina
A Flor Arco-íris usa as sete pétalas, sem perder itens se a bolsa não aceitar o prêmio. Ribombee Lv. 55 usa Occa Berry e aura +2 em cinco atributos. Pelipper vem primeiro por padrão; se Blissey for chamada primeiro por HP abaixo de dois terços, o Pelipper ainda pode entrar depois. Nenhum aliado pode ser chamado indefinidamente. Derrota permite revanche; vitória e Fairium Z são passos separados. Com o cristal recebido, pode começar a Grande Prova de Hapu. Prova completa no motor ainda pendente.

### Grande Prova de Poni: Hapu na Ilha Exeggutor
Só após receber Fairium Z, a balsa existente anuncia a revisita e Hapu aparece perto do pedestal da flauta no nível superior. Golurk, Gastrodon, Flygon e Mudsdale seguem o time de USUM. A vitória, o Groundium Z e o selo regional de Poni não sobrescrevem insígnias ou progresso de outras regiões. Derrota permite revanche; bolsa cheia mantém o prêmio. Hapu encaminha à escadaria norte de Tapu Village, ainda aguardando a montagem de Lanakila. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_26#Poni_Grand_Trial).

### Escadaria de Lanakila, Gladion e a caverna baixa
A escadaria de Tapu Village só abre após Hapu e leva ao recorte inferior do mapa aprovado (6112, filho da montanha). Gladion muda a Memory de Silvally conforme o inicial e entrega um PP Max; perder não abre a caverna. As duas cavernas aprovadas ficam em 6071 com divisor sólido. A saída da primeira fica fechada até existir um mapa próprio para a cratera; o pico da Liga não pode ser alcançado a pé pelo fundo cinza da prévia. Sem Game.exe nesta etapa.

### Lanakila: patamares, cratera e pico
Os dois exteriores intermediários e a cratera não faziam parte da prévia aprovada. No ramo de QA, foram desenhados com os tiles de Kanto para ligar as cavernas no percurso de USUM, sem copiar a imagem de referência. São setores provisórios de 6113 e precisam de revisão visual. O pico 6114 recorta a parte direita da arte aprovada, isolada da base. O caminho usa caverna inferior → patamar intermediário → cratera → caverna de gelo → patamar alto → elevador → pico. Checagem de colisão geométrica e regras de ida/volta local passaram em fixture; não executadas no Game.exe. A captura de Necrozma é opcional e ainda não está ativa. [Mapa USUM](https://pente.koro-pokemon.com/usum/map-ranakira-mountain.shtml).

### Captura opcional na cratera de Lanakila
Esta é a forma base Lv. 65 com Prism Armor, não o chefe Ultra. Pode ser ignorada para chegar à Liga. Derrota ou fuga interrompem o encontro até uma defesa efetiva de título (ainda não montada); perder para Necrozma permite tentar novamente. A captura habilita Ultranecrozium Z, N-Solarizer e N-Lunarizer, com entregas únicas e recuperação se a bolsa estiver cheia. Não opera em outras lutas roteirizadas. [Detonado USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_27#Crater).
