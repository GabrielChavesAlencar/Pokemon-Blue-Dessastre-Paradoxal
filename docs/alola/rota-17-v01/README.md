# Rota 17 de Ula’ula — MapID 6026 — prévia v01 USUM

Origem: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O cadastro reserva Rota 17 (6026), Po Town (6008) e Ula’ula Meadow (6068) para Alola. Nenhum ID criado para o posto. 48 × 38 tiles é a dimensão desta proposta, não uma medida nativa comprovada.

Referências: [mapa esquemático USUM](https://pente.koro-pokemon.com/usum/map-route-17.shtml), [trajetos e desníveis em USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-17), [conexões e diferenças entre edições](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_17). A base é USUM, sem misturar itens/eventos de SM. O pavimento segue pelo lado oeste; o morro oriental tem a subida pelo sudeste e descidas de mão única no original. A chuva do jogo-base não foi incorporada à matriz.

| Âncora visual | Destino | Estado |
|---|---|---|
| Sudoeste (2,36) | Ula’ula Meadow (6068) | Acesso do original; sem transfer. |
| Norte (25,5) | Po Town (6008) | Portão no desenho. Sem batalha, cena ou abertura nova. |
| Oeste (8,29) | Posto policial | Fachada e calçada; sem novo interior. |
| Sudeste (35,24) | Subida do morro | Rampa visual; colisão e acesso no motor pendentes. |
| Morro (30,17) | Desnível oeste | Arte em camadas; sem salto programado. |
| Morro (38,16) | Desnível leste | Arte em camadas; sem salto ou atalho novo. |

Conferência local: três camadas de 1.824 tiles; os caminhos previstos chegam do Meadow à frente do posto, à subida e ao portão. Ao remover os tiles ocupados pelo portão do conjunto de trilha, a saída fica isolada nessa geometria. Isso não valida colisão ou desníveis no motor. PNG 1.536 × 1.216, 32 px/tile. A imagem de referência só está no comparativo.

SHA-256 matriz: 12756fa3e26d9df2c33dc20f9a412c3c9239b9ed99d8d9a28831c3b1cca4122a.
SHA-256 PNG limpo: 0745981b651d7fdc0449b2cd1db2581d08c12a2d72d981fd489a54f86c1035b3.

Gabriel aprovou a v01 em 10/12/2026. PNG regenerado idêntico à prévia. Somente revisão visual; sem teste do motor nem integração.

Reprodução: `python render_approved.py map6026_usum_v01.json OUTSIDE.png SEA.png rota17.png`.
