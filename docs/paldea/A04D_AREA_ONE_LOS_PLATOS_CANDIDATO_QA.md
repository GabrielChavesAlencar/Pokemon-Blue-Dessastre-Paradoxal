# A04d: três pares de ida e volta preparados em QA

O [workflow Windows das seis aproximações fechadas](A04_DRAFT_NATIVO_SEIS_CAPS_FECHADOS.md)
aprovou todos os pontos antes de preparar qualquer evento.
A receita `qa/mapid_lab/paldea_a04_reciprocal_scratch.py` opera em memória.
Não é chamada pelo jogo ou instalador e não abre passagens para o jogador.

| Passagem | Área Sul 1 (8012): piso → toque | Los Platos (8001): piso → toque |
| --- | --- | --- |
| Sul | (28,30) → (28,29) | (15,28) → (15,29) |
| Oeste | (16,27) → (16,28) | (1,15) → (0,15) |
| Norte | (36,27) → (36,28) | (21,1) → (21,0) |

Cada ponto chega ao **piso** do seu par e deixa o personagem virado
para longe do toque de volta. Cada evento é invisível, incondicional
e tem um único comando de transferência sem script ou recompensa.
Só os três caps aprovados de cada mapa podem mudar de tile; as demais
camadas, metadados e registros existentes do índice não mudam.
Os dois setores de Área Sul 1 só se conectam via Los Platos,
não por um corte de terreno. A estrada de Poco Path, a saída física
para Mesagoza e o santuário continuam barrados. Nenhuma etapa de A03 é
pulada: a receita é isolada e não liga o corredor a Poco Path ou à gruta.

Na prova independente com o arquivo oficial FRLG fixado, cada tile de
toque pôde ser alcançado por exatamente uma direção; os componentes
caminháveis só ganharam os seis tiles permitidos. Nenhum arquivo foi
gravado. Ainda falta testar os seis toques e os retornos no Game.exe,
em outro workflow com slot Windows. A04 não foi fechada.

## Roteiro nativo preparado

O [workflow inativo](../../qa/mapid_lab/paldea_a04_roundtrip_native_workflow_draft.yml)
pré-compila primeiro os 385 mapas de Decades e Kanto. Depois, sem salvar
ou usar mapas fora do corredor, carrega Área Sul 1 uma vez em (16,26) e
retorna pelo próprio trajeto ao mesmo piso. A prova espera 248 passos
comuns, três batidas nos caps de Poco Path, santuário e Mesagoza e seis
Player Touch, usando cada um exatamente uma vez. As chegadas, direção
e identificação de cada evento são verificadas no motor. O preflight no
arquivo FRLG fixou a sequência em
`d237472c5d340daea8ef6c9b22b6dc7e6281a419ccb6720aa85680f0999e9b2d`.
