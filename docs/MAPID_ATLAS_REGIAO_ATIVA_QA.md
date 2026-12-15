# MapID: um único atlas local (código de QA)

A visualização usa o MapID físico e a região ativa concordando no verificador `BlueMapIDLocalFly.owner/current_region`. Não usa faixas numéricas, última região visitada, coordenadas de outra região, ícones de saves antigos ou fallback para o atlas 0. Uma travessia autorizada pelo Agente invalida a sessão aberta; na próxima abertura aparece unicamente o atlas local.

- Mapa terrestre: apenas a própria região; não permite mudar pelo seletor ou pelas bordas do atlas.
- Habitat do Pokémon na Pokédex: mantém as entradas, índices, vistos/capturados e formas. A lista e os pontos são filtrados por MapID proprietário e pelo atlas local; os registros globais ficam intactos. Na falta de atlas, a aba explica sem mostrar imagem de outra região.
- Habitat Dex: mostra só áreas locais; abrir um mapa externo ou sem posição verificável é recusado.
- Fly: aplica `visible` e `selection` do verificador separado ao ARM, não altera insígnias, HM, capacidade do Pokémon, execução de viagem ou seus destinos permitidos.

O ensaio do donor confirma o arquivo Beatha do motor como registro existente. Kalos, Johto etc. são exercitados com fixtures de código, não declarados instalados. Um mapa com arte/posição ausente deve ser completado com originais verificados, não com coordenadas ou arquivos inventados. Nenhuma atualização no instalador. Para incorporar futuramente no candidato QA, carregar o verificador Fly (que expõe as duas funções de proprietário) + `HabitatMap.rb` atualizado + `RegionAtlas.rb` depois dos plugins ARM/Pokédex/Blue, e chamar `BlueMapIDRegionalAtlas.install` uma vez. Nenhuma inicialização ou pacote Android/Windows/teste em dispositivo ocorreu neste branch.

## Inventário de arte, posição e destino (sem distribuir os originais)

A prova de UI `ef778a37ea53f1ccd416f6646841cd5b6b6dbe68` [combina](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49643495085) o guardião real `054fc80cf15e104ce6e4abd5a58f98dd47775510` (5 casos/58 asserções isoladas e 5/58 conjuntas). ARM preserva o quarto campo gráfico de um ponto; só os três campos transportáveis, após confirmação nativa, chegam à autorização. Uma troca de sessão encerra a tela antiga até no mesmo MapID.

A inspeção **somente leitura** da instalação POCO encontrou `Data/town_map.dat` SHA-256 `127a1241a85c50f2d86ce69771791bcd4f66f66d7b89ca4ba20e5205b922fd0b` e `PBS/town_map.txt` SHA-256 `4e9251b0a6d74165af2b139c44baae7563abf033cb781ef83ffe9f2dbf7b03c7`. Os blocos ativos [0] a [19] nomeiam Beatha e apontam para o mesmo `mapRegion0.png`; nomes encontrados apenas em comentários e PNGs que só diferem pelo número do arquivo não certificam mapas regionais. Beatha é a arte atestada para Decades, nunca fallback para regiões de campanha. Kanto, Johto, Hoenn, Sinnoh, Unova, Kalos, Alola, Galar, Paldea e Hisui permanecem **não certificados na instalação inspecionada**. A ausência de prova não afirma a ausência de todas as fontes do projeto.

| Fonte | O que existe fora da instalação | O que não está certificado |
| --- | --- | --- |
| Kanto FR/LG | [Sprites/índices originais](https://github.com/pret/pokefirered/tree/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/graphics/region_map): `region_map.png` blob `4e2d06c82cd140eac48898614bb254a728378e47`; `kanto.bin` blob `a8b0c176e37939a04dcfc489cf4d251725edd5c2`; [layout geográfico](https://github.com/pret/pokefirered/blob/ce6406d8c2eaf46d543c8a2606de0c3cb1951982/src/data/region_map/region_map_layout_kanto.h) blob `80fb433eb8cb0ad52898d373ed10d6a0a8d4f49b`. | O material é referência, não um PNG de atlas MapID aprovado; falta renderização autorizada e correspondência aos MapIDs/posições/locais nativos da versão. |
| Hoenn Emerald | [Arte, paleta e composição originais](https://github.com/pret/pokeemerald/tree/0d3100185e0b13faabfc589fc402dd46f83c1d6a/graphics/pokenav/region_map): `map.png` blob `08df6eb295f1c69f6976a0ba3bb4a8cf3248d481`; `map.bin` blob `889fd6d363f3c4700f0103305ffe09c141695393`; `map.pal` blob `78ffc009a345c22c9c27b1e9dc888eeeddac7eda`. [Seções geográficas](https://github.com/pret/pokeemerald/blob/0d3100185e0b13faabfc589fc402dd46f83c1d6a/src/data/region_map/region_map_sections.json) blob `49426128b8b75a640f47361f19296a33c82f3f71`. | A mesma separação entre arte original, mapa local instalado, pista na tela e destino Fly. Não autoriza conversão dos índices do original em MapIDs. |
| Outras regiões | Um mapa de terreno redesenhado/aprovado e um panorama do atlas são artefatos diferentes. | A inspeção não atestou seus atlas de abertura, metadados locais de posição ou destinos Fly nessa versão. |

O workflow `mapid-atlas-evidence.yml` coleta somente JSON de diagnóstico de objetos Git fixados (projeto, delta publicado do POCO e doador Decades). Separados de qualquer resultado está o manifesto de autoridade futuro: exige proprietário físico verificado, atlas próprio, posição aplicada, destino nativo exato e prova da instalação para cada linha. Contagem de `Point` no PBS do doador não é conversão, nem destinos liberados. Nenhuma imagem de origem, jogo, save ou pacote é publicado por esse workflow.

## Referências reconstruídas de Kanto e Hoenn

O estágio `qa/mapid_lab/compile_original_atlas_references.py` reproduz as duas camadas gráficas pelos índices reais de tiles, flip, matrizes e paletas do GBA, sem alteração de escala ou cópia para a instalação:

- Kanto: composição original 30×20 tiles (240×160 px), incluindo banco de 16 cores e flips; 38 seções geográficas.
- Hoenn: composição afim original 64×64 tiles (512×512 px, plano bruto sem HUD nem recorte de câmera), usando a paleta com deslocamento 112; 54 seções.
- Somente o SHA-256 dos pixels/PNG e a grade lógica por seção entram no artefato JSON. Não são render de gameplay, arquivos do jogo ou permissões.
- Celadon, MapID 372: corpo POCO `94d4af3d059064456f45a28e3430d1e8ddce5e664a3d093c13bce0baa6125bac`, comparado ao FRLG 114 (60×49). A grade original é [11,6].
- Littleroot, MapID 2000: nome nativo `BlueLab_hoenn_Littleroot Town` e corpo `6dd4ba07008909d08b64428c379459d635c29e20dd87fe0ddbf38da72ca8ee59` conferidos no arquivo POCO publicado, grade original [4,11].
- O mesmo arquivo contém 10 corpos físicos adicionais com nomes e hashes exatos, casados à matriz Emerald: 2001 Rota 101 [4,10]; 2006 Oldale [4,9]; 2010 Petalburg [1,9]; 2035 Mauville [8,6]–[9,6]; 2042 Verdanturf [4,6]; 2047 Fallarbor [3,0]; 2052 Lavaridge [5,3]; 2058 Fortree [12,0]; 2077 Sootopolis [21,7]; 2095 Rota 102 [2,9]–[3,9]. Nos dois casos com extensão preservamos ambas as células, não escolhemos um destino.
- Kanto 347 (Rota 9), 348 (Rota 10) e 352 (Lavender) têm nomes confirmados no índice e seções originais, mas o delta não contém os corpos físicos desses MapIDs. Permanecem propostas não armadas.

As grades são coordenadas **originais de seção**, não posição de pouso, célula do mapa jogável ou índice `TownMap` do MapID. O JSON conserva essa distinção e mantém todos os destinos nativos, seleção e pontos de Voo desativados. O estágio não cria `town_map.dat`, não preenche metadados locais e não ativa o adaptador de UI ou o manifesto de Fly. Isolar estes passos é necessário para não herdar `mapRegion0` como falsa arte de Kanto/Hoenn.
