# A04: prova Windows ainda inativa das seis pontas fechadas

O [workflow de QA](../../qa/mapid_lab/paldea_a04_approaches_native_workflow_draft.yml)
está fora de `.github/workflows`. Esta rodada só pode ser habilitada
quando o controlador liberar o único slot pesado. Não testa uma
ligação aberta ou campanha e não está vinculada ao instalador.
As [três duplas](A04C_AREA_ONE_LOS_PLATOS_APROXIMACOES.md) continuam
fechadas, inclusive entre os dois setores de Área Sul 1.

| Semente descartável | Percurso planejado em ida e volta | Bloqueios que precisam acontecer |
| --- | --- | --- |
| Área Sul 1, parte de baixo (28,50) | 40 passos, ponte ida e volta | 1: chegada sul de Los Platos |
| Área Sul 1, parte de cima (16,27) | 112 passos, ambas as estradas passam pela convergência | 2: oeste e norte de Los Platos |
| Los Platos, praça (17,16) | 94 passos, volta à praça | 3: sul, oeste e norte |

As sementes só são carregadas em QA, não são teleportes jogáveis.
Dentro do percurso, a prova proposta usa movimento do Game.exe
sem atravessar colisões ou reposicionamento, e volta à própria
semente em cada caso. Os scripts geram zero eventos/warp, missão,
cena, clima, serviço ou save. A fonte FRLG autorizada produz a
paleta real de Kanto e os dois mapas com as geometrias fixadas;
nenhum arquivo de terceiros sai no recibo. O Kanto é compilado
sem 8001/8012 e os 385 mapas preexistentes, o grafo e os bytes da
paleta são verificados antes e depois da caminhada.

O roteiro estático exato totaliza 246 passos comuns, seis tentativas
de saída bloqueadas e SHA-256 de dados do roteiro
`3348810fcd468b2428ac31d687f05383b7444f15d7dd1a119bca4a868c05f70d`.
Esta não é uma prova do Game.exe. Mesmo se passar, ainda faltará
habilitar e verificar a ligação real com ida e volta, bem como os
serviços e a chegada a Mesagoza antes de fechar A04.
