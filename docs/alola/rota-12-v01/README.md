# Rota 12 de Ula’ula — MapID 6021 — prévia v01 USUM

Origem: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O registro reserva esses IDs para Alola; o catálogo candidato trata-os como referência. 43 × 53 tiles é a escala desta proposta, não um tamanho do motor comprovado.

[Esquema USUM](https://pente.koro-pokemon.com/usum/map-route-12.shtml), [trajeto e rampa da praia em USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-12) e [conexões de SM e USUM](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_12). O caminho principal segue do noroeste para o sul, contorna o relevo central pelo leste e se bifurca. Em SM a saída sudeste leva a Ula'ula Back Bay; em USUM o lugar é Ula'ula Beach e tem Mantine Surf. Usei só USUM. O mar pertence à praia, fora da rota desenhada.

| Ponto da matriz | Destino | Estado |
|---|---|---|
| Noroeste (0,2) | Rota 11 (6020) | Entrada do original, sem conexão funcional nesta matriz. |
| Oeste (17,35) | Blush Mountain (6061) | Ramal do original; sem teleporte ou mapa do destino. |
| Sudoeste (10,48) | Rota 13 (6022) | Saída do original; sem transfer. |
| Sudeste (26,49) | Ula’ula Beach (6063) | Descida representada visualmente; Mantine Surf não programado. |
| Campo rochoso (28,14) | Mudsdale Gallop | Pedras locais marcam a travessia do original; Hapu e a trava não foram programadas. |
| Ramal estreito (25,25) | Beco com item no original | Sem saída nem evento adicionado. |

Três camadas de 2.279 tiles; trilha ortogonal entre os quatro acessos e o ramal, sem contorno dos campos de pedra pela trilha desenhada. Conferência local da geometria, não colisão do motor. Usa somente tiles Kanto Outside autenticados. Pixels da fonte aparecem unicamente na comparação. PNG 1376 × 1696, 32 px/tile.

SHA-256 matriz: 6de028a9ca841cf79b5d0d35fd5a9f33c5534b2cc34326fae3b3b669a7169eb1.
SHA-256 PNG limpo: 8bd21239a60e345a26630ce8078df8eaaac521f38a0f3a10ec0ca532425ce765.

Gabriel aprovou a v01 em 10/12/2026. PNG regenerado idêntico à prévia. Somente revisão visual; sem teste do motor nem integração.

Reprodução: `python render_approved.py map6021_usum_v01.json OUTSIDE.png SEA.png rota12.png`.
