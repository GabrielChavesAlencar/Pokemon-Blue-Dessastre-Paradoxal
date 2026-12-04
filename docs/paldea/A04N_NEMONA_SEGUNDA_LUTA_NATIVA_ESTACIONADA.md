# A04n · Segunda luta nativa de Nemona em scratch (Windows QA, sem integração)

## Ensaio nativo fechado concluído: vitória, derrota e Tera nas três variantes

O [run 47375784274](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47375784274) em Windows, revisão `ef3b03340919e825e2d697f5af972699368c950b`, gravou o marcador `MAPID_PALDEA_A04N_NEMONA_NATIVE_REAL_WIN_LOSS_TERA_GATE_CLOSED_OK` e o [recibo 15861903874](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47375784274/artifacts/15861903874).

| Inicial da cópia QA | Decisão real | Comandos | Terastal observado | Dinheiro volátil, restaurado |
|---|---:|---:|---|---:|
| fuecoco | vitória (1) | 2 | Pawmi, Elétrico | +270 |
| quaxly | derrota sem blackout (2) | 2 | Pawmi, Elétrico | -40 |
| sprigatito | vitória (1) | 2 | Pawmi, Elétrico | +270 |

Nos três processos, a abertura veio do toque físico #2 de Area One 8012 e da aproximação da atriz nativa autenticada. A ficha oficial permaneceu fixa apenas na tentativa exata. O tipo latente de um inicial `NoTera` não virou transformação; a fila Tera autorizou apenas o Pawmi. A Jornada reativou o XP apesar da regra `noExp`; o ensaio reaplicou `noExp` apenas no objeto descartável da luta, deixando o pagamento de Jornada intacto até conferência e restauração da carteira/contadores. Sem alteração de experiência, identidade da equipe, bolsa ou variável de resultado da campanha. A derrota registrou `canLose` e o inicial zerado antes da restauração nativa, sem deslocar o jogador por blackout.

A ida de volta ao toque não iniciou um segundo combate; o cap para Mesagoza recusou entrada antes e depois. **385** mapas anteriores, índices, PBS, sprites e dados compilados protegidos; **0** saves/portais/prêmios persistentes. O recibo é do laboratório, não uma promessa de prêmio oficial da campanha (**540 + Revives**), implantação ou integração. A04 ainda não fechou: o porto continua selado e serviços/cena de campanha/início permanecem separados. O disparo pesado voltou a ficar estacionado após o resultado.

## Histórico da preparação

O [workflow estacionado](../../qa/mapid_lab/paldea_nemona_fight_native_workflow_draft.yml)
depende de liberação do slot Windows. Reutiliza as posições e o
sprite stock exatos da [aproximação já testada](A04L_NEMONA_MOVIMENTO_NATIVO_ESTACIONADO.md)
e os [dados oficiais realmente compilados](A04M_NEMONA_ROSTER_RESTAURADO_SOMENTE_LEITURA.md).
Só o mapa 8012 e a batalha candidata são montados no perfil descartável;
mapas ligados, prêmio de história, portão, dados compartilhados e saves
ficam de fora. O teste usa um marcador de revisita apenas em memória.
Não registra um treinador novo no PBS/GameData.

| Escolha de inicial do caso | Ação no menu nativo | Resultado esperado |
| --- | --- | --- |
| Fuecoco | Ember | Vitória real |
| Quaxly | Growl até o KO | Derrota real, sem blackout |
| Sprigatito | Leafage | Vitória real |

Cada caso começa com o inicial genuíno daquele ramo, em um perfil
descartável. Os níveis do jogador são controles de QA para orientar
o desfecho, não níveis de uma campanha. Vida, resolução de golpes e
decisão nunca são impostas durante o combate; o teste observa
`TrainerBattle.start_core`, o resultado bruto da cena gráfica e a
notificação de fim. O motor recebe seu `canLose` normal
([código v21.1](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/012_Overworld/002_Battle%20triggering/001_Overworld_BattleStarting.rb)).
Não há fuga, derrota instantânea nem troca de Pokémon do oponente.

Nemona porta a Tera Orb real; o jogador não tem uma. Apenas Pawmi é
elegível à forma Tera, e sua primeira oportunidade usa a inscrição
nativa. A fase observa a mudança real de tipo para Elétrico, em vez
de desenhar uma coroa artificial ou presumir Tera pelo número do turno.
Se a derrota acontecer antes de Pawmi entrar, a ausência de Tera não
é erro. Toda vitória precisa dos dois KOs e da Tera visível no estado
da batalha.

As duas tentativas ao norte continuam bloqueadas; voltar à posição
da cena não pode disparar outra batalha. A base compilada, o grafo,
o índice original, os sprites e as tabelas PBS devem ficar iguais.
Sem save e sem avanço de campanha. **Este ensaio ainda não foi
executado no Windows e A04 continua aberta.**

## Primeira tentativa Windows: recusada (não aceitar como luta testada)

[47336420652](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47336420652) compilou a base protegida, montou o recorte e chegou de fato à abertura nativa da batalha pelo Player Touch original do teste. Falhou no contrato combinado de adversário/equipe/regra pré-batalha antes de aceitar qualquer resultado. Não há recibo de vitória, derrota ou Terastalização, nem reabertura do portão.

Diagnóstico: a fonte `BlueCampaign::Teams` substitui nível e pode evoluir equipes comuns e escolher novos golpes; `BlueStory::Teams` pode clonar e limitar as equipes pela progressão. Além disso `BlueCampaign::Preparation` pode reativar dinheiro mesmo após `noMoney`. A prova leve reproduz os dois efeitos na fonte atual com pequenos objetos de QA em memória, nas duas ordens de composição das camadas. Assim, a verificação no motor separa a equipe antes/depois do inicializador, regras de derrota, Terastal e dinheiro, sem aceitar resultado alterado ou permitir recompensa. O delta não instala uma exceção, não desliga o Modo História e ainda não prova qual item do contrato causou a falha inicial. O workflow pesado voltou a ficar estacionado para coordenação.

## Contrato isolado de dono/uma tentativa

O QA aplica em memória cópias dos dois inicializadores reais, nunca o jogo instalado. A única exceção proposta mantém o roster fixo do segundo combate de Nemona nos três ramos oficiais, no comando e pose exatos de Area One #8012. Exige evento de toque e intérprete ativos e idênticos, duas trajetórias originais, sprite e posição final da atriz, inicial correto, treinador e equipe originais pela identidade dos objetos e nenhum item extra. Ambos os adaptadores podem honrar a mesma tentativa única no mesmo objeto de batalha. Reentrada, mudança do ator, posição, equipe, porta, evento, exceção e treinador comum voltam para o comportamento normal. Não altera a escolha de modo, bônus/mecânicas Story, função de pagamento ou fontes reais; nem monta esse guard no teste Windows estacionado. Tampouco resolve o conflito de que a preparação da Jornada pode reativar dinheiro apesar de `noMoney`; o ensaio nativo permanece fechado até um contrato de isolamento sem recompensas adequado e aprovação da fila.

## Dinheiro em RAM: resultado do motor separado da recompensa de campanha

A prova leve carrega somente os métodos de dinheiro do [Essentials v21.1 oficial](https://github.com/Maruno17/pokemon-essentials/blob/ea7b5d56d2436591160983c4e641a2ceee2d875a/Data/Scripts/011_Battle/001_Battle/002_Battle_StartAndEnd.rb), verificando o blob Git `54d4f8d6a10df57937838b36ec145a96fdc7b91e`, e passa a mesma configuração pela preparação e multiplicador de treinador reais da Jornada, copiados em memória. A fixture tem zero insígnias, estágio zero, sem Pay Day/Amulet Coin/Happy Hour e Nemona não é líder de ginásio. O tipo exato de Nemona não define BaseMoney e herda 30; a maior adversária é Pawmi nível 9. Portanto o cálculo puro do motor é **+270** na vitória e **-40** em derrota do inicial nível 5, salvo quando NO_MONEY_LOSS do motor já for verdadeiro (**0**, sem escrever nele). `canLose` evita blackout; não evita eventual débito. Isso mede o comportamento stock de Blue na área isolada, **não** o prêmio canônico de 540 e Revives a ser decidido em integração futura.

O novo observador estacionado só admite a instância e o dono exatos, ambas as camadas de roster validadas, decisão bruta real, mesmo ator, posição e treinador. Delega uma única chamada ao método oficial e compara carteira, dois contadores de ganho/perda e partido antes/depois do dinheiro, recusando bônus, carteira no limite ou evento inadequado. Restaura somente a carteira e os dois contadores da cópia volátil de QA, inclusive em falha, sem suprimir as regras globais; treinador comum recebe seu dinheiro sem interceptação. Nada desse observador foi conectado ao Game.exe, salvo, ativado no jogo ou publicado.
