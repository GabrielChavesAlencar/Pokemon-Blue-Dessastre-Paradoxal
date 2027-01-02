# MapID — balanço regional de desenvolvimento (02/01/2027)

Esta revisão atualiza o portal, não o jogo. Corte dos registros de desenvolvimento: 01/01/2027. O site anteriormente apontava para a revisão [29/12](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/3ad92def5147fb139beddd9ad16512b1157ef526); seu conteúdo de fonte está no [snapshot de 29/12](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/c9c278f08dd6071e8a0b4402564515cb645d75ac/qa/mapid_lab/source_20261229/README.md). A main depois disso apenas sincronizou o histórico. Os resultados de desenvolvimento abaixo foram registrados nas sessões locais de integração e testes de 23/12–01/01. Não são novas execuções de CI no Game.exe. Os arquivos detalhados das instalações locais não estão no GitHub; a conferência remota não pode reconstruir integralmente as versões atuais de todos os catálogos, as tabelas por espécie ou todas as coordenadas. A seção de Paldea a seguir complementa o catálogo com equipes-base efetivamente publicadas.

**Critério:** programação, integração local, abertura do aparelho, verificação de motor em cópia descartável, jornada natural e release pública são estados distintos. Um mapa carregado não é necessariamente percorrido. Nenhum instalador, ativo de áudio, arte, save ou dado pessoal é publicado nesta revisão. A validação do portal testa a apresentação dos dados, não o jogo.

## Mudanças de recorte

- Galar: o relatório do dia 29 tinha 916/1.212 tabelas integradas localmente (908 na fonte publicada). Em 30/12 o escopo passou a 1.182, excluindo 30 tabelas de novas árvores de berries, preservando aquelas já existentes. 1.180/1.182 ativas (99,83%), duas retidas em Slumbering Weald e dois encontros fixos à parte. Mantém-se o denominador anterior como informação histórica; não são etapas de campanha. 98/99 tocas de Max Raid (98,99%) e sete comerciantes; uma toca de East Lake Axewell retida por acesso.
- Paldea: 2.264 → 2.271 de 2.914 pontos (+7; 77,93%). 600 retidos, 43 outras disposições. 273/273 treinadores do lote 5 instalados, 56/273 distintos confirmados em testes históricos registrados no aparelho até 25/12 (20,5%; 217 sem esse aceite); não inclui um novo teste natural na versão atual.
- Alola: 10 etapas de roteiro AL00–AL09 permanecem como matriz histórica. O plano local trabalha com 74 áreas: 46 completas, 26 parciais, 2 retidas (62,16%). 104 áreas de arte aprovada, 119 mapas e 1.212 eventos do pacote CP125 não são a mesma unidade. R2: 114 corpos de mapas carregados, 299 conexões inspecionadas e cinco cenários de persistência. Nove mapas de Melemele acessíveis no ensaio de áudio de 31/12 são o mínimo documentado, não censo integral.
- Unova: 32 fases U01–U32 permanecem como matriz histórica. A entrega local de 46 mapas do escopo aprovado atingiu 46/46 e foi instalada em Windows e Android em 31/12. As seis áreas sem arte aprovada permanecem excluídas. A barra nova mede o lote, não toda a região nem as 32 fases. Conserva-se o mínimo comprovado de sete mapas do piloto, sem somar automaticamente 46 ao censo de mapas jogáveis.
- Carregamento Android: comparação física de abertura até menu em 01/01, 245,656 s → 101,266 s (redução de 58,78%). Após Alola R2, primeira abertura 1m55 e segunda 1m40. Não são medidas de Continue ou FPS.

## Regiões

### Decades

Campanha-base preservada. O avanço das demais regiões não constitui novo censo de Decades; o último alcance documentado permanece como mínimo.

- **Localizações:** Sem novo censo de acesso; a base e a viagem regional foram preservadas.

### Kanto

Em 31/12, revisão de música aplicada no Windows e Android: quatro faixas novas, 146 associações ativas de mapas e 223 verificações técnicas. Mewtwo tem seleção própria. Mantém-se o mínimo de mapas com evidência de acesso; não há nova matriz completa de treinadores, chefes ou Liga.

- **Localizações:** 146 associações musicais ativas; as rotas e interiores existentes continuam no atlas. O número não representa mapas jogados.
- **Treinadores:** Seletores de batalha e vitória revisados; não há novo inventário nominal de treinadores disponível na revisão remota.
- **Chefes e líderes:** Tema específico de Mewtwo e seletores de batalha revisados. Equipes e níveis de referência permanecem distintos da execução instalada.
- **Liga:** Temas da Estrada da Vitória, epílogo e créditos integrados; aceite integral da Liga permanece pendente.

### Johto

Em 31/12, 24 faixas HGSS integradas no Windows e Android; 60 mapas associados, cinco temas lendários e 116 verificações técnicas aprovadas. A campanha foi atribuída para revisão, mas não há novo aceite de fases ou inventário de mapas e times após J14 disponível remotamente.

- **Localizações:** 60 mapas associados a áudio HGSS, incluindo cidades e rotas. Não é contagem de acesso.
- **Treinadores:** Música regional revisada; inventário e equipes atuais não reexportados.
- **Chefes e líderes:** Cinco temas de lendários integrados. As 13 referências Full Power continuam catalogadas separadamente.
- **Liga:** Sem nova comprovação de percurso integral; referências de Will, Koga, Bruno, Karen e Lance preservadas.

### Hoenn

Transições Littleroot ↔ Route 101 e áudio do resgate de Birch corrigidos. Em 31/12, 96 faixas Emerald instaladas no Windows e Android; 203 mapas associados a temas Emerald, com cinco associações provisórias, uma pendente, uma silenciosa intencional e um tema RSE preservado. 109 verificações técnicas e abertura no aparelho.

- **Localizações:** Littleroot ↔ Route 101 corrigida; revisão de áudio dos 211 MapIDs. Acesso a 106 mapas permanece o mínimo histórico.
- **Treinadores:** Temas regionais de batalha e vitória revisados; sem novo censo individual.
- **Chefes e líderes:** Áudio de selvagens, líderes e lendários revisado. Não altera as equipes de referência.
- **Liga:** Trilha da campanha Emerald aplicada; não é aceite de uma nova jornada completa.

### Sinnoh

Em 01/01, 55 faixas Diamond/Pearl instaladas no Windows e Android, 101 MapIDs associados e 288 verificações técnicas; três temas aguardam evento correspondente. O piloto de teleporte continua uma evidência distinta de campanha natural.

- **Localizações:** 101 MapIDs com novos vínculos de áudio, incluindo variações diurnas e noturnas.
- **Treinadores:** Seletores regionais de batalha revisados; não há nova lista nominal exportada.
- **Chefes e líderes:** Temas de história e batalha revisados; três aguardam os eventos correspondentes.
- **Liga:** Referências de Elite Four e Cynthia preservadas; novo aceite integral não confirmado.

### Unova

Em 31/12, campanha e pós-jogo do escopo aprovado, 46 mapas e lotes 6L/6M com correção de Bianca aplicados no Windows e Android. Oito ginásios, Hall da Fama, trio lendário e travessias foram testados no motor por recortes. 55 faixas integradas. Não há censo nominal integral da versão local nem comprovação de uma jornada natural completa.

- **Localizações:** 46/46 novos mapas do lote: Rota 3/Wellspring, Rota 4/Nimbasa, Rota 5/Driftveil, Chargestone/Mistralton, Celestial Tower, Twist Mountain/Icirrus, Dragonspiral, Desert Resort/Relic Castle, Opelucid, Victory Road, rotas pós-jogo, Village Bridge e Undella. Seis mapas sem artes aprovadas continuam fora.
- **Treinadores:** Testes de batalhas com Cheren e Bianca, sete recrutas Plasma, cinco treinadores no lote Skyla, seis no lote Brycen, oito na Victory Road, seis na Rota 16, seis em Undella Bay, além dos treinadores das Rotas 12, 13 e 17. São grupos de teste, não um total de treinadores únicos; revanches de Cheren, Bianca e Morimoto no pós-jogo.
- **Chefes e líderes:** Oito ginásios passaram nos testes principais, de Striaton a Iris. Trio Tornadus, Thundurus e Landorus capturável no mesmo save; Cobalion, Terrakion, Virizion, Darmanitan Zen Mode e eventos de Kyurem integrados no escopo aprovado. Não inferir times ou níveis novos.
- **Liga:** Elite Four, N/Ghetsis, Alder e retorno a Nuvema; Hall da Fama e revanches testados em recortes. Pós-jogo 6L/6M e eventos lendários aprovados; gameplay integral ainda pendente.

### Kalos

Em 31/12, seis faixas X/Y aplicadas no Windows e Android, cinco associações de mapas e quatro temas lendários; 32 verificações técnicas. O catálogo da campanha e a contagem mínima do piloto continuam distintos da atualização de áudio.

- **Localizações:** Cinco associações de mapas ajustadas na revisão de áudio.
- **Treinadores:** Não há novo inventário de treinadores exportado após a última revisão do portal.
- **Chefes e líderes:** Temas específicos de Xerneas, Yveltal, Zygarde e Mewtwo revisados; sem novo censo de batalhas.
- **Liga:** Trilha do Hall da Fama integrada; aceite integral do roteiro ainda não confirmado.

### Alola

v17 R2 instalada no Windows e Android em 01/01, incluindo seis Centros Pokémon, rotas 5 e 17, postos, adesivos, progressão da Liga e interiores. 46 faixas locais integradas. Restam áreas parciais e retidas, incluindo adaptações da missão de Eevee. Não é uma release pública.

- **Localizações:** Rota 5 e Rota 17; seis Centros Pokémon; dois postos policiais; Photo Club em Heahea, restaurante em Konikoni e Megamart; ligações de Liga. Na revisão R2, 114 mapas carregados e 299 conexões inspecionadas, cinco cenários de persistência. 26 áreas parciais e 2 retidas.
- **Treinadores:** Sequência de Poni Wilds (Julia e Focus Sash) verificada em bancada; eventos de Gladion, Colress e Ditto avançaram. O pacote contém 1.212 eventos de vários tipos, não 1.212 treinadores.
- **Chefes e líderes:** Progressão de provas, Kahunas, Gladion, Tapu Fini e Liga avançou em código. A revisão não certifica todos os chefes nem os times finais no aparelho.
- **Liga:** Entradas e conexões da Liga e ligação à missão de Eevee implementadas em recortes. Sem aceite de Liga completa jogada.

### Galar

Campanha dos oito ginásios, Copa dos Campeões, eventos finais e lendários considerada concluída para esta etapa de desenvolvimento. 98/99 tocas de Max Raid e sete comerciantes instalados; uma toca de East Lake Axewell retida. Registros de batalhas e abertura no aparelho aprovados, jornada natural completa pendente. O GitHub ainda tem fonte de 29/12; sem nova versão pública de jogo.

- **Localizações:** 43 exteriores e 50 pranchas de interiores aprovados visualmente (93 pranchas, não MapIDs). Rota 2, Rota 3, Rota 5, Outer Spikemuth, Rota 9, Circhester Bay e Galar Mine nº 2 tiveram validações recentes. 1.180/1.182 tabelas de selvagens; 98/99 tocas de raid, sem DLC.
- **Treinadores:** 97 fichas de treinadores com fonte na revisão pública de 29/12; campanha e treinadores integrados na versão de desenvolvimento. Oito batalhas da Rota 9 testadas em Sword, depois regressão Shield; sprites de personagens e classes de NPCs atualizados. O total nominal da instalação atual não foi reexportado.
- **Chefes e líderes:** Oito desafios, com Milo, Nessa, Kabu, Bea/Allister, Opal, Gordie/Melony, Piers e Raihan (10 fichas de líderes, variantes distintas). Dynamax e Gigantamax 2× quando cabem, ajuste adaptativo nos dois lados e em dupla; lendários e Max Raids integrados.
- **Liga:** Copa dos Campeões em Wyndon, torneio final e eventos de lendários integrados. Galar não tem Elite Four tradicional. A etapa de programação foi encerrada; testes naturais ainda pendem.

### Paldea

273/273 treinadores do Lote 5 instalados, 56 distintos confirmados em testes históricos do aparelho; 217 ainda sem esse aceite. Campanha base com oito ginásios, Team Star, Titãs, Liga e Área Zero; Terastalização e Tera Raids integradas. Em 01/01, correção das saídas de Artazon e Fly aprovada no motor (82 mapas carregados, duas saídas, 30 viagens) e aplicada. Coletas e jornada integral seguem pendentes de teste natural.

- **Localizações:** 2.271/2.914 coletas base. TM061 Shadow Claw e Protein de Tagtree aprovadas; Max Potion de Glaseado retida por falta de evidência de posição. Conexões de Artazon/Fly corrigidas, 82 mapas ativos carregados; Área Zero com seleção de Passado/Futuro e 14 Paradoxos condicionais. Sem Kitakami ou Blueberry neste lote.
- **Treinadores:** 273/273 treinadores do Lote 5 instalados (100%); 56/273 vitórias distintas confirmadas em testes históricos (20,5%; 217 restantes). Desafio automático por visão de quatro quadrados, aproximação do treinador, modos de luta e HUD revisados; equipes específicas continuam nas fichas com fonte.
- **Chefes e líderes:** Oito líderes de ginásio, cinco bases Team Star, Titãs e Arven. Música dos líderes unificada, Starmobiles, Tera, escala 2× só em Titãs e ajuste de posição de gigantes; treino de duplas revisado. Tera Raid tem recarga independente do uso normal.
- **Liga:** Rika, Poppy, Larry (Elite Four), Hassel, Geeta e Nemona têm registros históricos de vitória por recorte. Pós-Liga de Paldea: uma Terastalização por batalha sem recarga no Centro; antes, recarga na enfermeira. Campanha integral e revanches ainda não confirmadas em jornada contínua.

### Hisui

Permanece em planejamento. Não há nova entrega no jogo ou censo jogável aprovado.

- **Localizações:** Atlas de referência, sem confirmação de mapas instalados.
- **Treinadores:** Referências externas mantidas; não são treinadores integrados.
- **Chefes e líderes:** Referências de chefes e pós-jogo; nenhum novo aceite de implementação.
- **Liga:** Hisui não possui Liga tradicional.

## Pendências de documentação granular

Os atlas e as fichas nominais existentes continuam vinculados às fontes identificadas no projeto e ao catálogo de referência original. As novas provas de desenvolvimento por grupo não substituem uma exportação dos dados locais, embora as 273 equipes-base de Paldea já tenham sido reconciliadas com o código público R110. Fichas com dados de fonte, prévia, QA ou referência não devem ser confundidas com a versão pública do jogo. Quando houver uma exportação atual, reconciliar por MapID, evento, edição/forma, tipo de encontro, treinador e equipe, sem duplicatas. Não inferir equipes, níveis, taxas de encontro ou acessos individuais a partir da contagem agregada. O escopo atual de Galar e Paldea é base; referências de DLC podem continuar visíveis como referências não incluídas.

Nenhum novo jogo ou instalador é oferecido por este balanço.

## Complemento da ficha de treinadores de Paldea — 02/01

- A [fonte R110 publicada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/c9c278f08dd6071e8a0b4402564515cb645d75ac/qa/mapid_lab/source_20261229/src/Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb) contém 273 registros nominais em 44 MapIDs, com 402 posições de Pokémon. O inventário documental de 24/12 coincide em 273 chaves MapID + evento + identificador de referência, nome e tipo. O pré-check de espécies coincide nas 402 posições por composição; em três equipes a ordem do original difere do código, que foi preservada no portal. Não foram copiados caminhos privados, coordenadas, propostas de terreno, hashes de saves ou o arquivo de auditoria bruto.
- Cada ficha exibe Pokémon, forma quando explicitada e nível-base do código publicado, não um nível adaptado ou equipe revalidada na versão atual. Níveis em batalha podem ser recalculados pelo jogo. O lote está registrado como 273/273 instalado; o status individual permanece fonte de QA. Não se somam os 273 às nove fichas antigas de desafios de ginásios como se fossem o mesmo escopo.
- A contagem histórica correta é **56/273 (20,5%)**, 217 restantes naquele recorte; o checkpoint de 44 era anterior. Em 24–25/12 também foram registrados encontros observados em 32/32 mapas, revisão de colisões em 47/47 e 54 coletas no aparelho. Esses são marcos históricos, não aceites integrais da versão atual.
