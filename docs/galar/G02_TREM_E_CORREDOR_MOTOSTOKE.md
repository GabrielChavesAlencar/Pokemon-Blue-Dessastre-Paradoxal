# Galar: trem e primeiro caminho até Motostoke

Escopo: Galar base e candidato isolado. Não atribui IDs novos, não liga NPCs, não libera serviços, não grava saves e não descreve esta viagem como instalada.

## Primeiro embarque

1. Voltar à cidade após a luta de Hop, o endosso e a Pulseira Dynamax. O gatilho do trem exige os recibos da mesma campanha iniciada em Galar: não basta possuir o item vindo de outra origem. Não cobrar um bilhete inventado, não liberar DLC, táxi nem outras estações como consequência.
2. Rua de Wedgehurst (7001) → saguão reservado (7023): candidato atual de fachada `(14,40)`, aproximação `(14,41)` ao norte. É uma hipótese a provar na arte e nos tiles atuais; o encontro anterior com Leon usa `(14,41)`. Só deixar livre esse tile depois de completar a página do encontro, sem remover Leon de outros mapas nem mudar o início. No saguão V1, cap sul `(14,16)`, chegada `(14,15)`, catracas `(11,6)`. Guichê e máquinas não são pontos de embarque. A prova histórica 47317599733 usava `11,12` na cidade e `13,16` no hall de outro desenho: não copiar os números.
3. Trem → estação da Wild Area, que segue sem MapID atribuído. Catracas `(10,6)`; sair pela porta pública sul, cap `(13,16)`, aproximação `(13,15)`. O motivo do desembarque nessa primeira viagem é Wooloo nos trilhos ([trecho da primeira visita](https://www.youtube.com/watch?v=1pmqg2ODPgg)). Registrar rota e retorno como recibo de chegada somente após a transferência nativa confirmar destino, posição e dono do mesmo save. Cancelar a conversa não embarca. Retorno posterior à cidade não depende de reencenar a abertura.
4. Encontro com Sonia na cerca do Meetup Spot. Em teste, confirmar se a recepção da Caixa não duplica o item já existente `POKEMONBOXLINK` no PBS Decades, blob `60a775df6b53c673a63b01bf662e86c27c91504e`. Não recriar o item nem ampliar seu uso para cenários onde o motor já o proíbe.

## Caminho terrestre principal

`Hall de desembarque → Meetup Spot (7038) → Rolling Fields (7039) → East Lake Axewell (7042) → portão sul de Motostoke (7002)`.

- O itinerário de estreia **não passa obrigatoriamente por Motostoke Riverbank**. East Lake tem rampa diretamente a Motostoke. A passagem baixa para Riverbank (7048) é um ramal independente e não se confunde com viadutos de outros mapas. [Percurso original em jogo](https://www.youtube.com/watch?v=1pmqg2ODPgg).
- As coordenadas aprovadas de vista geral são rascunhos internos ao mapa, não contatos RGSS: saída do Meetup para Rolling no norte (11,5; 7,25), lado oposto em Rolling (47,5; 40,75); Rolling para East Lake no norte (29,5; 18,75), lado oposto em East Lake (10,75; 55); East Lake para Motostoke na rampa (22,75; 6,5). Na planta urbana aprovada, posição de borda Wild Area `(55,61)`. Medir o ponto de ação/colisão e posicionar o pouso fora do gatilho numa coorte compilada, sem estender automaticamente coordenadas para a borda.
- Axew’s Eye é água, Route 5 fica elevada, e Riverbank não abre um atalho à cidade ou ao ginásio de Kabu. Não confundir campos de encontro com caminho de primeira visita. As pranchas aprovadas estão indexadas em `GALAR_MAPID_ROTEIRO_IMPLEMENTACAO.md`.

## Aceite em Windows

- Provar portão anterior fechado e embarque só após endosso + band pelo mesmo jogador; opção voltar e nenhum transfer em cancelamento.
- Abrir os dois saguões certos e o Meetup; não misturar lojas, halls, Dens, Water Mode ou saídas para DLC.
- Caminhar até o portão de Motostoke e voltar de cada par. Confirmar o encontro inicial de Sonia, uma Caixa quando necessária, e nenhum portal via ponte alta.
- Provar Continuação com o recibo do trem e a chegada legítima. Separar deslocamento da introdução de Motostoke, do elevador, do hotel e da cerimônia. Tudo em save descartável até existir pacote candidato, sem publicar nem mexer no jogo do jogador.

A [compilação isolada das duas plantas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49089557229) confirma 257 células conectadas no piso de Wedgehurst e 271 no hall da Wild Area, com as soleiras ainda fechadas. Não confirma a viagem nem equivalência pixel a pixel.
