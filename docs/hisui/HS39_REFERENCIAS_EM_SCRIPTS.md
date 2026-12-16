# HS39 — Triagem de referências em scripts de Hisui

O analisador de Hisui aceita destinos até 9999 em chamadas e atribuições conhecidas. Lê os dois arquivos de scripts compilados e arquivos Ruby soltos da cópia revisada, sem executar o código do jogo. O relatório amarra a análise aos hashes dos arquivos e separa destinos literais, pistas numéricas de 9000 a 9999 (que podem ser coordenadas, itens ou constantes) e destinos calculados que precisam de revisão. Não divulga o texto dos scripts.

É um complemento da triagem de mapas e eventos do [HS38](HS38_REFERENCIAS_DE_QUATRO_DIGITOS.md). Destinos calculados, blocos de script dentro de eventos e reservas de outros PRs ainda precisam de prova. Resultado vazio não declara um ID livre. Não houve download da cópia QA, execução do analisador, teste no Game.exe, reserva de ID ou alteração de main.
