# Rota 9 e Caverna Cintilante: primeira prova candidata

Preparar no Windows hospedado a revisão fixa `e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75` e carregar, apenas em cópia descartável, a geometria existente de `scripts/regions/kalos_glittering.py` (blob `361cb0ff846990688b12edb79bda8ad9eb03dec4`) e os callbacks de `KalosGlittering.rb` (blob `4cd937abd07140bd400b96524628975229be428d`). Os IDs desta cópia não são reservas do jogo. Caverna com o doador 36 original, piso 610 e parede 513; não há redistribuição de gráficos.

- Partida pelo acesso alto de Ambrette (26,1): cidade → R09 → galeria → escavação e volta à cidade, em 244 passos planejados e seis transferências.
- Guarda da R09 cura a equipe sem alterar o checkpoint anterior de Santalune. O portão real da escavação é pisado antes da luta e recusa a transferência.
- O recruta não começa enquanto o piso e os treinadores ainda não têm a autorização interna da cópia de QA. A prova usa os fragmentos PBS do autor, verifica o roster carregado Houndour/Zubat nível 18 e registra separadamente os níveis efetivos, que podem ser escalados pela política já instalada. Dano, turnos, KOs e decisão ficam com o motor; não há vitória artificial. Nenhuma outra luta de Flare é marcada.
- Depois de vencer o recruta de entrada, o mesmo portão abre e o jogador fala com o cientista. Ele deve recusar o fóssil **sem** as duas vitórias restantes. Não há item nem adesão global de região neste estágio.

Três testes locais passaram: geometria com doadores exatos, fixture estrutural isolado e fontes incompletas/conflitantes recusadas. A prova nativa depende de o `Game.exe` concluir com `KALOS_GLITTERING_ENTRANCE_NATIVE_OK:R09_FLARE_SINGLE_DEEP_GATE_FOSSIL_DENIED`. O próximo estágio ainda precisa provar a luta de baixo e a dupla real com aliado correto, e só então escolha, consumo e restauração do fóssil; não usar flags sintéticas para chamar de conquista. Achados, encontros e montagem da região seguem fora do escopo.
