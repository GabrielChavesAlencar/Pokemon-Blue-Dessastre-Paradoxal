# Galar B01d | limiares e ordem da abertura

Predecessores: [corredor B01c Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47320717800) e [geometria B01d estática](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47321704417). As coordenadas abaixo vêm dos croquis RPG Maker XP deste projeto, **não** são coordenadas extraídas do Switch. Nenhuma conexão, item, estado narrativo ou arte externa é instalada.

| Proposta | Aproximação e limiar do lado de Postwick (7000) | Abordagem e limiar do outro lado |
|---|---|---|
| Casa do jogador (7021) | (8,12) para norte; soleira de fachada (8,11), tile Kanto 1993 sem evento | (12,11) para sul; barreira (12,12), mantida fechada nesta rodada |
| Slumbering Weald (7022) | (1,18) para oeste; barreira (0,18) | (33,17) para leste; barreira (34,17), profundidade (7,0) também fechada |

O tile 1993 desenha a porta; **não** se assume que bloqueie passos ou transfira. A proposta da casa é uma porta local em duas direções, não uma abertura global de mapa. Para Weald, uma ligação permanente ou desbloqueio atrelado apenas ao mapa permitiria pular a história; só se concebe um portão local condicionado ao estado narrativo depois de demonstrada a sequência. O caso negativo deve tentar a mesma entrada antes da autorização. Voltar fisicamente deve ser comprovado em ambos. Não abrir o interior inferido, o fundo de Weald, outros acessos residenciais, a Rota 2 ou a estação/serviços aqui.

## Sequência original e requisitos

O [jogo de referência capturado em vídeo](https://www.youtube.com/watch?v=PIgeoqMN30U) mostra o portão e Wooloo (5:31), a primeira luta de Hop (14:35) e a entrada inicial de Weald (19:06). A [sequência documentada de Postwick](https://marriland.com/sword-shield/walkthrough/grass-badge/postwick/) distingue a chegada de Leon, a escolha e a batalha; [primeira visita de Weald](https://marriland.com/sword-shield/walkthrough/grass-badge/slumbering-weald/) registra a trilha em direção oeste e a névoa. São fontes de topologia e comportamento, não de assets nem de transcrição.

1. Casa: Hop convida o jogador; bolsa e boné no quarto. Em Postwick, o Wooloo tenta o portão oeste, ainda fechado. A casa de Hop aparece na sequência e é pertinente ao enredo, mas **neste escopo tem apenas fachada**: falta comprovar sua identidade interna reservada e a sala original; não reaproveitar 7021, inventar outro ID ou bloquear verificação de terreno por isso.
2. A ida inicial pela Rota 1 usa apenas o corredor liberado, sem desvio de grama, e segue a Wedgehurst para o encontro com Leon. Não confundir esse encontro junto ao caminho com embarque ou serviço no hall. A volta com Leon conduz à escolha em Postwick.
3. Leon oferece Grookey, Scorbunny ou Sobble, uma única vez; Hop fica com o inicial fraco contra a escolha do jogador. A primeira batalha ocorre depois, com Wooloo e o inicial correspondente. Recusar/adiar a escolha mantém o bloqueio de progressão; perder/abortá-la não serve como prova de avanço. Fixar os textos próprios, as decisões de versão e o tratamento de derrota antes da implementação.
4. Só após o evento do Wooloo e a progressão real aproximar e testar a ida à floresta. A primeira visita atravessa a ponte e para na névoa original; a espécie lendária depende da versão de referência. Nenhuma captura, altar, trilha profunda, desbloqueio permanente ou batalha roteirizada é confirmada nesta etapa.

## Ordem dos testes

- Windows parado em `qa/B01D_HOME_WEALD_WINDOWS_DRAFT.yml`; executar somente no runner dedicado e após coordenação. Sem saídas ou eventos, o contrato mede 72 passos e 2 barreiras da casa, 84 passos e 3 barreiras da Weald. Render e passagem só passam com evidência do Game.exe; preparar fora de `.github/workflows` não dispara o job.
- Após terreno nativo: porta da casa bidirecional em um fixture descartável separado; a Weald permanece fechada. Futuro ensaio do portão depende de evidência própria da progressão e deve verificar a tentativa rejeitada a frio. Sem conexão de produção, sem ID novo, sem save pessoal nem instalação.
