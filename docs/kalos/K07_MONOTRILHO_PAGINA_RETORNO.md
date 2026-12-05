# K07 · Página nativa de volta da Estação Alta

A prova anterior [do monotrilho](K07_MONOTRILHO_MAPID_FONTE.md) já verificava destinos e política de ida/volta. Agora o CI entrega ao Ruby as duas páginas efetivamente emitidas pelo gerador Python e compara registro, plataformas, chegada e a lista exata de comandos. A descida nativa **5040 → 5041** continua disponível mesmo sem marcador de prontidão da subida e sem fazer consulta à permissão de Surf.

Uma transferência fora da condição, uma página que muda para a condição da direção oposta durante o diálogo, um modo de chegada diferente ou sair da posição de embarque não causa viagem. O CI leve compara ambos os caminhos e preserva o caso antigo dos IDs baixos. Não cria uma conexão nova nem bloqueia a descida por falta de avanço em R12. A ação é uma verificação de fonte: as posições e autorizações do jogo continuam modeladas, sem abrir Game.exe ou modificar terreno, índices ou saves.
