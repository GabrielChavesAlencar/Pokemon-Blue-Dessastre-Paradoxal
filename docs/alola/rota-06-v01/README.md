# Akala — Rota 6, MapID 6015 — v01 aprovada USUM

- Base qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. MapID 6015 conferido no registro central e no catálogo Alola. Sem mapa executável de R06 confirmado neste ramo. Os 32 × 40 tiles são o tamanho desta proposta, não uma migração.
- [Esquema da versão USUM](https://pente.koro-pokemon.com/usum/map-route-6.shtml), [conexões, desníveis e rochas de Tauros](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_6) e [guia do encontro com Hapu em USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-6). O esquema é sem escala equivalente; pixels só no painel esquerdo. O núcleo do traçado é comum a SM e USUM segundo as fontes; escolhas e eventos são de USUM, mas a prévia não os instala.
- A rua segue norte–sul. O acesso pela grama a oeste dá no canto isolado de Paniola Town (não é o caminho principal da Rota 4); no leste, o cruzamento de Hapu e da Equipe Skull precede a saída para Royal Avenue. As pedras e o circuito opcional a sudoeste não interrompem a rua central.
- PNG limpo 1024 × 1280, SHA-256 `24cacc1595bf97be4e66fe65efcf54b83fa3c2057d5d34b3b8eede9600e391ef`. Matriz SHA-256 `00a75fcd24c5c2ac805ff171968547f53e8d3e79d691f353c6e0b936fdc57f17`.
- Validação local: 1.280 células por camada, 3 camadas. As quatro aproximações se conectam na malha de trilhas, e o eixo norte→sul continua após retirar o ramal opcional. Não é prova de passabilidade, eventos nem testes no motor.

| Ponto visual | Alvo | Estado original / no projeto |
|---|---|---|
| Norte (17,0) | Rancho de Paniola 6043 | Original condicionado à progressão do Rancho. Não foi aberto aqui. |
| Sul (21,39) | Heahea City 6002 | Conexão no original. Sem transfer nesta matriz. |
| Leste (26,19) | Royal Avenue 6004 | Original após o encontro de Hapu e Skull. Sem eventos/transfer instalados. |
| Oeste (4,15) | Paniola Town 6003 | Canto acessado pelo mato. Não é ligação com o miolo da cidade. Sem transfer. |
| Sudoeste (9,30) | Circuito de pedras no 6015 | Obstáculo de Tauros no original; representação visual, sem configurar quebra nem item. |

Gabriel aprovou esta v01 exata em 10/12/2026. O [renderizador](./render_approved.py) reproduz o PNG aprovado byte a byte com a [matriz](./map6015_usum_v01.json) e as folhas Kanto já existentes. Sem arquivo de jogo alterado, teste de motor ou integração na campanha.

Reprodução: `python render_approved.py map6015_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota06.png`.
