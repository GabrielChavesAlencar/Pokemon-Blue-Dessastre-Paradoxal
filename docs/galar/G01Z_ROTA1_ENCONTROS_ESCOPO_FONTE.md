# G01Z: preparação isolada de encontros da Rota 1

**Nenhum encontro foi ativado.** Este preparatório amarra a espécie/forma/nível já selecionados à criação real de um oponente no motor; não escolhe o encontro, não implementa símbolo de campo e não chama a batalha em uma instalação.

## Referências e escopo

Cada edição tem duas tabelas originais diferentes, confirmadas pela fonte de dados do G01D/G01G:
- Sword [grama oculta](https://pasted.drakeerv.com/dghKRg8B) / [aparição visível](https://pasted.drakeerv.com/g1WMYbSn).
- Shield [grama oculta](https://pasted.drakeerv.com/AMjt66me) / [aparição visível](https://pasted.drakeerv.com/x3XrdcHH).

As duas edições coincidem nesta rota. Oculto: nível 2–5, Skwovet 40, Blipbug 30, Caterpie 15, Grubbin 10, Hoothoot 5; visível: nível 3–6, Skwovet 50, Rookidee 30, Wooloo 15, Nickit 5. Cada total 100 é peso **condicionado ao método**, não frequência a cada passo nem distribuição dos níveis. Frequência/Terreno/visibilidade ainda não são montadas pelo contrato.

Apenas Map7011 30×26 autenticado, condição pós-Mãe no mesmo save (jogador/PID inicial/recibo de resgate/recibo da entrega), e o centro atual da grama em um dos quatro componentes de 8/11/10/13 células. A geometria serializada base resolve 42 células `TallGrass` #10 e 110 secas fora da grama; o evento/tileset montado precisa ter seu próprio pin. Para esta fase de adaptação o símbolo visível também terá contato em célula de grama testemunhada, não em chão seco; não afirmar que essa decisão descreve todas as colisas do cartucho original. Não usar os Wooloo bloqueadores como candidatos de captura.

## Ambas as interfaces precisam preservar o oponente

No Journey da campanha em `c1b064022eda1279072feba06abc255a09dd02ed` (blob `9807278dab71bfeffbf07966573531fef64628b5`), `Wild#pbGenerateWildPokemon` muda espécie/nivel e `WildTeams#initialize` volta a mexer na equipe. Proteger só um deles não resolve. O motor fonte `ff6091b23603b3298ad72a7584b02a51e1d01c0e` (blob `0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35`) também chama `:on_wild_pokemon_created`: a flag stock `ScaleWildEncounterLevels` pode mudar o nível dentro do próprio gerador. Não ativar essa flag para a rota; se outro gerador alterar espécie/nível/forma, a amostra não recebe o recibo.

O teste em Ubuntu extrai a implementação original de `pbGenerateWildPokemon`, `WildBattle.generate_foes` e `Battle#initialize`. Só injeta dois ganchos em uma *cópia descartável* da versão exata de Journey. Um token disponível por operação autenticada consome primeiro o chamado exato do gerador e depois autentica o **mesmo objeto** Pokémon, solteiro e sem treinador, no Battle.initialize. Cópia, espécie igual de outro mapa, chamada repetida, pacote duplo ou método errado seguem o Journey comum ou não recebem recibo. O comprovante é local/não persistido e significa apenas geração/configuração, não batalha, captura ou save.

O teste usa um mundo e produtores de método de fixture. Os pins de montagem seguem vazios. Antes de montar: proteger os dois produtores separadamente (passo nativo e contato de símbolo), com uso único do comprovante de origem no produtor, autenticando mapa, célula, método, escolhido e propriedade atual. Nunca usar flag global, espécie, `$game_temp.encounter_type` isolado, chamada via evento genérico ou MapID pelo tamanho como autoridade. O tag 10 stock permite duplas; o contrato desta fase é para uma única criatura legítima. Verificar se o método ativo controla essa ramificação sem modificar outros mapas; não cair em Journey comum num falso "positivo". Posteriormente demonstrar espécie/nível/forma no Game.exe, um controle comum da mesma espécie, negativos pré-Mãe e no seco e, mais tarde, armazenamento real de uma captura após Continuar. Não publicar um rate sem outra evidência.
