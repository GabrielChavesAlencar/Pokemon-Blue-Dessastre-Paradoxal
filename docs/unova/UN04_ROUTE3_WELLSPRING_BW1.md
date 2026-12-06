# UN04: Cheren na Rota 3 e Plasma no primeiro andar de Wellspring

Evidência de fonte somente. Não habilita batalha, recompensa, bloqueio, MapID nem mapa na campanha. Os dados são de **Black/White 1**, nunca B2W2.

## Rota 3 (4048, reserva já registrada)

A [tabela localizada de treinadores da Rota 3](https://www.serebii.net/pokearth/unova/route3.shtml), seção **Black & White**, lista três variações de Cheren separadas pela sua escolha inicial. Todas listam primeiro o Pokémon inicial dele no nível 14 com Oran Berry e depois Purrloin no nível 12 sem item. A ordem da tabela não prova a ordem do motor original.

| Inicial escolhido | Inicial de Cheren | Ataques do inicial |
| --- | --- | --- |
| Snivy | Tepig | Tail Whip, Ember, Odor Sleuth, Defense Curl |
| Tepig | Oshawott | Tail Whip, Water Gun, Water Sport, Focus Energy |
| Oshawott | Snivy | Leer, Vine Whip, Wrap, Growth |

Purrloin tem Growl, Assist, Sand Attack e Fury Swipes nas três listas. Este encontro não é a batalha da escola em Striaton.

## Wellspring Cave (4076, reserva já registrada)

A [tabela localizada de Wellspring Cave](https://www.serebii.net/pokearth/unova/wellspringcave.shtml), seção **Black & White** do 1F, lista três grunts individualmente: cada um usa um Patrat nível 12 sem item, com Leer, Bite, Bide e Detect. A listagem individual não prova três lutas solo. O [guia de Black/White](https://bulbapedia.bulbagarden.net/wiki/Appendix%3ABlack_and_White_walkthrough/Section_3) descreve uma luta solo e, em seguida, uma luta em dupla junto com Cheren contra os dois demais grunts. A sequência é referência de roteiro, não leitura de script original; registre antes de instalar e valide separadamente no motor a mecânica em dupla, a vitória, a derrota/repetição e a devolução única.

### Estado da geometria

[Ubuntu 47688249755](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47688249755), revisão `ee44f8d`: planta autoral com tiles Kanto, 768 células conferidas, 23 passos da chegada até o ponto proposto para o Plasma e volta com a mesma distância. O teste nesse commit é em fonte, sem montar mapas ou eventos. [Windows 47690754514](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47690754514), revisão `8b5c707`, verifica só o acesso e a volta em cenário descartável, não instalação no jogo. A saída oeste para Nacrene continua fechada neste recorte.

Resultado Windows confirmado: tentativa 1, job 146212450766, marcador `UNOVA_UN04_WELLSPRING_NATIVE_RETURN_SCRATCH_OK`. Duas travessias por toque no motor, caminhada de 23 passos até o ponto e 23 na volta, 207 mapas originais intactos, zero saves. A caverna e a Rota 3 foram montadas apenas no cenário descartável. Sem evento Plasma ou abertura na campanha.

### Cheren no motor

[Windows 47694335319](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47694335319), job 146223758126, revisão `ac32da1`: três equipes construídas e conferidas no motor, variante Snivy contra Tepig/Purrloin realmente disputada com derrota e vitória, três bloqueios e marca única após serializar/reabrir em memória. Trio, resgate e C-Gear são condições preparadas no ensaio. Sem saves e sem instalação. As duas rodadas antigas foram substituídas: nome do retrato provisório isolado e ação corrigida para o evento à frente do jogador.

[Ubuntu 47694335344](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47694335344), job 146223758220, mesma revisão: Nacrene 42×28, 1.176 células e 29 passos até a fachada Kanto do museu, em fonte. Sem interior, Pinwheel fechado, sem montar saída real da Rota 3.

### Primeiro combate contra o Plasma

[Windows 47694642513](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47694642513), job 146224742420, `4a52cd2`: Patrat macho Lv. 12, Run Away, sem item, quatro golpes BW1. Derrota e revanche reais, três bloqueios, marca única após Marshal; vitória anterior de Cheren preparada somente no ensaio. Nenhuma dupla ou devolução montada nesse teste.

A tabela [Primeiro parceiro de Multi Battle em Black/White](https://bulbapedia.bulbagarden.net/wiki/Cheren#First_Multi_Battle_partner) especifica uma formação diferente da de Cheren como oponente: Tepig com Ember/Defense Curl/Odor Sleuth; Oshawott com Water Gun/Tail Whip/Water Sport; ou Snivy com Tackle/Leer/Vine Whip/Growth. Em cada partida, o inicial é Lv. 14 com Oran Berry e Purrloin reserva é Lv. 12 com Unburden, sem item e Scratch/Growl/Assist/Sand Attack. O rascunho da segunda luta usa dois NPCs independentes, um Patrat por recruta. O registro de parceiro é local à batalha, conforme o [fluxo de início de batalhas de Essentials 21.1](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/012_Overworld/002_Battle%20triggering/001_Overworld_BattleStarting.rb); nenhum acompanhamento permanente, item ou acesso instalado. A primeira prova visa vitória e isolamento com equipe real, não declara derrota/revanche da dupla nem conclui a devolução.

[Windows 47697028155](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47697028155), job 146232229530, revisão `d9efa4b`: 2×2 confirmado no motor, Cheren do lado do jogador, dois NPCs Plasma independentes com um Patrat cada, vitória registrada uma vez e parceiro removido, preservando um parceiro preexistente no controle. Três equipes aliadas construídas, mas só a variante do jogador com Snivy disputada. Essa rodada não testou derrota ou devolução.

[Ubuntu 47697073554](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47697073554), job 146232371360, revisão `c432462`: paleta autêntica do Pewter Museum Kanto, slot 18, `Museum interior.png`, 256×736, sem autotiles. Nenhum mapa doador, bitmap ou entrada de campanha foi instalado.

[Windows 47697310091](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47697310091), job 146233116145, `1fadb4d`: derrota e revanche efetivas na dupla; equipe do jogador e aliado começaram lesionadas apenas na prova de derrota. Duas lutas reais no motor 2×2, sem mudar os elencos, NPCs ou regras. O parceiro saiu nos dois resultados. Depois da dupla, o [guia BW1](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_3) registra que Cheren leva o Pokémon de volta; a menina, perto de Bianca na Rota 3, agradece com três Heal Balls. Não supomos a espécie ou registramos um Pokémon na equipe do jogador.
