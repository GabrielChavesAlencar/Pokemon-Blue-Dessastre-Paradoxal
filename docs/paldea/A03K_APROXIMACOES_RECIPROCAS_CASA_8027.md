# A03k · Aproximações recíprocas de 8027 ↔ 8000, sem abrir escada ou porta

A [gravação de Violet](https://www.youtube.com/watch?v=dLwBy9JLR0c&t=198s)
e as [capturas da entrada](https://archives.bulbagarden.net/wiki/File:Player_House_Entryway_SV.png)
e [fachada](https://archives.bulbagarden.net/wiki/File:Cabo_Poco_Player_house_SV.png)
sustentam a ordem quarto → escada → térreo → corredor da sala/cozinha →
porta da casa. A chegada pela fachada não é a casa de Nemona. As posições
abaixo são da geometria 2D de [A03j](A03J_CASA_DO_JOGADOR_8027_DOIS_ANDARES.md),
não réplicas da câmera/posição 3D nem o spawn oficial. As travessias aqui são
somente propostas para ensaio temporário; o original controla portas e
história dependendo do momento do prólogo.

| Lado | Piso livre ao lado | Barreira atualmente sólida | Ponto de retorno proposto |
| --- | --- | --- | --- |
| Escada, quarto | 8027 (16,19), leste | (17,19) | 8027 (26,4), sul |
| Escada, térreo | 8027 (26,4), norte | (26,3) | 8027 (16,19), oeste |
| Porta, lado de dentro | 8027 (26,24), sul | (26,25) | 8000 (10,12), sul |
| Porta, fachada do jogador | 8000 (10,12), norte | (10,11), tile 1994 | 8027 (26,24), norte |

Os testes recalculam 106 passos estáticos de ida/volta: 40 no quarto, 56 no
térreo passando pelos marcos de cozinha e sala, e 10 no quintal. Confirmam
dois pares recíprocos geométricos, 4 barreiras fechadas, e que nenhuma
chegada prevista cai sobre o próprio gatilho. O retorno para o térreo não
deve sair plantado sobre a porta. Não há ativação, indexação adicional,
música, NPC, escolha de inicial, cena, combate, checkpoint ou save.
As relações espaciais foram autenticadas, mas a prova no Game.exe ainda
é separada; não confundir o trajeto calculado com travessia executada.
