# Kalos: laboratório, luta de Sycamore e escolha única

O passo parte dos mesmos mapas autorais do
[ensaio R04/Lumiose](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46617925723).
A geometria real do Laboratório tem 21×17 tiles, uma porta de retorno
a Lumiose Sul e o evento de ação 302 em (10,3). A fonte real do
Professor declara Bulbasaur, Charmander e Squirtle, todos no nível 10,
cada um com quatro golpes definidos. O código do projeto aplica a
política dinâmica instalada; esse ensaio não muda a política nem
trata esses níveis de PBS como valores efetivos durante uma partida.

A nova CI prepara somente a versão-fonte privada fixada e testa
o Professor, sem refazer os workflows anteriores. Usa as duas
paletas oficiais já instaladas com a geometria autoral existente;
mantém todos os mapas da base intactos e usa aliases temporários.
O comportamento proposto é:

1. Caminhar onze passos nativos da porta ao balcão, até (10,4), e
   acionar o evento original. Confirmar que não há vitória/prêmio
   sem a insígnia local e confirmar também que o mesmo evento não
   inicia luta se os dados existem, mas ainda falta o gate de montagem.
2. Semear **apenas a pré-condição já provada** da insígnia Bug, não
   a vitória de Sycamore ou o prêmio. Depois de compilar os dois
   fragmentos autorais, criar seu marker de prontidão **apenas** na
   cópia descartável e apagá-lo no fim. Nada é instalado para usuário.
3. Derrotar os três oponentes no `TrainerBattle` real e confirmar
   o resultado do motor. O adaptador fornece os comandos de luta e
   responde aos diálogos, não altera HP de adversários nem cria
   vitória por fora do motor. A opção “Escolher depois” mantém a
   vitória, não entrega nada e conserva o próximo portão lógico fechado.
4. Com equipe cheia, voltar sem nova luta; não conceder nem consumir o
   presente. Depois de liberar espaço e cancelar uma confirmação, voltar,
   escolher e confirmar Bulbasaur. O evento deve entregar exatamente
   um Bulbasaur no nível 10 usando o motor, registrar a escolha e
   impedir duplicação em nova interação.
5. O predicado autoral de Camphrier, `BlueKalosCamphrier.r05_open?`,
   só deve aceitar após vitória e escolha. Isso não cria nem abre
   fisicamente R05: o ensaio não monta essa região.

Marcador esperado no Game.exe:
`KALOS_SYCAMORE_NATIVE_OK:3_FOES_DEFER_FULL_PARTY_GIFT_ONCE_R05_PREDICATE`.
O teste de estrutura/PBS local não é esse recibo. A prova não cobre
perder para o Professor, escolher os outros dois parceiros na prática,
save, Android, integração do instalador, MapIDs definitivos ou release.
