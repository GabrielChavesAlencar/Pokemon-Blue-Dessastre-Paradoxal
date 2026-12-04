# A04u · Máquina de MTs: três saídas autenticadas, serviço ainda fechado

O [comunicado oficial da Pokémon](https://press.pokemon.com/pt-BR/NEW-POKEMON-PICNICS-AND-MORE-REVEALED-FOR-THE-POKEMON-SCARLET-AND-POKE) exige LP e materiais obtidos dos Pokémon, amplia as receitas com o avanço e confirma que a MT é usada uma vez. A [tabela de receitas do jogo original](https://bulbapedia.bulbagarden.net/wiki/TM_Machine#List_of_TM_recipes) fornece estas três amostras, sem presumir que toda a lista esteja disponível por padrão no Blue.

| Saída | Movimento | LP | Material |
| --- | --- | ---: | --- |
| TM005 | Mud-Slap | 400 | 3 Wooper Slime |
| TM012 | Low Kick | 400 | 3 Mankey Fur |
| TM019 | Disarming Voice | 200 | 3 Ralts Dust |

[CI leve 47385849928](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47385849928) validou os IDs e os movimentos no [items.dat compilado de Decades](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Data/items.dat), blob `a95f40c9ae7e7b6616d2b2de181946a4f46fa42c`. Os três registros são **TR consumíveis** no modelo interno do Essentials, compatíveis com a regra de saída de uso único; não são o mesmo que uma receita ativa ou entregue. Os **25 arquivos PBS de itens** da base foram lidos com pins por arquivo. Mankey Fur, Ralts Dust e Wooper Slime não foram encontrados por nome/ID no PBS nem no compilado dessa base. Isso é uma lacuna de vínculo no Decades verificado, não autorização para rebatizar outro item, criar materiais gratuitamente ou afirmar ausência em todo projeto Blue.

A pose do balcão verde continua (25,11) no mapa 8001, olhando para norte; a marca 1369 do tileset não prova a identidade do dispositivo. A árvore fixada não mostrou uma arte nomeada para essa máquina entre os Characters/Tilesets inspecionados. Faltam **arte/origem, produtor real dos materiais, carteira separada de LP e estado de receitas/introdução** autenticados. Nenhum deles pode ser substituído por dinheiro, BP de outro lugar, itens do estoque ou um gatilho genérico. Zero mapas ou itens escritos, LP gasto, compra/fabricação, apresentação de Nemona, save ou instalação. A composição A04r e a enfermeira permanecem intactas.
