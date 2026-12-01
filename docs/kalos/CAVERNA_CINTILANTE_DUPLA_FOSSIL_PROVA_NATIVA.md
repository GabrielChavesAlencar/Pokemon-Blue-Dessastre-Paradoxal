# Escavação da Caverna Cintilante: dupla Flare e fóssil

**Candidato de QA isolada.** Precondição: vitória da galeria já observada no run 46644514334. O perfil descartável recebe essa única vitória Cintilante; não recebe vitórias da escavação, parceiro registrado nem fóssil. Mesmos 31 mapas da prova anterior, sem alteração binária, IDs permanentes ou instalação no usuário.

1. Partida na galeria (25,1), cruzar o portão da escavação. Parceria e cientista não avançam sem a vitória inferior.
2. Enfrentar o time autoral inferior (Gulpin/Electrike nível 18 no PBS). Reinteragir sem revanche. O cientista ainda não oferece o fóssil com a dupla em aberto.
3. Recusar e depois aceitar a dupla dos dois treinadores Flare (Scraggy/Croagunk nível 20 no PBS), com Serena ou Calem conforme o jogador descartável. A prova exige 2×2 e um combatente aliado real controlado pela IA do motor, verificado contra o perfil escolhido. Pokémon e efeitos efetivos são registrados separadamente do PBS. Só o slot do jogador recebe comandos; as decisões, HP, dano, KOs e resultado são da batalha original. Após a luta o parceiro temporário e as regras devem sair.
4. Adiar e negar a confirmação não concede item. Aceitar Mandíbula deve usar o `pbReceiveItem` original: método nativo, diálogos lidos pela sonda, Bolsa nativa recebe exatamente um Jaw Fossil e nenhum Sail Fossil. Nova interação não concede outro. Retornar a Ambrette mantendo o checkpoint de Santalune e sem registrar o parceiro na equipe pessoal.

A geometria produz 158 passos, quatro transferências e doze interações; os mapas não diferem da prova anterior. O local de escavação, seleção entre três opções, conteúdo de Bolsa e recebimento supervisionado não substituem testes de obtenção do outro fóssil, laboratório no mesmo percurso, balanceamento, variantes de protagonista, encontros, montagem ou publicação. Aprovação nativa só com o marcador `KALOS_GLITTERING_DEPTH_NATIVE_OK:LOWER_SINGLE_NATIVE_PARTNER_DOUBLE_FOSSIL_ONCE` no Windows hospedado.
