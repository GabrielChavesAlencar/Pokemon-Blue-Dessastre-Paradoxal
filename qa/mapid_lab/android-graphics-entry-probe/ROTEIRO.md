# Prova de renderização do Android: entrada normal × Agente Regional

Este diagnóstico é para uma nova cópia de teste, não para a edição estável. A rotina não acessa saves, inicia partidas, teleporta, muda cache, divide atlas ou altera limites. Só observa o mapa após a criação de sprites e após o retorno bem-sucedido da transação do Agente. O módulo não é carregado pelo jogo ou pelo instalador; o provedor de uma futura exportação descartável autenticada teria que instalá-lo explicitamente e entregar o log redigido.

| Controle/caso | Mapa | Slot | PNG deste candidato |
| --- | --- | --- | --- |
| Pallet, Kanto | 276 | 28 | FRLG_Preview_Outside 256×16064 |
| Littleroot, Hoenn | 2000 | 48 | BlueLab_hoenn_RSE_Outside 256×28160 |
| Cherryhill, Decades | 9077 | 25 | Outside 256×32928 |

1. No perfil de teste, feche todo o JoiPlay e comece uma partida nova na região, sem usar o Agente até chegar ao mapa exato. Registre a aparência do cenário. `no_agent_seen` significa apenas que não se observou uma viagem por Agente no processo; anote Novo Jogo à parte. Não continue uma partida importada.
2. No mapa inicial de outra região, use o Agente para chegar ao mesmo mapa. Registre a aparência logo após a volta do diálogo. Uma viagem cancelada ou revertida não produz `after_agent`.
3. Compare mesmo mapa e atlas. Se a diferença aparece só após o Agente, verifique reconstrução de sprites, contagem do cache e eventual troca de renderizador antes de culpar limites de textura. Se os dois caminhos distorcem, confira o carregamento e a dobra do atlas, ainda sem concluir que seja o limite da GPU. Pallet é controle, não confirmação da altura máxima.
4. Em arquivo de diagnóstico, cada linha TSV inclui tipo, fase, nome de atlas permitido, ID, slot, largura/altura historicamente verificadas do PNG (não abrem o PNG), largura/altura medidas do bitmap em cache, limite informado por Bitmap, limite arredondado visto no wrapper, contagem no cache, ID efêmero do renderizador, marcou dobra, bitmap classificado como mega e os dois donos de método compatíveis com a classe histórica. Linhas ausentes não contam como passagem. A aparência observada nunca é inferida pelas dimensões.

No Decades histórico lido como dados, `Scene_Map#transfer_player` reconstrói sprites e limpa RPG::Cache mas reutiliza o renderizador não descartado. A classe de cache de tilesets já chama `wrapTileset` para bitmaps marcados como mega; o wrapper usa `Bitmap.max_size`, não a dimensão Vulkan medida em separado. Ainda é preciso observar a implementação carregada pelo JoiPlay; os hashes da inspeção histórica não atestam plugins executados no Android.
