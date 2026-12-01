# Aquacorde: inicial, carta e portão Rota 2 (QA isolado)

A prova carrega [os eventos autorais](../../scripts/regions/kalos_opening_story_events.py)
e [a lógica Ruby original](../../scripts/regions/KalosOpeningStory.rb) em três
cenas descartáveis: térreo de Vaniville, praça de Aquacorde e Rota 2.
Os mapas têm a geometria original e tiles Kanto 7/5 verificados pela fonte
FRLG. Usa só um marcador gráfico inofensivo que já existe na instalação
(placa, ou `Object ball` para QA, o objeto nativo do Decades).
Não publica gráficos, não cria IDs de produção e não ativa seleção Kalos.

1. Acionar a escolha real no evento 101 de Aquacorde, cancelar e recusar a
   confirmação e checar que não ganha Pokémon nem carta nesses casos.
2. Acionar novamente com uma resposta roteirizada, confirmar Chespin nível 5
   criado pelo jogo e carta recebida. Interagir de novo não duplica o time.
3. Tocar a porta da Rota 2 antes e depois de receber a carta, mas antes
   de entregá-la. Ambos os passos devem acionar a recusa original.
4. Acionar a mãe no térreo via evento 101, confirmar a entrega e cruzar
   Aquacorde → Rota 2. O retorno segue funcionando sem parceiro apto.

O teste usa o interpretador RMXP, eventos de ação/toque e
`pbAddPokemonSilent` real. Só as respostas de escolha/confirmação e o
estado inicial de região são fornecidos em memória; não é um teste visual
do menu nem de seleção de nova campanha. As três cenas são posicionadas
separadamente e não substituem a prova anterior de circulação a pé.
Casa e floresta não são conectadas nesta cópia; não inclui encontros, saves,
instalação, Android ou publicação. O build fixado e os checks anteriores
são reaproveitados no mesmo runner hospedado.

Recibo esperado:
`KALOS_OPENING_STARTER_LETTER_R02_NATIVE_OK:1_STARTER_2_DENIALS_2_TRANSFERS`.
A prova estática local confirma o Marshal dos mapas/portas/ações e
compatibilidade dos tiles nativos. O recibo requer o Game.exe.
