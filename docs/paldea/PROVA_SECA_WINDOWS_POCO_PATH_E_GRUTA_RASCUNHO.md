# Paldea: prova seca aprovada em Windows

O [roteiro do runner](../../qa/mapid_lab/paldea_prologue_native_workflow_draft.yml)
foi ativado no ramo de QA quando houve janela de Windows. Não é parte do
instalador. A base de Kanto foi compilada antes de montar os dois mapas. A receita recusa a
presença de 8028/8029 na compilação e confere os 385 mapas anteriores
(207 Decades + 178 Kanto), as artes e a tabela da paleta, as conexões
e o índice final, sem abrir saves de usuário.

O [roteiro fixo](../../qa/mapid_lab/paldea_prologue_native_routes.json) foi
recalculado com os [bits reais da paleta de Kanto](PALETA_KANTO_COMPOSICAO_ESTATICA.md).
Resultado dos passos no motor:

| Montagem de QA | Passos em ida e volta | Movimentos que devem falhar |
| --- | ---: | ---: |
| Poco Path 8028, chegada pelo sul (15,30) | 110 | 3: Cabo Poco, Área Sul 1 e descida de história |
| Inlet Grotto 8029, câmara inferior (6,26) | 30 | 3: boca da praia, poça e primeira pedra |
| Inlet Grotto 8029, câmara intermediária (11,14) | 54 | 2: primeira e segunda pedras |
| Inlet Grotto 8029, câmara alta (25,9) | 26 | 2: segunda pedra e saída alta |

São quatro montagens de teste, não quatro teleportes jogáveis.
Cada montagem tem um ponto inicial fixado para QA; depois o jogo conseguiu
mover o personagem a pé e voltar ao mesmo ponto, sem `through`, modo
debug, warp ou reposicionamento no percurso. Não houve guardas,
inicial, batalhas, montaria, recompensas ou gravação de save.
A02 e A03 continuam abertas. Este teste comprova
terreno e bloqueios; a ligação ativa Cabo Poco ↔ Poco Path ainda
exige uma prova separada da travessia real e sua volta.

A [rodada Windows 47309161412](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47309161412) no commit `c71ef5fccfd82ce95db073fc001678287a7d838b` aprovou 220 passos, 10 recusas, os 385 mapas preexistentes preservados e o marcador `MAPID_PALDEA_POCO_PATH_AND_INLET_GROTTO_NATIVE_CLOSED_OK`. Nenhuma travessia entre mapas foi ativada.
