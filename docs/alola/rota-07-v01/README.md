# Rota 7 de Akala — MapID 6016 — v01 USUM aprovada

- Base qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O 6016 é a única referência da rota, no registro central e catálogo de Alola. O mapa de 44 × 42 tiles é uma proposta visual, não substitui mapa executável.
- Referências: [esquema da Rota 7 em USUM](https://pente.koro-pokemon.com/usum/map-route-7.shtml), [variantes e conexões](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_7) e [percurso da Rota 7 após o desafio de Kiawe](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-8). Os pixels do esquema aparecem só no comparativo e não entram na matriz.
- Em USUM a saída norte é para o Túnel Dividing Peak; ele leva à Rota 8. Não se usou a ligação direta de SM. Portão visual de Kanto remete à barreira de Kiawe. Nenhuma condição de história é ativada nesta prévia.
- Melhoria costeira: contornos Kanto arredondados nas quinas, perfil fino na areia e margem espessa nas rochas; a ilhota leste e a praia noroeste não estão ligadas à estrada em terra. O lago da ilhota e os rochedos não criam pontos de pesca, monstros ou itens.
- PNG limpo 1408 × 1344, SHA-256 `7d49d839e454105c649e2eef16e6e67ca577a4c0fa101abf3ec367e4f8d5d4ae`. Matriz SHA-256 `137a3e609c6f7ffa32fee81c44786dfb095dad774ae618d0744f2b787b745a94`. Checagem local: 1.848 células por camada; chegada ao Parque Wela pela malha de terra, sem acesso ao lado norte com a cerca mantida e sem caminho seco às ilhas. Não equivale a teste no motor.

| Ponto visual | Alvo | Estado |
|---|---|---|
| Sul (14,41) | Royal Avenue 6004 | Acesso do original, sem transfer na matriz. |
| Oeste (0,32) | Wela Volcano Park 6046 | Acesso do original, sem transfer na matriz. |
| Norte (9,25) | Dividing Peak Tunnel 6047 | Condicionado ao desafio de Kiawe no original de USUM. Só representação, sem abrir nem ligar à Rota 8 diretamente. |
| Praia noroeste (21,14) | Mesmo mapa 6016 | Via aquática no original. A prévia não adiciona montaria, eventos ou passabilidade nativa. |
| Ilhota leste (34,27) | Mesmo mapa 6016 | Via aquática no original, sem atalho em terra nesta matriz. |

Gabriel aprovou esta v01 exata em 10/12/2026. O [renderizador](./render_approved.py) reproduz o PNG aprovado byte a byte com a [matriz](./map6016_usum_v01.json) e as folhas Kanto já existentes. Sem arquivo de jogo alterado, teste de motor ou integração na campanha.

Reprodução: `python render_approved.py map6016_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota07.png`.
