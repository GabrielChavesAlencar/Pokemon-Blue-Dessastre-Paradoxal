# Android MapID: auditoria de música dos mapas

Escopo: correção de BGM após a Rota 10 e auditoria estática do inventário inteiro da compilação Android. Sem editar mapas, saves, Flash, campanha de Galar ou o pacote arquivado.

| MapID | Local | Trilha do FireRed/LeafGreen no arquivo do projeto |
|---|---|---|
| 349 | Centro Pokémon da Rota 10 | Pokémon Center (faixa 21) |
| 350 | Rock Tunnel 1F | Mt. Moon (faixa 34) |
| 351 | Rock Tunnel B1F | Mt. Moon (faixa 34) |

A [fonte do centro](https://github.com/pret/pokefirered/blob/master/data/maps/Route10_PokemonCenter_1F/map.json) usa `MUS_POKE_CENTER`; o [1F](https://github.com/pret/pokefirered/blob/master/data/maps/RockTunnel_1F/map.json) e o [B1F](https://github.com/pret/pokefirered/blob/master/data/maps/RockTunnel_B1F/map.json) usam `MUS_MT_MOON`. As duas faixas já constam do catálogo e da configuração do projeto. No manifesto arquivado os três IDs estavam no escopo, mas sem entradas MAP; não há fallback deles no leitor de música. Rotas 9 e 10 (347/348) continuam com as suas entradas existentes. Não há novos MP3s no patch.

## Reprodução

Na raiz do repositório, modo só GitHub:

```sh
python3 android/poco-20261213/verify_delta.py
python3 scripts/music/audit_poco_map_bgm.py --output /tmp/mapid-bgm-audit
```

Audita todos os IDs do índice e gera JSON de resultados e uma cópia do manifesto com três entradas novas. O delta arquivado tem índice de 996 mapas, arquivos de 53 mapas e nenhum arquivo de áudio; as entradas e lacunas desse delta não representam toda a instalação. A cópia corrigida só é gerada para o manifesto com SHA-256 `204a52d5975bd8890093d3dfe68377d04c667211f5969e16b31b72d846173e88` e nunca substitui nada automaticamente. Se a instalação tiver outro manifesto, compare os símbolos/IDs e acrescente só as três entradas ausentes; não use a cópia inteira para sobrescrever uma configuração mais nova.

Quando uma fonte integral de jogo estiver disponível para auditoria, execute fora da instalação:

```sh
python3 scripts/music/audit_poco_map_bgm.py --game /caminho/build --output /tmp/mapid-bgm-completo
```

Esse modo é somente leitura na compilação: não lê saves, inventaria BGM nativo e manifesto Kanto, sinaliza arquivos inexistentes/capitalização/volume zero/abafamento explícito e aponta eventos contendo comandos de áudio ou scripts que precisam de análise. A ausência de autoplay pode indicar herança do mapa anterior ou música acionada por evento; não é motivo para sobrescrever silêncio de propósito. Overlays Lua/Ruby e decisões dinâmicas de região precisam de revisão independente. Presença de arquivo não prova que o decoder do JoiPlay toca o arquivo.

Validação no aparelho quando houver autorização: conferir retorno da Rota 9→10, Centro Pokémon, entrada do Rock Tunnel, 1F→B1F e volta nas duas direções; confirmar tema correto e não apenas som ambiente. Manter o File B intacto.

## Auditoria completa sem copiar a biblioteca de músicas

Não confundir a [oficina de 991 mapas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48354350315), que o GitHub recria **antes da compilação nativa**, com a instalação JoiPlay de 996 IDs. O delta verificado contém 53 mapas, não um jogo inteiro; a atualização de áudio mais recente do POCO foi feita por cabo e não faz parte desse delta. Não juntar arquivos de uma compilação Windows ou de outra versão só porque os IDs coincidem.

Quando houver autorização para ligar o POCO, identifique a instalação JoiPlay em uso, feche o jogo, confirme que não há atualizador escrevendo e confira o mesmo índice antes e depois da coleta. Use armazenamento temporário isolado e uma lista positiva de caminhos. Colete `Data/MapInfos.rxdata` e exatamente o `Data/MapNNN[N].rxdata` de cada ID do índice; não colete um diretório inteiro. Colete também, se presentes: `Data/blue-kanto-music.txt`, `Data/blue-music.rxdata`, `Data/map_metadata.dat`, `Data/metadata.dat`, `Data/Scripts.rxdata`, `Data/PluginScripts.rxdata` e os adaptadores de áudio realmente carregados pelo boot, como os arquivos `.rb` selecionados de `Data/blue-mapid-poco-av/`. Não leia ou copie `Game.rxdata`, arquivos manuais/automáticos, backups ou outros perfis. Valide MapInfos, scripts e configurações por SHA-256; mantenha a coleta privada.

Para `Audio/BGM`, registre somente nomes relativos exatos e tamanhos em bytes, sem mover/copiar faixas, em JSON como `{"Kanto/1-34. Mt. Moon.mp3":123456}`. Preserve a capitalização e inclua arquivos vazios para que sejam sinalizados. Rode:

```sh
python3 scripts/music/audit_poco_map_bgm.py --game /caminho/snapshot-sem-saves \
  --audio-inventory /caminho/bgm-inventory.json --require-complete \
  --output /tmp/mapid-bgm-completo
```

Com `--require-complete`, a falta de qualquer mapa do índice, erro no parser ou ausência de inventário retorna erro. Isso não certifica sons como reproduzidos: o auditor mostra o estado por ID e separa pistas nativas, eventos e sobreposições que ainda exigem revisão. Quando `Data/map_metadata.dat` está disponível, o relatório também mostra o `dark_map` compilado (não testa existência do sprite de escuridão durante jogo). Teste no JoiPlay com volume de mídia audível e sem salvar: R9 → R10 → Centro, Rota 10 → Rock Tunnel 1F → B1F → retorno, e cuidado com música puxada por evento e silêncio intencional.

### Nomes nativos e teste no jogo

O coletor exige o nome canônico `Data/Map%03d.rxdata` por ID, com a grafia exata. Um `Map0349.rxdata` não substitui `Map349.rxdata`. A cópia extra aparece no relatório sem ser contada como corpo canônico. Para música nativa, nomes com pontos podem ter extensão acrescentada; o relatório também lista a trilha noturna opcional (sufixo `_n`). A falta dessa variante não torna a faixa principal ausente. As configurações explícitas continuam usando o caminho exato. Referência: [resolução e extensões do Essentials v21.1](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/001_Technical/002_Files/001_FileTests.rb#L184-L215) e [seleção da música noturna](https://github.com/Maruno17/pokemon-essentials/blob/v21.1/Data/Scripts/004_Game%20classes/004_Game_Map.rb#L113-L131); confirmar o comportamento do JoiPlay em uma cópia descartável.

No teste descartável, validar a trilha na Rota 10, nos dois pisos do Rock Tunnel e no centro próximo, incluindo o retorno. Para Flash, verificar o bolso TMs/HMs, abrir a seleção de ensino para Voltorb e Clefairy e cancelar antes de substituir um golpe. Depois, no piso escuro, usar Pokémon → Skills com Flash ausente dos quatro slots. Não abrir nem usar o save principal para esses testes.
