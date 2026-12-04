# UN02 — casa de Bianca e placeholders de Kanto

Autorização de Gabriel em 04/12/2026: enquanto faltarem sprites definitivos BW1, usar personagens de Kanto como placeholders **só para QA de Unova**, e desenhar a casa de Bianca no tileset Kanto. Conservar atores/narrativa de Unova e as artes BW1 já localizadas de Cheren e Bianca. Nenhum ajuste em Kanto.

## Casa de Bianca: desenho autoral de um térreo funcional

![Planta da casa de Bianca](CASA_BIANCA_PLANTA_QA.svg)

O [trecho do gameplay White BW1 a partir de 11:00](https://www.youtube.com/watch?v=K_z-54S5Lsg&t=660s) indica a visita nessa parte do prólogo. A [referência de Nuvema](https://bulbapedia.bulbagarden.net/wiki/Nuvema_Town#Bianca's_house) localiza a casa a sudoeste e confirma a conversa com o pai antes da ida ao laboratório. O desenho recria a função da sala: entrada ao sul, móveis fora do corredor, tapete e área central livre para a cena. É uma adaptação de 15×11, não uma cópia exata ou um rip de cenário. O andar de cima não é necessário para a cena e não recebe mapa separado.

A malha utiliza os IDs de tile do papel 7, **Interior general**, do [Essentials FRLG 21.1/1.1](https://eeveeexpo.com/resources/1797/). São **IDs de tile**, não MapIDs. O código aceita uma reprodução anônima em RAM somente quando as três entradas da fonte correspondem aos SHA-256 fixados e os tiles têm as passagens previstas. O CI desta rodada valida o desenho e o caminho interno, **não** recebe a paleta binária para renderizar nem liga a porta externa. A planta SVG usa cores/esquema próprios e não distribui gráficos de terceiros. A chegada interna (7,9) fica um tile antes da saída (7,10), com corredor até a cena e saída livre mesmo com Bianca e o pai presentes.

Antes de reservar o MapID do interior ou desenhar a fachada física em Nuvema, verificar o registro central e o perfil-alvo, o ponto sudoeste e a conectividade com o caminho existente, sem ocupar a porta da casa inicial, a do laboratório ou o agente. Não escrever na instalação, não alterar os 7 mapas existentes e não ativar transferências antes de provar ida e volta. O cômodo existe por uma cena narrativa, não como interior decorativo.

## Artes provisórias: já presentes no Decades fixado

| Ator lógico de Unova | Referência provisória de Kanto |
| --- | --- |
| Juniper | Professor Oak (`NPC_DPP_Professor_Oak`) |
| Mãe do jogador | Daisy Oak (`NPC_FRLG_Daisy_Oak`) |
| Pai de Bianca | Gentleman (`NPC_FRLG_Gentleman`) |
| N | Ruin Maniac em campo, `KANTOIAN_FRLG_RUIN_MANIAC` só como retrato |
| Ghetsis | Mr. Fuji (`NPC_FRLG_Mr_Fuji`) |

Referenciar as imagens existentes da base com hashes fixados; não copiar um pacote de sprites. Nomes, classes, equipes, flags e diálogos **não** mudam para Kanto. Não usar Gary. A troca futura de arte não deve mudar o ator/evento. Os placeholders não são confirmação do sprite definitivo BW1 nem de escala/renderização no motor.

**Próxima prova:** montar a paleta de fonte em cópia isolada, validar a porta externa e o retorno, ligar a cena ao evento único do prólogo, testar eventos no Windows em vaga combinada. Nenhuma fase nativa ou jogável foi adicionada ao ramo por este desenho. Castelo 4040, Rota 2 4047 e escolhas dos lendários seguem inalterados.

## Prova isolada de paleta e fachada

O passo UN02B ensaia a fachada sudoeste numa **cópia** da malha de Nuvema, em x=2..6/y=15..16: soleira (4,16), retorno (4,17). Compara as camadas RMXP serializadas com a fonte do piloto e só admite diferença na fachada. Mantém o índice, as três portas, a zona de viagem e os sete mapas de origem intactos. Percorre a malha partindo das chegadas da casa inicial, laboratório e Rota 1, excluindo as demais soleiras e as duas áreas candidatas do agente. A ida/volta é geométrica e não instala transferências. Não foi escolhido MapID para o interior: as reservas atuais de Unova não listam um para essa casa.

O workflow separado de paleta baixa o RAR da fonte do autor, confere tamanho e SHA-256 antes de extrair somente os três membros fixados, monta o interior RMXP em RAM e renderiza um PNG temporário de 480×352. Não publica o pacote, mapa doador ou tileset. A imagem privada de prévia não equivale a screenshot do motor. O teste nativo de ida/volta e a cena com o pai continuam pendentes e não liberam a UN03.

### Portas compiladas no perfil de QA derivado de UR03

**4078 é candidato exclusivamente descartável**, não reserva ou ID de campanha. A cópia-alvo é o Decades fixado em `ff6091b23603b3298ad72a7584b02a51e1d01c0e` com a montagem histórica UR03, não a instalação MapID Lab de 990 mapas. O verificador compara os 207 arquivos com o índice, lê reservas, transferências diretas, eventos comuns, dados compilados e tabelas PBS relevantes. Transferências variáveis e Ruby compilado não são certificados pelo teste estático. O perfil integrado fica intacto, e a condição de 990 do agente não é afrouxada.

A sobreposição candidata em memória acrescenta 4002 (4,16) → 4078 (7,9) e 4078 (7,10) → 4002 (4,17), com dois eventos Player Touch e sem cair numa segunda porta. O hash dos outros seis mapas e os eventos anteriores são preservados pela compilação; o índice da cópia vai de 214 para 215 mapas. Nenhum RXDATA, PNG doador, instalador ou save é publicado. Ainda falta rodar a travessia no Game.exe em vaga combinada e provar o agente de viagem no perfil integrado antes de qualquer promoção. A cena com o pai permanece separada.

### Prova nativa da travessia e cena independente

A [rodada Windows 47340383994](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47340383994) provou seis travessias em `51cf7323`, incluindo as duas da casa, e caminhada até o ponto (7,5), sem salvar. Não exercitou o agente do perfil de 990 mapas. Esse recibo prova a travessia, não a cena.

A cena BW1 acrescenta dois atores e um gatilho na própria casa de QA. Exige a entrega do Xtransceiver pelo contrato do prólogo, marca a visita apenas quando as falas terminam, não entrega item e não repete após reentrada. A flag permite ligar a sequência do laboratório no futuro; este recorte não instala o início principal, nem o laboratório, nem o roteiro inteiro. A prova em Ruby e a compilação em fonte não substituem a execução da cena no Game.exe.

A [rodada Windows 47342711253](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47342711253) provou no interpretador do Game.exe que o gatilho fica inativo antes da pré-condição do Xtransceiver, executa uma vez e não repete depois de sair, voltar e reabrir o estado em memória. A pré-condição foi injetada apenas no fixture, e a janela de diálogo não foi aberta (o teste observou as chamadas). Nenhum save foi gravado ou lido.

A etapa de Juniper prepara a interação seguinte no laboratório 4003 sem tocar na porta original ou no NPC da missão Canal. Exige a visita a Bianca e habilita a Pokédex uma vez; a pele provisória é a já autorizada, sem copiar assets. O Town Map e o prólogo real ficam fora deste recorte.

A [rodada Windows 47343355144](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47343355144) comprovou a Pokédex depois da visita a Bianca, uma vez, com três interações, persistência em memória e sem save. O mapa original e a missão Canal ficaram separados.

A próxima interação BW1 coloca a mãe em (24,10), junto à saída do laboratório, usando o placeholder de Kanto permitido. Exige a Pokédex entregue por Juniper, oferece o item real `TOWNMAP` no máximo uma vez e não ocupa chegadas, portas ou a área de busca do agente. Falha ao adicionar o item não marca a entrega. É uma sobreposição de QA, não afeta a versão instalada e não abre a Rota 1 da campanha.

A [rodada Windows 47347483682](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47347483682) comprovou uma única unidade real do Town Map após a Pokédex, sem save. Em seguida a cena BW1 na Rota 1 acrescenta Bianca, Cheren e o gatilho (5,18), exigindo a entrega do item e sua presença na bolsa. Os eventos de porta, a leitura do medidor e os encontros são preservados. Tutorial de captura, recompensas e acesso da campanha ficam fora deste recorte.

O [Windows 47352610181](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47352610181) comprovou a cena de grupo da Rota 1 após o Town Map, sem mexer no Canal. O recorte seguinte prepara a recompensa do tutorial em separado: Juniper exige a cena de grupo **e** uma comprovação da demonstração, além de capacidade para exatamente cinco Poké Bolas. A flag da demonstração não é produzida por esse recorte. Os kits do Canal e do tutorial não compartilham estado. A inspeção do motor busca APIs de tutorial/captura no Decades fixado, sem executar scripts do doador ou chamar interação de batalha nesta prova em fonte.

A [rodada Windows 47359648437](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47359648437) provou somente a recompensa: cinco Poké Bolas adicionais, uma vez, com a comprovação do tutorial injetada no ensaio. A captura nativa separada usa a cena de batalha do Decades e a Poké Bola do motor, com Minccino e Patrat em estado descartável. O adaptador precisa confirmar o Patrat de demonstração entre as capturas da batalha e a animação de sucesso antes de liberar a flag; não executa armazenamento ou prêmios de batalha. Não altera regras globais, instalação, saves, agente ou equipe real. [Referência visual de White BW1](https://www.youtube.com/watch?v=5xwe1yOFtC4).

A [rodada Windows 47364230509](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47364230509) comprovou a captura demonstrativa real de Patrat, a animação e o prêmio único, sem alteração da equipe, Box ou estatísticas originais. A etapa seguinte adiciona a introdução de Juniper a Accumula 4006, em (8,7), com aproximação por (8,8). Exige tutorial concluído, é apenas diálogo sem cura automática, item ou transferência e preserva integralmente o posto do Canal e a porta nativa. O discurso Plasma não está instalado neste recorte.

A [rodada Windows 47369237924](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47369237924) comprovou a introdução do Centro após o tutorial, três visitas e os dois trajetos, sem alteração de cura, bolsa ou posto do Canal. O próximo recorte coloca o discurso BW1 de Ghetsis na praça de Accumula 4005, usando o placeholder autorizado e o gatilho (18,16). Só habilita após o Centro, registra uma única fala e não concede nada nem instala N ou a Rota 2.

O [Windows 47374851874](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47374851874) comprovou a fala única de Ghetsis após o Centro sem ligar N. O próximo recorte usa a equipe da [primeira batalha BW1 em Accumula](https://bulbapedia.bulbagarden.net/wiki/N#Pokémon), **Purrloin macho nível 7, Scratch e Growl**, montada explicitamente no código do ensaio. A arte e o tipo temporários de Kanto não fornecem equipe. Derrota e empate não avançam; vitória do motor marca somente a batalha. Não há conexão ou mapa da Rota 2 neste ensaio.

A [rodada Windows 47380731809](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47380731809) comprovou derrota real, revanche e vitória real contra N em Accumula; Rota 2 continuou fechada. O recorte seguinte volta ao começo: presente de Juniper no quarto 4000, em (8,5). Escolha única de Snivy, Tepig ou Oshawott no nível 5, sem tocar no parceiro da missão Canal. Voltar, não escolher ou ter equipe cheia não concede Pokémon. O identificador da escolha fica disponível para o futuro recorte de Bianca e Cheren; este evento não instala as batalhas.

O [Windows 47386368914](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47386368914) comprovou os três iniciais, ausência de prêmio após cancelamento ou equipe cheia e escolha única após reentrada. A primeira batalha de Bianca reaproveita a folha de caminhada e o tipo de treinadora BW1 conferidos na fonte fixada. No quarto 4000, Bianca só desafia depois da escolha real; leva Oshawott contra Snivy, Snivy contra Tepig ou Tepig contra Oshawott, sempre no nível 5. O progresso aceita resultado nativo 1 (vitória) ou 2 (derrota), mas não empate. Não entrega item nem dinheiro.

A [rodada Windows 47392122986](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47392122986), tentativa 1, revisão `a01584aef111e1621560f0da35214fad00b7dae0`, comprovou as três equipes no Game.exe e os resultados **2, 1, 1** a partir das três escolhas reais no ensaio focado. Marcador `UNOVA_UN02_BIANCA_FIRST_BATTLE_NATIVE_ADVANCE_OK`: duas travessias de escada, bloqueio antes do presente, não repete após reentrada/reabertura em memória, zero saves e autonomia do Canal preservada. As rodadas 47391373683, 47391610423 e 47391883902 ficaram superadas: o pin é verificado diretamente nos objetos Git em pasta descartável sem alterar o checkout original. Não comprova abertura jogável de ponta a ponta, novo acesso ou Rota 2. Próximo recorte: Cheren com o inicial mais forte; provar vitória e derrota e a transição após derrota de Bianca sem softlock.

Cheren foi montado após Bianca no mesmo quarto 4000, ator (12,5), abordagem (12,6); sem nova sala. O [workflow de fonte 47396366681](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47396366681) verificou os bytes BW1 e o mapeamento em `3fc87b5f0fadb07080cc4f1ca9e697fd6205d5bd`. O [Windows 47396484456](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47396484456), tentativa 1, job 145263258594, revisão `3f3d661b5b15f1bda280af306fa592ae13022d72`, registrou `UNOVA_UN02_CHEREN_FIRST_BATTLE_NATIVE_AFTER_BIANCA_OK`. No fluxo real do ensaio, perder para Bianca permitiu falar com Cheren sem intervenção de QA na equipe; o próprio evento restaurou o time e a derrota para Cheren avançou normalmente. Os testes focados das outras duas equipes confirmaram vitória real e cura de HP/status; todas as equipes de Cheren usaram o inicial mais forte no nível 5. Sem reexecução ou nova cura após voltar/reabrir estado, duas travessias, sem save, Canal preservado e Rota 2 fechada. Isso não é prova ponta a ponta da abertura. Próximo recorte: Xtransceiver único da mãe depois dos dois rivais, sem contaminar itens do jogo-base.
