# Pokémon Blue: Desastre Paradoxal — Rota 3 (Melemele), MapID 6012 — v02 aprovada
- Base: `qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4`; 6012 reservado para a Rota 3 no registro central. Não foi criado MapID.
- Rota completa 43 × 44 tiles de Kanto FRLG Outside a 32 px/tile. Captura, recorte ou pixels do guia não aparecem na matriz; apenas no painel comparativo. A referência é um esquema sem escala, não uma captura do motor.
- PNG SHA-256 `5108c1e0e104dbbec1dca4ed02da67ebc3fc0131e11b9f372aea1b8c9932c737`. Matriz SHA-256 `1f2e3a137bfb41079ba8058873b83d3685374334dd5d60410a6ed0d644130af1`.
- Referências: [mapa completo da Rota 3 em USUM](https://pente.koro-pokemon.com/usum/map-route-3.shtml); [descrição de topologia e diferenças por versão](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_3); [percurso de USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/alola-route-3). Não foi necessário assumir diferenças na geometria do tronco entre SM e USUM. O evento Rockruff/Sableye e os prêmios do treinador divergem, não foram transpostos nem ativados.
- A adaptação separa os caminhos ao redor do maciço, a boca do Prado, a ponte e o trecho sul. A faixa de água e a margem arborizada no enquadramento são cenário. Não há item, NPC, encontro selvagem, animação nem mudança de progressão.
- Checagem de geometria local: 1892 tiles × 3 camadas; trilhas norte e baixa mantêm a conexão quando a outra é cortada no conjunto de teste. A ponte usa 18 tiles e a trilha não tem desvio para o sul sem o tabuleiro. Isso verifica a malha geométrica, não a colisão nativa.

| Ponto visual v02 | Alvo | Estado e contrato atual |
|---|---|---|
| Oeste (0,13) | Rota 2 / 6011 | Limiar selado em (0,14), aproximação (1,14) no baseline. Não ativar reciprocidade antes da progressão de Verdant. |
| Prado (21,18) | Prado de Melemele / 6036 | Existe no recorte QA, evento 902 Action a partir de (35,1) sobre (35,0), chega em (40,14). Não transplantado. |
| Ponte (30,28) | Mesmo mapa / 6012 | Visual na matriz; o recorte norte 43 × 29 só tem aproximação (35,27), fronteira (35,28) selada. |
| Sul (33,43) | Rota 1 / 6010 | Saída em USUM; não é um transfer da matriz nem foi provada a saída efetiva no novo mapa. |
| Mirante (39,17) | Mesmo mapa / sem warp para Kala’e | Visual. Não cria atalho para a baía nem altera o bloqueio de Tauros. |

Gabriel aprovou a v02 exata em 10/12/2026. O [renderizador](./render_approved.py) reproduziu byte a byte o PNG aprovado a partir da [matriz](./map6012_usum_v02.json) e das folhas Kanto já usadas no projeto. Aprovação visual não autoriza ativar a rota: antes de qualquer integração, reconciliar tamanho, posição dos eventos e entradas/saídas com o QA. Nenhum workflow nem arquivo de jogo foi alterado.

## Delta v02
194 posições de borda sobre a água foram refeitas com tiles de Kanto. O solo, a camada superior, o traçado, os pontos visuais, a ponte e o MapID permanecem os mesmos. A troca é visual e não constitui teste de colisão no motor.

Reprodução: `python render_approved.py map6012_usum_v02.json /caminho/Outside.png /caminho/Sea.png rota03.png`.
