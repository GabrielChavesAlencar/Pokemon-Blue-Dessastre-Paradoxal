# Rota 2, Floresta de Santalune e Rota 3 no motor (QA isolado)

A abertura anterior comprovou a carta e o portão de Aquacorde até a posição
(12,23) da Rota 2. Esta prova começa nesse mesmo ponto e caminha pela
geometria autoral de [R2, Floresta e R3](../../scripts/regions/kalos_opening_terrain.py).
São 158 passos contínuos e quatro transferências nativas com direção de chegada
original. Após iniciar, o teste não teleporta o jogador nem configura mapas
manualmente. Volta ao mesmo ponto depois de alcançar a saída norte de R3.

A grama comum segue os trechos originais de `grass_layout` de
[abertura](../../scripts/regions/kalos_opening_bundle.py): slot 390, tag
nativa 2, passagem aberta, válido na paleta oficial Kanto role 5.
O motor deve identificar grama de encontro terrestre nos três mapas.
Os encontros ficam desligados: este teste **não** confirma batalha,
taxas de encontro, Austin, Shauna ou outros eventos.

As saídas que não pertencem à prova ficam fechadas (Aquacorde e Santalune).
A tentativa a pé na saída de Santalune, em R3 (12,1→12,0), também precisa
ser recusada pelo motor. IDs 297–299 só entram na cópia própria
do runner, com índice e arquivos novamente verificados vazios nesses slots.
O mesmo workflow reaproveita a compilação original, conserva as cinco
provas anteriores e não publica, habilita Kalos ou toca saves.

Recibo esperado: `KALOS_R02_FOREST_R03_NATIVE_OK:3_MAPS_4_TRANSFERS_158_STEPS_3_GRASS`.
A estrutura foi confirmada localmente com os dados do doador FRLG real.
O recibo depende da execução no Game.exe hospedado.
