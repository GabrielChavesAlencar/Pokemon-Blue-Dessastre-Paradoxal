# Entrada do resgate de Nebby na campanha principal

O registro mantém a Trilha de Mahalo em `6028`, Iki em `6000` e as Ruínas do Conflito em `6029`; não há MapID criado para a ponte neste recorte. O ponto de Lillie em Mahalo é o do teste autoral anterior: jogador em (11,14), voltado ao norte para (11,13). Não se abre a borda norte para iniciar a cena.

A entrada em fonte recompõe a vitória autenticada de Hau a partir do recibo do mesmo treinador, edição, jornada e inicial. Recusa visitante, derrota, posição ou ator incorreto. A entrega da pedra continua proibida até completar batalha e sequência do resgate. O teste provisório antigo permanece um controle separado.

**Validação da entrada:** [Game.exe, rodada 48364475411](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48364475411), revisão `51adcef1968af18d68e7d8739cfb1314f4ecb716`, marcador `ALOLA_PRIMARY_NEBBY_ENTRY_NATIVE_OK`. Seis encontros a pé (três iniciais e reabertura), bloqueio sem vitória de Hau, recusa sem cura e aceitação com cura da mesma equipe, sem mexer na bolsa. Lillie usa sprite neutro apenas em QA.

**Validação de Spearow:** [Game.exe, rodada 48367889915](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48367889915), revisão `f3bc7533a45620f199d72df4c9c3561c3da053e7`, marcador `ALOLA_PRIMARY_SPEAROW_NATIVE_OK`. Doze batalhas nativas: derrota e revanche dos três iniciais antes e depois de recarregar o jogo. Vitória libera somente a sequência desta sessão e não concede pedra nem abre ruínas. Os resultados não estão distribuídos.

**Validação do resgate:** [Game.exe, rodada 48376188873](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48376188873), revisão `d1eeb27de600eb104b271ccb242b22e07e3d47ca`, marcador `ALOLA_PRIMARY_RESCUE_NATIVE_OK`. Seis cenas no terreno autoral, 36 sinais em ordem, comandos nativos e atores gravados no mapa. A bolsa ficou intacta e as Ruínas do Conflito ficaram fechadas.

**Validação da Sparkling Stone:** [Game.exe, rodada 48380767188](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48380767188), revisão `73dc41d9a0bc81b074458751984d7085fde467d7`, marcador `ALOLA_PRIMARY_STONE_NATIVE_OK`. Três entregas únicas depois do resgate e três recargas confirmadas sem repetição ou alteração de outras bolsas. Nenhum save pessoal, publicação ou mudança ao instalador.

**Próxima prova:** conversa com Hala em Iki. O NPC fica ao lado do jogador em (15,2), junto de Lillie em (13,2), sem ocupar as duas passagens. Confirmação exige a pedra recebida na mesma jornada e não consome o item; save/recarga ainda a testar. Atores neutros e eventual item registrado em memória permanecem apenas no QA até integração.

## Encaminhamento após a validação de Hala

A conversa em Iki passou no [Windows Game.exe #48384470642](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48384470642), revisão `73685c01fd7f3a7829771409630d6a2aaa7b5a2b`, marcador `ALOLA_PRIMARY_HALA_HANDOFF_NATIVE_OK`. Os três iniciais completaram o diálogo depois do resgate e da entrega da pedra; três recargas a frio preservaram o relato e a bolsa. A caminhada começou na casa e utilizou os dois setores aprovados do Map6010. Os 385 mapas de base foram preservados. O [controle de fonte #48384470507](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48384470507) e as sete regressões da revisão passaram. Isso é execução de uma instalação descartável, com atores neutros de QA; não é campanha distribuída.

Para substituir o terreno provisório na campanha, use o mesmo dono de 6010 e as matrizes v02 intactas. A receita de QA monta os mapas em `alola_route01_primary_hau_native.py`; ela não é carregada pela entrada normal de `scripts/install_game.py`. Extraia a composição de mapa e eventos (não o injetor, os atores neutros ou os testemunhos de teste) para uma receita reutilizável, primeiro em cópia Windows descartável. Antes de habilitar essa receita, confira o catálogo compilado de itens e os recursos visíveis dos atores sem recorrer ao registro em memória usado no QA.

| Passagem | Estado desta revisão |
|---|---|
| Casa (6027) ⇄ Rota 1B (6010) | Verificada com a porta da matriz aprovada. |
| Rota 1A (6010) ⇄ Iki (6000) ⇄ Mahalo (6028) | Verificada no motor com os bloqueios da história. O limite norte de Mahalo permanece fechado. |
| Rota 1B ⇄ Escola e caminho de Hau’oli | Referências visuais na v02. A prova antiga do pátio não confirma a conexão nesta matriz; confirmar portas, retorno e desbloqueio. |
| Rota 1A ⇄ Rota 3 (6012) | A prova antiga usava outra matriz da Rota 1: conferir o encaixe, a colisão e o retorno na v02, sem adiantar o desbloqueio da história. |
| Lab. Kukui, costa e Ten Carat | Âncoras de referência não equivalem a transfer instalado; conservar os bloqueios até evidência do acesso original e da lógica do projeto. |

A Rota 2 (6011) continua fora desta rodada. Nenhum MapID foi alocado ou renumerado. Antes de tratá-la como próxima revisão, verificar que o mapa 6010 aprovado substituiu de fato o provisório no fluxo normal do jogo. Publicação ou ativação no instalador não fazem parte desta prova.

A montagem foi extraída para `alola_route01_primary_opening.py`, sem acesso a disco, e passou no [controle de fonte #48390363360](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48390363360) (31 testes) e nas oito rodadas Windows de `c5965bce4254983d09427b8a944037c2d591ed73`, incluindo [Hala #48390363395](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48390363395). A montagem no ramo ainda não ativa o jogo principal.

A base de QA Decades usa Pocket 8 para `TOWNMAP` no [PBS de itens](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/PBS/items.txt). O fragmento autoral `items_alola_route01.txt` usa essa mesma bolsa de itens-chave. O teste Windows de Hala agora exige a pedra compilada pelo motor, preservação do catálogo anterior e reabertura sem registrar o item em memória. Essa rodada não prepara assets para distribuição.
