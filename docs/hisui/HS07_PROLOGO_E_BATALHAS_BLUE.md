# HS07 — prólogo e batalhas no formato do Blue

Estado: programação no ramo de Hisui, sem instalar eventos, alocar MapIDs ou executar testes/Actions.

## Praia, campo, portão e vila

- `opening_event_layout.json` descreve **15 ações de roteiro** nas três plantas aprovadas do prólogo. A sequência começa em Prelude Beach, segue pelo campo de treino, passa pelo portão costeiro e pelo Wallflower, e continua com alojamento, Cyllene, Laventon e inicial. Não são 15 eventos instalados. Laventon reutiliza o mesmo evento lógico para a recarga e o mesmo NPC no Galaxy Hall para a escolha; não duplicar o personagem.
- `blue_opening_input.rb` prepara interação com o interpretador, menu sem escolha em caso de cancelamento, comando de RPG Maker restrito aos eventos da abertura e objetos desconectados. Não adiciona evento a mapa, não abre a vila e não altera o New Game. Início dedicado, lançamento no campo e confirmação de chegada por porta exigem pontos reais e rotinas separadas.
- `blue_opening_party.rb` usa as mesmas chamadas de equipe usadas pelo projeto em [Unova](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/qa/mapid-unova-campaign-unified/qa/unova_campaign/un02_starter_gift.rb). Prepara Rowlet, Cyndaquil ou Oshawott no nível 5, um único recibo e retirada só de um objeto recém-criado se a entrega falhar. A captura provisória nunca usa essa chamada.
- `blue_opening_state.rb` e a restauração em `hisui_opening/opening.rb` validam fase, localização, bolas de treino e escolha no compartimento de Hisui. Só gravam em memória para o salvamento normal do jogo. O estado recuperado passa à campanha antes da primeira batalha com Volo, sem dar o inicial duas vezes.

## Batalhas do Blue

`blue_battles.rb` usa as APIs de [selvagens](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/qa/mapid-unova-campaign-unified/qa/unova_campaign/un11_native_optional_wild.rb) e de [treinadores](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/qa/mapid-unova-campaign-unified/qa/unova_campaign/un02_bianca_first_battle.rb) já vistas no projeto. Uma espécie, forma, elenco ou tipo sem correspondência nativa não inicia a luta; não troca uma forma de Hisui pela comum. Só um combate aceito pelo motor é contado como disparado. Derrota não entrega a vitória. Nobres e sequências especiais permanecem separados.

## Situação

- **15 ações de abertura programadas no catálogo; 0 instaladas.**
- Introdução, equipes e batalhas aguardam MapID verificado, pontos de interação, tipos/sprites e formas presentes na instalação QA. **0/130 etapas com ligação nativa**, 0 novos testes.
- Próximo trabalho sem depender da reserva: montar o gancho local de passos, conectar a prova de terreno/relógio e preparar os elencos e gráficos de NPCs com o catálogo da base. Sem registro de Hisui, nenhum evento deve ser injetado.
