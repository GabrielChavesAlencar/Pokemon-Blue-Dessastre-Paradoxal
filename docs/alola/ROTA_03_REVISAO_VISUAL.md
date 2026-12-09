# Rota 3 de Alola — primeira prévia com tiles de Hoenn

**Estado:** prévia de arte aceita provisoriamente em 09/12/2026; não altera o 6012 que já entra nos testes de Verdant, Prado e Hala. PNG de revisão entregue no chat, sem os arquivos de gráficos de Hoenn no GitHub. Nenhum outro mapa foi redesenhado ou instalado.

## Método e medidas

- O [atlas de Melemele no Tiled](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_melemele.tmx) dá os contornos, os níveis de altura e a base da ponte. A [Wiki](https://wiki.pokeclicker.com/#!Routes/Alola_Route_3) destaca a rota sobre a ilha; o código do [destaque em AlolaSVG](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/src/components/regionMaps/AlolaSVG.html) permite separar o trecho de seus vizinhos.
- O destaque cobre **102 células únicas**, de `x=[31,51)` e `y=[3,25)` no atlas; o desenho foi composto em um quadro de contexto de **29 × 29 células**, a partir da origem `(28,0)` do atlas. A ponte visual ocupa 3 × 4 células nessa referência. Nenhuma dessas células foi tratada como colisão do Blue.
- Para conferir os marcos do USUM, ver a [descrição do trajeto no jogo](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_4#Route_3). O desenho destaca a subida rochosa que vem da Rota 2, o desvio para Melemele Meadow, a ponte de madeira e a descida costeira em direção à Rota 1. As curvas e ressaltos de pedra foram montados com as peças de Hoenn; nenhum pixel do atlas do PokéClicker foi copiado.
- A folha de Hoenn usada na comparação é a [RSE Outside do projeto-fonte identificado](https://github.com/SocomSeal/The-PMon-World-Project/blob/c59233bdbaac4fbfeca6aa01c7f05be628da2a92/The%20Pok%C3%A9mon%20World%20Project%20-%20Hoenn/Graphics/Tilesets/RSE_Outside.png). A permissão de redistribuição continua pendente. Esta rodada não adiciona o tileset nem uma folha convertida ao repositório.

## Limites

Rota 1 (6010), Rota 2 (6011), Melemele Meadow (6036), Seaward Cave (6037) e Kala’e Bay (6038) mantêm seus registros separados. A ponte, o acesso ao Prado e as bordas são apenas visuais nessa prévia, sem portas, eventos ou novas reservas. Antes de integrar, conferir a aproximação dos dois lados da ponte, a beira do penhasco, as entradas, o piso e as ações já validadas antes de qualquer troca da geometria.
