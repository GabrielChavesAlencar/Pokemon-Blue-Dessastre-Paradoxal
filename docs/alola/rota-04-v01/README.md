# Rota 4 de Akala — MapID 6013 — v01 aprovada
- Base de QA: `qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4`. O catálogo `qa/mapid_lab/alola_lab_candidate.json` lista 6013 como referência sob a reserva de Alola. Não foi encontrado baseline executável de R04 neste ramo; 44 × 34 tiles é dimensão do estudo, não um plano de migração.
- Base do traçado: [guia de Ultra Sun/Ultra Moon](https://pente.koro-pokemon.com/usum/map-route-4.shtml), [descrição e distinção de versões](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_4). O Vale dos Pikachu é exclusivo de USUM; nenhuma regra de SM foi misturada. A reconstrução antiga de Hoenn não foi tomada como baseline executável.
- É uma rota interior, sem costa inventada. A subida foi convertida para 2D com patamares, caminhos e mata. A cerca/parede do desnível não configura passagem de mão única por si mesma. O esquema original aparece apenas à esquerda para comparação; não fornece pixels à matriz de Kanto.
- PNG 1408 × 1088 (32 px/tile), SHA-256 `c21d543128f3aaffae2af79dba1e3381a67dc2b28c106a7802520a2cffc45e7c`. Matriz SHA-256 `42399f51e31a9150387f6bf8247ad904f96d5c6f55c1c9b6bf9e9014adbfabd2`.
- Checagem local: 1496 tiles em 3 camadas, caminho visual de Heahea aos dois acessos setentrionais. Não verifica motor, colisões direcionais, mapa de destino, eventos, itens, encontros ou persistência.

| Marco visual (tile) | Alvo | Situação |
|---|---|---|
| Entrada sudoeste (0,29) | Heahea City 6002 | Existente no original, sem transfer implementado nesta prévia. |
| Saída noroeste (7,2) | Vale dos Pikachu 6042 | Existente apenas em USUM. Não inclui nem instala mapa do Vale. |
| Saída nordeste (36,3) | Paniola Town 6003 | Existente no original, sem transfer implementado nesta prévia. |
| Clareira leste (41,9) | Árvore de frutas | Ponto visual, sem coleta. |
| Ramal curto (28,21) | Rochedo do cogumelo | Sem saída para outro mapa. Item não ativado. |

Gabriel aprovou esta v01 exata em 10/12/2026. A [matriz](./map6013_usum_v01.json) e o [renderizador](./render_approved.py) reproduzem byte a byte o PNG aprovado com as folhas Kanto já usadas no projeto, sem redistribuí-las. Nada foi montado no motor nem publicado na campanha. Nenhum workflow foi necessário para versionar estes arquivos de documentação.

Reprodução com Pillow: `python render_approved.py map6013_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota04.png`.
