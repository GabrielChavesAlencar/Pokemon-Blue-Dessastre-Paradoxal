# Rota 1A e Rota 1B: geometria principal de Alola USUM

A v02 aprovada para uso na campanha substitui a geometria provisória **como fonte da Rota 1**. As duas seções são parte de um só Map6010, sem MapID novo. Os arquivos anteriores continuam apenas como baseline e referência de regressão até a migração. Não alterar a main, base Kanto, instalador ou saves.

## O que entra nesta rodada

- Rota 1A (trecho principal) e Rota 1B (Arredores de Hau’oli) usam as matrizes aprovadas do redesenho em Kanto, com os hashes fixados. As matrizes ocupam [1,65) × [1,27) e [3,67) × [29,64) no mapa 68×65.
- Única junção interna em (48,27) e (48,28). É terra contínua, sem teleporte, fora de ambos os painéis. A borda externa fica bloqueada. O teste de fonte compara todas as células das três camadas dos painéis; não repinta a arte.
- O compilador produz bytes RPG::Map em memória com as mesmas tabelas autenticadas de Kanto. O Windows de QA deve carregar a candidata como Map6010 em cópia descartável com 385 mapas de base, caminhar 284 passos de ida/volta pelos dois setores e testar quatro bloqueios. Sem eventos, warps externos, save ou publicação.

## Antes de ativar na campanha

Não usar o RPG::Map de terreno sem eventos como substituto do pacote jogável. As fixtures confirmadas de casa/inicial/Hau/Iki, escola e saída da Rota 3 usam coordenadas e autoridades diferentes da arte v02. A etapa seguinte é migrar coordenadas e testar os mesmos IDs de eventos, destinos, condições e retorno do jogador, sem abrir saídas que continuam bloqueadas. A verificação do motor para terreno é necessária, mas não demonstra progressão nem compatibilidade de saves. A instalação só pode trocar o mapa depois dessa regressão; esta rodada não modifica main, instalador, Vercel ou arquivos de campanha distribuídos.

Guias de referência: [trecho principal USUM](https://www.pokekalos.fr/jeux/3ds/ultrasoleilultralune/articles-route-1-529.html) e [Arredores USUM](https://www.pokekalos.fr/jeux/3ds/ultrasoleilultralune/articles-abords-d-ekaeka-532.html).
