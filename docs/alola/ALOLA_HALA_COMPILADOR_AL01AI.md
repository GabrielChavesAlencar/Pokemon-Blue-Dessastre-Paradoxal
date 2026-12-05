# AL01ai — rascunho de compilador e NPCTrainer de Hala

Não dispara em rascunho. O único ramo futuro é `qa/mapid-alola-hala-compile-native` e o pai antes de promover deve ser `edf2e4eaac439f3a9635b2157ac2bac5c03de3e0`. Promover apenas com a vaga pesada liberada e instrução do responsável; não usar Codex ou computador pessoal.

Preserva o fixture Iki 6000/1 validado em AL01ag, com aproximação ao substituto Kanto, 24 passos e 2 provas de colisão. Na parada já validada, chama o **compilador existente** do Essentials para o PBS exato de AL01ah (nenhum dado de treinadores é inventado no teste). O CWD é temporariamente um segundo diretório novo, abaixo do perfil descartável, não o projeto ou pasta de instalação, portanto `Data/trainers.dat` é gravado só lá. O estoque de registros em memória é restaurado no `ensure`; a tabela de mensagens do compilador é efêmera, termina junto do processo de QA e nunca é gravada no jogo. O SHA do `trainers.dat` do baseline e a identidade do retrato original de Kanto são verificados separadamente após o processo.

Exige registro compilado pelo jogo e `NPCTrainer` / `Pokemon` reais com 3 membros, gênero, níveis, habilidades, moves e objeto Fightinium Z segurado. Rejeita alterações a party do jogador, inventário, switches, variáveis, saves ou mapa. Aquele evento continua terminal 0; a execução **não chama TrainerBattle**, não concede experiência ou itens, não habilita Tauros/viagem e não substitui prova da futura batalha, das escalas nem do dano Z. Nenhum recibo de campanha é sintetizado.

Marcador esperado somente depois de Windows real: `MAPID_ALOLA_AL01AI_HALA_DISPOSABLE_NPCTRAINER_OK`; recibo em JSON exclusivamente. A pré-checagem Linux mostra só sintaxe e ramo estacionado. Nenhum executável novo publicado.
