# Rota 4 de Alola: primeira prévia com tiles de Hoenn

**Estado:** prévia de arte aceita provisoriamente em 09/12/2026, sem instalação, teste no motor ou publicação. O PNG foi preparado para revisão no chat; nenhuma folha de terceiros foi adicionada ao GitHub.

## Referência e recorte

- A Rota 4 fica em **Akala**, entre Heahea City e Paniola Town. Pikachu Valley é vizinho a noroeste, não parte do mapa da rota. As cidades junto às saídas aparecem apenas como contexto.
- O [atlas de Akala no Tiled](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_akala.tmx) tem 100 × 60 células de 16 px e 44 camadas, inclusive as agrupadas. O [AlolaSVG](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/src/components/regionMaps/AlolaSVG.html) e o [destaque da rota](https://wiki.pokeclicker.com/#!Routes/Alola_Route_4) delimitam nove retângulos, com 41 células únicas em `x=[54,64)`, `y=[30,38)`. Todas as 41 têm marca de trilha na camada Routes; isso não é uma prova de colisão.
- Quadro de contexto: `x=[48,67)`, `y=[25,41)`, ou **19 × 16 células a 32 px (608 × 512)**. A composição mantém a curva que vem de Heahea, a pequena ilha verde no meio do caminho, a bifurcação curta, a subida para Paniola e o desnível junto ao vale. Árvores, cerca, pavimentação e fachadas são aproximações com peças de Hoenn, não os edifícios de referência incorporados ao jogo.

## Limites e próximo passo

A arte foi composta com RSE Outside e RSE Ocean do mesmo [doador fixado](https://github.com/SocomSeal/The-PMon-World-Project/tree/c59233bdbaac4fbfeca6aa01c7f05be628da2a92), sem copiar pixels do atlas do PokéClicker. O registro central não foi alterado, não houve nova reserva de MapID e as rotas anteriores permanecem intactas. Conferir o traçado e os desníveis antes de preparar geometria, colisão e transições reais.