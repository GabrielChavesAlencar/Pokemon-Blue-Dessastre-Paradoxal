# K06: Erika, Rainbow e Cut (triagem de fonte)

Este lote vem depois da loja de Celadon, já publicada nas duas plataformas. A triagem é de leitura; não importa mapa, distribui fonte ou altera saves. Game Corner, Rocket Hideout, Giovanni, Silph Scope e K07 ficam fora.

- Fonte FRLG fixada: porta de Celadon → ginásio e saída → cidade; o auditor verifica as duas transferências e os oito perfis de batalha, incluindo Erika. Uma porta da fonte não comprova conexão na instalação atual.
- A referência do piloto já descreve derrota sem recompensa, vitória com uma Rainbow única e estado de Erika persistente após reabrir. Reaproveitar o comportamento aprovado no corredor gerenciado, sem copiar scripts ou flags da fonte, e verificar as portas indo e voltando em uma instalação atual.
- Cut é entregue pelo capitão e exige a Cascade de Kanto para uso local. Este lote deve verificar o obstáculo e o caminho de retorno, sem conceder outro HM, exigir a Rainbow no lugar da Cascade ou usar insígnias de outra região. Sem HM/Cascade válidos, o obstáculo permanece fechado sem prender o jogador.
- Antes de publicar: partir de Celadon instalado, testar entrada/saída, Cut antes e depois da permissão, derrota e nova tentativa com Erika, persistência de prêmio e saves. No Android usar a receita exata de Celadon como antecessora, preservando outras regiões e testando aplicação repetida e recuperação. Não há recompensa nova ou mudança nativa validada por este PR.

A prova `KANTO_K06_ERIKA_READ_ONLY_SOURCE_OK` habilita apenas a triagem. Não substitui automação nativa, não inicia passagens de Rocket e não produz publicação.
