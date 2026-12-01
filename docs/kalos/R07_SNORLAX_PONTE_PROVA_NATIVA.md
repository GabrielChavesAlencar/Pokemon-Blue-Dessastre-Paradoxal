# Rota 7: Snorlax e travessia da ponte

A [prova anterior de Parfum](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46626333129)
confirmou a Flauta Poké como empréstimo narrativo local, **não** como item
na Bolsa. A fase nova testa o encontro real usando
[`KalosRouteSeven.rb`](../../scripts/regions/KalosRouteSeven.rb) e
[`kalos_route_seven.py`](../../scripts/regions/kalos_route_seven.py),
sem editar essas fontes nem reutilizar um save. A prova roda separada no
Windows hospedado e remonta exclusivamente a cópia de QA.

Com o doador original, a estrutura fechou **21 mapas descartáveis** e o
novo trajeto percorre apenas as duas margens da Rota 7: **116 passos,
duas travessias e três tentativas bloqueadas**.

- O jogador entra apenas uma vez na margem leste. O movimento real deve
  negar a ponte antes da flauta, depois do empréstimo sozinho e mesmo após
  fugir do encontro. O guardião real também deve negar sem flauta, sem
  Pokémon apto, sem prontidão local de teste e após recusar o diálogo.
- A prova reapresenta o empréstimo já verificado no momento certo;
  não forja vitória, captura ou abertura. O marker de montagem é
  escrito e apagado apenas na cópia descartável, depois de confirmar
  as dependências nativas do encontro.
- A ação no guardião nativo chama `WildBattle.start_core`. O ensaio
  verifica o Snorlax autoral nível 15, Sitrus Berry e os quatro golpes
  de fonte. As decisões vêm do motor: o botão Fugir gera resultado
  nativo 3 e mantém Snorlax disponível; a segunda batalha usa o
  golpe Flying Press da equipe de QA e só abre a ponte depois do
  resultado 1, com HP adversário zerado. O código não escreve esses
  resultados, HP ou flags. Nova ação após a vitória não repete o encontro.
- Caminha fisicamente para oeste e retorna para leste. O letreiro
  autoral está presente e a futura caverna continua bloqueada, com
  colisão nativa e coordenadas inalteradas.

Marcador esperado no Game.exe:
`KALOS_R07_SNORLAX_NATIVE_OK:ESCAPE_DENIED_KO_ONCE_BRIDGE_ROUNDTRIP_CAVE_SEALED`.
Não atesta captura, perda, Creche, Château, Caverna, plantações, Android,
integração de usuário, saves, IDs finais ou release. O teste estrutural
local não substitui a nova prova de execução.
