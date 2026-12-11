# Kalos no instalador principal do MapID
**Roteiro de implementação para o Codex · 11/12/2026 · Windows primeiro.**

**9,1% feito (2/22 rotas: R04 e R05); 90,9% falta validar (20/22).** A métrica é ida e volta no jogo Windows, não arte, interiores ou instalador. Os [123 desenhos aprovados](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/afba0a498a201e47988aae85801aac0c7731a019) são 22 rotas, 37 outros exteriores e 64 cenas de interiores; incluem 47 mestres, 22 painéis limpos e 54 painéis com marcadores. Uma rota com dois MapIDs conta uma vez, mas os dois lados previstos precisam passar. Um PNG não é um mapa jogável.

## Primeiro lote: o que já existe e o que falta
1. Reusar o checkout e a cópia Windows de QA. Conferir revisão e hashes. Buscar só o delta faltante, nunca clonar ou baixar uma árvore inteira a cada rodada. Registrar arquivos alterados e SHA-256 no recibo do lote.
2. O [run 48854265178](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48854265178) montou a base de 991 IDs e compilou Sycamore no runner, mas o jogo parou no térreo de Vaniville (5001/e2). Localmente, 3/6 deltas da base R05 foram recuperados; faltam a paleta completa exata e as duas tabelas de treinadores compiladas. A correção do controlador e contratos de percurso passaram em simulação. A cadeia de paletas é 218 → 219 → 220; não mascarar uma divergência da base anterior.
3. Confirmar o destino exclusivo de slots, autosave e backups da cópia de QA. Usar uma entrada do motor suportada localmente, sem fingir que o PC é runner hospedado. Após o jogo legítimo, salvar pela interface depois da vitória sobre Sycamore e do presente de Bulbasaur, em 5099 [28,17]. Fechar o processo e usar **Continuar** em outro processo, no mesmo namespace, com o mesmo File A e a mesma equipe.
4. R06: provar que o portão está fechado antes do guardião. Fazer o diálogo real em **Shabboneau 5139/e401 [9,4]**. Caminhar **5112 → 5111 → 5106 → 5111 → 5112** no jogo, registrar chegadas reais e restauração do ambiente de QA. O corredor não libera encontros, alas opcionais nem R07 Oeste.
5. Parfum: após chegada ao jardim, validar Shauna oeste, rastros leste, Shauna leste, rastros oeste e mordomo. Aproximações de QA, não posições de NPC: [15,65], [58,57], [65,65], [22,57], [44,97]. Se houver opção de Cut, ela é separada de falar com Shauna. Fazer as duas etapas de Furfrou e emprestar a Flauta uma vez. **5112/e501 [2,21]**: Snorlax. Sem Flauta ou após fuga/derrota, ponte fechada; vitória/captura libera **5113** e persiste no save. Só então andar ida e volta e provar a abertura.
6. Agrupar várias tarefas por rodada: fechar o bloqueio atual e preparar os mapas/contratos da fase seguinte em paralelo. Não repetir teste verde sem mudança material. Nenhum arquivo de QA, save ou observador deve entrar no instalador final.

## Procedimento por mapa
- **Identidade e arte.** Kalos usa 5000–5999. Validar posse em MapInfos/registro, dimensões e grade aprovadas. Montar camadas de chão, colisão, altura e objetos no RGSS; não converter captura achatada em mapa. Preservar escadas, árvores inteiras, proporções, portas e máscaras. Painéis com marcadores são referência para reconstruir por tiles, não atlas. Fachada de ginásio de Kalos no estilo clássico Kanto; interiores e puzzles mantêm identidade própria. Nova aparência exige revisão visual antes de workflow/integrar.
- **Portas, entradas e saídas.** Cada ponta precisa de MapID/evento, coordenadas, rumo, direção de chegada, passagem, volta e condição permanente ou temporária com o teste negativo correspondente. Usar apenas saída comprovada; não criar atalho para atravessar progressão. Escadas, falésias, pontes superpostas e teletransportes de ginásio devem respeitar camada e direção; bloquear as bordas falsas.
- **NPCs.** Usar ponto acessível com célula adjacente livre e rumo correto. Registrar chave, sprite aprovado, condição e páginas antes/depois. Balcões não bloqueiam circulação. Treinadores usam identidade e equipes PBS verificadas, visão que não fecha o caminho e falas distintas após derrota/vitória conforme o caso. Coordenação exata deve ser medida no mapa aprovado e testada no jogo; não usar letras/ícones da prévia como tiles ou coordenadas.
- **Itens.** Visíveis em nichos alcançáveis; ocultos em tile auditável com o Dowsing Machine quando necessário; presentes em NPC/evento correto. Chave de coleta única por evento, não pelo nome do item. Testar mochila cheia, desistência, repetição e save/reload. Resolver ID no PBS pelo item/golpe (números de TM/HM podem divergir). Berries renováveis não são recompensas únicas. Nenhum item opcional atrás de um gate acidental.
- **Pokémon selvagens.** Cruzar tabela X/Y abaixo com espécies/formas PBS. Em mapa partido associar cada habitat ao lado realmente alcançável; não duplicar por MapID. Flores de cores diferentes têm tabelas distintas. Grama decorativa, escadas, transferências, cidades secas, interiores e corredor central seco da R06 não recebem encontro comum. Água precisa ser navegável ou ter margem de pesca; neve, brejo, pedras e piso de caverna precisam de máscara própria. Horda, pedra quebrável, árvore de Berries, lixeira e queda do teto exigem sua própria implementação; não disfarçar como grama. Presentes/estáticos só em eventos. Dados de X/Y são referência, não prova de disponibilidade na build. Sem prova de andar/habitat/coordenada, manter pendente.
- **Ficha por MapID.** Identidade, revisão, fonte, hash, dimensões, tileset, colisão, transferências, condições, NPCs, itens, máscaras/metodologias de encontro, áudio, evidência. IDs com interrogação no inventário requerem confirmação; não atribuir pelo nome sozinho.
- **Entrega.** Novo Jogo com escolha de Kalos e início físico em Aquacorde após Vaniville, sem entradas de teste. Provar viagem ida e volta por NPC regional no instalador principal e passagem sem liberar capítulo indevidamente. Proteger IDs e demais regiões, testar instalação limpa, atualização incremental e Continuar com save descartável. Windows antes de Android. Não publicar pelo roteiro de QA.

## Como aprovar a posição no jogo sem inventar coordenadas

Defina um ponto de partida válido em cada lado do mapa e gere uma busca de alcance usando as camadas de colisão, permissões de direção e alturas do motor. Faça a busca **com e sem** as habilidades aplicáveis. Para cada evento, cheque a célula e uma aproximação de interação, simule o bloqueio do NPC para garantir que a rua fica atravessável, e guarde pelo menos uma volta válida. O teste do motor tem a palavra final quando a geometria e a simulação divergem.

| O que colocar | Onde deve ficar | Reprovar se |
|---|---|---|
| Placa, treinador ou NPC parado | Faixa lateral/recuo; sujeito visível, uma célula adjacente válida para diálogo. | Atrás de parede invisível, em cima de transferência ou impedindo o caminho obrigatório. |
| Líder/chefão | Arena, com aproximação, derrota e saída. Chave da luta específica, equipe e recompensa do capítulo. | Oferece insígnia se perder/sair; só dá para deixar o mapa após vencer. |
| Item visível ou oculto | Nicho no mesmo lado da referência, alcançável no estado pretendido; oculto tem âncora exclusiva. | Sobre passagem, água não navegável ou atrás de uma habilidade que a própria coleta deveria liberar. |
| Portão, escada e queda | Entrada alinhada à planta e à altura certa; pouso não ativa o retorno automaticamente. | Move para um tile bloqueado, atravessa desnível inválido, bate em ator ou forma loop. |
| Grama/água/piso de caverna | Polígono físico aprovado; cada máscara tem método explícito e teste negativo na borda. | Ativa no asfalto ou em grama decorativa; usa água da cena que não pode ser alcançada; mistura pisos. |

Áudio: registrar BGM de campo/interior/estrada e transições com faixas autorizadas do projeto. Conferir entrada, troca de mapa e Continuar; se a faixa original não puder ser distribuída, usar substituto autorizado ou sinalizar a lacuna. Não bloquear gameplay por trilha faltante nem distribuir áudio de terceiros sem permissão.

**Provas que não precisam ser refeitas do zero:** [R05 nativa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48650922511); [geometria da R06](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48832364156); [Encaixe R07 Leste/Oeste](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48839057788); [Parfum/Furfrou em fonte](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48842609923); [eventos e bloqueio da ponte em fonte](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48850457337); [atlas da R07](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48851889250). Os resultados de fonte precisam de verificação no motor quando o pacote exato estiver montado.


## Campanha: eventos que precisam existir e como aceitar

| Lote | Eventos, NPCs, itens e dependências | Prova antes de abrir o seguinte |
|---|---|---|
| A · Vaniville a Viola | Quarto, escada, mãe e saída. Em Aquacorde: Tierno/Trevor/Shauna/rival, Chespin/Fennekin/Froakie, Pokédex e carta na ordem do roteiro. Captura com tutorial na R02; acompanhante da Floresta se implementada; patins em Santalune; puzzle da teia, Viola, insígnia, Infestation e encontro com Alexa/Exp. Share. | Três iniciais selecionáveis; não duplicar presentes; derrota de Viola não libera R04; portas ida/volta. |
| B · R04/R05 | Dexio/Sina e Return na aproximação a Lumiose; Sycamore em laboratório (batalha, um inicial de Kanto, pedra correspondente conforme implementação). Tierno/Trevor na R05. | R04/R05 já têm prova anterior; fazer regressão no candidato, File A legítimo e Continuar. |
| C · R06/R07 | Shabboneau, guardião, ingresso de Parfum se a adaptação o mantiver, sequência Furfrou, mordomo, Flauta, Snorlax; Berries, Day Care e Château em ramais não obrigatórios. | Bloqueio antes do guardião, ida/volta R06; Flauta sozinha não abre R07; retorno persistente após vitória/captura. |
| D · Ambrette/Cyllage | Caverna de Conexão V3 com três bocas visuais e só duas ativas; Old Rod em Ambrette; Rhyhorn e obstáculos R09; Team Flare na escavação, escolha Jaw/Sail Fossil e restauração no laboratório; bicicleta em Cyllage; Grant e Rock Tomb. | Ida e volta pelas duas bocas ativas; terceira boca selada, volta do litoral, restos da luta não bloqueiam, prêmio/fóssil único, teste de escalada. |
| E · Mega Evolução | Menires da R10, Flare em Geosenge, Korrina/Lucario no ponto apropriado; R11 e Reflexos por andares; rival, conselho, pista e arena; Power-Up Punch, Mega Ring, Lucario/Lucarionite no evento da Torre, Surf liberado na hora certa. | Pista e arena, derrota e retorno, evento da Torre único, Mega Evolução persistente. |
| F · Coumarine/Prisma | Lapras presente na R12, Skiddo no Rancho, Azure por água liberada, monotrilho ida/volta; Ramos e Grass Knot; Fly com o NPC pertinente; Passe da Usina, Flare, energia restaurada; quiz, Clemont e Thunderbolt. | Bloqueios de energia, estações nos dois sentidos, quiz recuperável, portas da Torre sem teleporte prematuro. |
| G · Laverre/Fábrica | Rivais/casa assombrada R14 conforme roteiro, portais e Valerie/Dazzling Gleam; pátio, esteiras, Flare e presidência; Master Ball e Big Nugget conforme regra confirmada. R16 e Lost Hotel opcionais. | Portais retornam, esteiras não causam softlock, prêmio uma vez, derrota não finaliza Fábrica. |
| H · Neve/Anistar | Flare/Abomasnow e Abomasite na Frost; Mamoswine e neve funda na R17 só depois do resgate; Olympia, Calm Mind, sinal do Flare e Relógio Solar em fase separada. | Bloqueio antes do resgate/derrota, subida e retorno, pós-jogo não antecipado. |
| I · Flare | Café Lysandre e passagem secreta, laboratórios e cientistas/elevador, AZ, painel com semântica confirmada, sede de Geosenge, lendário, Lysandre e saída de serviço. Escolher Xerneas ou Yveltal na campanha; o outro só após Liga, voltando ao mesmo local. | Derrota/captura/fuga com retorno definido; sem duplicar lendário ou avanço, sem softlock. |
| J · Wulfric/Liga | Reencontros de Couriway/R19, Wulfric na Vila e volta ao ginásio; plataformas, Ice Beam; R21/R22, Pórtico com 8 insígnias, Victory Road com rival; Malva, Wikstrom, Drasna, Siebold; Diantha, Hall, cerimônia e AZ. | Oito insígnias, Elite completa, perda não conta; pós-Liga e saída de volta ao mundo. |
| K · Pós-jogo | Bilhete/transporte a Kiloude, rival, Safari com regras do fork, Sycamore/Relógio Solar e retorno do segundo lendário. Mewtwo, ave errante e Zygarde somente em lugares e regras confirmados, separados da campanha. | Save/Continue antes e depois, Safari não vaza para lago/praça; instalador principal testado com outras regiões. |

**Regra de colocação:** referências externas descrevem o original. A linha “colocar” abaixo é o plano para a arte 2D aprovada. Se o original e a planta divergirem, achar um nicho válido da mesma função ou deixar bloqueado até aprovação; não inventar a geometria.

## As 22 rotas: arte, conexões, eventos, itens e encontros

### Rota 1 V1 · 5003 R01

**Conexão:** Vaniville ↔ Aquacorde. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/1b4b9eb07f9f5eb0c3f11af72fc3e3e55831448f).

**Colocar:** Passeio seco, placas só à margem, sem treinadores de rota nem encontros comuns.

**Inventário de itens e treinadores:** sem registro extraído nesta seção; conferir a referência antes de concluir ou adicionar eventos. Não interpretar ausência como “nenhum”.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route1.shtml) · Nenhum encontro nesta localização na extração X/Y.

### Rota 2 V3 · 5005 R02

**Conexão:** Aquacorde ↔ Floresta de Santalune. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/4436fa1cb976b154fbfe8b9b5e5e2891b6d6d8b3).

**Colocar:** Tutorial do rival na entrada e treinador jovem no trecho de grama sem fechar o caminho. Itens do tutorial por evento próprio; grama em manchas da trilha.

**Treinadores de referência:** Youngster Austin. Conferir equipe, posição original e progressão antes de montar.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route2.shtml) · [Encontros](#kalos-route-2)

### Rota 3 V3 · 5007 R03

**Conexão:** Floresta ↔ Santalune. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/25b59d096b79f270e45ab4ff32b7801c22f68432).

**Colocar:** Crianças/treinadores nos alargamentos, nichos de coleta sem ocupar escadas; grama e água só onde existem.

**Treinadores de referência:** Preschooler Oliver, Preschooler Ella, Schoolgirl Bridget, Schoolboy Brighton. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): NPC/evento: Adventure Rules; exploração: Super Potion, Dawn Stone, Revive.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route3.shtml) · [Encontros](#kalos-route-3)

### Rota 4 V2 · 5109 R04

**Conexão:** Santalune ↔ Lumiose Sul. **Travessia nativa comprovada em QA anterior.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/61275b5493dffd305b02825c6b6c3fa52900221d).

**Colocar:** Jardineiros e patinadores ao redor da fonte e labirintos, não na passagem do portão. Repel, Super Potion e Great Ball nos nichos; Return de Dexio pelo acesso de Lumiose. Flores separadas se a arte/engine suportarem.

**Treinadores de referência:** Gardener Wheaton, Roller Skater Calida, Roller Skater Roland, Poké Fan Agnes, Preschooler Adrian, Preschooler Mia, Poké Fan Gabe, Gardener Fabian, Gardener Rover. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Repel, Super Potion, Great Ball, Poison Barb, Ether, Net Ball, Antidote; NPC/evento: TM27; oculto: Honey, Super Potion.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route4.shtml) · [Encontros](#kalos-route-4)

### Rota 5 V3 · 5110 R05

**Conexão:** Lumiose Sul ↔ Camphrier. **Travessia nativa comprovada em QA anterior.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/cd9ff6c85581f98c261b4cab7a61324537145145).

**Colocar:** Evento de Tierno/Trevor (e hordas conforme suporte), treinadores nas laterais ou no skatepark, sem bloquear a travessia. Reservar rampas/rails a sua regra real.

**Treinadores de referência:** Pokémon Trainer Tierno, Twins Faith & Joy, Rising Star Hamish, Roller Skater Winnie, Roller Skater Florin, Rising Star Tyson, Backpacker Heike, Youngster Keita, Youngster Anthony. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Great Ball, Super Potion, Oran Berry, TM01, X Attack, Sharp Beak; NPC/evento: Honey; oculto: Paralyze Heal, Super Potion.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route5.shtml) · [Encontros](#kalos-route-5)

### Rota 6 V1 · 5111 R06

**Conexão:** R07 Leste ↔ Jardim Parfum. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/54e11c6e0c6e9395bb5f816963d0b2b8d1ba6cc2).

**Colocar:** Corredor central seco e gate por guardião de Shabboneau. Treinadores e encontros só nos ramais de grama autenticados; duas bocas antigas fechadas no candidato central.

**Treinadores de referência:** Tourist Hiroko, Tourist Eriko, Backpacker Jerome, Tourist Takemi, Tourist Mari, Youngster Jacob, PokéFan Family Jan & Erin, Beauty Brigitte, Youngster Tyler, Backpacker Roderick. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Antidote, X Speed, Paralyze Heal, TM09, Awakening, Aguav Berry, Ultra Ball, X Sp. Atk; oculto: Tiny Mushroom.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route6.shtml) · [Encontros](#kalos-route-6)

### Rota 7 V3 · 5112 R07_LESTE / 5113 R07_OESTE

**Conexão:** Camphrier/Parfum ↔ Caverna de Conexão. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/84714a5dc5eb135194ac602ab7597bf1dd843c60).

**Colocar:** Leste é o lado de Camphrier; oeste só após Snorlax; não duplicar seu evento nos dois IDs. Day Care e Château nos respectivos ramais quando existirem. Flores na margem a que pertencem; água real na seção ribeirinha.

**Treinadores de referência:** Artist Georgia, Artist Mona & Paolo, Artist Pierre, Pokémon Trainer Tierno, Pokémon Trainer Trevor. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Oran Berry, Pecha Berry, Sprinklotad, SilverPowder, Miracle Seed, Heal Ball, PP Up, X Sp. Def, Tiny Mushroom, Persim Berry; NPC/evento: Rich Mulch, Surprise Mulch, Boost Mulch.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route7.shtml) · [Encontros](#kalos-route-7)

### Rota 8 V2 · 5114 R08_ALTA / 5115 R08_BAIXA

**Conexão:** Altura de Connecting Cave ↔ costa de Ambrette/Cyllage. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8599c61f42d8945bae207e4a1d6d72b89a894391).

**Colocar:** Separar R08 alta (encostas, degraus/ledges, detecção de aproximação) da baixa (praia, pescadores e água). Montar retorno real sem teleporte entre níveis.

**Treinadores de referência:** Rising Star Paulette, Rising Star Rhys, Black Belt Cadoc, Sky Trainer Howe, Swimmer F Genevieve, Sky Trainer Aveza, Fisherman Wharton, Fisherman Shad, Swimmer F Marissa, Sky Trainer Colm, Swimmer M Estaban, Swimmer M Ramses. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Leaf Stone, Mago Berry, TM19, HP Up, Water Stone, Heart Scale; NPC/evento: Dowsing Machine; oculto: Super Potion, Escape Rope, Heart Scale, Pearl, Ultra Ball, Stardust.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route8.shtml) · [Encontros](#kalos-route-8)

### Rota 9 V1 · 5116 R09

**Conexão:** Ambrette ↔ Caverna Cintilante. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/93ccdb65a87b47e52aededecfa2df68fa871fe3f).

**Colocar:** Rhyhorn no começo da trilha da montaria, rochas e desníveis não atravessáveis a pé. Itens em recuos onde é possível desmontar/retornar. Encontros só no terreno correto.

**Treinadores de referência:** Sky Trainer Orion. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: X Defense, Paralyze Heal, Fire Stone.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route9.shtml) · [Encontros](#kalos-route-9)

### Rota 10 V1 · 5117 R10

**Conexão:** Cyllage ↔ Geosenge. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b4c27962d9948eb6da14caa0420449b23bbdb7fe).

**Colocar:** Preservar corredores de menires; treinadores em espaços transitáveis, itens entre pedras sem cobrir vias. Não antecipar eventos HQ.

**Treinadores de referência:** Psychic Robert, Tourist Fumiko, Psychic Sayid, Tourist Tomoko, Team Flare Grunt. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Iapapa Berry, TM73, Thunder Stone, Mind Plate, X Accuracy; oculto: Revive, Burn Heal, Paralyze Heal.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route10.shtml) · [Encontros](#kalos-route-10)

### Rota 11 V1 · 5118 R11

**Conexão:** Geosenge ↔ Caverna dos Reflexos. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/e4b11d804debe5ee6a18e04faf9fe4325ca45413).

**Colocar:** Escadas, barrancos e aproximação da caverna sem obstruções. Treinadores nos recuos; encontros por grama/ambush comprovados, não na colocação visual dos penhascos.

**Treinadores de referência:** Psychic Emanuel, Battle Girl Gerardine, Brains & Brawn Frank & Sly, Sky Trainer Yvette. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Sitrus Berry, Hyper Potion, TM69; oculto: Super Potion, Thunder Stone.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route11.shtml) · [Encontros](#kalos-route-11)

### Rota 12 V1 · 5119 R12_LESTE / 5120 R12_OESTE

**Conexão:** Shalour ↔ Coumarine, ligações Rancho/Azure. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/00b553b4fcf0c95b144d368f4fea580d5fd47456).

**Colocar:** Lapras como presente por NPC no lado correto; separação terra/costa, portões com Surf se exigido. Rancho e pasto não são qualquer grama de R12; usar âncoras próprias.

**Treinadores de referência:** Swimmer M Alessandro, Backpacker Joren, Pokémon Breeder Amala, Youngster Aidan, Pokémon Breeder Foster, Fisherman Murray. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Shiny Stone, Leftovers, Whipped Dream, Ice Heal, Sachet; NPC/evento: Water Stone, TM45; oculto: Honey, Net Ball.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route12.shtml) · [Encontros](#kalos-route-12)

### Rota 13 V1 · 5121 R13_NORTE / 5122 R13_SUL

**Conexão:** Coumarine ↔ Lumiose Norte/Usina. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/c08316992318a0f9ab0543a6a5543bc785f4f69e).

**Colocar:** Areia, vento e encontros de terreno; Team Flare no acesso da usina, Passe com método confirmado. Não liberar Lumiose Norte/Prisma antes da energia.

**Treinadores de referência:** Team Flare Grunt. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): NPC/evento: PP Up, Rare Candy; exploração: Hyper Potion, TM57, Power Plant Pass, Flame Plate, X Accuracy, Smooth Rock, Sun Stone, Thunder Stone, Stardust, Burn Heal; oculto: Nest Ball, Guard Spec., Fire Stone.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route13.shtml) · [Encontros](#kalos-route-13)

### Rota 14 V1 · 5123 R14

**Conexão:** Lumiose Norte ↔ Laverre. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/3e5b8f84a3bc1985db60b43958a5bedf5cb43044).

**Colocar:** Evento de encontro com rivais/trecho assombrado conforme referência; pântano com máscaras de terreno e água, itens visíveis longe da trilha estreita.

**Treinadores de referência:** Pokémon Trainer Serena, Pokémon Trainer Calem, Pokémon Ranger Melina, Pokémon Ranger Nash, Hex Maniac Anina, Pokémon Ranger Reed, Fairy Tale Girl Imogen. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Cleanse Tag, Big Mushroom, Hyper Potion, Damp Rock, Roseli Berry, TM61, Tiny Mushroom, Spell Tag; NPC/evento: TM06; oculto: Super Potion, Revive.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route14.shtml) · [Encontros](#kalos-route-14)

### Rota 15 V1 · 5124 R15

**Conexão:** Laverre ↔ Dendemille. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f99b78b0c90515369414063b587c7007d33d93a9).

**Colocar:** Rivais/treinadores nas margens e ruínas, acessos ao Lost Hotel comprovados; não usar o mesmo NPC para bloquear ambas as saídas. Folhagem/água situadas por subárea.

**Treinadores de referência:** Pokémon Ranger Silas, Hex Maniac Luna, Pokémon Ranger Dean, Pokémon Ranger Keith, Pokémon Ranger Pedro, Mysterious Sisters Rune & Rime, Fairy Tale Girl Mahalyn, Hex Maniac Carrie. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Revive, Net Ball, Full Heal, Protein, Macho Brace, PP Up, Leppa Berry, Dire Hit, Stone Plate, Pretty Wing; NPC/evento: TM97; oculto: Antidote, Tiny Mushroom, HP Up, X Defense.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route15.shtml) · [Encontros](#kalos-route-15)

### Rota 16 V1 · 5125 R16

**Conexão:** Ramificação para Lost Hotel/Lumiose. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/00ca1839e1441cd01f726dd9a997700b43b1c76b).

**Colocar:** Não tornar obrigatório. Skaters e Hex Maniacs somente onde cabem, saída opcional selada até o retorno estar comprovado; itens de exploração e pesca só nas áreas válidas.

**Treinadores de referência:** Sky Trainer Clara, Roller Skater Jet, Roller Skater Olle, Sky Trainer Gavin, Pokémon Ranger Lee, Hex Maniac Osanna, Pokémon Ranger Bjorn, Mysterious Sisters Achlys & Eos, Fairy Tale Girl Alice, Fisherman Seward, Fisherman Wade, Fisherman Finn. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Lum Berry, Max Potion, Dive Ball, Manectite, Houndoominite, Rare Candy, Fist Plate; NPC/evento: Super Rod; oculto: Max Revive, Big Mushroom, Rare Candy, Repel.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route16.shtml) · [Encontros](#kalos-route-16)

### Rota 17 V1 · 5126 R17_PORTAO / 5127 R17_TRILHA_BAIXA

**Conexão:** Dendemille ↔ Anistar. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b3a92154e0ff5859b86a7aac804d919a166c5bc7).

**Colocar:** Manter portão/solo baixo separado da neve funda; Mamoswine com resgate de Abomasnow validado; colher itens só com pouso seguro. Não pôr spawn em portaria seca.

**Treinadores de referência:** Sky Trainer Anila. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Timer Ball, Icicle Plate, Calcium, Rare Candy, Snowball; oculto: Paralyze Heal.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route17.shtml) · [Encontros](#kalos-route-17)

### Rota 18 V1 · 5128 R18

**Conexão:** Anistar ↔ Couriway. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/585b611aa136d3ea570532e7cc467096eafcf111).

**Colocar:** Confirmar o ramal de Terminus Cave separadamente; treinadores nas plataformas e ponte; pedras quebráveis e itens ocultos em seus tiles reais.

**Treinadores de referência:** Youngster Jayden, Lass Sara, Hiker Orestes, Battle Girl Justine, Black Belt Yanis, Sky Trainer Jeremy, Psychic Inver. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Hyper Potion, Wacan Berry, PP Up, Max Ether, Ether, Super Repel, X Defense, Honey, Sun Stone, Moon Stone, Fire Stone, Thunder Stone, Water Stone, Leaf Stone, Shiny Stone, Dusk Stone, Dawn Stone, Everstone, Rare Candy; NPC/evento: Sitrus Berry, Colbur Berry; oculto: Poke Ball.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route18.shtml) · [Encontros](#kalos-route-18)

### Rota 19 V1 · 5129 R19

**Conexão:** Couriway ↔ Snowbelle. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/222e00ff6982d143f274771d5949e4fa0f760d4a).

**Colocar:** Encontro de rivais na ponte com derrota/repetição sem travar. Brejo/água separados da passarela; itens em bolsões de terreno.

**Treinadores de referência:** Hex Maniac Josette, Rangers Ivy & Orrick, Swimmer F Coral, Pokémon Ranger Clementine, Pokémon Ranger Ambre, Pokémon Ranger Shinobu, Sky Trainer Sera, Fairy Tale Girl Lovelyn, Pokémon Trainer Shauna, Pokémon Trainer Tierno, Pokémon Trainer Trevor. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Max Revive, Toxic Plate, PP Up, Yache Berry, TM36, Rare Bone, HP Up; NPC/evento: HM05; oculto: Net Ball, Damp Rock, Escape Rope, Antidote, Timer Ball.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route19.shtml) · [Encontros](#kalos-route-19)

### Rota 20 V1 · 5130 R20

**Conexão:** Snowbelle ↔ Vila Pokémon. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/67bbd01a25c52fdd3de0aa10e03a1312efdd380f).

**Colocar:** Winding Woods: trilhas e saídas com orientação preservada; área de flores/grama sem cobrir a saída. Wulfric na Vila, não antecipar batalha de ginásio.

**Treinadores de referência:** Twins Nana & Nina, Poké Fan Roisin, Fairy Tale Girl Wynne, Poké Fan Corey, Hex Maniac Desdemona. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: TM53, Protein, Paralyze Heal, Kasib Berry, Antidote, Repeat Ball, Mental Herb, X Accuracy, Balm Mushroom, Tiny Mushroom; NPC/evento: Meadow Plate.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route20.shtml) · [Encontros](#kalos-route-20)

### Rota 21 V1 · 5131 R21

**Conexão:** Snowbelle ↔ Pórtico da Liga. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/baf19bec56f55b6e0d8b28e6012a6200cab6229f).

**Colocar:** Escadas, água e Strength nos ramais corretos; acessos de pórtico separados da R22. A Liga só após 8 insígnias.

**Treinadores de referência:** Ace Trainer Mireille, Ace Duo Elina & Sean, Veteran Louis, Ace Trainer Evan, Veteran Trisha. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: TM22, Insect Plate, Elixir, PP Up, Repeat Ball, Figy Berry; oculto: Guard Spec., Pearl String.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route21.shtml) · [Encontros](#kalos-route-21)

### Rota 22 V1 · 5132 R22

**Conexão:** Santalune ↔ Pórtico; ramal Câmara do Vazio. **Travessia nativa ainda não validada.** [Revisão aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/737e10ab284400cbe41c1f8e076174e4a59e2606).

**Colocar:** Lado de Santalune é visitável quando previsto, o gate da Liga fica guardado por insígnias; saída opcional com Surf/Waterfall só se a geometria e habilidades comprovarem. Não confundir fechar o Pórtico com fechar toda a R22.

**Treinadores de referência:** Rising Star Louise, Lass Elin, Rising Star Loic, Schoolboy Rabbie, Schoolgirl Mackenzie, Lass Elsa, Ace Trainer Hilde, Ace Trainer Adelbert. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Draco Plate, Tanga Berry, TM26, Elixir, Super Potion; oculto: Full Restore, Max Elixir.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/route22.shtml) · [Encontros](#kalos-route-22)

## Inventário: 37 exteriores e 64 interiores

IDs abaixo vêm da reserva/manifesto técnico e da correspondência de cenas. São **destinos candidatos**, não autorização de que já foram montados. Conferir os campos e a planta antes de operar. As fichas de Victory Road e o Portão de Coumarine exigem atenção ao alias e ao lado exato. Sem fonte para um item opcional ou NPC, não marcar como implementado.

### Outros exteriores

| # | Cena | MapID / símbolo | Colocar e testar |
|---:|---|---|---|
| 1 | [Vaniville V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/bfa0e482578593f8d9d3705f57ae60d2b8996a91) | 5002 VANIVILLE | Saída da casa e da cidade, mãe no térreo; sem spawn urbano. |
| 2 | [Aquacorde V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/15e57cfe27c496ec806ff3f9baba73105e9705aa) | 5004 AQUACORDE | Mesa dos iniciais, rivais, Pokédex, carta, balcões e ligações R01/R02. |
| 3 | [Floresta de Santalune V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/34c6ac1f3bccca0f80b79614c6df50a230119425) | 5006 FLORESTA | Shauna, capim da floresta, bolsões de itens e travessia R02/R03. |
| 4 | [Santalune V3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/cdee1e356cdfbe53f0d887d845a743309f2abfb7) | 5008 SANTALUNE | Centro/loja, patins, ginásio, saídas R03/R04/R22. |
| 5 | [Lumiose Sul V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ae9f2c90ab0812c6a3f943814de24510f4d9b431) | 5099 LUMIOSE_SUL | Portaria da R04, laboratório, saída R05; setores sem energia fechados. |
| 6 | [Camphrier V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f1fabe6fc4f4189b12f67f9eb4aa427dd7b72f8d) | 5022 CAMPHRIER | Centro, castelo, R05/R07; NPC local sem bloquear rua. |
| 7 | [Campos de Berries V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b3ff64c581b0bc9fccbcea2ec8e7f3cbd5d69e45) | 5023 CAMPOS_BERRIES | Berries, orientação, colheita renovável; encontros de árvore separados. |
| 8 | [Jardim Parfum V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/063b6d896abc59146062bca3f81953cb8f157dd5) | 5106 PARFUM_JARDIM | Furfrou, Shauna, rastros e mordomo; pesca somente na água aprovada. |
| 9 | [Ambrette V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/37b63d0055843700f7c9831cd9ec3c5251f0ac6f) | 5011 AMBRETTE | Portas de laboratório/aquário/centro, saídas R08/R09 e água se aplicável. |
| 10 | [Cyllage V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/5ec238b4679c909ee51839b3bf6a0c7f9461c4f1) | 5045 CYLLAGE | Bicicleta, ginásio, centro, acessos à R08/R10 e pesca costeira. |
| 11 | [Geosenge V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/615e63c19cf5949ca6fbefe3cbab515dd3b95931) | 5055 GEOSENGE | Cenas de Korrina/Flare; negar HQ até a história. |
| 12 | [Shalour V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/3fcb45061d4fe156cc620aabefe4f8646c9fe7bb) | 5140 SHALOUR | Centro, ginásio e trecho de surf confirmado; Torre na costa. |
| 13 | [Calçada da Torre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f9aa092c58da7647d8124cd554b28a067b0eaddc) | 5141 SHALOUR_CALCADA_TORRE | Aproximação de maré/escadas, sem amarrar spawn do mar à passarela. |
| 14 | [Terraço da Torre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/dfa10598fc17b68d0f5c73d67471213023b71ad9) | 5151 TORRE_MESTRA_TERRACO | Recompensas da Torre por fase; não repetir o evento de Mega no terraço. |
| 15 | [Rancho Baa V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/504a552c0879de96d90e692cd53d1a71660317c8) | 5133 RANCHO_BAA | Montaria Skiddo, cercas e retorno à R12; presente Lapras fora do pasto. |
| 16 | [Marina de Coumarine V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/504a552c0879de96d90e692cd53d1a71660317c8) | 5042 COUMARINE_MARINA | Entrada estação, barco/água somente se funcional; acesso à parte alta. |
| 17 | [Coumarine Alta V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/57a158a343495be1b4d4dea721c2b8b0b9bb754c) | 5037 COUMARINE_ALTA | Chegada da estação, centro e Ramos, ligação R13. |
| 18 | [Copa V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8cab6573e128eeed3970dd57f4e62f7804cd9002) | 5039 COUMARINE_COPA | Passagens elevadas e retorno da fase de Coumarine; sem spawn de chão. |
| 19 | [Lumiose Norte V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b7ee5c6fb3b184bd8373e380e911be9ed169db80) | 5097 LUMIOSE_NORTE | Acesso pós-energia, Praça/Torre, R13/R14 e cafés pertinentes. |
| 20 | [Praça Rouge V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/756143b776f2662f41833bc2a18bb0a20d84bf95) | 5098 LUMIOSE_ROUGE_ISOLADA | Ligações de praça e acesso comprovado; não usar como atalho de energia. |
| 21 | [Entrada de Laverre V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/4ab9433f91973e1ceb18ec91eb973eb911e3c24e) | 5076 LAVERRE_ENTRADA | Centro Pokémon no mapa V2 e chegada R14; transição à praça. |
| 22 | [Praça da Árvore V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a317f6efe466340b2a7238c2eed9fb03a7862613) | 5074 LAVERRE_CENTRO | Árvore/ginásio, ponto de entrada de Valerie, saída Fábrica. |
| 23 | [Pátio da Fábrica V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/05aebaf22009676c02cdec98b45d1e82d083e35f) | 5050 FABRICA_POKEBOLAS_PATIO | Portão e entrada da fábrica após fase correta; sem encontros de pátio. |
| 24 | [Dendemille V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f0960da202ce691bd7e496a33a49ecb080293838) | 5046 DENDEMILLE | Centro, Frost, R15/R17; gate de Mamoswine separado. |
| 25 | [Anistar V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/58f7b75b5fb1899df6a37cadd31dcec6a27b8fd0) | 5012 ANISTAR | Centro, ginásio, R17/R18 e evento de Olympia. |
| 26 | [Relógio Solar V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/7827ff84993c0f5c7d51b23f181d4c06f2f4bb16) | 5015 ANISTAR_RELOGIO | Sycamore/atualização no pós-jogo; não duplicar gatilho da Liga. |
| 27 | [Couriway V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/0bdbd0155885f49248f48b9bdb972a41f55f5761) | 5043 COURIWAY | Centro, cachoeiras com desnível, Sycamore e passagem R18/R19. |
| 28 | [Snowbelle V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a94e34b7f4feb69609822f271e50608ee9d31772) | 5142 SNOWBELLE | Centro, acesso Vila/R20, ginásio fechado até Wulfric voltar. |
| 29 | [Vila Pokémon V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/487b8eabbb287ed77605e2fb7584a5d4d0f1e4fc) | 5160 VILA_POKEMON | Wulfric, encontros naturais e eventos de lixeira só se suportados; caverna opcional fechada até aceite. |
| 30 | [Pórtico V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/7b8edcc61ec2f2f84749defdbb3134db84191f9d) | 5108 PORTICO_R21_R22 | Insígnias, controle explícito de R21/R22/Victory Road. |
| 31 | [Terraço Antigo V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8c63666c826ad71ba67d0c930052e77594b69735) | 5164 VITORIA_RUINAS (?) | Travessia superior/retorno com ruínas; preservar formato V2 e desnível. |
| 32 | [Mirante V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/465136e906f65beea41b14728f655322560dbcb6) | 5163 VITORIA_MIRANTE (?) | Pontas do mirante e conexão real; nenhuma queda de borda falsa. |
| 33 | [Baía Azure V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b35037bd5c95d10fee2cb1e3a06573bce4de5789) | 5018 AZURE_BAIA | Surf/pesca, itens em ilhas; acertar ligação ao estreito. |
| 34 | [Estreito Azure V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8608e36904d8b11b7638db6312db4011a54f4d78) | 5019 AZURE_ESTREITO | Separar água navegável de rocha; acesso à gruta só se montada e liberada. |
| 35 | [Praça de Kiloude V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/bc5e2a3af568187c78fa059b350788902e5ee841) | 5067 KILOUDE_PRACA | Chegada pós-Liga e acesso local, rival na fase certa. |
| 36 | [Lago Norte de Kiloude V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/88b0e989538a6658ebc833a226dd0c3f890860ac) | 5064 KILOUDE_LAGO_NORTE | Escadas e caminho do lago, sem replicar tabela de Friend Safari. |
| 37 | [Observação do Safari V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/94206b283614c3a66489ef59db6f71e17cba2282) | 5068 KILOUDE_SAFARI_OBSERVACAO | A observação não é a zona de captura; dar acesso só com Safari autorizado. |

### Interiores de campanha

| # | Cena | MapID / símbolo | Colocar e testar |
|---:|---|---|---|
| 1 | [Quarto de Vaniville V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/9249520d614bf6a613aa1ee91a733742538d7cba) | 5000 QUARTO | Spawn/nome, escada para térreo e retorno. |
| 2 | [Térreo de Vaniville V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/24860346b2fc1e28df3924f13eea801d1d9643d2) | 5001 TERREO | Mãe, carta e porta externa; escada que não desvia para a saída. |
| 3 | [Ginásio de Santalune V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/96caa17a613d880ece7744c837112c4a2177c42d) | 5010 GINASIO | Teia, treinadores, Viola e prêmio após vitória. |
| 4 | [Laboratório de Sycamore V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/58fbcdacdfa0ccadb3275eb6ec3537fe1228c8d5) | 5071 LAB_SYCAMORE | Équipe Sycamore, presente de Kanto, retorno a Lumiose. |
| 5 | [Castelo Shabboneau V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a1237576012ceb140e85c3b93a24478dcd109fe5) | 5139 SHABBONEAU | Guardião e401, diálogo e permissão R06, entrada e retorno. |
| 6 | [Caverna de Conexão V3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f0cbe243de97dec8ab7963daf205c6d919e7811b) | 5025 CAVERNA_CONEXAO | Três bocas visuais, duas saídas ativas (R07 Oeste e R08 Alta). Testar a terceira selada e sem atalho a Cyllage. Zubat e demais apenas no chão válido. |
| 7 | [Laboratório de Fósseis V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/d426be4d7b22c0cf911a7599b32e68fa348cc450) | 5070 LAB_FOSSEIS | Diálogo de eleição/reativação de fóssil; balcão com fila livre. |
| 8 | [Entrada da Caverna Cintilante V3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a643d1920ad029a6d77f3a52e6f945220e55241f) | 5036 CINTILANTE_GALERIA | Entrada estreita/proporção V3, trilha e encontros de caverna por mecanismo. |
| 9 | [Escavação da Caverna Cintilante V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ac94b85ce9bb859c9990f678e62d782cd03800d1) | 5035 CINTILANTE_ESCAVACAO | Team Flare e pesquisador, um Jaw/Sail Fossil, volta à galeria. |
| 10 | [Aquário de Ambrette V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/302f380abd543eb1fe894c8f8b8d3898c9fc54a3) | 5016 AQUARIO_AMBRETTE | Old Rod do pescador em ponto confirmado; aquário não é água pescável automaticamente. |
| 11 | [Ginásio de Cyllage V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/d5a7f409a93590b42f67f1e7ef94802339f90b4a) | 5057 GINASIO_CYLLAGE | Escalada, treinadores, Grant e recompensa; retorno sem escalar tile inválido. |
| 12 | [Galeria do Eco V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/9e65d7007ec008f5261d8a943b3c382ff18dea13) | 5137 REFLEXOS_ENTRADA | Primeiro percurso de Reflexos, pisos/treinadores pesquisados. |
| 13 | [Subsolo B1 V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8579918e75fa6c9dfbbbdf7c8a4a99cfb20b3187) | 5135 REFLEXOS_B1 | B1 com ligações de ida e volta, encontros apenas no próprio piso. |
| 14 | [Galeria Leste V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8f66160f3f0313010d35e3a7f8a68726b5c12507) | 5138 REFLEXOS_SAIDA | Galeria/saída a Shalour, preservar escadas e retorno. |
| 15 | [Sala do Conselho V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/35eb00e0fafe9a7835c2443c97fc3768f34b49ef) | 5152 TORRE_MESTRA_TERREO | Conselho Mega, rival, escolha e progressão sem repetição. |
| 16 | [Pista de Patinação V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f6c27fe61d0df94dd927e1cf96b5ea9bba15845f) | 5058 GINASIO_SHALOUR | Pista de patins, treinadores e rotas sem softlock. |
| 17 | [Arena de Korrina V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/95ac68c40a5b5cea02bbe6eb936348cb1303a31f) | 5017 ARENA_SHALOUR | Korrina e insígnia só na vitória; saída da arena. |
| 18 | [Galeria Alta da Torre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ed104b6233a82112cf71c610ec4e0303c374a5ad) | 5150 TORRE_MESTRA_SUPERIOR | Evento Mega, batalha/presente Lucario e Lucarionite conforme roteiro. |
| 19 | [Estação da Marina V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/6262423c0b1d8d2dd3142c99a241b7021f89a491) | 5041 COUMARINE_ESTACAO_MARINA | Embarque de ida e volta, chegada fora do balcão. |
| 20 | [Estação do Mirante V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/422fe2cfa62c9db6ad44d902b7b1df43a281e303) | 5040 COUMARINE_ESTACAO_ALTA | Desembarque da marina e saída alta, sem economia duplicada. |
| 21 | [Trilhas da Treliça V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/d882a2b67636396a8f6c0d77b99c7886f6ffdf59) | 5056 GINASIO_COUMARINE | Treliças, treinadores e travessia de Ramos; provar a arena correta. |
| 22 | [Portão de Coumarine V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/36175032c6ef400119ffff6a912b06b56052e275) | 5107 PORTAO_MONTANHA (?) | Bloquear/retornar conforme requisito confirmado do acesso a R13. |
| 23 | [Portaria da Usina V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/3fd1bd87a2640a08e97e3bfac9a9273566bafb0d) | 5158 USINA_ENTRADA | Bloqueio da Usina, validação do Passe e volta à R13. |
| 24 | [Ala de Acesso V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f0292624922dffb2f1cea2b3933c64c052dfc821) | 5157 USINA_CORREDOR | Flare no acesso, portas corretas de ida e volta. |
| 25 | [Galeria do Gerador V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a97e3699d76e1a806b780894ee3dc133861ce7f1) | 5159 USINA_GERADOR | Luta/corredor e geradores, sem encontro aleatório. |
| 26 | [Comando da Usina V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/7f33095e2e48546bb63eae3e15bbdc08756410fd) | 5156 USINA_COMANDO | Comando que restaura energia uma vez após a vitória. |
| 27 | [Recepção da Torre Prisma V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a039f7437a3cf058193b2c246d1c8626960d6629) | 5154 TORRE_PRISMA_ENTRADA | Recepção, quiz inacessível antes da energia. |
| 28 | [Estações do Quiz V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/6a04cf3a87d5961993f701ade62a59bdd8384ca5) | 5155 TORRE_PRISMA_QUIZ | Portas do quiz, erro recuperável, saídas antes/depois. |
| 29 | [Arena de Clemont V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/edc5cc60e384374cfc95d41e10cd743b34b0118a) | 5153 TORRE_PRISMA_ARENA | Clemont, insígnia, TM e retorno. |
| 30 | [Vestíbulo de Laverre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f7d11912cebc48eb03d71d1c31fca77b2bfa37e9) | 5077 LAVERRE_GINASIO | Vestíbulo, portais e caminhos iniciais. |
| 31 | [Ala Oeste de Laverre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/fcf6c182357262a628d35ca71f982e27f5d5f22f) | 5073 LAVERRE_ALA_OESTE | Portais oeste; revisão do pareamento e carga. |
| 32 | [Ala Leste de Laverre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/e8aefff96af28a5f26ecc7e258990879734de9a8) | 5072 LAVERRE_ALA_LESTE | Portais leste; não confundir com Rota 14/Laverre exterior. |
| 33 | [Arena de Valerie V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/facc9b8204a5e277e6567e96788b453327737c1e) | 5078 LAVERRE_VALERIE | Valerie e prêmio após vitória, retorno aos portais. |
| 34 | [Salão de Produção V3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/eb7d88315846e7d45a73063fd9600eec62161703) | 5051 FABRICA_POKEBOLAS_PRODUCAO | Esteiras/passarelas V3, Flare, pista de retorno. |
| 35 | [Escritório da Presidência V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/4232096fb9e5710500adfdecdae3326574489c27) | 5049 FABRICA_POKEBOLAS_COMANDO | Presidente, recompensas únicas, saída depois da missão. |
| 36 | [Entrada da Caverna do Gelo V3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/98ee1bec82a89fe9244802cb381a5416ff92e8d2) | 5052 FROST_ENTRADA | Desníveis e passagens V3, retorno sem gelo implícito. |
| 37 | [Galeria Gelada V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/7cfa3858c447207e01f62f7a190d5cfab973e0f0) | 5053 FROST_GELO | Piso de gelo, colisão e retomada em erro; seleção de pools do andar. |
| 38 | [Refúgio do Abomasnow V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ff0c0bec4cf28b752b7d512ef601446a073ce57d) | 5054 FROST_REFUGIO | Flare, Abomasnow, Abomasite e desbloqueio de Mamoswine. |
| 39 | [Observatório de Anistar V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/79281a50e52e3b708a46808d698cc8213520373b) | 5013 ANISTAR_GINASIO | Chegada/degraus e puzzle astral de acesso. |
| 40 | [Câmara Astral V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b76e464d7f4224d7f6a9d12cef857650ecf8193f) | 5014 ANISTAR_OLYMPIA | Olympia e Calm Mind, saída após vitória. |
| 41 | [Café Lysandre V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/2c40a87a421ac4b6c78e47f0b95271c8296efb30) | 5021 CAFE_LYSANDRE | Acesso secreto mediante capítulo correto; café não vira ponto de encontro selvagem. |
| 42 | [Recepção dos Laboratórios V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/821da253cb91754157d715a1bd1608d847f2c130) | 5105 LYSANDRE_RECEPCAO | Entrada de laboratório, guardas e retorno seguro. |
| 43 | [Distribuição B1 V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/6c81f9b371d3d855e41c88024744738b5d880c21) | 5102 LYSANDRE_B1 | Distribuição B1 V2, elevador/alas, colisão e entradas. |
| 44 | [Ala Leste dos Laboratórios V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/84744ff275045f6e8844e9585ed11f8449b916fc) | 5100 LYSANDRE_ALA_LESTE | Equipe cientista e retorno da ala leste, recompensas ancoradas. |
| 45 | [Ala Oeste dos Laboratórios V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/0a811c690d7b66eaa8ebca2e50248dcc8b334a5f) | 5101 LYSANDRE_ALA_OESTE | Equipe cientista e retorno da ala oeste, sem duplicar chave. |
| 46 | [Segundo Subsolo V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/c90ae07efa2220e70875dd3244e7f65cd5248b67) | 5103 LYSANDRE_B2 | B2: cena/cientistas e elevador com saídas provadas. |
| 47 | [Terceiro Subsolo V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b121da85400976f0708d9300b614c2f8eba60b1e) | 5104 LYSANDRE_B3 | B3: painel/combate, manter escolha e narrativa rastreadas. |
| 48 | [Portaria Subterrânea V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/a523b8a59a20098e1df59c4990ccbc72686e0880) | 5061 HQ_FLARE_ENTRADA | Portaria subterrânea com gate, aproximação e retorno. |
| 49 | [Perímetro Interno V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/5354e0900c1235386b7e90d1b49d47597a4a13db) | 5062 HQ_FLARE_PERIMETRO | Lendário/confrontos e persistência da escolha X/Y; não abrir pós-Liga cedo. |
| 50 | [Saída de Serviço V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f44c70a1a34cc84189776ab2274430fa7b1c5cbc) | 5063 HQ_FLARE_SAIDA_SERVICO | Saída de serviço sem virar atalho para a entrada antes da hora. |
| 51 | [Ginásio das Plataformas V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/8d644b8c987d20fd7ea1d7f957fec17fbbbcefb5) | 5145 SNOWBELLE_GINASIO | Plataformas e estados antes/depois de Wulfric. |
| 52 | [Ala Oeste de Snowbelle V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/279aa40c5dc26978913aa444d4f8006620d7476e) | 5144 SNOWBELLE_ALA_OESTE | Ala oeste e estado da plataforma de retorno. |
| 53 | [Ala Leste de Snowbelle V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ab413b67d0f4a99f23e33776884178c4d6a72d79) | 5143 SNOWBELLE_ALA_LESTE | Ala leste e estado da plataforma de retorno. |
| 54 | [Arena de Wulfric V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f3ac49589bbe958e9e47c14b5fadf202cd05419a) | 5146 SNOWBELLE_WULFRIC | Wulfric, prêmio após vitória e saída recuperável. |
| 55 | [Galeria dos Ecos V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/3d46dfc26c3e8af6d6a6e757719eee5a8f6526e9) | 5161 VITORIA_ENTRADA (?) | Transição/galeria de Victory Road, rival se mapa autêntico e retorno comprovado. |
| 56 | [Galeria Alta da Victory Road V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/55a022abb357a54004f33a7edd657224b4029a8b) | 5162 VITORIA_GALERIA_ALTA | Galeria alta, escadas/degraus, conexão ao topo e pools corretos. |
| 57 | [Recepção da Liga V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/7f88011d45bcbe39ac4c48a392590fdb47d6ac75) | 5086 LIGA_KALOS_VESTIBULO | Recepção e Elite, portas sem resgate de progresso inválido. |
| 58 | [Câmara das Brasas V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ce3dc98f8be2bd55976f92333b843f6597a208aa) | 5083 LIGA_KALOS_MALVA | Malva: sela a luta, vitória registrada, retorno à Liga. |
| 59 | [Câmara da Forja V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/11399bef45b677db1667085d62a9064309873aaf) | 5087 LIGA_KALOS_WIKSTROM | Wikstrom: vitória única e retorno à Liga. |
| 60 | [Câmara dos Dragões V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/d11a4eb62c1d8c8ce30cf0564694a09242baaeac) | 5081 LIGA_KALOS_DRASNA | Drasna: vitória única e retorno à Liga. |
| 61 | [Câmara das Marés V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/895ddeadac5d3681e69df662b1b5ac68fd955b25) | 5085 LIGA_KALOS_SIEBOLD | Siebold: vitória única e retorno à Liga. |
| 62 | [Arena de Diantha V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/e2ba4de97910c5e14ae5684592c0de161a2d0b22) | 5080 LIGA_KALOS_DIANTHA | Diantha apenas após as quatro vitórias. |
| 63 | [Hall da Fama V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/c9d6dbff7fe91e8c7886cd930bf1707cff7a7805) | 5082 LIGA_KALOS_HALL | Hall após Diantha, persistir ficha da equipe e estado pós-Liga. |
| 64 | [Pátio Cerimonial de AZ V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/78160b1f5e3eeba4d599d785ff8c9d6fd4586e94) | 5079 LIGA_KALOS_AZ | AZ/cerimônia, retorno ao mundo sem refazer a Liga. |

**Caverna de Conexão V3 (5025):** a [geometria aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/f0cbe243de97dec8ab7963daf205c6d919e7811b/qa/mapid_lab/kalos_connecting_cave_v3_approved.py) garante o portão leste em (28,8) com pouso em (27,8), e o oeste em (0,12) com pouso em (1,12). A terceira boca é visual; células (21,8), (22,8) e (23,8) permanecem fechadas. Não ligar a Cyllage pela caverna: Alta vai até Ambrette; Baixa segue do Aquário a Cyllage, sem warp direto Alta↔Baixa. Não copiar coordenadas de mapas antigos para o redraw sem confirmar a planta do lado receptor. Manter o cientista em (14,12) fora do corredor de teste e não confundir a prova de geometria com teste nativo.

## Itens e treinadores: pontos especiais de exploração

Cidades, dojos e prêmios de campanha são tratados no roteiro, no inventário e nos guias de capítulo. Estes complexos têm itens/treinadores adicionais: conferir o mesmo piso e se a versão aprovada incluiu o ramal. Nunca transformar uma espécie do dataset em treinador nem um presente em evento de grama.

### Santalune Forest

**Treinadores de referência:** Youngster Joey, Lass Anna, Lass Lise. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Potion, Antidote, Pinsirite, Heracronite, Poke Ball; NPC/evento: Paralyze Heal, Poke Ball.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/santaluneforest.shtml) · [Encontros](#santalune-forest)

### Connecting Cave

**Treinadores de referência:** Pokémon Breeder Mercy. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: TM40; NPC/evento: TM21.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/connectingcave.shtml) · [Encontros](#connecting-cave)

### Glittering Cave

**Treinadores de referência:** Team Flare Grunt. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Hard Stone, TM65; NPC/evento: Kangaskhanite.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/glitteringcave.shtml) · [Encontros](#glittering-cave)

### Reflection Cave

**Treinadores de referência:** Backpacker Lane, Battle Girl Hedvig, Ace Trainer Monique, Hiker Dunstan, Tourist Monami, Black Belt Igor, Psychic Franz, Tourist Haruto, Honeymooners Yuu & Ami, Ace Trainer Emil. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Moon Stone, Nest Ball, Revive; NPC/evento: Reveal Glass.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/reflectioncave.shtml) · [Encontros](#reflection-cave)

### Frost Cavern

**Treinadores de referência:** Hiker Ross, Sky Trainer Celso, Sky Trainer Era, Artist Salvador, Ace Trainer Cordelia, Ace Trainer Neil, Hiker Alain, Hiker Delmon, Brains & Brawn Eoin & Wolf, Battle Girl Kinsey, Black Belt Alonzo, Hiker Brent, Black Belt Kenji, Team Flare Grunt, Team Flare Mable, Battle Girl Gabrielle. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: TM71, Heart Scale; oculto: X Sp. Def, Escape Rope.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/frostcavern.shtml) · [Encontros](#frost-cavern)

### Azure Bay

**Treinadores de referência:** Swimmer M Kieran, Swimmer F Romy, Fisherman Ewan, Sky Trainer Indra, Swimmer F Islad, Sky Trainer Elata. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): NPC/evento: Ampharosite; exploração: Big Pearl, Splash Plate, Dive Ball, Deep Sea Tooth, Deep Sea Scale, TM81; oculto: Heart Scale.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/azurebay.shtml) · [Encontros](#azure-bay)

### Pokémon Village

**Itens de referência** (nicho/coord. a validar): NPC/evento: Chople Berry, Pretty Wing; exploração: Full Restore, Max Ether, Pixie Plate, TM29; oculto: Honey, Pretty Wing.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/pokemonvillage.shtml) · [Encontros](#pokemon-village)

### Victory Road

**Treinadores de referência:** Ace Trainer Robbie, Ace Trainer Alanza, Ace Trainer Bence, Black Belt Markus, Battle Girl Veronique, Backpacker Farid, Battle Girl Sigrid, Psychic William, Black Belt Ander, Brains & Brawn Arman & Hugo, Fairy Tale Girl Corinne, Hex Maniac Raziah, Pokémon Trainer Serena, Pokémon Trainer Calem, Pokémon Ranger Petra, Veteran Inga, Pokémon Ranger Ralf, Veteran Gerard, Artist Vincent, Ace Trainer Michele, Hiker Corwin, Veteran Timeo, Veteran Catrina, Veteran Gilles. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Dusk Ball; oculto: X Attack.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/victoryroad.shtml) · [Encontros](#kalos-victory-road)

### Parfum Palace

**Itens de referência** (nicho/coord. a validar): exploração: Amulet Coin, HM01, Super Potion, Antidote, Guard Spec.; NPC/evento: Pokeflute, TM17; oculto: X Sp. Atk, Rare Candy, Pretty Wing.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/parfumpalace.shtml) · [Encontros](#parfum-palace)

### Lost Hotel

**Treinadores de referência:** Punk Guy Sid, Punk Couple Zoya & Asa, Punk Girl Jeanne, Punk Guy Slater, Punk Guy Jaques, Punk Girl Cecile. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Smoke Ball, Iron, Dread Plate, Protector, TM95, Twisted Spoon; NPC/evento: TM56.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/losthotel.shtml) · [Encontros](#lost-hotel)

### Terminus Cave

**Treinadores de referência:** Worker Narek, Hiker Aaron, Worker Dimitri, Hiker Bergin, Battle Girl Andrea, Black Belt Gunnar, Battle Girl Hailey, Rangers Fern & Lee, Worker Yusif, Black Belt Ricardo. Conferir equipe, posição original e progressão antes de montar.

**Itens de referência** (nicho/coord. a validar): exploração: Moon Stone, X Attack, Heat Rock, Escape Rope, Soft Sand, Star Piece, Revive; oculto: Dusk Ball, Hyper Potion.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/terminuscave.shtml) · [Encontros](#terminus-cave)

### Chamber of Emptiness

**Itens de referência** (nicho/coord. a validar): exploração: Banettite, Spooky Plate.

[Referência Pokéarth](https://www.serebii.net/pokearth/kalos/chamberofemptiness.shtml) · Nenhum encontro nesta localização na extração X/Y.

## Apêndice: catálogo X/Y de encontros por habitat

Extração reprodutível: [PokéAPI, CSVs fixados](https://github.com/PokeAPI/pokeapi/tree/2bf639e5572812a67d2b94903fdcb9d095f5aeb2/data/v2/csv), região 6, versões 23 (X) e 24 (Y), cruzando locais, subáreas, método, condições, espécies e níveis. **2,940 registros brutos**, agrupados por espécie/forma, método e, quando disponíveis, condições. “X e Y” = mesmo registro nos dois jogos. Níveis indicam faixas encontradas na fonte, não pesos ou taxa pretendida para o MapID. A lista de capturas fixas/presentes é apenas a encontrada na fonte, não substitui os eventos de campanha. Não fazer a união de X e Y sem política de versão da versão unificada.

- walk: identificar o habitat real (grama, grama funda, piso de caverna ou neve, conforme o local). Flores são métodos separados. rough-terrain: só no terreno especial correspondente, não atribuir automaticamente pelo nome. old/good/super-rod: desde margem ou água comprovada conforme regra do fork. surf: só água navegável. horde/ambush/rock-smash: mecanismo próprio ou pendência. gift/static: apenas evento. Área unknown-area-* é uma etiqueta de origem; só vincular a andar após comparar subárea/relevo.
- Rota 1 não tem tabela nesta extração e não recebe encontros. R06: alocar o que consta abaixo apenas em alas de habitat aprovadas, **nunca** no corredor central seco. Pokémon fixo de uma campanha não se repete em outro mapa por conveniência.
- Café, restaurante, guarita, casa, ginásio e recepção não recebem encontro genérico. Encontros de cidade abaixo são aquáticos ou eventos e não podem acontecer em ruas. Friend Safari, grutas opcionais e termos pós-jogo abaixo não significam que esses mapas foram desenhados/ligados; se forem de fato implementados, exigem ficha própria. O Mirante de Kiloude por si só não é local de captura.


<a id="kalos-route-2"></a>
### Route 2 (kalos-route-2)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | walk | bunnelby Nv.2/3; fletchling Nv.2/3; pidgey Nv.3/4; scatterbug Nv.2/3; zigzagoon Nv.3/4 | weedle Nv.3/4 | caterpie Nv.3/4 |

<a id="kalos-route-3"></a>
### Route 3 (kalos-route-3)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | corphish Nv.25; goldeen Nv.25 | — | — |
| local | old-rod | magikarp Nv.15 | — | — |
| local | super-rod | crawdaunt Nv.35; gyarados Nv.35; seaking Nv.35 | — | — |
| local | surf | marill Nv.25/27; masquerain Nv.25/26/27 | — | — |
| local | walk | azurill Nv.5; bidoof Nv.3/4; bunnelby Nv.3/4; burmy Nv.5; dunsparce Nv.5; fletchling Nv.3/5; pidgey Nv.4; pikachu Nv.4/5 | — | — |

<a id="kalos-route-4"></a>
### Route 4 (kalos-route-4)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | red-flowers | budew Nv.8; combee Nv.8; flabebe Nv.6/7/8; ledyba Nv.6/7/8; ralts Nv.8; skitty Nv.8 | — | — |
| local | yellow-flowers | budew Nv.8; combee Nv.6/7/8; flabebe Nv.6/7/8; ledyba Nv.8; ralts Nv.8; skitty Nv.8 | — | — |

<a id="kalos-route-5"></a>
### Route 5 (kalos-route-5)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | gulpin Nv.5; minun Nv.6; plusle Nv.6; scraggy Nv.5 | — | — |
| local | purple-flowers | abra Nv.10; bunnelby Nv.10; doduo Nv.10; furfrou Nv.10; gulpin Nv.10; pancham Nv.8/9; skiddo Nv.8/9/10 | plusle Nv.9/10 | minun Nv.9/10 |
| local | walk | abra Nv.10; bunnelby Nv.8/9/10; doduo Nv.10; furfrou Nv.8/9; gulpin Nv.10; pancham Nv.10; skiddo Nv.10 | plusle Nv.9/10 | minun Nv.9/10 |

<a id="kalos-route-6"></a>
### Route 6 (kalos-route-6)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | rough-terrain | espurr Nv.11/12; honedge Nv.11/12; kecleon Nv.11/12; nincada Nv.12; oddish Nv.10/11/12; sentret Nv.10/11 | — | — |
| local | rustling-bush-ambush | audino Nv.10–12; venipede Nv.10–12 | — | — |

<a id="kalos-route-7"></a>
### Route 7 (kalos-route-7)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | hoppip Nv.7; psyduck Nv.7; roselia Nv.8 | — | — |
| local | purple-flowers | croagunk Nv.14; ducklett Nv.14; flabebe Nv.12/13/14; illumise Nv.13; roselia Nv.14; smeargle Nv.14; volbeat Nv.13 | swirlix Nv.14 | spritzee Nv.14 |
| local | static | snorlax Nv.15 | — | — |
| local | walk | croagunk Nv.12/13/14; ducklett Nv.14; flabebe Nv.13/14; illumise Nv.13; roselia Nv.14; smeargle Nv.14; volbeat Nv.13 | swirlix Nv.14 | spritzee Nv.14 |
| local | yellow-flowers | croagunk Nv.14; ducklett Nv.14; flabebe Nv.12/13/14; illumise Nv.13; roselia Nv.14; smeargle Nv.14; volbeat Nv.13 | swirlix Nv.14 | spritzee Nv.14 |

<a id="kalos-route-8"></a>
### Route 8 (kalos-route-8)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | — | clauncher Nv.25; staryu Nv.25 | shellder Nv.25; skrelp Nv.25 |
| local | horde | seviper Nv.8; taillow Nv.7; wingull Nv.7; zangoose Nv.8 | — | — |
| local | old-rod | luvdisc Nv.15 | — | — |
| local | rock-smash | — | binacle Nv.18/20; dwebble Nv.18/19/20 | binacle Nv.13/15; dwebble Nv.13/14/15 |
| local | super-rod | qwilfish Nv.35 | clawitzer Nv.35; starmie Nv.35 | cloyster Nv.35; dragalge Nv.35 |
| local | surf | tentacool Nv.25/26/27; wailmer Nv.25/27 | — | — |
| local | walk | absol Nv.15; bagon Nv.14/15; drifloon Nv.13/14/15; inkay Nv.14/15; mienfoo Nv.15; spoink Nv.13/14 | zangoose Nv.14 | seviper Nv.14 |
| local | yellow-flowers | absol Nv.13/14; bagon Nv.14/15; drifloon Nv.15; inkay Nv.14/15; mienfoo Nv.13/14/15; spoink Nv.15 | zangoose Nv.14 | seviper Nv.14 |

<a id="kalos-route-9"></a>
### Route 9 (kalos-route-9)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | rough-terrain | helioptile Nv.15/16/17; hippopotas Nv.15/16/17; sandile Nv.15/16/17 | — | — |

<a id="kalos-route-10"></a>
### Route 10 (kalos-route-10)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | nosepass Nv.10; yanma Nv.10 | houndour Nv.11 | electrike Nv.11 |
| local | walk | eevee Nv.21; emolga Nv.19/20; golett Nv.19/20/21; hawlucha Nv.19/20; sigilyph Nv.19/20; snubbull Nv.21 | houndour Nv.21 | electrike Nv.21 |
| local | yellow-flowers | eevee Nv.19/20; emolga Nv.19/20; golett Nv.21; hawlucha Nv.21; sigilyph Nv.21; snubbull Nv.19/20/21 | houndour Nv.19/20 | electrike Nv.19/20 |

<a id="kalos-route-11"></a>
### Route 11 (kalos-route-11)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | nidoran-f Nv.11; nidoran-m Nv.11; starly Nv.12; stunky Nv.11 | — | — |
| local | walk | chingling Nv.21; dedenne Nv.21/22; hariyama Nv.22/23; nidorina Nv.21; nidorino Nv.21; staravia Nv.22/23; stunky Nv.21 | sawk Nv.22/23 | throh Nv.22/23 |

<a id="kalos-route-12"></a>
### Route 12 (kalos-route-12)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | gift | lapras Nv.30 | — | — |
| local | good-rod | clamperl Nv.25; remoraid Nv.25 | — | — |
| local | horde | mareep Nv.13; miltank Nv.14; tauros Nv.14; wingull Nv.13 | — | — |
| local | old-rod | luvdisc Nv.15 | — | — |
| local | rock-smash | binacle Nv.23/25; dwebble Nv.23/24/25 | — | — |
| local | super-rod | corsola Nv.35; octillery Nv.35 | huntail Nv.35 | gorebyss Nv.35 |
| local | surf | lapras Nv.27; mantyke Nv.27; tentacool Nv.25/26/27 | — | — |
| local | walk | chatot Nv.23/24/25; exeggcute Nv.24; miltank Nv.25; pachirisu Nv.23/24; slowpoke Nv.23/24/25; tauros Nv.25 | pinsir Nv.25 | heracross Nv.25 |
| local | yellow-flowers | chatot Nv.27; exeggcute Nv.26; miltank Nv.25/26/27; pachirisu Nv.25/26; slowpoke Nv.27; tauros Nv.25/26/27 | pinsir Nv.27 | heracross Nv.27 |

<a id="kalos-route-13"></a>
### Route 13 (kalos-route-13)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | ground-ambush | dugtrio Nv.26–28; gible Nv.26–28; trapinch Nv.26–28 | — | — |
| local | rock-smash | graveler Nv.26/27/28; slugma Nv.26/28 | — | — |
| local | rough-terrain | dugtrio Nv.26/27/28; gible Nv.26/27/28; trapinch Nv.26/27/28 | — | — |

<a id="kalos-route-14"></a>
### Route 14 (kalos-route-14)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | barboach Nv.25/35; poliwhirl Nv.35 | — | — |
| local | horde | bellsprout Nv.16; ekans Nv.17; skorupi Nv.16 | — | — |
| local | old-rod | poliwag Nv.15 | — | — |
| local | rough-terrain | carnivine Nv.31/32; goomy Nv.31/32; haunter Nv.31; karrablast Nv.30; quagsire Nv.30/31/32; shelmet Nv.30; stunfisk Nv.31/32 | — | — |
| local | super-rod | poliwhirl Nv.35; whiscash Nv.35 | — | — |
| local | surf | goomy Nv.31; quagsire Nv.30; stunfisk Nv.30/31/32 | — | — |
| local | walk | carnivine Nv.30/31/32; goomy Nv.30; haunter Nv.31; karrablast Nv.30; quagsire Nv.30; shelmet Nv.30; skorupi Nv.30/31; weepinbell Nv.31/32 | — | — |

<a id="kalos-route-15"></a>
### Route 15 (kalos-route-15)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | poliwhirl Nv.25 | basculin-blue-striped Nv.25 | basculin-red-striped Nv.25 |
| local | horde | foongus Nv.18; klefki Nv.19; murkrow Nv.18 | — | — |
| local | old-rod | poliwag Nv.15 | — | — |
| local | red-flowers | foongus Nv.34/35; klefki Nv.34/35/36; pawniard Nv.34/35; skorupi Nv.36; watchog Nv.34/35/36 | mightyena Nv.36 | liepard Nv.36 |
| local | super-rod | poliwhirl Nv.35 | basculin-red-striped Nv.35 | basculin-blue-striped Nv.35 |
| local | surf | floatzel Nv.34/36; lombre Nv.34/35/36 | — | — |
| local | walk | foongus Nv.34/35; klefki Nv.34/35/36; pawniard Nv.36; skorupi Nv.34/35; watchog Nv.36 | mightyena Nv.34/35/36 | liepard Nv.34/35/36 |

<a id="kalos-route-16"></a>
### Route 16 (kalos-route-16)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | poliwhirl Nv.25 | basculin-blue-striped Nv.25 | basculin-red-striped Nv.25 |
| local | horde | foongus Nv.18; klefki Nv.19; murkrow Nv.18 | — | — |
| local | old-rod | poliwag Nv.15 | — | — |
| local | rough-terrain | foongus Nv.34/36; klefki Nv.34/35; phantump Nv.35; pumpkaboo-average Nv.34/35; pumpkaboo-large Nv.36; pumpkaboo-small Nv.35/36; pumpkaboo-super Nv.36 | — | — |
| local | super-rod | poliwhirl Nv.35 | basculin-red-striped Nv.35 | basculin-blue-striped Nv.35 |
| local | surf | floatzel Nv.34/36; lombre Nv.34/35/36 | — | — |
| local | yellow-flowers | floatzel Nv.35/36; foongus Nv.34/36; klefki Nv.34/35/36; phantump Nv.35; skorupi Nv.34/35; weepinbell Nv.35/36 | — | — |

<a id="kalos-route-17"></a>
### Route 17 (kalos-route-17)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | rough-terrain | abomasnow Nv.40; delibird Nv.38/39/40; sneasel Nv.38/39/40; snover Nv.38/39 | — | — |

<a id="kalos-route-18"></a>
### Route 18 (kalos-route-18)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | durant Nv.23; geodude Nv.23; heatmor Nv.23 | — | — |
| local | red-flowers | durant Nv.44; graveler Nv.45/46; gurdurr Nv.46; heatmor Nv.45/46; sandslash Nv.44/45; torkoal Nv.46 | lairon Nv.44/45/46 | pupitar Nv.44/45/46 |
| local | rock-smash | graveler Nv.44/45/46; shuckle Nv.44/46 | — | — |
| local | rustling-bush-ambush | durant Nv.44–46; heatmor Nv.45 | — | — |
| local | walk | durant Nv.44; graveler Nv.45/46; gurdurr Nv.44/45/46; heatmor Nv.45/46; sandslash Nv.46; torkoal Nv.44/45 | lairon Nv.46 | pupitar Nv.46 |

<a id="kalos-route-19"></a>
### Route 19 (kalos-route-19)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | barboach Nv.35; poliwhirl Nv.35 | — | — |
| local | horde | arbok Nv.25; gligar Nv.24; weepinbell Nv.24 | — | — |
| local | old-rod | poliwag Nv.25 | — | — |
| local | purple-flowers | carnivine Nv.46/48; drapion Nv.46/47/48; haunter Nv.47; karrablast Nv.47; quagsire Nv.48; shelmet Nv.47; sliggoo Nv.48; weepinbell Nv.46/47 | — | — |
| local | rough-terrain | carnivine Nv.46/48; haunter Nv.47; karrablast Nv.47; quagsire Nv.46/47/48; shelmet Nv.47; sliggoo Nv.47/48; stunfisk Nv.47/48 | — | — |
| local | super-rod | politoed Nv.50; poliwhirl Nv.45; whiscash Nv.45 | — | — |
| local | surf | quagsire Nv.46; sliggoo Nv.47/48; stunfisk Nv.46/48 | — | — |
| local | yellow-flowers | carnivine Nv.46/48; drapion Nv.48; haunter Nv.47; karrablast Nv.47; quagsire Nv.46/47/48; shelmet Nv.47; sliggoo Nv.46/47; weepinbell Nv.48 | — | — |

<a id="kalos-route-20"></a>
### Route 20 (kalos-route-20)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | foongus Nv.25; sudowoodo Nv.25; trevenant Nv.25 | — | — |
| local | red-flowers | amoonguss Nv.48/49/50; gothorita Nv.48/49/50; jigglypuff Nv.50; noctowl Nv.50; trevenant Nv.48/49; zoroark Nv.48/50 | — | — |
| local | walk | amoonguss Nv.48/49/50; gothorita Nv.50; jigglypuff Nv.48/49; noctowl Nv.48/49/50; trevenant Nv.50; zoroark Nv.48/50 | — | — |

<a id="kalos-route-21"></a>
### Route 21 (kalos-route-21)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | basculin-red-striped Nv.40; dratini Nv.40; poliwhirl Nv.40 | — | — |
| local | horde | scyther Nv.27; spinda Nv.26; swablu Nv.26 | — | — |
| local | old-rod | poliwag Nv.30 | — | — |
| local | purple-flowers | altaria Nv.50/51; floatzel Nv.50/51/52; scyther Nv.50/51/52; spinda Nv.50/52; ursaring Nv.52 | — | — |
| local | red-flowers | altaria Nv.50/51; floatzel Nv.52; scyther Nv.50/51/52; spinda Nv.50/52; ursaring Nv.50/51/52 | — | — |
| local | super-rod | basculin-red-striped Nv.50; dragonair Nv.50; poliwhirl Nv.50 | — | — |
| local | surf | floatzel Nv.50/52; lombre Nv.50/51/52 | — | — |

<a id="kalos-route-22"></a>
### Route 22 (kalos-route-22)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | carvanha Nv.25; goldeen Nv.25 | — | — |
| local | old-rod | magikarp Nv.15 | — | — |
| local | super-rod | gyarados Nv.35; seaking Nv.35; sharpedo Nv.35 | — | — |
| local | surf | azumarill Nv.25/27; psyduck Nv.25/26/27 | — | — |
| local | walk | azurill Nv.6/7; bidoof Nv.6; bunnelby Nv.5/6; dunsparce Nv.7; farfetchd Nv.7; litleo Nv.5/6; psyduck Nv.6; riolu Nv.6/7 | — | — |
| local | yellow-flowers | azumarill Nv.25/26; bibarel Nv.26/27; diggersby Nv.27; dunsparce Nv.26; farfetchd Nv.26; litleo Nv.25; psyduck Nv.25/26; riolu Nv.25/26 | — | — |

<a id="ambrette-town"></a>
### Ambrette Town (ambrette-town)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | horsea Nv.25 | clauncher Nv.25 | skrelp Nv.25 |
| local | old-rod | luvdisc Nv.15 | — | — |
| local | rock-smash | — | binacle Nv.18/20; dwebble Nv.18/19/20 | binacle Nv.13/15; dwebble Nv.13/14/15 |
| local | super-rod | relicanth Nv.35; seadra Nv.35 | clawitzer Nv.35 | dragalge Nv.35 |
| local | surf | tentacool Nv.25/26/27; wailmer Nv.25/27 | — | — |

<a id="aquacorde-town"></a>
### Aquacorde Town (aquacorde-town)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | gift | chespin Nv.5; fennekin Nv.5; froakie Nv.5 | — | — |

<a id="azure-bay"></a>
### Azure Bay (azure-bay)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | chinchou Nv.25; remoraid Nv.25 | — | — |
| local | horde | exeggcute Nv.14; slowpoke Nv.13; wingull Nv.13 | — | — |
| local | old-rod | luvdisc Nv.15 | — | — |
| local | rock-smash | binacle Nv.23/25; dwebble Nv.23/24/25 | — | — |
| local | super-rod | alomomola Nv.35; lanturn Nv.35; octillery Nv.35 | — | — |
| local | surf | lapras Nv.27; mantyke Nv.27; tentacool Nv.25/26/27 | — | — |
| local | walk | chatot Nv.25/26/27; exeggcute Nv.26; inkay Nv.26/27; slowpoke Nv.25/26/27 | — | — |

<a id="connecting-cave"></a>
### Connecting Cave (connecting-cave)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | horde | axew Nv.8; whismur Nv.7; zubat Nv.8 | — | — |
| local | walk | axew Nv.13/14/15; meditite Nv.13/14/15; whismur Nv.13/14/15; zubat Nv.13/14/15 | — | — |

<a id="couriway-town"></a>
### Couriway Town (couriway-town)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | poliwhirl Nv.35 | basculin-blue-striped Nv.35 | basculin-red-striped Nv.35 |
| local | old-rod | poliwag Nv.25 | — | — |
| local | super-rod | poliwhirl Nv.45 | basculin-red-striped Nv.45 | basculin-blue-striped Nv.45 |
| local | surf | floatzel Nv.44/46; lombre Nv.44/45/46 | — | — |

<a id="cyllage-city"></a>
### Cyllage City (cyllage-city)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | horsea Nv.25 | clauncher Nv.25 | skrelp Nv.25 |
| local | old-rod | luvdisc Nv.15 | — | — |
| local | rock-smash | dwebble Nv.15 | dwebble Nv.17; onix Nv.15/16/17 | binacle Nv.13/15; dwebble Nv.13/14 |
| local | super-rod | relicanth Nv.35; seadra Nv.35 | clawitzer Nv.35 | dragalge Nv.35 |
| local | surf | tentacool Nv.25/26/27; wailmer Nv.25/27 | — | — |

<a id="friend-safari"></a>
### Friend Safari (friend-safari)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| bug | walk | beautifly Nv.30 (friend-safari-slot-2); butterfree Nv.30 (friend-safari-slot-1); combee Nv.30 (friend-safari-slot-1); heracross Nv.30 (friend-safari-slot-3); illumise Nv.30 (friend-safari-slot-2); ledyba Nv.30 (friend-safari-slot-1); masquerain Nv.30 (friend-safari-slot-2); paras Nv.30 (friend-safari-slot-1); pinsir Nv.30 (friend-safari-slot-3); venomoth Nv.30 (friend-safari-slot-3); vivillon Nv.30 (friend-safari-slot-3); volbeat Nv.30 (friend-safari-slot-2) | — | — |
| dark | walk | absol Nv.30 (friend-safari-slot-3); cacturne Nv.30 (friend-safari-slot-2); crawdaunt Nv.30 (friend-safari-slot-2); inkay Nv.30 (friend-safari-slot-3); liepard Nv.30 (friend-safari-slot-3); mightyena Nv.30 (friend-safari-slot-1); nuzleaf Nv.30 (friend-safari-slot-1); pawniard Nv.30 (friend-safari-slot-1); sableye Nv.30 (friend-safari-slot-3); sandile Nv.30 (friend-safari-slot-2); sneasel Nv.30 (friend-safari-slot-2); vullaby Nv.30 (friend-safari-slot-1) | — | — |
| dragon | walk | dragonair Nv.30 (friend-safari-slot-2); druddigon Nv.30 (friend-safari-slot-3); fraxure Nv.30 (friend-safari-slot-1); gabite Nv.30 (friend-safari-slot-1); noibat Nv.30 (friend-safari-slot-2); shelgon Nv.30 (friend-safari-slot-2); sliggoo Nv.30 (friend-safari-slot-3) | — | — |
| electric | walk | dedenne Nv.30 (friend-safari-slot-1); electabuzz Nv.30 (friend-safari-slot-2); electrode Nv.30 (friend-safari-slot-1); emolga Nv.30 (friend-safari-slot-1); galvantula Nv.30 (friend-safari-slot-3); helioptile Nv.30 (friend-safari-slot-2); luxio Nv.30 (friend-safari-slot-3); manectric Nv.30 (friend-safari-slot-3); pachirisu Nv.30 (friend-safari-slot-1); pikachu Nv.30 (friend-safari-slot-2); stunfisk Nv.30 (friend-safari-slot-2); zebstrika Nv.30 (friend-safari-slot-3) | — | — |
| fairy | walk | clefairy Nv.30 (friend-safari-slot-3); dedenne Nv.30 (friend-safari-slot-1); floette Nv.30 (friend-safari-slot-3); jigglypuff Nv.30 (friend-safari-slot-2); kirlia Nv.30 (friend-safari-slot-1); mawile Nv.30 (friend-safari-slot-2); snubbull Nv.30 (friend-safari-slot-1); spritzee Nv.30 (friend-safari-slot-2); swirlix Nv.30 (friend-safari-slot-2); togepi Nv.30 (friend-safari-slot-1) | — | — |
| fighting | walk | breloom Nv.30 (friend-safari-slot-3); hariyama Nv.30 (friend-safari-slot-3); machoke Nv.30 (friend-safari-slot-1); mankey Nv.30 (friend-safari-slot-1); meditite Nv.30 (friend-safari-slot-1); mienfoo Nv.30 (friend-safari-slot-1); pancham Nv.30 (friend-safari-slot-2); riolu Nv.30 (friend-safari-slot-3); sawk Nv.30 (friend-safari-slot-2); throh Nv.30 (friend-safari-slot-2); tyrogue Nv.30 (friend-safari-slot-3) | — | — |
| fire | walk | braixen Nv.30 (friend-safari-slot-3); charmeleon Nv.30 (friend-safari-slot-2); fletchinder Nv.30 (friend-safari-slot-3); growlithe Nv.30 (friend-safari-slot-1); larvesta Nv.30 (friend-safari-slot-2); magmar Nv.30 (friend-safari-slot-1); ninetales Nv.30 (friend-safari-slot-3); pansear Nv.30 (friend-safari-slot-1); ponyta Nv.30 (friend-safari-slot-1); pyroar-male Nv.30 (friend-safari-slot-2); slugma Nv.30 (friend-safari-slot-2) | — | — |
| flying | walk | doduo Nv.30 (friend-safari-slot-1); farfetchd Nv.30 (friend-safari-slot-1); fletchinder Nv.30 (friend-safari-slot-3); hawlucha Nv.30 (friend-safari-slot-3); hoothoot Nv.30 (friend-safari-slot-2); pidgey Nv.30 (friend-safari-slot-1); rufflet Nv.30 (friend-safari-slot-3); spearow Nv.30 (friend-safari-slot-1); swanna Nv.30 (friend-safari-slot-2); tranquill Nv.30 (friend-safari-slot-2); tropius Nv.30 (friend-safari-slot-3); woobat Nv.30 (friend-safari-slot-2) | — | — |
| ghost | walk | drifblim Nv.30 (friend-safari-slot-3); dusclops Nv.30 (friend-safari-slot-3); golurk Nv.30 (friend-safari-slot-3); lampent Nv.30 (friend-safari-slot-1); phantump Nv.30 (friend-safari-slot-2); pumpkaboo-average Nv.30 (friend-safari-slot-2); shuppet Nv.30 (friend-safari-slot-1); spiritomb Nv.30 (friend-safari-slot-3) | — | — |
| grass | walk | gogoat Nv.30 (friend-safari-slot-3); ivysaur Nv.30 (friend-safari-slot-2); maractus Nv.30 (friend-safari-slot-3); oddish Nv.30 (friend-safari-slot-1); pansage Nv.30 (friend-safari-slot-1); petilil Nv.30 (friend-safari-slot-2); quilladin Nv.30 (friend-safari-slot-3); sawsbuck Nv.30 (friend-safari-slot-2); sunkern Nv.30 (friend-safari-slot-1); swadloon Nv.30 (friend-safari-slot-2); tangela Nv.30 (friend-safari-slot-1) | — | — |
| ground | walk | camerupt Nv.30 (friend-safari-slot-2); diggersby Nv.30 (friend-safari-slot-3); dugtrio Nv.30 (friend-safari-slot-2); gastrodon Nv.30 (friend-safari-slot-3); marowak Nv.30 (friend-safari-slot-2); nincada Nv.30 (friend-safari-slot-2); palpitoad Nv.30 (friend-safari-slot-3); phanpy Nv.30 (friend-safari-slot-1); sandshrew Nv.30 (friend-safari-slot-1); trapinch Nv.30 (friend-safari-slot-1); wooper Nv.30 (friend-safari-slot-1) | — | — |
| ice | walk | beartic Nv.30 (friend-safari-slot-2); bergmite Nv.30 (friend-safari-slot-2); cloyster Nv.30 (friend-safari-slot-3); delibird Nv.30 (friend-safari-slot-1); dewgong Nv.30 (friend-safari-slot-3); lapras Nv.30 (friend-safari-slot-3); piloswine Nv.30 (friend-safari-slot-3); sneasel Nv.30 (friend-safari-slot-2); snorunt Nv.30 (friend-safari-slot-1); snover Nv.30 (friend-safari-slot-1); spheal Nv.30 (friend-safari-slot-1) | — | — |
| normal | walk | aipom Nv.30 (friend-safari-slot-1); audino Nv.30 (friend-safari-slot-2); chansey Nv.30 (friend-safari-slot-3); ditto Nv.30 (friend-safari-slot-3); dunsparce Nv.30 (friend-safari-slot-1); eevee Nv.30 (friend-safari-slot-3); kecleon Nv.30 (friend-safari-slot-2); lillipup Nv.30 (friend-safari-slot-1); loudred Nv.30 (friend-safari-slot-2); minccino Nv.30 (friend-safari-slot-2); smeargle Nv.30 (friend-safari-slot-3); teddiursa Nv.30 (friend-safari-slot-1) | — | — |
| poison | walk | ariados Nv.30 (friend-safari-slot-2); cascoon Nv.30 (friend-safari-slot-1); drapion Nv.30 (friend-safari-slot-3); garbodor Nv.30 (friend-safari-slot-2); gloom Nv.30 (friend-safari-slot-1); kakuna Nv.30 (friend-safari-slot-1); muk Nv.30 (friend-safari-slot-3); seviper Nv.30 (friend-safari-slot-1); swalot Nv.30 (friend-safari-slot-2); toxicroak Nv.30 (friend-safari-slot-3); venomoth Nv.30 (friend-safari-slot-2); whirlipede Nv.30 (friend-safari-slot-3) | — | — |
| psychic | walk | abra Nv.30 (friend-safari-slot-1); drowzee Nv.30 (friend-safari-slot-1); duosion Nv.30 (friend-safari-slot-3); espurr Nv.30 (friend-safari-slot-2); girafarig Nv.30 (friend-safari-slot-3); gothorita Nv.30 (friend-safari-slot-3); grumpig Nv.30 (friend-safari-slot-1); munna Nv.30 (friend-safari-slot-1); sigilyph Nv.30 (friend-safari-slot-2); wobbuffet Nv.30 (friend-safari-slot-2); xatu Nv.30 (friend-safari-slot-3) | — | — |
| rock | walk | barbaracle Nv.30 (friend-safari-slot-3); boldore Nv.30 (friend-safari-slot-1); corsola Nv.30 (friend-safari-slot-2); dwebble Nv.30 (friend-safari-slot-1); magcargo Nv.30 (friend-safari-slot-2); nosepass Nv.30 (friend-safari-slot-1); onix Nv.30 (friend-safari-slot-2); pupitar Nv.30 (friend-safari-slot-2); rhydon Nv.30 (friend-safari-slot-3); shuckle Nv.30 (friend-safari-slot-3) | — | — |
| steel | walk | bronzong Nv.30 (friend-safari-slot-3); excadrill Nv.30 (friend-safari-slot-3); ferroseed Nv.30 (friend-safari-slot-1); forretress Nv.30 (friend-safari-slot-2); klang Nv.30 (friend-safari-slot-2); klefki Nv.30 (friend-safari-slot-3); magneton Nv.30 (friend-safari-slot-1); mawile Nv.30 (friend-safari-slot-1); metang Nv.30 (friend-safari-slot-2); skarmory Nv.30 (friend-safari-slot-2) | — | — |
| water | walk | azumarill Nv.30 (friend-safari-slot-3); bibarel Nv.30 (friend-safari-slot-1); floatzel Nv.30 (friend-safari-slot-2); frogadier Nv.30 (friend-safari-slot-3); gyarados Nv.30 (friend-safari-slot-2); krabby Nv.30 (friend-safari-slot-1); octillery Nv.30 (friend-safari-slot-1); panpour Nv.30 (friend-safari-slot-1); poliwhirl Nv.30 (friend-safari-slot-3); quagsire Nv.30 (friend-safari-slot-2); wartortle Nv.30 (friend-safari-slot-2) | — | — |

<a id="frost-cavern"></a>
### Frost Cavern (frost-cavern)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| unknown-area-313 | good-rod | poliwhirl Nv.30 | basculin-blue-striped Nv.30 | basculin-red-striped Nv.30 |
| unknown-area-313 | horde | cubchoo Nv.20; smoochum Nv.21; vanillite Nv.20 | — | — |
| unknown-area-313 | old-rod | poliwag Nv.20 | — | — |
| unknown-area-313 | super-rod | poliwhirl Nv.40 | basculin-red-striped Nv.40 | basculin-blue-striped Nv.40 |
| unknown-area-313 | surf | floatzel Nv.38/40; poliwhirl Nv.38/39/40 | — | — |
| unknown-area-314 | horde | cubchoo Nv.20; smoochum Nv.21; vanillite Nv.20 | — | — |
| unknown-area-314 | walk | beartic Nv.39/40; bergmite Nv.39/40; cryogonal Nv.40; haunter Nv.38/39/40; jynx Nv.39/40; piloswine Nv.38/39 | — | — |
| unknown-area-315 | good-rod | poliwhirl Nv.30 | basculin-blue-striped Nv.30 | basculin-red-striped Nv.30 |
| unknown-area-315 | horde | cubchoo Nv.20; smoochum Nv.21; vanillite Nv.20 | — | — |
| unknown-area-315 | old-rod | poliwag Nv.20 | — | — |
| unknown-area-315 | super-rod | poliwhirl Nv.40 | basculin-red-striped Nv.40 | basculin-blue-striped Nv.40 |
| unknown-area-315 | surf | floatzel Nv.38/40; poliwhirl Nv.38/39/40 | — | — |
| unknown-area-315 | walk | beartic Nv.39/40; bergmite Nv.39/40; haunter Nv.38/39/40; jynx Nv.39/40; piloswine Nv.38/39 | cryogonal Nv.40 | — |
| unknown-area-316 | horde | cubchoo Nv.20; smoochum Nv.21; vanillite Nv.20 | — | — |
| unknown-area-316 | walk | beartic Nv.39/40; bergmite Nv.39/40; cryogonal Nv.40; haunter Nv.38/39/40; jynx Nv.39/40; piloswine Nv.38/39 | — | — |
| unknown-area-317 | horde | cubchoo Nv.20; smoochum Nv.21; vanillite Nv.20 | — | — |
| unknown-area-317 | walk | beartic Nv.39/40; bergmite Nv.39/40; cryogonal Nv.40; haunter Nv.38/39/40; jynx Nv.39/40; piloswine Nv.38/39 | — | — |

<a id="glittering-cave"></a>
### Glittering Cave (glittering-cave)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| unknown-area-303 | ceiling-ambush | ferroseed Nv.15–17; woobat Nv.15–17 | — | — |
| unknown-area-303 | gift | amaura Nv.20; tyrunt Nv.20 | — | — |
| unknown-area-303 | walk | cubone Nv.15/16; kangaskhan Nv.17; lunatone Nv.17; machop Nv.15/16/17; mawile Nv.15/16; onix Nv.17; rhyhorn Nv.17; solrock Nv.17 | — | — |
| unknown-area-304 | ceiling-ambush | ferroseed Nv.15–17; woobat Nv.15–17 | — | — |
| unknown-area-304 | rock-smash | dwebble Nv.15/17; onix Nv.15/16/17 | — | — |

<a id="kalos-berry-fields"></a>
### kalos-berry-fields (kalos-berry-fields)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | berry-trees | burmy Nv.14–15 (berry-tree-type-green); combee Nv.14–15 (berry-tree-type-yellow); illumise Nv.14–15 (berry-tree-type-purple); ledyba Nv.14–15 (berry-tree-type-red); spewpa Nv.14–15 (berry-tree-type-pink); volbeat Nv.14–15 (berry-tree-type-blue) | — | — |

<a id="kalos-victory-road"></a>
### Victory Road (kalos-victory-road)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| outside | good-rod | poliwhirl Nv.45 | basculin-blue-striped Nv.45 | basculin-red-striped Nv.45 |
| outside | old-rod | poliwag Nv.35 | — | — |
| outside | sky-ambush | fearow Nv.57–59; hydreigon Nv.59; skarmory Nv.57–59 | — | — |
| outside | super-rod | poliwhirl Nv.55 | basculin-red-striped Nv.55 | basculin-blue-striped Nv.55 |
| outside | surf | floatzel Nv.57/59; lombre Nv.57–59/58/59 | — | — |
| unknown-area-322 | ceiling-ambush | ariados Nv.58–59; graveler Nv.57; noibat Nv.57–59 | — | — |
| unknown-area-322 | good-rod | poliwhirl Nv.45 | basculin-blue-striped Nv.45 | basculin-red-striped Nv.45 |
| unknown-area-322 | horde | floatzel Nv.29; geodude Nv.28; lickitung Nv.30 | — | — |
| unknown-area-322 | old-rod | poliwag Nv.35 | — | — |
| unknown-area-322 | rock-smash | graveler Nv.57/58/59; shuckle Nv.57/59 | — | — |
| unknown-area-322 | super-rod | poliwhirl Nv.55 | basculin-red-striped Nv.55 | basculin-blue-striped Nv.55 |
| unknown-area-322 | surf | floatzel Nv.57/59; poliwhirl Nv.57/58/59 | — | — |
| unknown-area-322 | walk | druddigon Nv.58/59; graveler Nv.57/58; gurdurr Nv.57/58/59; haunter Nv.58; lickitung Nv.58/59; zweilous Nv.59 | — | — |
| unknown-area-324 | ceiling-ambush | ariados Nv.58–59; graveler Nv.57; noibat Nv.57–59 | — | — |
| unknown-area-324 | horde | geodude Nv.28; graveler Nv.29; lickitung Nv.30 | — | — |
| unknown-area-324 | rock-smash | graveler Nv.57/58/59; shuckle Nv.57/59 | — | — |
| unknown-area-324 | walk | druddigon Nv.58/59; graveler Nv.57/58; gurdurr Nv.57/58/59; haunter Nv.58; lickitung Nv.58/59; zweilous Nv.59 | — | — |
| unknown-area-326 | ceiling-ambush | ariados Nv.58–59; graveler Nv.57; noibat Nv.57–59 | — | — |
| unknown-area-326 | horde | geodude Nv.28; graveler Nv.29; lickitung Nv.30 | — | — |
| unknown-area-326 | walk | druddigon Nv.58/59; graveler Nv.57/58; gurdurr Nv.57/58/59; haunter Nv.58; lickitung Nv.58/59; zweilous Nv.59 | — | — |
| unknown-area-328 | ceiling-ambush | ariados Nv.58–59; graveler Nv.57; noibat Nv.57–59 | — | — |
| unknown-area-328 | good-rod | poliwhirl Nv.45 | basculin-blue-striped Nv.45 | basculin-red-striped Nv.45 |
| unknown-area-328 | horde | floatzel Nv.29; geodude Nv.28; lickitung Nv.30 | — | — |
| unknown-area-328 | old-rod | poliwag Nv.35 | — | — |
| unknown-area-328 | super-rod | poliwhirl Nv.55; poliwrath Nv.60 | basculin-red-striped Nv.55 | basculin-blue-striped Nv.55 |
| unknown-area-328 | surf | floatzel Nv.57/59; poliwhirl Nv.57/58/59 | — | — |
| unknown-area-328 | walk | druddigon Nv.58/59; graveler Nv.57/58; gurdurr Nv.57/58/59; haunter Nv.58; lickitung Nv.58/59; zweilous Nv.59 | — | — |

<a id="laverre-city"></a>
### Laverre City (laverre-city)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | poliwhirl Nv.25 | basculin-blue-striped Nv.25 | basculin-red-striped Nv.25 |
| local | old-rod | poliwag Nv.15 | — | — |
| local | super-rod | poliwhirl Nv.35 | basculin-red-striped Nv.35 | basculin-blue-striped Nv.35 |

<a id="lost-hotel"></a>
### Lost Hotel (lost-hotel)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | trash-can-ambush | garbodor Nv.36–38 (trash-can-type-daily); rotom Nv.38 (trash-can-type-tuesday); trubbish Nv.35 (trash-can-type-daily) | — | — |
| local | walk | electrode Nv.37/38; klefki Nv.36/37/38; litwick Nv.37/38; magneton Nv.37/38; pawniard Nv.36/37 | — | — |

<a id="lumiose-city"></a>
### Lumiose City (lumiose-city)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | gift | bulbasaur Nv.10; charmander Nv.10; squirtle Nv.10 | — | — |

<a id="parfum-palace"></a>
### Parfum Palace (parfum-palace)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | corphish Nv.25; goldeen Nv.25 | — | — |
| local | old-rod | magikarp Nv.15 | — | — |
| local | super-rod | crawdaunt Nv.35; gyarados Nv.35; seaking Nv.35 | — | — |

<a id="pokemon-village"></a>
### Pokémon Village (pokemon-village)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | poliwhirl Nv.40 | basculin-blue-striped Nv.40 | basculin-red-striped Nv.40 |
| local | horde | foongus Nv.25; lombre Nv.25; poliwag Nv.25 | — | — |
| local | old-rod | poliwag Nv.30 | — | — |
| local | purple-flowers | amoonguss Nv.49/50; ditto Nv.50; gothorita Nv.50; jigglypuff Nv.48/49; noctowl Nv.48/49/50; zoroark Nv.48/49/50 | — | — |
| local | super-rod | poliwhirl Nv.50 | basculin-red-striped Nv.50 | basculin-blue-striped Nv.50 |
| local | surf | lombre Nv.48/49/50; poliwhirl Nv.48/50 | — | — |
| local | trash-can-ambush | banette Nv.46–50 (trash-can-type-thursday); garbodor Nv.46–50 (trash-can-type-daily) | — | — |
| local | yellow-flowers | amoonguss Nv.49/50; ditto Nv.48/49; gothorita Nv.48/49/50; jigglypuff Nv.50; noctowl Nv.50; zoroark Nv.48/49/50 | — | — |

<a id="reflection-cave"></a>
### Reflection Cave (reflection-cave)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| unknown-area-305 | ceiling-ambush | ferroseed Nv.21–23; woobat Nv.21–23 | — | — |
| unknown-area-305 | horde | carbink Nv.11; mime-jr Nv.11; roggenrola Nv.11 | — | — |
| unknown-area-305 | walk | carbink Nv.23; chingling Nv.21/22; mr-mime Nv.22/23; roggenrola Nv.21/22; sableye Nv.22/23; solosis Nv.22/23; wobbuffet Nv.22 | — | — |
| unknown-area-306 | horde | carbink Nv.11; mime-jr Nv.11; roggenrola Nv.11 | — | — |
| unknown-area-306 | walk | carbink Nv.23; chingling Nv.21/22; mr-mime Nv.22/23; roggenrola Nv.21/22; sableye Nv.22/23; solosis Nv.22/23; wobbuffet Nv.22 | — | — |
| unknown-area-307 | horde | carbink Nv.11; mime-jr Nv.11; roggenrola Nv.11 | — | — |
| unknown-area-307 | walk | carbink Nv.23; chingling Nv.21/22; mr-mime Nv.22/23; roggenrola Nv.21/22; sableye Nv.22/23; solosis Nv.22/23; wobbuffet Nv.22 | — | — |
| unknown-area-308 | horde | carbink Nv.11; mime-jr Nv.11; roggenrola Nv.11 | — | — |
| unknown-area-308 | walk | carbink Nv.23; chingling Nv.21/22; mr-mime Nv.22/23; roggenrola Nv.21/22; sableye Nv.22/23; solosis Nv.22/23; wobbuffet Nv.22 | — | — |

<a id="roaming-kalos"></a>
### Kalos (Roaming) (roaming-kalos)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | static | articuno Nv.70 (starter-chespin); moltres Nv.70 (starter-froakie); zapdos Nv.70 (starter-fennekin) | — | — |

<a id="santalune-forest"></a>
### Santalune Forest (santalune-forest)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | walk | caterpie Nv.2; fletchling Nv.4; panpour Nv.4; pansage Nv.4; pansear Nv.4; pikachu Nv.3/4; scatterbug Nv.2/3; weedle Nv.2 | kakuna Nv.4; weedle Nv.3 | caterpie Nv.3; metapod Nv.4 |

<a id="sea-spirits-den"></a>
### Sea Spirit’s Den (sea-spirits-den)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | static | articuno Nv.70 (other-found-11-times-roaming, starter-chespin); moltres Nv.70 (other-found-11-times-roaming, starter-froakie); zapdos Nv.70 (other-found-11-times-roaming, starter-fennekin) | — | — |

<a id="shalour-city"></a>
### Shalour City (shalour-city)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | good-rod | chinchou Nv.25; remoraid Nv.25 | — | — |
| local | old-rod | luvdisc Nv.15 | — | — |
| local | super-rod | alomomola Nv.35; lanturn Nv.35; octillery Nv.35 | — | — |
| local | surf | mantyke Nv.27; tentacool Nv.25/26/27 | — | — |

<a id="team-flare-secret-hq"></a>
### Team Flare Secret HQ (team-flare-secret-hq)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | static | — | xerneas Nv.50 | yveltal Nv.50 |

<a id="terminus-cave"></a>
### Terminus Cave (terminus-cave)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| 1f | ceiling-ambush | ariados Nv.44–46; noibat Nv.44–46 | — | — |
| 1f | horde | durant Nv.23; geodude Nv.23 | aron Nv.24 | larvitar Nv.24 |
| 1f | rock-smash | graveler Nv.44/45/46; shuckle Nv.44/46 | — | — |
| 1f | walk | durant Nv.44/45/46; graveler Nv.44/45/46; sandslash Nv.45/46 | lairon Nv.45/46 | pupitar Nv.45/46 |
| b1f-left | ceiling-ambush | ariados Nv.44–46; noibat Nv.44–46 | — | — |
| b1f-left | horde | durant Nv.23; geodude Nv.23 | aron Nv.24 | larvitar Nv.24 |
| b1f-left | rock-smash | graveler Nv.44/45/46; shuckle Nv.44/46 | — | — |
| b1f-left | walk | durant Nv.44/45/46; graveler Nv.44/45/46; sandslash Nv.45/46 | lairon Nv.45/46 | pupitar Nv.45/46 |
| b1f-right | ceiling-ambush | ariados Nv.44–46; noibat Nv.44–46 | — | — |
| b1f-right | horde | durant Nv.23; geodude Nv.23 | aron Nv.24 | larvitar Nv.24 |
| b1f-right | rock-smash | graveler Nv.44/45/46; shuckle Nv.44/46 | — | — |
| b1f-right | walk | durant Nv.44/45/46; graveler Nv.44/45/46; sandslash Nv.45/46 | lairon Nv.45/46 | pupitar Nv.45/46 |
| b2f | ceiling-ambush | ariados Nv.44–46; noibat Nv.44–46 | — | — |
| b2f | horde | durant Nv.23; geodude Nv.23 | aron Nv.24 | larvitar Nv.24 |
| b2f | walk | durant Nv.44/45/46; graveler Nv.44/45/46; sandslash Nv.45/46 | lairon Nv.45/46 | pupitar Nv.45/46 |
| zygardes-chamber | ceiling-ambush | ariados Nv.44–46; noibat Nv.44–46 | — | — |
| zygardes-chamber | horde | durant Nv.23; geodude Nv.23 | aron Nv.24 | larvitar Nv.24 |
| zygardes-chamber | static | zygarde-50 Nv.70 (story-progress-hall-of-fame) | — | — |
| zygardes-chamber | walk | durant Nv.44/45/46; graveler Nv.44/45/46; sandslash Nv.45/46 | lairon Nv.45/46 | pupitar Nv.45/46 |

<a id="tower-of-mastery"></a>
### Tower of Mastery (tower-of-mastery)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | gift | lucario Nv.32 | — | — |

<a id="unknown-dungeon"></a>
### Unknown Dungeon (unknown-dungeon)
| Área | Método | X e Y | Exclusivo X* | Exclusivo Y* |
|---|---|---|---|---|
| local | static | mewtwo Nv.70 (story-progress-hall-of-fame) | — | — |

\* “Exclusivo” na tabela é o **registro de área/método/nível/condição** da coluna, não afirma que a espécie inteira só existe naquela edição.

## Critério final de aceite
- [ ] 123 cenas reconciliadas: cada uma montada com prova ou exceção explícita; sem tile, shape ou fachada trocados sem validação visual.
- [ ] Transferências bidirecionais, episódios de bloqueio, derrota/volta e partes de rotas no motor em candidatos identificados. Contagem de rotas a partir dos logs, não do número de execuções.
- [ ] Cada NPC, item e pool de encontro com posição/área/método aprovados e validação real. NPC de região e Novo Jogo sem elementos de teste.
- [ ] Liga completa, pós-jogo e ambos os lendários conforme regras; sem duplicações ao salvar/reabrir. Onde faltar conteúdo opcional, mostrar como pendente e fechar acesso.
- [ ] Instalador principal Windows monta/atualiza com as demais regiões, reusa downloads, não altera save real e não embarca script/provedor de QA. Só após esse aceite abrir a frente Android.

## Fontes e lacunas
- [Arquivo visual e índices técnicos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/afba0a498a201e47988aae85801aac0c7731a019): revisão e recortes da obra aprovada. O inventário nesta ficha usa os MapIDs reservados do projeto como ponto de partida.
- [PokéAPI CSVs na revisão fixada](https://github.com/PokeAPI/pokeapi/tree/2bf639e5572812a67d2b94903fdcb9d095f5aeb2/data/v2/csv) para dados estruturados de encontros X/Y; [Pokéarth Kalos](https://www.serebii.net/pokearth/kalos/) para nomes de itens/treinadores e checagem de campo; [índice de roteiro X/Y](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_X_and_Y) para conferir sequência de enredo e capítulos. São referências do original; as propostas de posição são do MapID, não dados de coordenada do jogo original.
- Antes de fechar um lote: obter captura comparável/grade e colocação real, equipe por treinador, quantidades e pesos de encontro por método, conferir as opções de X/Y e regras da versão unificada. Preservar alternativas das quais não há prova como pendentes, nunca preencher por aproximação silenciosa.

