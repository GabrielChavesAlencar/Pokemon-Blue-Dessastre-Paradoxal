# Galar | Próxima montagem isolada da primeira Weald

**Duas peças novas e destacadas.** `scripts/regions/GalarWealdChapter.rb` guarda a sequência no jogador/inicial confirmados; `qa/mapid_lab/galar_weald_v2_event_blueprint.rb` propõe páginas nativas de três mapas em memória, sem gravar arquivos nem chamar `attach!`. Nenhum dos dois alterou o montador oficial. A aprovação do design, o teste da porta seca e os testes de contrato não atestam o roteiro integral em Game.exe.

### Pré-requisitos de montagem

- Usar os preimages exatos: Postwick 7000 V3 (51×33), casa 7021 (39×14) e Weald 7022 V2 (50×72, arquivo destacado SHA256 `195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261` antes de realocar o papel). No método `build`, fornecer verificador de mapas e papéis de passagem real; `overlay` é apenas para testes/dry-run. Não montar se um ID ou posição já pertence a outro evento. A única substituição permitida é o par exato da última porta seca, com destinos e páginas conhecidos, não uma página de outro ramo.
- Não modificar o grafo cardinal. As soleiras Postwick (0,30) e Weald (49,66) continuam sólidas. A patrulha do Wooloo parte de (3,29), usa os três passos autênticos da rota do motor (com atravessar apenas no personagem) até a borda ainda fechada (0,29). O primeiro Action após Hop mostra/persegue o Wooloo, o segundo atravessa. A armadura do evento exige a própria lista do interpretador e uma transferência real no mapa.
- Páginas Player Touch no corredor foram validadas no modelo: Skwovet 2 (39,65), ponte (22,32), Rookidee 2 (27,31), aviso 1 (30,29), Skwovet 3 (35,28), aviso 2 (36,27), névoa (37,27). Não gerar mais encontros no mato. Depois da névoa, Leon fica em (38,27) à frente da posição (37,27); Wooloo visível em (37,28). Em casa, mãe em (24,6), posição (24,7) olhando norte; ambos validam o corredor de cozinha aprovado. Fazer o crivo no mapa montado antes de ativar; os sprites ausentes não são substituídos automaticamente.
- O criador da página só fecha a fase após `command_201`, callback de saída + entrada e script posterior com coordenadas/direção reais; o callback de entrada sozinho acontece antes de mover o jogador. Retorno voluntário não dá recibo. Estado do same-slot só avança com os contatos nativos previstos. Conferir derrota real no início, inclusive destino padrão de `pbStartOver` no perfil Galar; o adaptador exige uma reconciliação positiva de recuperação em destino Galar autenticado, não teleporta nem adivinha fallback. Se a base hidratada apontar para casa/centro de outra região, bloquear a montagem até corrigir o destino de recuperação (não mudar outros centros).
- A despedida da mãe exige o recibo de resgate anterior e o contato Action exato. Usa `PokemonBag#add_all` sincrônico, confere a inserção das cinco Poké Bolas antes de colocar a marca e só reverte o delta se uma inserção inconsistente ocorreu. Mochila cheia é reexecutável. Não dá dinheiro, não mexe no item inicial de outra região, não substitui a futura oferta de Leon na Rota 2. As duas leituras `read_weald(meta)` e `read_mom(meta)` são distintas e alinhadas ao mesmo jogador/inicial; as referências de Rota 1/Wedgehurst ainda precisam ser ligadas seletivamente pelo integrador.

### Atribuição e verificação visual

Reutilização da cópia autorizada do Decades fixada em [ff6091b23603b3298ad72a7584b02a51e1d01c0e](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e), sem binário novo no repositório. São sprites de terceiros já presentes nessa base, **não arte autoral recém-criada**; créditos originais do projeto continuam aplicáveis, e isso não presume licença de redistribuição separada.

| Ativo usado | Caminho em Decades | Git blob |
|---|---|---|
| Leon exterior | `Graphics/Characters/NPC_SWSH_Leon.png` | `28c1a7c27da23f9b7ce4a81905e68ec5b6f83401` |
| Mãe exterior | `Graphics/Characters/NPC_SWSH_Mom.png` | `c29e4c6823cf412416dbf2c3fa94281bdf575040` |
| Wooloo exterior não brilhante | `Graphics/Characters/Followers/WOOLOO.png` | `a84305320f8b42240387b7cb2b1a2a10d86ea58f` |
| Som de Wooloo | `Audio/SE/Cries/WOOLOO.ogg` | `5f48e70dcbe943877eb3f9fd41f50ac975b17e21` |

Os três sprites têm dimensões 256×256 verificadas. A busca completa na árvore pinada não localizou um asset nomeado Hop; usar por ora fala do Hop sem retrato/ator gráfico emprestado, e não afirmar acompanhamento visual. Atribuição de sprites internos do cameo em névoa, animação da cerca e qualidade de enquadramento exigem QA nativo posterior. O teste de fixtures atesta apenas forma das páginas, identidades, simulação da ordem de callback, negativos e recuperação do estado da mãe. Não monta mapas com recursos reais nem produz recibo nativo.
