# Rota 11 de Ula’ula — MapID 6020 — prévia v01 USUM

Origem qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O catálogo candidato marca Malie 6006, Rota 11 6020 e Rota 12 6021 como referências, não como mapas implementados. 56 × 22 tiles é a dimensão da proposta, não uma dimensão do motor confirmada.

Referências: [mapa esquemático de Ultra Sun / Ultra Moon](https://pente.koro-pokemon.com/usum/map-route-11.shtml), [percursos e acesso à Rota 12 em USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-11) e [descrição e conexões de SM](https://bulbapedia.bulbagarden.net/wiki/Appendix%3ASun_and_Moon_walkthrough/Section_16). O eixo Malie–Rota 12 é comum. A presença do lutador adicional no leste em USUM não altera os tiles e não foi programada. Os recortes japoneses são apenas comparativos, sem escala equivalente.

| Âncora visual | Destino no catálogo | Estado |
|---|---|---|
| Norte (6,0) | Malie City 6006, saída sul no original | Somente visual; sem transfer comprovado no projeto. |
| Leste (55,15) | Rota 12 6021 | Portão visual. A exigência de Electrium Z vale no original, não está programada aqui. |
| Centro (26,12) | Clareira do TM74 entre bambus | Representada por vegetação de Kanto; sem TM ou evento nesta proposta. |
| Norte (30,7) | Campo de grama alta | Visual, sem tabela de encontros adicionada. |

Transposição: curva ao sair de Malie, corredor leste-oeste, ramal curto pelo sul da clareira central, grama antes do portão e nenhuma saída para sul ou oeste. Árvores intactas e patamares baixos de acabamento ao sul, sem novos desníveis navegáveis. A matriz usa somente o tileset Kanto Outside autenticado. O PNG é 1792 × 704, 32 px/tile.

Matriz SHA-256: 9e3e592793af87352c43fe250989ebe64d6957d2cb38b6bcb0314a528d0b72a2.
PNG limpo SHA-256: e5a5976aad178f3517855a88aa671e4c1a8b3bef331023de4c016e7778ab7223.
Conferência local: 3 camadas de 1.232 células, trilha ortogonal contínua, ramal acessível, sem mar nem contorno do portão pelo conjunto de tiles de trilha. Não comprova colisão nativa, transferência, saves ou publicação.

Gabriel aprovou a v01 em 10/12/2026. A reprodução gerou um PNG idêntico ao entregue. Arquivo visual, sem teste no motor ou ativação no jogo.

Reprodução: `python render_approved.py map6020_usum_v01.json OUTSIDE.png SEA.png rota11.png`.
