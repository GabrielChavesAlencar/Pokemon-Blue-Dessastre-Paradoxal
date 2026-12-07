# A07f · Aproximação sul de Levincia (estudo de geometria)

O [mapa de jogo da Província Leste (Área 2)](https://archives.bulbagarden.net/w/index.php?title=File:Paldea_East_Province_(Area_Two)_Map.png&oldid=832942) e o [mapa de Levincia](https://archives.bulbagarden.net/w/index.php?title=File:Paldea_Levincia_Map.png&oldid=830266) são evidência de contexto costeiro. A direção da chegada, o farol e a separação da Área 1 já constam do [inventário P11](../PALDEA_PD02_INVENTARIO_E_PROGRESSAO.md) e do estudo [A07b](A07B_PROVINCIA_LESTE_1_SOMENTE_REFERENCIA.md). Referências visuais não foram copiadas, importadas nem embaladas. A escala, o tamanho dos caminhos, as pedras e os marcos do esboço são composições próprias na paleta Outside de Kanto verificada em A07a; não reproduzem coordenadas do jogo original.

- **Área 2 (8022)** permanece uma reserva P11. O trecho terrestre do lado da Área 1, o acesso da ponte em direção a Levincia sul e a borda da falésia são fechados. O passeio seco de teste vai até a esplanada anterior ao acesso, não até a cidade.
- O plateô do farol é um marco externo sem porta/ação. A falésia separa o passeio da área costeira ainda não desenhada. Nenhum rio, ponte navegável, nado ou atalho costeiro é implementado.
- A07c/d (8021) e A07e (8004) continuam isolados. Esta fase não deduz a ligação, a condição Schedar, acesso de montaria, nenhum save, chegada, batalha ou colocação de NPC. A ponte real exige duas pontas correspondentes confirmadas e teste de retorno em ambiente isolado.

O teste Ubuntu serializa a malha em memória, verifica as três camadas, ida/volta, todos os caps, o estrangulamento do percurso seco e regressões A07c/d/e. Sem alocação, persistência, escrita de mapa, `MapInfos`, instalação, publicação ou teste nativo.
