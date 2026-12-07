# Unova: relatório consolidado da implementação e dos testes

Projeto: **Pokémon Blue: Desastre Paradoxal**  
Ramo: `qa/mapid-unova-campaign-unified`  
Revisão de encerramento do QA: `744cba24208f31b055ba481609fea886bbb05734`  
Aceite técnico: **07/12/2026 (BRT)**

## Resultado

**12 de 12 etapas do plano UN00–UN11 passaram no escopo de QA.** A conferência inicial incluiu auditoria de fonte e registro. Os recortes jogáveis foram exercitados no motor Windows, pelo GitHub Actions, em perfis descartáveis. **Zero testes manuais pendentes para este aceite.** A automação de acompanhamento foi encerrada.

Isso **não** significa que a campanha de Unova esteja liberada no jogo principal. As provas são de recortes isolados ou compostos, alguns com requisitos anteriores preparados. Não houve uma sessão única do início ao fim no perfil de distribuição. A referência de história é **Pokémon White / Black & White 1**, não Black 2 / White 2.

## Fase a fase

### UN00 — Inventário inicial e limites do piloto

- Conferi as **78 reservas** de Unova: sete mapas do piloto `4000–4006` e 71 referências não montadas. Conferi as **12 passagens** e o caminho de retorno.
- Separei o primeiro clímax, a Liga pós-jogo e a condição para voltar ao Castelo. Nenhuma reserva virou instalação nesta conferência.
- Prova de fonte: [Actions 47327521024](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47327521024). Ver [plano de execução](PLANO_EXECUCAO_WORKFLOWS.md) e [contrato Reshiram/Zekrom](RESHIRAM_ZEKROM_CONTRATO_QA.md).

### UN01 — Nuvema, agente, acervo visual e casa da Bianca

- Auditei a origem de Cheren e Bianca em BW1, os tipos de treinador e os arquivos gráficos de referência. Os PNGs históricos não foram redistribuídos. Testei substitutos autorais provisórios no motor sem trocar os tipos dos personagens. O conjunto conferido tinha sete folhas e três retratos.
- Conferi uma cópia real de **990 mapas** e montei um candidato de **992** apenas em QA. Mantive Nuvema `4002`, agente de viagem, piloto e retornos; as **983 entradas de fora de Unova** permaneceram intactas na prova. Rota 2 `4047` e casa `4078` só entraram na montagem descartável. A guarda especial do agente no teste não mudou a guarda do jogo entregue.
- Desenhei e testei a casa da Bianca com tileset **Kanto FRLG obtido diretamente na fonte fixada**, sem empacotar a imagem do doador. Validei duas passagens com Nuvema, as três falas da cena Bianca/pai e o Continue descartável. A alternativa de paleta BLUE foi descartada.
- Evidências: [fontes BW1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47328850741), [índice 990](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47508951997), [arte provisória nativa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47577809097) e [casa Kanto e fechamento do prólogo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47652623964). Ver [casa Kanto](UN01_CASA_BIANCA_KANTO_FONTE_DIRETA.md), [agente em QA](UN01_IB02_AGENTE_992_QA.md) e [matriz de aceite](UN01_UN03_GATES_E_EVIDENCIA_QA.md).

### UN02 — Prólogo, iniciais, rivais e Rota 2

- Preparei e exercitei a escolha de inicial, as primeiras batalhas com Bianca e Cheren, a mãe e o Xtransceiver, laboratório/Pokédex, mapa, Rota 1, Accumula e N. Conferi derrotas/revanche, revisita sem reset, prêmios e progressão sem duplicação. A missão do Canal permaneceu separada.
- No candidato com agente, provei saídas e retornos da Rota 2, tênis de corrida uma vez e reabertura do save. O aceite final incluiu Oshawott; Snivy e Tepig têm recibos separados. A saída de Striaton continuou bloqueada nessa etapa.
- Evidências: [agente a Rota 2 e save/reload](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47546631422), [prólogo aceito](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47652623964) e [matriz das três escolhas](UN01_UN03_GATES_E_EVIDENCIA_QA.md). Ver [checkpoint Rota 2](UN02_IB02_ROTA2_CHECKPOINT.md).

### UN03 — Striaton, Trio, Cut e Dreamyard

- Montei em QA o trecho Accumula → Rota 2 → Striaton → Dreamyard. Validei N e Bianca, placas certas/erradas do ginásio, derrota/revanche contra Chili, Trio e esmeralda únicos, HM01/Cut, quatro batalhas Plasma, resgate, C-Gear offline uma vez e volta a Accumula.
- Provei ida/volta pela saída oeste separadamente, sem liberar o restante da Rota 3. A auditoria gráfica compôs seis quadros com pixels da fonte Kanto, sem exportar imagens de terceiros nem aprovar estética.
- Evidências: [circuito nativo: 10 transferências, cinco mapas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47685023288), [saída oeste](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47687841978) e [auditoria de paleta](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47687995501). Ver [matriz UN01–UN03](UN01_UN03_GATES_E_EVIDENCIA_QA.md).

### UN04 — Rota 3, Wellspring, Lenora, Pinwheel e Burgh

- Liguei três recortes de QA: Cheren, Wellspring e Hawes; biblioteca de Nacrene, Lenora, roubo/devolução da caveira e Plasma em Pinwheel; Skyarrow, chegada a Castelia, resgate, arlequins, chaves e Burgh.
- Os recortes somaram **18 vitórias e 18 transferências**. BASIC e INSECT, com uma esmeralda por insígnia, foram conferidas; a TM de QA não substitui item stock.
- Evidências: [Wellspring/Hawes](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704096698), [Lenora/Pinwheel](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704499176) e [Castelia/Burgh](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47705058474). Ver [provas compostas](UN04_COMPOSED_QA_PLAN.md).

### UN05 — Nimbasa, Elesa, Driftveil, Cold Storage e Clay

- Exercitei Rota 4 e os rivais, entrega de Ultra Balls de Juniper, resgate/bicicleta, revelação de N, carrinhos do ginásio e Elesa. Conferi Bolt, esmeralda e recompensa única. A animação da roda-gigante não foi certificada.
- Testei Rota 5, derrota/revanche e batalha em dupla com Cheren, abertura e passagem física da ponte de Driftveil, gelo do Cold Storage, Zinzolin, contribuições separadas do jogador e de Cheren, custódia e liberação por Ghetsis.
- Validei os patamares do ginásio e Clay, Quake/esmeralda únicas e Bulldoze no contato posterior na Rota 6, **não na vitória sobre Clay**. Chargestone permaneceu fechada nessa prova.
- **16 vitórias, seis derrotas e 33 transferências** em cinco sessões. Evidências: [Rota 4](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47711895910), [Elesa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712749750), [ponte](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712381128), [Cold Storage](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712902378) e [Clay](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47713028296). Ver [provas compostas](UN05_COMPOSED_QA_PLAN.md).

### UN06 — Chargestone, Skyla, Rota 7, Twist Mountain e Brycen

- Separei a entrega de Fly por **Bianca** da vitória sobre Skyla. Exercitei a abertura/escadas de Chargestone, N e Cedric, torre e sino, convite de Skyla, hangar, Jet e esmeralda. Não confundi entrega de HM com uso em campo.
- Na Rota 7, provei Cheren e a entrega nativa de Surf por Alder. Testei travessias normal e com neve de Twist Mountain, sem alegar calendário automático. Em Icirrus, validei piso/chave, treinadores, Brycen, Freeze e esmeralda. Curva e rampa de gelo passaram em provas separadas.
- Evidências: [Chargestone e N](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47718579716), [Skyla](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47718487875), [Surf e Twist Mountain](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47718047147) e [Brycen](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47719018901). Ver [provas compostas](UN06_COMPOSED_QA_PLAN.md).

### UN07 — Relic Castle, Opelucid White e acesso à Liga

- Exercitei recortes de Dragonspiral, Relic Castle, custódia entregue por Lenora, Ghetsis/Tubeline e chegada por Rota 9 a Opelucid. Um Fly real de Nacrene a Icirrus revisitada passou com antecedentes preparados, sem afirmar menu Fly completo.
- Em Opelucid **White**, conferi os treinadores, as pontes e **Iris**: Legend, esmeralda e TM únicas. Depois, Master Ball de Juniper, duelo com Cheren, três Max Revives de Bianca, oito portões de insígnias, escadas de Victory Road e retorno do pátio da Liga. Não abriu Elite, Alder ou o Castelo nesse recorte.
- Evidências: [Lenora, voo e Opelucid](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47723914089), [Iris](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47721743155) e [Rota 10 e pátio](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47723421910). Ver [recibos de percurso](UN07_ROUTE_GATES_QA.md).

### UN08 — Primeira Elite 4, sem Alder

- Validei as quatro câmaras no MapID `4022`, separadas do pátio `4045`. A ordem é livre; uma derrota ou saída invalida a tentativa, e uma luta repetida não vira nova vitória.
- No motor: **oito vitórias em duas ordens, uma derrota e 24 transferências**. O resultado registrou apenas o marco preparatório depois das quatro vitórias. Não houve Alder, título ou portal do Castelo nesse ensaio.
- Evidência: [Actions 47724853828](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47724853828). Ver [recibos da primeira Elite](UN08_FIRST_ELITE_QA.md).

### UN09 — Castelo, escolha do primeiro dragão, N e Ghetsis

- Provei **mapa, acesso e evento neutro** do Castelo `4040` antes de ativar a escolha em QA. O 4040 segue reservado fora dos testes. No ponto `4040/54/10`, testei a escolha persistente de **Reshiram ou Zekrom**.
- Fuga, nocaute, cancelamento e armazenamento cheio não registram captura. Nas duas aventuras, o primeiro dragão foi capturado e guardado de verdade: Reshiram no time em uma, Zekrom no Box na outra.
- Em ambos os ramos, **N usa o outro dragão**, Ghetsis só entra depois de N, derrota não adianta a história e o encerramento não repete. Testei créditos do motor com tempo acelerado em QA e o Continue real do File A descartável, sem reescrever o arquivo no teste de reabertura.
- Evidências: [acesso](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47726011250), [evento neutro](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47726234413), [duas primeiras capturas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47727117552), [N e Ghetsis](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47735651470) e [créditos e Continue](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47736498618). Ver [recibos do Castelo](UN09_CASTLE_GATES_QA.md).

### UN10 — Elite 4 + Alder e volta para capturar o outro

- Provei o anexo de Alder e a **nova tentativa pós-jogo**, separada da primeira Elite: quatro vitórias distintas em ordem livre, só então Alder. A derrota invalida a tentativa. O acesso ao segundo não é liberado por quatro vitórias sem campeão, por outra tentativa ou por outro save.
- Nos dois sentidos, depois de Alder, retornei ao **mesmo ponto 4040/54/10**, capturei o dragão oposto **uma única vez** e reabri o mesmo save com ambos preservados. Foram **22 transferências por ramo**, com fuga/nocaute sem avanço antes da captura válida. **Kyurem não substitui o outro dragão.**
- Evidências: [anexo neutro](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47737270200), [Elite 4 + Alder](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47739417243) e [dois retornos e saves frios](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47741965874). Ver [recibos da Liga e do retorno](UN10_POSTGAME_ALDER_PREFLIGHT.md).

### UN11 — Pós-jogo White, sábios, rotas, opcionais e revanches

- **Looker e seis sábios:** Gorm, Ryoku, Zinzolin, Bronius, Rood e Giallo. Provei seis entregas únicas e conclusão só após a sexta; Surf/Waterfall nativos e HM05 na Rota 18; reabertura real do save descartável. A TM01 stock continua Focus Punch; Hone Claws usa um alias próprio de QA. [Actions 47746812338](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746812338).
- **Circuito leste:** Opelucid → Rota 11 → Village Bridge → Rota 12 → Lacunosa → Rota 13 → Undella → Rota 14 → White Forest → Rota 15 → Marvelous Bridge → Rota 16 → Nimbasa, mais o desvio de Undella Bay. **13 pares, 26 passagens, 834 passos.** Usei White Forest, não Black City. [Actions 47746542327](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47746542327).
- **Undella Bay / Abyssal Ruins:** Dive e retorno nativos em duas camadas de teste no ID `4070`, sem novo MapID. Visita submersa registrada uma vez e persistente no save. Isso **não** reproduz o labirinto completo das ruínas. [Actions 47749720140](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47749720140).
- **Encontros opcionais:** Cobalion, Terrakion, Virizion, Kyurem, Thundurus e Landorus; Volcarona é encontro especial, não lendário. Testei guarda de time de Landorus. Tornadus entrou só como objeto de importação no perfil de teste; não como encontro selvagem White. Thundurus ambulante também passou separadamente entre Mistralton e a Rota 7, sem afirmar o mapa inteiro de tempestades. Nenhuma distribuição de Victini, Keldeo, Meloetta ou Genesect foi ativada. [capturas opcionais](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47747570303) e [Thundurus ambulante](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47748882763).
- **Royal Unova e Battle Subway:** três vitórias no passeio de terça do cenário, tarifa de 1.000 em dinheiro interno e um prêmio; sete vitórias na primeira série simples com três Pokémon em nível 50 e três BP. Quatro transferências e save reaberto com hash idêntico. Não são todos os horários, dias, linhas ou equipes oficiais. [Actions 47749247310](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47749247310).
- **Duas revanches extras:** dez vitórias reais, 23 transferências, nenhuma recompensa duplicada, selo original de Alder e os dois dragões preservados ao reabrir File A. [Actions 47750568629](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47750568629).
- Evidências consolidadas: [pós-jogo](UN11_WHITE_POSTGAME_QA.md), [circuito leste e Dive](UN11_EASTERN_WHITE_LAYOUTS.md) e [Royal Unova/Subway](UN11_WHITE_OPTIONAL_FACILITIES.md).

## Como foi validado

1. **Fonte e modelo:** conferi referências, IDs, procedência, geometria, equipes e regras. São pré-condições, não prova de jogabilidade. Exemplos: 24 ordens da primeira Elite, 48 cenários de tentativa no pós-jogo e 720 ordens dos seis sábios.
2. **Motor Windows:** montei somente os recortes necessários em cópias descartáveis; testei portas, colisões, batalhas, inventário, duplicação e persistência. Quando um workflow falhou, corrigi a rodada afetada e não repeti os testes verdes por rotina. Entre os ajustes: tratar corretamente a Master Ball reutilizável do motor stock, separar ação de captura de comando contra treinador, conservar os dragões reais no Box durante trocas de equipes de QA e aceitar somente os slots automáticos stock dentro do sandbox.
3. **Campanha distribuída:** não foi instalada nem publicada. Algumas passagens entre cenários são do controlador QA, não teleportes destinados ao jogador. As variantes visuais provisórias também não equivalem a revisão estética.

A paleta nova ficou em **Kanto**; a alternativa BLUE não foi adotada. Preservados Nuvema, NPC de viagem e piloto, com as provas de pilar e agente separadas das montagens de pós-jogo. Não alterei o registro central de MapIDs, mapas de outras regiões, `main`, instalador, site/Vercel ou saves pessoais. Não usei Codex nem o computador do Gabriel. Não houve verificação Android/JoiPlay, merge, lançamento ou prova de uma campanha integral no perfil distribuído.

Para uma futura integração, em etapa separada: reconciliar o candidato com a versão atual do jogo principal e a guarda do agente, auditar MapIDs e direitos/arte finais, rodar um percurso integrado e regressões de save/migração/rollback, depois validar Windows e Android antes de qualquer publicação autorizada. **Nada disso está sendo enviado à main neste relatório.**

## Índice das provas e documentos

- [Plano e histórico de aceites](PLANO_EXECUCAO_WORKFLOWS.md).
- [Arquivos dos testes no GitHub](../../qa/unova_campaign) e [workflows do repositório](../../.github/workflows). Os links Actions acima são recibos por execução; os documentos a seguir guardam também marcadores, revisões, referências e limites.

### UN01

- [UN01 CASA BIANCA KANTO FONTE DIRETA](UN01_CASA_BIANCA_KANTO_FONTE_DIRETA.md)
- [UN01 FONTES RIVAIS BW1](UN01_FONTES_RIVAIS_BW1.md)
- [UN01 IB02 AGENTE 992 QA](UN01_IB02_AGENTE_992_QA.md)
- [UN01 KANTO PLACEHOLDERS QA](UN01_KANTO_PLACEHOLDERS_QA.md)
- [UN01 RECONCILIACAO ACEITE](UN01_RECONCILIACAO_ACEITE.md)
- [UN01 SPRITES PROVISORIOS ORIGINAIS](UN01_SPRITES_PROVISORIOS_ORIGINAIS.md)
- [UN01 UN03 GATES E EVIDENCIA QA](UN01_UN03_GATES_E_EVIDENCIA_QA.md)

### UN02

- [UN02 CASA BIANCA E PLACEHOLDERS](UN02_CASA_BIANCA_E_PLACEHOLDERS.md)
- [UN02 IB02 ROTA2 CHECKPOINT](UN02_IB02_ROTA2_CHECKPOINT.md)
- [UN02 PREFLIGHT PROLOGO WHITE](UN02_PREFLIGHT_PROLOGO_WHITE.md)
- [UN02 ROUTE2 GATE](UN02_ROUTE2_GATE.md)

### UN03

- [UN03 CONTRATO STRIATON DREAMYARD](UN03_CONTRATO_STRIATON_DREAMYARD.md)
- [UN03 CUT DREAM MIST C GEAR QA](UN03_CUT_DREAM_MIST_C_GEAR_QA.md)
- [UN03 DREAMYARD ARVORE RETORNO QA](UN03_DREAMYARD_ARVORE_RETORNO_QA.md)
- [UN03 FONTES E BLOQUEIOS](UN03_FONTES_E_BLOQUEIOS.md)
- [UN03 PALETAS KANTO DIRETO DA FONTE](UN03_PALETAS_KANTO_DIRETO_DA_FONTE.md)
- [UN03 PREVIA STRIATON DREAMYARD](UN03_PREVIA_STRIATON_DREAMYARD.md)
- [UN03 SALAS GINASIO CANDIDATO](UN03_SALAS_GINASIO_CANDIDATO.md)
- [UN03 STRIATON BATALHA ISOLADA QA](UN03_STRIATON_BATALHA_ISOLADA_QA.md)
- [UN03 TRIO ESMERALDA QA](UN03_TRIO_ESMERALDA_QA.md)

### UN04

- [UN04 CASTELIA BW1](UN04_CASTELIA_BW1.md)
- [UN04 COMPOSED QA PLAN](UN04_COMPOSED_QA_PLAN.md)
- [UN04 NACRENE CASTELIA PREFLIGHT](UN04_NACRENE_CASTELIA_PREFLIGHT.md)
- [UN04 NACRENE LIBRARY BW1](UN04_NACRENE_LIBRARY_BW1.md)
- [UN04 PINWHEEL BW1](UN04_PINWHEEL_BW1.md)
- [UN04 ROUTE3 WELLSPRING BW1](UN04_ROUTE3_WELLSPRING_BW1.md)

### UN05

- [UN05 COMPOSED QA PLAN](UN05_COMPOSED_QA_PLAN.md)
- [UN05 NIMBASA DRIFTVEIL PREFLIGHT](UN05_NIMBASA_DRIFTVEIL_PREFLIGHT.md)

### UN06

- [UN06 CELESTIAL TOWER QA](UN06_CELESTIAL_TOWER_QA.md)
- [UN06 CHARGESTONE QA](UN06_CHARGESTONE_QA.md)
- [UN06 COMPOSED QA PLAN](UN06_COMPOSED_QA_PLAN.md)
- [UN06 FLY BIANCA ORIGEM BW1](UN06_FLY_BIANCA_ORIGEM_BW1.md)
- [UN06 MISTRALTON ICIRRUS PREFLIGHT](UN06_MISTRALTON_ICIRRUS_PREFLIGHT.md)
- [UN06 ROUTE7 ICIRRUS BW1](UN06_ROUTE7_ICIRRUS_BW1.md)
- [UN06 SKYLA GINASIO BW1](UN06_SKYLA_GINASIO_BW1.md)

### UN07

- [UN07 COMPOSED QA PLAN](UN07_COMPOSED_QA_PLAN.md)
- [UN07 IRIS WHITE REFERENCE](UN07_IRIS_WHITE_REFERENCE.md)
- [UN07 OPELUCID REGULAR TRAINERS REFERENCE](UN07_OPELUCID_REGULAR_TRAINERS_REFERENCE.md)
- [UN07 PLASMA BW1 ROSTERS](UN07_PLASMA_BW1_ROSTERS.md)
- [UN07 ROUTE10 CHEREN REFERENCE](UN07_ROUTE10_CHEREN_REFERENCE.md)
- [UN07 ROUTE GATES QA](UN07_ROUTE_GATES_QA.md)
- [UN07 VICTORY ROAD TRAINERS REFERENCE](UN07_VICTORY_ROAD_TRAINERS_REFERENCE.md)
- [UN07 WHITE OPELUCID LEAGUE PREFLIGHT](UN07_WHITE_OPELUCID_LEAGUE_PREFLIGHT.md)

### UN08

- [UN08 FIRST ELITE QA](UN08_FIRST_ELITE_QA.md)
- [UN08 FIRST ELITE REFERENCE](UN08_FIRST_ELITE_REFERENCE.md)
- [UN08 WHITE FIRST ELITE PREFLIGHT](UN08_WHITE_FIRST_ELITE_PREFLIGHT.md)

### UN09

- [UN09 CASTLE GATES QA](UN09_CASTLE_GATES_QA.md)
- [UN09 CASTLE WHITE PREFLIGHT](UN09_CASTLE_WHITE_PREFLIGHT.md)
- [UN09 FINALE ROSTERS REFERENCE](UN09_FINALE_ROSTERS_REFERENCE.md)

### UN10

- [UN10 POSTGAME ALDER PREFLIGHT](UN10_POSTGAME_ALDER_PREFLIGHT.md)
- [UN10 POSTGAME LEAGUE ROSTERS REFERENCE](UN10_POSTGAME_LEAGUE_ROSTERS_REFERENCE.md)

### UN11

- [UN11 EASTERN WHITE LAYOUTS](UN11_EASTERN_WHITE_LAYOUTS.md)
- [UN11 WHITE OPTIONAL FACILITIES](UN11_WHITE_OPTIONAL_FACILITIES.md)
- [UN11 WHITE POSTGAME PREFLIGHT](UN11_WHITE_POSTGAME_PREFLIGHT.md)
- [UN11 WHITE POSTGAME QA](UN11_WHITE_POSTGAME_QA.md)

Prévia histórica: [planta da casa da Bianca](CASA_BIANCA_PLANTA_QA.svg). A [comparação com a alternativa BLUE](UN01_CASA_BIANCA_PALETA_BLUE_OPCIONAL.md) é apenas registro da opção rejeitada.
