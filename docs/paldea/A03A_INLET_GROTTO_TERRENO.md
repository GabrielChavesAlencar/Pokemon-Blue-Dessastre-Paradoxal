# Paldea A03a: terreno fechado de Inlet Grotto

**Estado:** candidato autoral de terreno para o slot reservado 8029; sem
montagem final, nenhum warp, NPC, batalha, encontro ou mudança de save
e sem validação no Game.exe. Não fecha A02 nem A03.

A planta 36×29 vem da [captura do jogo](https://archives.bulbagarden.net/wiki/File:Inlet_Grotto_SV.png),
do [atlas PD05](../PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md) e
do [percurso de Scarlet/Violet](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2).
Preserva a boca baixa da praia, a poça próxima da entrada, a câmara
intermediária com coluna, ramo curto e musgo, e a câmara alta que
devolve ao penhasco. A sequência passa por duas pedras de história,
não por uma escada pública ou saída direta ao farol. A aproximação
baixa e a saída de cima apontam conceitualmente para Poco Path (8028),
mas devem continuar separadas, com coordenadas e estados próprios.
A flora é um detalhe de Kanto, não um efeito luminoso já implementado.

No fixture as duas passagens de pedras e as duas bocas ficam seladas.
Cada câmara tem seu próprio ponto de teste estático, não um ponto de
viagem ou reposição que o jogador possa usar:

| Câmara | Ponto de teste local | Caminhável no modelo | Marcos |
|---|---:|---:|---|
| Boca baixa | (6,26) | 109 células | areia, margem da água, primeira pedra |
| Intermediária | (11,14) | 138 células | coluna, ramo lateral, túnel com musgo e segunda pedra |
| Alta | (25,9) | 69 células | câmara alta e aproximação da saída (33,4) |

O arquivo de terreno foi desenhado do zero. Usa apenas peças de pedra,
mar, areia e vegetação do tileset `Outside` de Kanto, já identificado
pela âncora Pallet no piloto Cabo Poco. Nenhum arquivo de terceiros foi
importado ou embarcado. A etapa de exportação do candidato exige o PNG
e as tabelas de colisão verificadas; o workflow Linux leve, quando não
recebe a fonte autorizada, só prova o formato, as reservas e o modelo
estático. O cenário não pressupõe montaria ou HM nem o uso de formas de
batalha da montaria pela equipe.

```sh
python qa/mapid_lab/paldea_inlet_grotto.py --mode installed \
  --kanto-root /tmp/mapid-qa --out /tmp/inlet-grotto-stage
```

**Próximo:** liberar o contato correto apenas após validar os extremos
de 8028 com a paleta real no Windows e definir a chegada baixa e o
retorno alto sem bypass. Depois provar o estado da cena e as pedras
separadamente do terreno. Não substituir a introdução por uma
transferência direta ou conceder captura/poder antes do ponto previsto.
