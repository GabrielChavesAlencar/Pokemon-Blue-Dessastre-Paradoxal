# A03c: propostas de posição dos atores da gruta (sem sprites)

A [referência do jogo lançado](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2)
mostra o guia conduzindo o jogador junto às duas pedras, Nemona
observando de cima, os Houndour atrás da primeira pedra e mais adiante,
e Houndoom primeiro à esquerda e depois na interceptação. Scarlet
refere-se a Koraidon e Violet a Miraidon; as coordenadas propostas
são deste mapa autoral e não foram extraídas da escala 3D.

O [manifesto de marcas](../../qa/mapid_lab/paldea_inlet_grotto_actor_marks.json)
tem nove posições de teste para os papéis de guia da edição, Nemona,
Houndour e Houndoom (câmara do resgate). São sugestões por cena, não
instâncias de atores. A mesma posição de Nemona corresponde à chamada
inicial e ao reencontro posterior, duas cenas diferentes. Campo
`sprite` fica nulo por regra. Não foi comprovado um conjunto de sprites
de campo das edições, nas rotas e dimensões esperadas pelo motor.
Sprite de batalha, numeração de espécie, retrato ou substituto não
vale como esse asset.

Dois papéis continuam sem coordenada:
- Guia na **praia baixa**: não usar a coordenada do mirante alto de
  Poco Path como chegada ou posição do ator. Praia e acesso permanecem
  sem transmissão.
- Houndoom no **mirante à esquerda**: a altura e linha de visão ainda
  não estão comprovadas no recorte; não deslocar a cena para o piso
  para o teste passar.

O verificador provou que as nove marcas estão dentro de suas câmaras,
nenhuma ocupa ponto do jogador ou cap, e mesmo tratando os corpos
propostos de cada cena como sólidos os checkpoints não ficam presos.
Foram usados os bits de colisão da paleta real de Kanto. Zero sprites
ativados, eventos, warps, clima ou alterações em Map8029. O próximo
passo depende do terreno de praia e das fontes de atores.
