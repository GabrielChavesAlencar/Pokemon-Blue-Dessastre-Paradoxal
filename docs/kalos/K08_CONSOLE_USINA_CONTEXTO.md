# K08 · Contexto do console e recompensa da Usina

Prova de **fonte**, sem montagem ou novo avanço no jogo. O [inventário MapID](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/373fccf77f6ee08d6aec00f288531dec65a9e0f5/qa/mapid_lab/kalos_lab_candidate.json) fixa `5156` para `USINA_COMANDO`; o [gerador autoral](../../scripts/regions/kalos_power_generator.py) já usa o console local `#2703 (13,6)` e sua única página dispara `BlueKalosPowerGenerator.restore_grid`. Nenhum ID ou evento novo. Os cenários pequenos de Kalos ainda precisam da página original.

A rodada anterior [observou no motor](USINA_CONSOLE_TRANSMISSAO_WINDOWS.md) recusa, transmissão uma vez, retorno e duas unidades de Full Restore, mas não cobriu bolsa cheia, nova tentativa ou troca de contexto entre diálogos. Este ajuste exige o mesmo evento ativo, página, posição, jogador, estado regional e bolsa entre contato, confirmação e recompensa. Se não couberem as duas unidades, a energia continua ligada, o prêmio fica pendente e o console o oferece de novo sem repetir a transmissão. Confirmado o acréscimo nativo das duas unidades na mesma bolsa, a entrega não volta a ficar disponível se o contexto mudar dentro de um hook.

Não altera o estado de outros cenários, não libera por si só a passagem de Lumiose/Fly e não substitui a prova Windows. O ramo implementado continua isolado do instalador e da Rota 12; não altera os manifestos ou a versão publicada.

O CI também chama os predicados reais de Avenida Norte e Torre Prisma: a transmissão com bolsa cheia já libera os dois predicados, enquanto a ausência da vitória comprovada contra Aliana bloqueia ambos mesmo se a marca de energia ainda existir. Isso verifica a dependência em fonte, não travessia física, batalha ou insígnia.
