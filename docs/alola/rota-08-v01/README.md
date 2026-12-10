# Rota 8 de Akala — MapID 6017 — v01 USUM aprovada

Base qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. MapID 6017 já reservado no registro central. 52 × 39 tiles é o tamanho da proposta visual. Nenhum ID foi criado. Nenhuma alteração em mundo jogável ou distribuição.

Referências: [guia original USUM](https://pente.koro-pokemon.com/usum/map-route-8.shtml), [diferenças de versão e bolsão de Machamp](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_8), [percurso do túnel aos fósseis e à Rota 5](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-8). O guia indica Rota 7 como destino mais distante; em USUM o vizinho imediato é o Túnel Dividing Peak, não a ligação direta de SM. Nenhum pixel da referência entrou na matriz.

A estrada acompanha a costa norte e vira para o sul, com motel e Centro Pokémon na ala oeste, Base Aether na ala leste e ramal próprio dos fósseis. A praia de Wimpod no sudoeste e o recorte separado de Lush Jungle não criam encontros ou novos caminhos de campanha. Elementos de fachada usam Kanto como aproximação dos volumes originais.

| Ponto visual | Alvo | Estado nesta revisão |
|---|---|---|
| Leste (50,14) | Dividing Peak Tunnel 6047 | Conexão do original; sem transfer na matriz. |
| Sul (21,28) | Rota 5 / 6014 norte | Conexão do original; sem transfer nesta matriz. |
| Ramal (24,21) | Fossil Restoration Center 6049 | Representação da entrada; sem restauração, interior ou evento. |
| Base (42,9) | Aether Base | Fachada visual; nenhum novo MapID ou entrada atribuída. |
| Bolsão (43,30) | Lush Jungle 6048 | Acesso separado que exige Machamp no original. Nenhuma passagem direta para a estrada. |

PNG limpo 1664 × 1248, SHA-256 `4960758cfe608fdc57b80827efeb8530a72805031901ae7b1704c9ad12640f0f`. Matriz SHA-256 `5572f3bf53ce1c548e4593315fd071b635ab1d7bd67f70932973e187147b7c97`. Checagem local: 2.028 tiles por camada; caminhos visuais entre o túnel, o acesso à Rota 5 e o ramal dos fósseis, sem atalho ao bolsão. Ainda não foi testado no motor.

Gabriel aprovou esta v01 exata em 10/12/2026. O [renderizador](./render_approved.py) reproduz o PNG aprovado byte a byte com a [matriz](./map6017_usum_v01.json) e as folhas Kanto já existentes. Sem arquivo de jogo alterado, teste de motor ou integração na campanha.

Reprodução: `python render_approved.py map6017_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota08.png`.
