# Rota 10: aprender Strength e mover a pedra no Windows

Sonda nova no Decades Windows original fixado em `ff6091b23603b3298ad72a7584b02a51e1d01c0e`. Reusa os mesmos dois mapas e portais autorais, byte por byte, da prova de caminhada 46683126839. Não ativa o instalador nem altera permissões compartilhadas.

- **Duas regras diferentes, ambas verificadas:** o Decades de origem configura `FIELD_MOVES_COUNT_BADGES=true` e `BADGE_FOR_STRENGTH=0`; seu teste nativo aceita zero insígnias da base em modo normal. **Kalos continua exigindo a Insígnia Penhasco regional**, HM04 recebido localmente e um Pokémon apto que saiba Strength. Só o registro regional já comprovado na luta real de Grant (run 46679343115) é reproduzido. Nenhum bit de insígnia nativa ou configuração é alterado.
- O guia entrega o **HM04 original** na Bolsa pela API nativa. A pedra recusa antes de ensinar. A sonda usa a chamada de item original da tela de equipe em um Machop compatível, primeiro recusando e depois ensinando Strength de verdade. O HM continua na mesma Bolsa; o teste não edita a lista de golpes. Não é teste de navegação por menus.
- Pela ação original da pedra, recusar conserva (24,12). Aceitar aciona `pbStrength` e `pbPushThisBoulder` no motor. É necessário ver a própria pedra em (24,11), registro nativo de evento movido, estatística +1 e o caminho antes bloqueado se tornar transitável.
- Caminhar pelo desvio até a recompensa autoral, receber um único `TM73` de Thunder Wave pela Bolsa nativa e repetir sem duplicar. Retornar fisicamente a Cyllage. São 84 passos planejados e duas travessias, sem alegar travessia a Geosenge nem que a pedra persiste após sair/reentrar.

Prova hospedada só após o marcador `KALOS_WINDOWS_STRENGTH_NATIVE_OK:HM_LEARN_CLIFF_REAL_PUSH_TM73_ONCE`. Testes locais batem a geometria e os contratos nativos originais, sem executar o motor.
