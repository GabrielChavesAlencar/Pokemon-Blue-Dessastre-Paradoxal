# A04n: segunda luta real de Nemona em QA (estacionada)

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
