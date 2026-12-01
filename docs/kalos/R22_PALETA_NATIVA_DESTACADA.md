# Kalos R22 — prova de paleta nativa destacada
Depois da prova offline R17/R22 do [PR #469](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/469), examinamos o [Decades público fixado em ff6091b2](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e). Os binários MapInfos e Tilesets da cópia disponível são byte a byte iguais aos arquivos públicos baixados novamente dessa revisão. O inventário lido tem 207 mapas físicos/indexados e hash do conjunto `dad8b91e01260bf572340ced035cb2aedd305ba1ba45ecc523934ff64a0179ed` (formato: uma linha `nome:sha256` por mapa, nomes ordenados lexicograficamente).

| Tileset já na tabela | Uso nos 207 mapas | Dados reais de terreno | Prova/limite |
| --- | ---: | --- | --- |
| #2 `Outside waterfall`, arte `Outside.png` | 0 | Corpo 288/tag 8, topo 240/tag 9, base alternativa 336/tag 8; todos com máscara 15/prioridade 0. Piscina escolhida 1072/tag 6, máscara 15; a paleta tem água tag 7 também. | O algoritmo existente em `kalos_final_routes.py` aceita **quando recebe a paleta explicitamente para esta checagem destacada** e compõe a trilha de R22 em memória. Gatilho [22,12], piscina inferior [22,13], saída alta [23,4] e retorno seco [17,16] preservados no desenho; a máscara dos dois pisos secos é 0. |
| #25 `Outside`, a mesma arte de base | 148 | O autotile `Waterfall2` na posição 48 tem tag 8, mas máscara 0; não há par corpo/topo que cumpra o predicado (o slot 240 é grama/tag 22). | O gerador retorna `SEALED_NO_NATIVE_WATERFALL_TAGS`. O nome do PNG não substitui a checagem da tabela. |
| #6 `Caves` | 0 | Corpo/topo também têm as tags e máscara válidas. | Paleta de caverna e não substituto visual do tileset externo. |

As imagens oficiais da paleta #2 foram verificadas por SHA e cabeçalho PNG: `Outside.png` 256×32928 e as três imagens de cascata 128×32. Não houve carregamento gráfico no motor. Os blobs não são incluídos nos outputs da ação. Nenhuma licença nova, arquivo de mapa, warp, ID ou instalação foi produzida.

## Próxima evidência antes de usar
A instalação candidata de Kanto pode usar outro tileset. `kalos_opening_bundle.py:read_sheet` seleciona o tileset associado ao mapa-doador **do papel Kanto 5**, não qualquer tabela compatível do Decades. Um Decades limpo não fornece esse recibo ou vínculo. Além do teste de tiles de grama, retornos e arte no motor, é preciso um recorte nativo da fonte/instalação candidata de Kanto com recibo, mapa-doador, índice e hashes para validar a escolha; se for adotada a #2, a alteração da política de paleta tem de ser explicitamente revisada sem substituir um tileset em uso. A R17 não usa essa via: a fonte autorizada da montaria/rochas ainda falta.

## Verificações sem PC pessoal
- `python -B qa/kalos_r22/native_waterfall_probe.py --data-game <cópia-de-referência> --art-game <insumos-artísticos-públicos> --full-map-census` passou com oito arquivos de prova e 207 mapas.
- `.github/workflows/kalos-r22-native-source.yml` propõe repetir o teste leve no Windows hospedado com apenas oito downloads fixados e verificados, sem clone de 926 MiB. Esse modo confere quantidade indexada e a diferença de paleta, **não repete a contagem de uso por mapa**. Disparo em `kalos-r22-native-proof` ou PR pertinente para `programacao-kalos-corredor-inicial`.
- Green de fonte não aumenta a barra jogável/testada nem habilita a subida no jogo.
