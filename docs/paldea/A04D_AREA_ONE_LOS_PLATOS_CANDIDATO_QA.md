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
gravado. A04 não foi fechada.

## O que passou no Game.exe

A [rodada Windows 47322028897](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47322028897),
job `145003656213`, marcou
`MAPID_PALDEA_A04_NATIVE_SIX_TOUCH_ROUNDTRIP_OK 248,3,6`.
Comprovou 248 passos comuns e as seis transferências reais por
Player Touch, uma por direção de cada par, voltando a pé ao ponto
inicial em Área Sul 1 (16,26). As três tentativas de avançar para
Poco Path, Mesagoza e o santuário foram bloqueadas. Nenhum save foi
gravado. O [workflow](../../.github/workflows/mapid-lab-paldea-a04-roundtrip-native.yml)
só roda nesse ramo, com os mapas da base já compilados: 385 mapas,
paleta, índice e grafo conferidos antes e depois. Anexou somente
o recibo `15833173720`.

A04 segue aberta: ainda faltam a conexão com Poco Path, o acesso real
a Mesagoza/academia, os serviços e a recuperação segura. Isso não
libera o corredor no instalador, não altera A03 e não conta como
campanha completa. SHA-256 do roteiro verificado:
`d237472c5d340daea8ef6c9b22b6dc7e6281a419ccb6720aa85680f0999e9b2d`.
