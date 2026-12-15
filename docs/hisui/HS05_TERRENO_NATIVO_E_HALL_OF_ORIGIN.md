# HS05 — passabilidade nativa e arena de Arceus

**Estado:** programação na branch de Hisui. Nenhuma API de jogo foi chamada, nenhum teste ou workflow foi executado e nenhum MapID, evento, batalha ou música foi instalado.

## Terreno conectado ao motor: camada preparada, ainda sem instalação

- `native_terrain_survey.rb` recebe dimensões, hash da base, hash do mapa indexado, terreno e passabilidade provenientes da instalação QA. Só lê mapas que a porta de Hisui já reconhece com propriedade comprovada. O script não move o jogador nem toca nos saves. Lados atravessáveis nos dois sentidos são registrados por célula; desníveis unidirecionais não conectam pools.
- `compile_encounter_grid.rb` valida a procedência do relatório e usa as arestas transitáveis. As expedições usam os marcadores e o terreno; as cavernas partem de entradas comprovadas. Solo, água e áreas seguras não se misturam. Os três exteriores sem âncora ainda precisam da base física.
- `native_zone_bindings.rb` recusa as grades visuais do HS04, IDs duplicados ou de outra região, mapas de outra revisão e blobs sem hash correspondente à revisão. O contrato não substitui o adaptador concreto nem afirma que as grades foram capturadas no jogo.

## Hall of Origin

[Prévia vetorial de layout](./hall-of-origin-v01/previa.svg) · [planta](./hall-of-origin-v01/layout.json) · [captura de Pokémon Legends: Arceus](https://archives.bulbagarden.net/wiki/File:Hall_of_Origin_PLA.png).

A proposta coloca a arena luminosa e isolada em uma grade de 30 × 24, células de 32 px. A escada pertence à cena de subida no Temple of Sinnoh, sem jogar a plataforma por cima das ruínas e sem usar o desenho de Diamond, Pearl ou Platinum. É uma prévia autoral, não mapa aprovado, tileset nativo nem captura reaproveitada.

`origin_runtime.rb` prepara: Pokédex regional baseada em captura de não míticos, posse nativa da Flauta Azure depois de Volo/Giratina, ida e volta verificadas, uso de bálsamos temporários sem remover o Arc Phone, e tentativa que não confunde derrota com vitória. Não implementa por si só o desafio de movimento/bálsamos nem entrega nenhum Pokémon ao time.

Métrica: **128/130** etapas com ambiente aprovado de referência; **1** regra automática (Placa Draco), **1** arena em rascunho. **0/130** ligadas ao motor. As **65/68** tabelas externas com zonas visuais e as **24** plantas internas classificadas mantêm o estado anterior.

## Seguinte

O registro central ainda não confirma faixa de Hisui. Antes de ativar, reconciliar uma instalação QA confiável com o índice e os arquivos, APIs reais de passabilidade, donos/IDs e revisão do pacote. Continuar a preparar as pontes para movimentação, eventos, áudio autorizado e entrega ao time. Não iniciar testes nesta fase.
