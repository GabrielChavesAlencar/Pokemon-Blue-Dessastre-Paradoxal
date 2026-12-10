# Rota 5 de Akala — MapID 6014 — v01 aprovada
Base QA: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O catálogo reserva o MapID 6014 para esta rota. Não foi localizado mapa executável de R05 nesta revisão. 44 × 40 tiles (32 px/tile) são as dimensões do estudo, não uma alteração aplicada ao jogo.

Referências: [esquema do original USUM](https://pente.koro-pokemon.com/usum/map-route-5.shtml) e [descrição de acesso à parte alta em Ultra Sun/Ultra Moon](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_10). O esquema aparece só para comparação; seus pixels não compõem o desenho. Jogos-base SM têm diferenças de itens/trocas, não importadas aqui.

Sul: integração visual do Rancho, Centro Pokémon, dois lagos, braço leste e acesso oeste a Brooklet Hill. Norte: acesso pela Rota 8, bifurcação para Lush Jungle e desníveis de descida. O limite entre alto e baixo está desenhado sem subida ou transferência, não implementa salto de mão única.

| Ponto v01 | Destino | Estado |
|---|---|---|
| Sul (28,39) | Rancho de Paniola 6043 | Conexão existente no jogo original; sem transfer neste estudo. |
| Oeste (0,25) | Brooklet Hill 6045 | Conexão existente no original; sem transfer nesta matriz. |
| Norte (28,0) | Lush Jungle 6048 | Conexão existente no original; não abre o portão do desafio. |
| Ramal superior (14,6) | Rota 8 6017 | Conexão existente no original; não há encaixe nativo ativo nesta versão. |
| Degraus (28,20) | Mesmo mapa 6014 | Visual. Esta matriz não configura salto ou atalho. |
| Centro Pokémon e lagos | Marcos internos | Visuais. Não ativam cura, prédio, coleta, Surf ou pesca. |

Checagem local da matriz: 1.760 tiles por camada, 3 camadas; Rancho→Brooklet e Rota 8→Lush Jungle conectados nas respectivas trilhas, sem trilha contínua do Rancho a qualquer saída alta. Não equivale a teste no motor. Gabriel aprovou esta v01 exata em 10/12/2026. O [renderizador](./render_approved.py) reproduz o PNG aprovado byte a byte a partir da [matriz](./map6014_usum_v01.json) e das folhas Kanto existentes. Nenhum arquivo de jogo ou workflow foi alterado.

PNG limpo SHA-256: `a038e48c30285eb24827e45c489d0a24b40827f7f753ac2212684c2eeee10758`.
Matriz SHA-256: `1332071a384d006569e3a32e2af86fb6ef5d9cdffc66154df33220e72574cf13`.

Reprodução com Pillow: `python render_approved.py map6014_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota05.png`.
