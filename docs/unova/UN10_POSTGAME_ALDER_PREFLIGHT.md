# UN10 — Liga real e retorno ao outro dragão

A primeira Elite nunca incluiu Alder. A revanche usa **outra tentativa**, com os quatro membros em ordem livre; só então o próprio Alder real é elegível. Validar batalha, derrota e reinício sem carregar vitórias da primeira tentativa. Usar as equipes [BW1 de revanche e Alder](https://www.serebii.net/blackwhite/elitefour.shtml), não a sequência de Black 2/White 2.

O retorno exige no **mesmo save/aventura** uma primeira captura confirmada pela espécie e identidade, o clímax anterior, quatro vitórias e vitória sobre Alder na **mesma tentativa de revanche**. Retomar a âncora de UN09, derivar o outro em vez de criar opção de duplicata. Testar os dois ramos; derrota/KO/fuga/Box cheio, outra aventura, outro ponto ou qualquer vitória não verificada não avançam. Não alterar registro central para essa prova isolada, não mexer nos saves do Gabriel, instalador ou main.

Preflight não monta mapa, ativa campeão ou encontro; as provas são separadas. Depois da captura dupla ainda resta UN11, pós-jogo.

## Resultado da conferência

[Ubuntu 47737030576](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47737030576), `e1ccb39`, job 146359366896, confirmou as reservas 4022/4045/4040, separando a primeira Elite sem Alder da nova tentativa pós-jogo com Alder. Marcador `UNOVA_UN10_POSTGAME_ALDER_AND_RETURN_PREFLIGHT_REFERENCES_ONLY`. Nenhum mapa montado nem segundo dragão ativado. As provas de fonte seguintes isolam o elenco, a planta e a política de tentativa antes do teste no motor.

## Fontes aprovadas antes do motor

- [Elencos da revanche BW1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47737125327), job 146359674046: quatro equipes de Elite 4 e a de Alder, armazenadas separadamente da passagem inicial.
- [Modelo de tentativa e retorno](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47737125308), job 146359674287: 48 cenários de ordens, derrotas, recepção por aventura e bloqueio do segundo antes de Alder; não são batalhas no motor.
- [Planta neutra](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47737125350), job 146359674310: 3.185 células e os 1.140 tiles do pátio de referência preservados. Corredor interno de 11 passos. Sem evento de Alder no mapa de fonte.

A próxima rodada Windows monta **só 4045** de forma descartável para provar bloqueios, caminhada e volta. Estados sintéticos de três e quatro marcas são controles de travessia, não vitórias. Não monta o Castelo nem habilita capturas.

## Anexo no motor, ainda sem Alder

[Windows 47737270200](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47737270200), `9ddfabd`, job 146360125146, marcador `UNOVA_UN10_NEUTRAL_ALDER_ANNEX_ROUNDTRIP_NATIVE_SCRATCH_OK`: zero ou três marcas mantiveram o portão fechado; a quarta marca fictícia liberou o teste de travessia e volta. Duas transferências reais em 4045, nenhum treinador, save ou encontro, e os 207 mapas stock não mudaram. A composição seguinte volta a exigir captura e créditos reais antes de abrir a tentativa, derrota/reabertura, quatro vitórias em ordem livre e Alder no motor. Sem retorno ou possibilidade de capturar o segundo dragão nessa rodada.

## Liga pós-jogo nativa antes do segundo encontro

[Windows 47739417243](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47739417243), `e85ae8e`, job 146366928778, marcador `UNOVA_UN10_POSTGAME_FOUR_ELITE_AND_ALDER_NATIVE_SAME_ATTEMPT_OK`: depois de capturar Zekrom realmente e concluir os créditos nativos, o controle perdeu uma vez e a tentativa foi apagada. A nova tentativa terminou Caitlin, Shauntal, Marshal, Grimsley e Alder, com seis decisões nativas [2,1,1,1,1,1] no total, 15 transferências e selo atrelado à primeira captura da mesma aventura. Alder estava fechado antes das quatro vitórias; nenhum segundo encontro ativo neste ensaio. A próxima prova faz o retorno físico nas duas escolhas, registra o oposto uma única vez e reabre dois File A descartáveis.

## Aceite técnico: os dois retornos ao Castelo

[Windows 47741965874](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47741965874), `7ae315f`, job 146374965689, marcador `UNOVA_UN10_BOTH_OPPOSITE_DRAGONS_AFTER_REAL_ALDER_AT_SAME_ANCHOR_OK`. Nos dois perfis descartáveis, uma derrota anulou a primeira tentativa pós-jogo; Elite 4 e Alder foram derrotados juntos na nova tentativa. O caminho retornou à âncora original 4040/54/10, com 22 transferências no pós-jogo por perfil. Fuga e nocaute não registraram captura ([3,1,4]); o outro dragão só foi capturado após Alder e permaneceu único. Reshiram inicial ficou no time e Zekrom no Box; na ordem inversa Zekrom inicial ficou no Box e Reshiram no time. As duas capturas e o selo persistiram em File A reaberto em novos processos, sem reescrever o arquivo. Os dois perfis registraram Auto 1, Auto 2 e File A, todos dentro do sandbox do runner. Nenhum save pessoal ou item da campanha instalado.

Auditoria `e1ccb39b…7ae315f`: seis commits, 17 arquivos exclusivamente QA/documentação/workflows Unova. Motor stock com 207 mapas preservados; referências centrais, a campanha, instaladores e outras regiões intocados. Castelo 4040 reservado fora da montagem temporária; sem Android/JoiPlay ou revisão de arte.
