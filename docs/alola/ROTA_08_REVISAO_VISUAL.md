# Rota 8 de Alola: primeira prévia com tiles de Hoenn

**Estado:** arte para revisão, sem instalação, teste no motor nem alteração de progressão.

- Referências: [Tiled de Akala](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_akala.tmx), [AlolaSVG](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/src/components/regionMaps/AlolaSVG.html) e [destaque da rota](https://wiki.pokeclicker.com/#!Routes/Alola_Route_8). Os 12 retângulos somam 83 células distintas, em `x=[61,82)`, `y=[3,17)`. Delas, 81 têm marcas de trilha traduzidas nas camadas Routes ou Land +2; as duas restantes ficam no destaque, sem inferência de piso ou colisão.
- O quadro vai de `x=[56,85)`, `y=[0,18)` do atlas, totalizando 29 × 18 células a 32 px (928 × 576). O desenho mantém a curva do caminho acompanhando o litoral norte, a descida em direção à Rota 5 e a aproximação oriental do Dividing Peak Tunnel. O telhado e os patamares vizinhos são marcos visuais. Nenhum interior, evento de motel ou centro de fósseis foi instalado.
- Lush Jungle, Wela e o túnel permanecem separados. Em USUM, não há conexão física direta da Rota 8 para a Rota 7 sem o túnel.
- O PNG de revisão usa RSE Outside e RSE Ocean do [doador de Hoenn fixado](https://github.com/SocomSeal/The-PMon-World-Project/tree/c59233bdbaac4fbfeca6aa01c7f05be628da2a92), sem copiar pixels do atlas para a arte. O PNG foi entregue no chat; o repositório não recebe os assets de terceiros. Nenhum MapID, arquivo jogável, instalador ou mapa anterior mudou.
