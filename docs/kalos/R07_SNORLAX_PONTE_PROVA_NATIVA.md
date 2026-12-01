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
- A ação no guardião nativo chama `WildBattle.start_core`. O
  [primeiro ensaio](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46628411381)
  chegou com Snorlax autoral nível 15, Sitrus Berry e os quatro golpes
  de fonte, mas reprovou a validação estrita de espécie da arena.
  A restauração de
  [Journey e53a9b9](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75/scripts/battle_polish/Journey.rb)
  aplica o teto inicial de BST 350 também a encontros pré-construídos,
  seleciona a substituição, escala o nível a 45% do maior Pokémon
  da equipe e recalcula os golpes naturais. Nenhuma das regras foi
  desligada no diagnóstico. O teste agora exige e informa exatamente
  a espécie, forma, nível 45, item, golpes, side sizes, decisão e HP do
  adversário efetivo, antes e depois da inicialização do render.
- Com esse **adversário ajustado**, a prova propõe verificar que
  resultado nativo 3 (fuga) não abre a ponte e resultado 1 com HP
  zerado abre uma vez. Não se atribui essa luta a um Snorlax efetivo.
  Uma correção de identidade do encontro é uma etapa independente.
- Caminha fisicamente para oeste e retorna para leste. O letreiro
  autoral está presente e a futura caverna continua bloqueada, com
  colisão nativa e coordenadas inalteradas.

Marcador esperado no Game.exe:
`KALOS_R07_BRIDGE_POLICY_QA_OK:ESCAPE_DENIED_EFFECTIVE_FOE_KO_ROUNDTRIP_CAVE_SEALED`.
Não atesta captura, perda, Creche, Château, Caverna, plantações, Android,
integração de usuário, saves, IDs finais ou release. O teste estrutural
local não substitui a nova prova de execução.

## Comparação A/B sem mexer na versão publicada

A mesma preparação da receita roda uma vez. A prova A lê Journey e
o script regional originais, verificados por SHA, e não permite chamar
o substituto de Snorlax. A prova B usa um perfil e uma cópia novos, com
a mesma geometria e o candidato em `qa/kalos_r07_native/identity_candidate`.
Apenas Journey é trocado no plugin da cópia e seu cache é recompilado;
o script de evento candidato é carregado localmente. Cada prova valida
os resultados reais de fuga/derrota e as duas travessias, sem escrever
resultado artificial. A prova B espera a espécie **Snorlax**, mantendo
o nível 45 calculado pelo motor, os golpes naturais e Sitrus Berry.

A exceção de B exige o **mesmo objeto** criado pelo evento 501 enquanto
seu guardião real está na frente do jogador, com mesmo mapa, ator, temp,
estado Kalos, flauta e regras nativas de corrida. Deixa de valer após
resultado/erro. Um Snorlax diferente, outro selvagem ou outro mapa ainda
segue o comportamento comum, inclusive substituição por BST. A regra
geral de nível, movimentos, cura e cálculo de stats é a mesma.
O contrato Ruby verifica esses casos negativos e limpeza após exceção.

Marcador B:
`KALOS_R07_AUTHORED_IDENTITY_QA_OK:SNORLAX_L45_ESCAPE_DENIED_KO_ROUNDTRIP_CAVE_SEALED`.
Os dois marcadores têm significados diferentes. Mesmo se B passar,
isso não libera nenhum mapa, save, portal de usuário, compilação Android
ou lançamento. O candidato permanece em QA, fora dos arquivos de produto.

O [primeiro A/B](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46632409840)
não chegou à batalha: os dois caminhos pararam no checksum do
`KalosRouteSeven.rb` copiado do checkout Windows. Os quatro objetos
originais do Git foram reconferidos na API em formato binário. Agora
o workflow valida o commit e a identidade do objeto, lê `git cat-file
blob` em bytes, exige tamanho e SHA-256 e materializa os mesmos bytes
no staging descartável. Não normaliza linhas nem altera os hashes.
Também reconfere o SHA do Journey depois da instalação da cópia.
Nenhum resultado novo de combate é atribuído à rodada que falhou.
