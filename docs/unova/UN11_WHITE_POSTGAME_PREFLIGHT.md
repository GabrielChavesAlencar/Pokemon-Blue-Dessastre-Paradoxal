# UN11 — inventário de pós-jogo White

A fase vem depois do clímax e do retorno do segundo dragão. O catálogo de projeto [G02.4](../UNOVA_G02_4_LOOKER_SABIOS_LENDARIOS_POSJOGO.md) identifica Looker, seis sábios e atividades leste; referências de MapIDs apenas leem o registro central. Nenhum selo simbólico é uma entrega real de Super Rod ou TM.

Prioridade nativa: Looker e seis encontros únicos em ordem livre; testar entregas uma vez nas seis áreas, devolutiva única, derrotas/repetições, preservação de Nuvema/agente, e compatibilidade isolada. Separar rotas leste e White Forest, atividades opcionais, lendários genuínos de BW1 e revanche, sem confundir o par de dragões com Kyurem nem usar Black 2/White 2. Eventos distribuídos continuam fora de escopo se não houver origem/autorização legítimas. Nada no registro ou instalador é modificado por este inventário.

## Referências aprovadas

[Ubuntu 47744180802](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47744180802), `c6fdfac`, job 146382080531, marcador `UNOVA_UN11_WHITE_POSTGAME_PREFLIGHT_REFERENCES_ONLY`: White/BW1, seis sábios, retorno da UN10 como dependência e 13 IDs já reservados. Nem Looker nem encontros adicionais foram ativados. As próximas provas isolam o modelo dos sábios, os três layouts Kanto e a correspondência real de recompensas e HMs, ainda sem os afirmar no motor.

## Fontes dos sábios aprovadas

- [720 ordens sem repetir recompensa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47744308428), job 146382484585: o modelo não afirma atores ou itens no jogo.
- [Três plantas provisórias Kanto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47744308534), job 146382484700: Relic Castle, Route 14 e Route 18 separados; não há travessia a pé pelos canais.
- [Inventário stock](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47744308285), job 146382483841: cinco TMs coincidem; Zinzolin requer Hone Claws, enquanto TM01 stock é Focus Punch. O futuro alias isolado de QA não altera a TM global. Surf, Waterfall e Dive encontrados na fonte, ainda sem prova de uso.

A próxima prova de motor monta só três mapas neutros. Os dois lados dos canais usam spawns independentes para confirmar suas áreas secas e a barreira à caminhada; isso não representa uso de Surf/Waterfall, teleporte na campanha, evento de sábio ou alteração de Nuvema.

## Primeira prova nativa das três áreas neutras

[Windows 47744456690](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47744456690), `1964df7`, job 146382954468, marcador `UNOVA_UN11_SAGE_LANDINGS_AND_DRY_WATER_BARRIERS_NATIVE_SCRATCH_OK`: 178 passos reais em cinco spawns independentes, duas margens ocidentais com passagem a pé bloqueada, pontos secos dos sábios e canto de Volcarona acessíveis a partir das áreas testadas. Sem HMs, NPCs, saves, integração ou Nuvema alterada. A próxima prova monta os canais e a cachoeira com tags stock só no tileset temporário; diferencia permissões controladas no perfil de movimento nativo real.

## Provas de campo e da missão em separado

O primeiro teste de HMs parou antes de iniciar o mapa por não ter montado a cópia descartável do registro regional. O ajuste monta apenas os dois arquivos de leitura usados pela prova; não edita o registro do projeto. Em paralelo, a missão terrestre monta uma cópia QA dos sete mapas iniciais e conserva as doze portas já existentes. Looker e quatro sábios são eventos temporários de teste; as transferências entre cenários pertencem ao controlador QA, não são um caminho de campanha ou uma nova política de viagem. Rood/Giallo e a checagem do uso de HMs continuam em etapas próprias. Mantém a entrada de TM01 stock e registra Hone Claws em um alias descartável separado.

## Surf, Waterfall e revanche independente

[Windows 47745750283](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47745750283), `0653967`, job 146387022336, marcador `UNOVA_UN11_ROUTE14_ROUTE18_NATIVE_SURF_WATERFALL_SCRATCH_OK`: o motor embarcou e desembarcou via Surf nas duas rotas, subiu e desceu a cachoeira pela poça superior na Route 14. As permissões locais e itens foram exercitados em perfis de teste; não são prova de que o treinador já pode obtê-los na campanha. Nenhum sábio nessa rodada, zero saves.

[Ubuntu 47745936368](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47745936368), job 146387625960, confirmou o contrato de rematches com 48 resultados no modelo sem prêmios extras e a exclusão de lendários de distribuição. Uma rodada Windows separada testa duas novas Elite+a Alder com decisões reais, mantendo o primeiro selo e as capturas anteriores intactos.

## Looker e quatro sábios terrestres no motor

[Windows 47745518773](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47745518773), `feaa7cc`, job 146386298378, marcador `UNOVA_UN11_LOOKER_AND_FOUR_DRY_SAGES_NATIVE_REWARDS_COLD_OK`: Looker em Nuvema e quatro sábios terrestres interagiram com o interpretador nativo. Cada item entrou uma vez no inventário e persistiu no slot descartável; quest não fecha com quatro. TM01 stock permaneceu Focus Punch enquanto o alias local correspondeu a Hone Claws. Cópia QA de Nuvema e 12 portas preservadas; sem revalidar o agente integrado de 990 mapas. O movimento entre os cenários foi do controlador de teste.

A etapa dos seis agora usa os canais nativos de Surf e Waterfall já provados. A [localização de HM05 do guia de Black/White](https://www.scribd.com/doc/122913737/Pokemon-Black-and-Pokemon-White-Official-Game-Guide-pdf) é a Route 18: o perfil transitório prova a entrega local após navegação real, uma vez. HM03 é antecedente do perfil QA. Os dois pontos costeiros só dão recompensa depois de registrar a travessia naquela aventura; a conclusão ocorre só de volta a Looker com seis recibos.

## Próximas provas de encontros opcionais

[Plantas Kanto dos pontos opcionais](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746051120), job 146388000453, passaram em fonte sem montar encontros. A rodada seguinte usa os níveis da [referência de lendários de Black/White](https://www.pokemon-france.com/en/guides/black-and-white/legendary-mythical/); testa captura nativa, travessias controladas de Surf, dependência de Cobalion e os dois gênios na equipe para Landorus. Tornadus é somente um objeto importado de perfil de teste, não um encontro no White. Thundurus é uma prova de batalha/captura fixa de cenário; a rota de roaming do jogo ainda não está representada por esse workflow. Volcarona é um encontro especial separado. Nenhuma distribuição externa, implantação ou publicação.

## Missão dos seis validada no motor

[Windows 47746812338](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746812338), `7088b0b`, job 146390376920, marcador `UNOVA_UN11_LOOKER_ALL_SIX_SAGES_WITH_NATIVE_HMS_AND_COLD_SAVE_OK`: a missão negou interação costeira sem navegar, confirmou Surf e Waterfall, entrega única do HM05 na Route 18 e seis recompensas sem repetição, concluiu com Looker uma vez e reabriu o mesmo File A sem mudar hash. Preservou as 12 portas do clone de Nuvema; transferências de cenário QA não são itinerário ou reaprovação do agente integrado.

[Ubuntu 47747712887](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47747712887), job 146393224568, confirmou os ganchos de roaming stock. A próxima prova exercita o próprio roamer em Mistralton e Route 7, liga os dois em portas QA distintas e verifica persistência da captura única de Thundurus. Não é a implementação de todo o mapa de tempestades de Unova nem um encontro White de Tornadus.
