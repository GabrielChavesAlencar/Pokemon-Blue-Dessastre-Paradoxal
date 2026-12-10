# Rota 14 de Ula’ula — MapID 6023 — prévia v01 USUM

Origem: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. A Rota 14 (6023), Tapu Village (6007) e o Megamart abandonado (6066) são referências no catálogo e estão reservados no registro. 48 × 29 tiles é a dimensão da proposta, não uma medida de mapa nativo confirmado.

Fontes: [mapa esquemático de USUM](https://pente.koro-pokemon.com/usum/map-route-14.shtml), [descrição da praia, ruínas e diferenças entre edições](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_14). A costa de areia escura e o acesso ao Megamart são comuns a SM e USUM. A revisão usa USUM e não transfere os eventos opcionais ou itens de uma versão para a outra.

| Âncora visual | Destino | Estado |
|---|---|---|
| Norte (18,0) | Tapu Village (6007) | Acesso do original; sem transfer. |
| Nordeste (36,7) | Thrifty Megamart abandonado (6066) | Fachada, sem interior ou evento de Acerola. |
| Escadaria (36,10) | Patamar do Megamart | Alturas representadas por tiles. Passabilidade real pendente. |
| Ruínas no mar (9,13) | Fundação isolada | Representação visual. Nenhuma ponte, Surf ou encontro programado. |
| Estrada desabada (23,9) | Pavimento interrompido | Visual; sem ligação nova. |
| Ponta de praia (43,12) | Fim da faixa escura | Sem saída ou evento novo. |

A areia escura foi traduzida com a textura cinza do tileset de Kanto; costa e rochas foram redesenhadas como um arco sem conectar a fundação à praia. A conferência local liga Tapu à escadaria e à ponta leste e mantém a fundação sem caminho seco. Validação de tiles em três camadas com 1.392 células cada. Não comprova colisão no motor, progressão ou jogabilidade. PNG 1.536 × 928, 32 px/tile; arte do guia só no comparativo.

SHA-256 matriz: d66c9dd577808760d1fe18bbdde50e73140451a27e37fdce4439f52c7ed2321c.
SHA-256 PNG limpo: bec263e9ac78fa5d8b75733eec77d7fa98b2875654dd3ce6dabd24714d8c036c.

Gabriel aprovou a v01 em 10/12/2026. PNG regenerado idêntico à prévia. Somente revisão visual; sem teste do motor nem integração.

Reprodução: `python render_approved.py map6023_usum_v01.json OUTSIDE.png SEA.png rota14.png`.
