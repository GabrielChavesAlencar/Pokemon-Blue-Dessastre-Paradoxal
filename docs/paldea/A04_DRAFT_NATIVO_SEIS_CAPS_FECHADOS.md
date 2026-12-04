# A04: prova Windows das seis pontas fechadas

O [teste Windows](../../.github/workflows/mapid-lab-paldea-a04-approaches-native.yml)
executa somente no ramo piloto. Em [47318221746](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47318221746),
o job `144990646784` confirmou o marcador
`MAPID_PALDEA_A04_AREA_ONE_LOS_PLATOS_6_NATIVE_CAPS_OK`.
Não foi testada uma ligação aberta ou campanha, e nada foi para o instalador.
As [três duplas](A04C_AREA_ONE_LOS_PLATOS_APROXIMACOES.md) continuaram
fechadas, inclusive entre os dois setores de Área Sul 1.

| Semente descartável | Percurso nativo em ida e volta | Saídas bloqueadas |
| --- | --- | --- |
| Área Sul 1, parte de baixo (28,50) | 40 passos, cruzando a ponte nas duas direções | 1: chegada sul de Los Platos |
| Área Sul 1, parte de cima (16,27) | 112 passos, com passagem pela convergência das duas estradas | 2: oeste e norte de Los Platos |
| Los Platos, praça (17,16) | 94 passos, voltando à praça | 3: sul, oeste e norte |

As sementes só são carregadas em QA, não são teleportes jogáveis.
O observador usou colisão e passos reais do Game.exe em cada percurso;
não houve evento ativo, warp, missão, cena, clima, serviço ou save.
A fonte FRLG autorizada forneceu a paleta real de Kanto; os dois mapas
montados conservaram as geometrias travadas. Os 385 mapas da base já
compilada, os registros preexistentes do índice, o grafo e os bytes da
paleta ficaram iguais antes e depois. O workflow anexou só o recibo (artefato `15832995105`).

Total: 246 passos e seis tentativas de saída bloqueadas. SHA-256 dos
dados do roteiro:
`3348810fcd468b2428ac31d687f05383b7444f15d7dd1a119bca4a868c05f70d`.
A04 ainda está aberta: falta ligar e testar o trajeto de ida e volta,
os serviços e a chegada a Mesagoza. A03 não foi alterada.
