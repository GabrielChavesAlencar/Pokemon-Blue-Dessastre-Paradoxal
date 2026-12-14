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
