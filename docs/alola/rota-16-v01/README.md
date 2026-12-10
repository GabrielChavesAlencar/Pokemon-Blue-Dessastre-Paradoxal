# Rota 16 de Ula’ula — MapID 6025 — prévia v01 USUM

Origem: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O catálogo e o registro listam Rota 16 (6025), Rota 15 (6024) e Ula’ula Meadow (6068) como referências reservadas. A Base Æther desta rota não é a Aether House da Rota 15. Nenhum ID para fachadas foi criado. 44 × 27 tiles é a dimensão da proposta.

Fontes: [mapa esquemático USUM](https://pente.koro-pokemon.com/usum/map-route-16.shtml) e [descrição das conexões e da Base Æther em SM/USUM](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_16). Ambos os jogos compartilham o eixo Rota 15–Meadow. O funcionamento de Dexio, Sina e Zygarde na Base Æther difere entre versões; a matriz retrata o exterior USUM sem importar cenas ou eventos.

| Âncora visual | Destino | Estado |
|---|---|---|
| Sudoeste (10,20) | Rota 15 (6024) | Entrada do original; sem transfer. |
| Norte (11,0) | Ula’ula Meadow (6068) | Saída do original; sem transfer. A Rota 17 não liga diretamente aqui. |
| Meio (18,13) | Centro Pokémon | Fachada e piso externo; sem interior ou serviço novo. |
| Leste (32,15) | Base Æther | Fachada; abertura baixa na lateral apenas visual, sem passagem ou TM81. |
| Oeste (5,11) | Árvore de frutas | Sem coleta ou encontro ativo. |
| Leste (39,19) | Grama no fim do ramal | Sem saída artificial ou encontros novos. |

Verificação local: três camadas de 1.188 células e acesso pelos tiles ortogonais a partir da Rota 15 até o Meadow e os ramais. Nenhum caminho toca as fachadas; nenhum sai pelas laterais. Isso não é validação no motor. PNG limpo 1.408 × 864, 32 px/tile. Fonte só na comparação.

SHA-256 matriz: 15abea1d9fa8d742e7cddf98c774029a5a6f2bd468332f5dd96d4ca18edb7707.
SHA-256 PNG limpo: e179a1786943c7e6ed302ab48573e610713360e1d86b5d1f11f00137631b9d6a.

Gabriel aprovou a v01 em 10/12/2026. PNG regenerado idêntico à prévia. Somente revisão visual; sem teste do motor nem integração.

Reprodução: `python render_approved.py map6025_usum_v01.json OUTSIDE.png SEA.png rota16.png`.
