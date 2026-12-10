# Rota 10 de Ula’ula — MapID 6019 — prévia v01 USUM

Base qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O catálogo de Alola e o registro central tratam 6019 como referência existente, não como nova reserva ou mapa publicado. 49 × 33 tiles é o tamanho desta proposta visual.

Referências: [esquema de Ultra Sun/Ultra Moon](https://pente.koro-pokemon.com/usum/map-route-10.shtml), [conexões e função do ônibus](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_10) e [passo a passo de USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-10). O núcleo do trajeto é comum a SM e USUM; a prévia toma USUM como edição e não adiciona qualquer evento. Pixels da referência só no comparativo, nunca na matriz do mapa.

A estrada sai de Malie a leste, faz uma curva larga junto às clareiras e sobe ao ponto do Exeggutor Express. A transposição 3D→2D usa patamares de Kanto e mantém o trajeto como único acesso de terra ao ponto. Monte Hokulani não está incluído aqui e não há subida a pé inventada. O ponto é visual: bloqueios da Equipe Skull, ônibus, árvores, itens, Pokémon e encontros não foram ativados.

| Ponto visual | Alvo | Estado |
|---|---|---|
| Leste (48,25) | Malie City 6006 | Passagem no original; sem transfer nesta matriz. |
| Noroeste (5,4) | Monte Hokulani 6059 (ônibus) | Embarque após cena com Skull no original. A prévia não abre o embarque nem liga ao Observatório 6060 por caminhada. |
| Centro (25,23) | Clareira das frutas | Visual. Não inclui coleta ou missão. |
| Sudoeste (10,22) | Patamar rochoso | Visual, sem nova saída ou evento. |

PNG limpo 1568 × 1056 (32 px/tile), SHA-256 `3d91f9ee5f7adb1c4cada84031a397059414d81c6105fc4b8ee388cb9830efa3`. Matriz SHA-256 `9137c2c7f8cae3fedc0cbdae66ec29c1486b08ee3de2a9074c65e0a33802dfe1`. Conferência local: 1.617 tiles por camada, 3 camadas. Trilha contínua entre Malie, o terminal e os dois ramais, sem mar ou conexões novas. Não é teste de passabilidade no motor.

Gabriel aprovou a v01 em 10/12/2026. A reprodução gerou um PNG idêntico ao entregue. Arquivo visual, sem ativação de jogo ou teste no motor.

Reprodução: `python render_approved.py map6019_usum_v01.json OUTSIDE.png SEA.png rota10.png`.
