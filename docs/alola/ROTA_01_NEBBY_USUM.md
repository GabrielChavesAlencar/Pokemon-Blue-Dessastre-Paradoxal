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

## Pedra compilada e saídas da Rota 1B

A Pedra Cintilante do PBS passou no [Game.exe #48394573060](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48394573060), junto com o relato a Hala e as três reaberturas. Esse modo não chama o substituto em memória do teste antigo. O [controle de fonte #48394572979](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48394572979) também passou. A prova ainda usa sprites neutros em cópia descartável.

Na v02 aprovada, a fachada da Escola fica em (14,44), o Lab. Kukui em (53,54) e o limite de Hau’oli em (3,54). A nova auditoria usa as camadas aprovadas e a colisão de Kanto real para medir o caminho às aproximações, sem abrir portas. O percurso registrado de USUM é festival de Iki, Lab. Kukui/Rotom Dex, Escola, e só então passagem liberada para Hau’oli: [Part 2, referência do jogo](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_2) e [vídeo de Ultra Moon na Escola](https://www.youtube.com/watch?v=CT4IAXVVRt4). Relato de Nebby não substitui festival, Rotom Dex nem vitória na Escola; não usar esse recibo para antecipar uma passagem.

A [coleção de Droid779](https://eeveeexpo.com/resources/284/) é candidata para personagens de SM/USUM em estilo Gen III e pede crédito ao autor. A publicação de apresentação não lista os arquivos individuais de Hala/Lillie; sem inventário, verificação do sprite e política de distribuição, não substituir o neutro de QA por essa fonte.

A rodada [#48397904829](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48397904829) provou, no cálculo de colisão pelas tabelas de Kanto, 29 passos da casa ao Lab. Kukui, 36 à Escola e 56 ao limite de Hau’oli. O limite permaneceu selado e o relatório de topologia não executou transferências. A mesma rodada confirmou novamente a regressão nativa de Hala.

O adaptador do festival no ramo agora vincula o relato persistido de Nebby ao primeiro Hau vencido e à jornada atual, sem aceitar uma cópia do recibo, item duplicado ou um recibo do Hau de outra etapa. O contrato de fonte ainda não agenda o festival nem conecta batalha, empréstimo da pedra, entrega do anel, laboratório ou jogo principal.

O convite de Hala passou no [Game.exe #48406752025](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48406752025), revisão `c810f3a7287eef5879e07d091c2d0b6d35548f0a`, marcador `ALOLA_PRIMARY_FESTIVAL_INVITATION_NATIVE_OK`: três convites, três recargas, sem duplicar nem consumir a pedra. O teste de fonte #48406751975 também passou.

No jogo de referência, Hala pede a Pedra Cintilante e a transforma no [Z-Power Ring](https://bulbapedia.bulbagarden.net/wiki/Z-Power_Ring) depois da luta cerimonial com Hau. Na implementação em etapas, o diálogo de convite fica separado do empréstimo. A próxima prova usa a Ação real de Hala para recusar e aceitar o empréstimo uma vez na cópia descartável após carregar a jornada; retira só a pedra. Ainda não grava um save de empréstimo, inicia a luta ou entrega o anel. Não habilitar este recorte sozinho na campanha pública.

O empréstimo passou no [Game.exe #48409780788](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48409780788), revisão `1ff143c261bc77c4ca14eb5b71279865a4d20b7c`. Após recuperar o convite, a Ação de Hala permitiu recusar e depois emprestar somente a Pedra Cintilante, uma vez. Incluiu os três iniciais em cópia descartável sem gravar a etapa emprestada.

O passo seguinte monta o Hau separado sobre o tablado de Iki e exige o empréstimo da mesma jornada. A batalha observada distingue o Pichu de nível 6 e o inicial rival de nível 7 do primeiro confronto. A prova planejada caminha até o ator e executa recusa, vitória e bloqueio da repetição. Ainda não prova derrota do festival, entrega do Z-Power Ring ou recarga de uma vitória do festival. Não altera o mapa 6010 ou a distribuição.

A batalha de Hau no festival passou no [Game.exe #48412823419](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48412823419), marcador `ALOLA_PRIMARY_FESTIVAL_BATTLE_NATIVE_OK`: três vitórias, recusa sem vitória, bloqueio de repetição, elenco correto e primeiro Hau preservado. Os nove workflows da revisão `2548ab0fe9958c0dd4cc2c7aeae715e13667d6d0` passaram.

O catálogo [PBS da base Decades](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/PBS/items_zpower.txt) tem duas chaves distintas. O evento do festival USUM usa `ZPOWERRING`, não `ZRING`. A próxima rodada testa o prêmio de Hala depois da vitória e a gravação e leitura de um segundo slot descartável da mesma jornada, com o slot original intacto. A leitura deste segundo slot será no mesmo processo do jogo, não uma inicialização a frio.

O [Game.exe #48416209206](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48416209206) validou um Z-Power Ring por jornada, entregue pelo próprio Hala após o duelo. Vitória, empréstimo e anel permaneceram juntos ao ler novamente o segundo slot descartável; o File A foi preservado. São três experiências no mesmo processo (uma por inicial); não é recarga a frio da fase do anel, publicação nem APK/JoiPlay. A fonte passou em #48416209092.

### Entrada do laboratório
- O registro central vincula `alola:usum:professor_lab` ao 6031. Na Rota 1B aprovada, a aproximação externa é (53,55), olhando para a porta (53,54), já medida no #48397904829. Não reaproveitar a casa do jogador como interior do laboratório.
- [Gameplay Ultra Sun, capítulo do laboratório e Escola, a partir do ponto indicado pelo autor como 01:40](https://www.youtube.com/watch?v=oiEWI7NwN8s&t=100s) e [gameplay Ultra Moon, percurso até Kukui](https://www.youtube.com/watch?v=_mbbhOIkSu0). São gravações do jogo base, não tiles reaproveitáveis; o horário vem do índice fornecido pelo autor do vídeo. A [rota em Ultra Sun/Ultra Moon](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_2) sustenta festa → visita ao laboratório → atualização do Pokédex → Escola. A porta não deve abrir só por possuir âncora gráfica, Z-Ring de SM ou um recibo de outro jogador.
- A regra de entrada nova não monta o 6031, não abre transfer e não cria um item Rotom Dex. Antes de ligar a porta da campanha, confirmar e montar o térreo fiel ao USUM com retorno à mesma fachada e sem habilitar porão/sótão não verificados.

O [Windows Game.exe #48423032588](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48423032588) passou `ALOLA_PRIMARY_LAB_DOOR_SEALED_NATIVE_OK`. Os três iniciais caminharam entre os setores 1A e 1B, chegaram à fachada e voltaram; antes do festival o evento recusou a entrada, depois do prêmio recarregado reconheceu a condição. O teste confirmou que o evento fecha a célula transitável do tileset, sem repintar o Map6010. Lab 6031 e Escola 6030 não foram montados nessa prova.

A [captura da cena no laboratório](https://www.gamerguides.com/assets/media/17/134/pokemon_usum_014_rotomdex_left.jpg) mostra aquário no fundo, tapete azul na área de conversa, escada do sótão à esquerda, e armário com escada descendente à direita. A [segunda captura](https://www.gamerguides.com/assets/media/17/134/pokemon_usum_014_rotomdex_right.jpg) é o diálogo do Rotom Dex, não revela outra vista da sala. Como são imagens em perspectiva, o esboço 20×16 adapta apenas o trecho visível para Kanto; a entrada sul é uma convenção provisória de conversão, não uma coordenada extraída. O teste local conferiu 21 tiles, colisão e prioridade pela folha autenticada `Interior general` e a tabela de passabilidade do slot 3. Os móveis e a aproximação são estudados separadamente; sótão, porão, transfers, Kukui e Rotom Dex não são adicionados nesta revisão.
