# AL01aj — duelo real de Hala em Windows descartável (rascunho)

Ramo pesado único: qa/mapid-alola-hala-battle-native. Pai: b8ee077769e14ea67e7210a3c3c96906cd234371. Não disparar sem vaga liberada; sem Codex, PC pessoal, main ou save real.

Reaproveita AL01ag e AL01ai (contato de Iki e NPCTrainer nativos) e o PBS exato USUM de AL01ah. A folha de caminhada e o retrato do Cavalheiro de Kanto são substitutos explícitos, não o Hala original. O mapa armazenado continua opcode 0; o clone em memória recebe callback apenas no processo de QA. O evento original é reposto após a verificação.

Trata-se de Battle Mode descartável, não Story. Contato real no mesmo ponto, equipe inalterada do chefe, callbacks nativos, vitória 1 e derrota 2, sem blackout nem prêmio, dois declínios e duas repetições inertes. Comandos do jogador assistidos pelo teste, sem forçar resultado. O observador de DBK Z-Power não registra/força o Z: exige ALLOUTPUMMELING com hit real do Crabrawler, uma vez na vitória. Se o AI não usá-lo, falha. O NPCTrainer vem exclusivamente do compilador e arquivo provisório validado.

Sem recibo de campanha, item entregue, acesso a Akala, promoção de batalha, história ou mapa de produção. Só o JSON de QA sai do runner. Marcador apenas depois de Windows real: MAPID_ALOLA_AL01AJ_HALA_DISPOSABLE_NATIVE_DUEL_OK; Linux só prova sintaxe e isolamento de gatilho.
