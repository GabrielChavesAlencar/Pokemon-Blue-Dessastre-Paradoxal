# A03l · Rascunho nativo para 8027 ↔ 8000

O [A03k](A03K_APROXIMACOES_RECIPROCAS_CASA_8027.md) aprovou as aproximações
estáticas, não as travessias. O rascunho monta os dois mapas em memória
depois de um pré-compilado descartável Kanto+Decades de 385 mapas, com o
mesmo testemunho real do compilador e da paleta Museu de A04ab. Cada uma das
quatro barreiras continua sólida nos bytes, e cada evento começa com
página fria sem comando. A página temporária selecionada usa Player Touch
e comando 201, autorizado só para o evento, jogador, posição/direção e
perna local em ensaio. O código restaura a barreira e apaga o marcador
de sessão imediatamente antes da troca, sem ativar porta em produção.
A fachada de 8000 conserva o tile 1994 em disco. Os quatro eventos são
só de QA: não registram progresso, atores ou liberação de prólogo.

## Integração ainda necessária antes do primeiro disparo em Windows

O rascunho tem gerador e observador, **ainda não possui workflow Windows
nem bootstrap para carregar Game.exe**. Não existe marcador nativo.
O responsável pelo slot deve usar a branch de QA exata
`qa/mapid-paldea-a03l-player-home-native-draft`, preparar o JIT/renderer e a revisão fixada de Kanto como
na A04ab, colher o testemunho nativo de reescrita legítima de Map300,
recusar run/host diferente e preservar hash do índice original, 385 mapas,
conexões, palettes e imagens. Só depois deve instalar os quatro arquivos
retornados pelo gerador na cópia temporária, carregar o observador e chamar
`PaldeaA03lHomeNative.prove(profile,nonce)` **já no Scene_Map do quarto**
(8027,9,6), exclusivamente pelo bootstrap de ensaio. O posicionamento inicial
de inspeção nunca é título/início jogável nem prova de owner PALDEA. Não
se deve encaminhar o método da title screen, salvar, perder batalha, usar
um perfil real ou contornar `pbStartOver`. O teste deve exigir 106 passos,
4 transferências nativas, 6 recusas frias e zero alterações em owner, bag,
equipe, badge, dinheiro, checkpoint e saves. O marcador ferramental só
vale quando o Game.exe descartável produzi-lo. Se qualquer caminho ficar
indevido, não mover o estado de fases.

O workflow que acompanha este rascunho é **somente Linux**: valida páginas
frias/quentes e desserialização sem mudar as tabelas; só checa sintaxe Ruby.
Não inicia, entrega, ativa, publica nem concede aceitação.
