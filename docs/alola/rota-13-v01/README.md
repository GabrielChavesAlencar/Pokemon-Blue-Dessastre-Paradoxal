# Rota 13 de Ula’ula — MapID 6022 — prévia v01 USUM

Origem: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O cadastro reserva 6022, 6021, 6007 e 6064 para Alola e o catálogo trata esses mapas como referências. 46 × 33 tiles é a dimensão desta proposta, não uma dimensão nativa confirmada.

[Mapa esquemático de USUM](https://pente.koro-pokemon.com/usum/map-route-13.shtml) e [descrição do oásis, acessos e motel](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_13). SM e USUM compartilham o eixo Rota 12–Tapu Village e o portão de Haina. A prévia toma USUM como edição; não mistura eventos, itens ou carimbos das versões. A transposição conserva o lago no centro, trailers a noroeste, motel perto da entrada oriental e o trecho costeiro baixo separado do lago.

| Âncora visual | Destino | Estado |
|---|---|---|
| Oeste (0,17) | Tapu Village (6007) | Saída do original; não foi ativada. |
| Leste (45,10) | Rota 12 (6021) | Saída do original; sem transfer. |
| Norte (16,0) | Haina Desert (6064) | Portão visual. No original abre após o desafio de Acerola; nenhum evento novo. |
| Nordeste (36,10) | Fachada do motel | Somente exterior, sem interior novo. |
| Centro (19,14) | Lago do oásis | Água separada do mar; sem conexão aquática. |
| Sul (23,25) | Costão baixo | Ramal local junto ao mar, não saída para um mapa novo. |

Matriz de 3 camadas, 1.518 células por camada. Conferência local do trajeto liga os acessos, o costão e a frente do motel, sem cruzar água ou fachada; removendo os tiles do portão da trilha, Haina fica separado. Não valida colisão no motor. Pixels da fonte apenas no comparativo. PNG limpo 1.472 × 1.056 (32 px/tile).

SHA-256 matriz: 650897250a844f3c2af1ea9af53577fa1fd0b6b57a9bf90525a64f788e7ca318.
SHA-256 PNG limpo: 0f762e7f5ebde2136210241039692a008feac674a74838f230aca316c46cd2c9.

Gabriel aprovou a v01 em 10/12/2026. PNG regenerado idêntico à prévia. Somente revisão visual; sem teste do motor nem integração.

Reprodução: `python render_approved.py map6022_usum_v01.json OUTSIDE.png SEA.png rota13.png`.
