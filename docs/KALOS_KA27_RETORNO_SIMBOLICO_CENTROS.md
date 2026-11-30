# KA27 / KA21 — âncoras simbólicas dos Centros de Couriway e Snowbelle

[BlueRegionalRespawn](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/battle_polish/RegionalRespawn.rb#L4-L17) define o contrato nativo para as regiões registradas, não para Kalos. O gancho chama primeiro o `pbSetPokemonCenter` original e só memoriza se o mapa atual coincidir com um Centro reconhecido da região proprietária. Na derrota, o `pbStartOver` nativo continua responsável pela cura e transferência. Os [ramos de propriedade](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/battle_polish/RegionalRespawn.rb#L80-L103) e a [seleção do retorno](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/battle_polish/RegionalRespawn.rb#L184-L220) não contemplam Kalos. As enfermeiras de [Couriway](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/regions/KalosCouriway.rb#L59-L67) e [Snowbelle](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/regions/KalosSnowbelleApproach.rb#L58-L65) só recuperam a equipe; o comentário de Couriway exclui expressamente registro de retorno da campanha.

| Centro | Porta e âncora na praça | Porta e âncora no Centro |
| --- | --- | --- |
| Couriway | (9, 8), (9, 9), sul | (9, 11), (9, 10), norte |
| Snowbelle | (10, 9), (10, 10), sul | (9, 11), (9, 10), norte |

As âncoras são os espaços já escritos para **chegada e volta pela porta**, não o azulejo do gatilho, posições inventadas ao lado da enfermeira ou checkpoints de derrota comprovados. [Couriway](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/regions/kalos_couriway.py#L64-L73) e [Snowbelle](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/regions/kalos_snowbelle_approach.py#L71-L79) definem as duas pernas; o [compositor](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/2ac8152c7707ef784a67837287d6a9c722bfeaec/scripts/regions/kalos_opening_bundle.py#L382-L412) deriva o sentido e a âncora na outra ponta e exige terra firme.

## Transformação offline

`plan_center_return(manifest, fragments, *, owner, stage, current_symbol, center_symbol)` é pura e não conectada ao compositor. Aceita somente um contexto de autoria declarado Kalos em `SYMBOLIC_GEOMETRY_ONLY`, sem IDs atribuídos, composição instalável ou runtime ligado. Exige o mesmo Centro simbólico selecionado e corrente, modo isolado correspondente e nomes e bytes dos dois mapas simbólicos consistentes com o SHA-256 da tabela e dos registros. Também exige as portas recíprocas com os gatilhos, âncoras e sentidos exatos, sem anotações de requisito e sem reutilizar a âncora como gatilho. Sem essas evidências, retorna `None`, nunca uma alternativa automática.

Os hashes conferem consistência dos dados fornecidos, não autenticam um manifesto externo. O contexto descreve a composição offline, nunca uma prova de posição ou região em save. O retorno contém só símbolos, coordenadas e direções. A função não lê ou grava arquivos, não escolhe o Centro mais próximo, não cria fallback ou liga o trecho isolado à campanha.

Continuam faltando identificação Kalos confiável por instalação, associação das enfermeiras à política nativa, prova de posse e posição em execução e critérios de retorno por etapa. Não foram presumidos ou implementados neste lote.

## Blobs de referência

- `scripts/battle_polish/RegionStart.rb`: `54df93e33dfe83aef9074647f303fb2e48aa2df9`
- `scripts/battle_polish/RegionTravel.rb`: `260b0dce9c7369ee9c8a81a547300caebb6654af`
- `scripts/battle_polish/RegionalRespawn.rb`: `a14d9ae972f0931c4e83ded2b786c155632485ed`
- `scripts/regions/KalosCouriway.rb`: `0b05a89f7b18d21dfef9d1016a518e7d911d079b`
- `scripts/regions/KalosSnowbelleApproach.rb`: `9eff4469e8658366b6c56474e10de98021b0c60a`
- `scripts/regions/kalos_couriway.py`: `d82b5330756353a96fa010d92bcdc6d66dfbeef4`
- `scripts/regions/kalos_opening_bundle.py`: `4c9c4084639cfedb802723152349ac0a9415de94`
- `scripts/regions/kalos_snowbelle_approach.py`: `c311bbad4d69b11209e9ea4e590cd6c9b45e6b6d`
