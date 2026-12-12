# Galar no instalador principal do MapID
**Roteiro de implementação · Pokémon Blue: Desastre Paradoxal · Windows primeiro · 12/12/2026**

[Primeiro lote](#primeiro-lote-executável-postwick-rota-1-e-wedgehurst) · [Campanha](#sequência-jogável-eventos-e-gates) · [Exteriores](#inventário-de-arte-43-exteriores) · [Interiores](#inventário-de-arte-28-complexos-internos-50-pranchas) · [Selvagens](#apêndice-encontros-de-referência-sword-e-shield) · [Treinadores](#apêndice-catálogo-de-treinadores-líderes-e-copa)

## Escopo e ponto de partida

- **Arte aprovada:** 43 exteriores (10 rotas numeradas + 33 outros ambientes) e 50 pranchas em 28 complexos internos do jogo base. **93 pranchas não são 93 MapIDs.** O [índice dos exteriores](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/README.md) e o [índice dos interiores](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/README.md) são as referências fixas. A revisão do lote exterior é V3, mas cada mapa mantém a versão indicada no índice.
- **Base da campanha:** Sword/Shield unificados na adaptação. Usar uma única Galar, com escolha ou política explícita para os confrontos alternativos. Bea/Allister compartilham a quarta insígnia; Gordie/Melony, a sexta. Não somar as variantes. A escolha do herói lendário não precisa determinar a variante dos ginásios.
- **DLCs:** Isle of Armor e Crown Tundra têm reservas de referência e planejamento no [GD02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/GALAR_GD02_INVENTARIO_E_PROGRESSAO.md), mas não pertencem ao lote de 93 pranchas. Estações de acesso, Dojo/Kubfu e Calyrex/Max Lair são trilhas opcionais da adaptação, não condições para Wyndon.
- **MapID:** 7000–7999. O [catálogo candidato](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/qa/mapid_lab/galar_lab_candidate.json) usa 7000–7055 para jogo base e 7056–7097 para referências de DLC. Os 98 registros são reference_only, não mapas instalados nem alocação final para submapas. Não reatribuir por nome parecido ou por número livre na cópia antiga.
- **Métrica:** 10/10 rotas desenhadas. Não há, neste roteiro, comprovação das 10 montadas e atravessadas na mesma revisão aprovada do instalador. Manter contagens separadas: arte, QA estrutural, ida/volta nativa na revisão correspondente e integração final. Este arquivo não inicia Codex, roda workflows, altera saves ou publica o instalador.

## Provas já aproveitáveis

- O [relatório B01c](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/83d8c7e5b7b9a4688ca90bb5a153abc1939abb26/docs/galar/CORREDOR_B01C_COMBINADO_DESTACADO.md) registra **três pares nativos de laboratório**: [Postwick↔R01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47312063105), [R01↔Wedgehurst](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47316945611) e [Wedgehurst↔estação](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47317599733). Não provam a revisão V2/V3 junta, iniciais, viagem, compras, trem ou save. A receita de corredor combinado aponta as pré-imagens e não autoriza publicação.
- [R03, mina e Turffield em QA portátil](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/6244238e29f1d53d202282378c98655186c433c4) é base para topologia selada; não valida que todo o arco Milo está jogável. [Contrato portátil do par lendário](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/e9b2c1749974bc9b8df995cd3caf9eab2dad1b2d) é fixture, não captura.
- [Ordem e inventário do projeto (GD02)](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/GALAR_GD02_INVENTARIO_E_PROGRESSAO.md). Retomar o recibo da etapa certa e comparar versão/escopo. Nenhuma das fontes citadas instala sozinha a nova Galar.

## Primeiro lote executável: Postwick, Rota 1 e Wedgehurst

1. Identificar versão da base e árvore de instalação alvo; comparar MapInfos, manifesto, receita Windows, provedores de viagens, PBS e hashes. Reutilizar o checkout e caches válidos; transferir só deltas. Trabalhar em cópia isolada com save próprio e bloqueio contra saída da raiz.
2. Testar primeiro apenas **casa 7021 → Postwick 7000 → quintal do Hop/Leon → Slumbering Weald 7022 (trilha inicial) → R01 7011 → Wedgehurst 7001**. Não trocar o fundo inteiro da cópia stock pelo PNG. Conservar chaves de estado e pré-imagens dos vizinhos.
3. Na R01 V2 (30×26 tiles), a prévia fecha as duas pontas. Sul: soleira visual (14,25), aproximação (14,24), vizinho 7000. Norte: (17,0)/(17,1), vizinho 7001. A geometria não habilita nenhuma das duas; alinhar ambos os receptores na revisão validada dos pares. Preservar caminho seco oeste, circuito de grama leste, a ordem dos Wooloo e os pontos de retorno. Confirmar ida/volta sem acionar spawn no corredor. [Geometria aprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/01-rota-01-v2.json).
4. Novo Jogo seleciona Galar no modo história, com personagem e nome. Mom/casa, Hop e Leon no lugar certo; escolha física no quintal em Postwick de **Grookey, Scorbunny ou Sobble**, uma vez. A casa de Hop/Leon é térreo; a entrega não ocorre dentro dela ou no menu. Provar aceitação, cancelamento sem grant, repetição, primeiro duelo e névoa sem captura na Weald. No projeto, Wedgehurst/lab é passo seguinte, não local alternativo para dar um segundo inicial.
5. Wedgehurst: Sonia e Pokédex no arco do laboratório; se o roteiro ligar falas exteriores e interiores, validar a entrega na página correta. Centro Pokémon real, estação inicialmente fechada conforme capítulo, R02 e Magnolia como próxima etapa. Salvar pela UI e usar Continuar em novo processo. Testar entrada/saída pelo NPC regional em um save descartável distinto (sem reiniciar a campanha ou avançar a história).
6. Preparar no mesmo ciclo R02/Magnolia e trem/Meetup Spot em fonte, mantendo portões fechados até o primeiro recibo. Não repetir automaticamente uma prova verde de outro candidato.

### Pré-voo do corredor aprovado: retarget em ambas as pontas

- Postwick V3 é 51×33: boca para R01 passa do x25 de QA à âncora visual (32,0). Wedgehurst V1 é 56×47: limite sul passa de (16,29) para a âncora (16,46). Confirmar posição de andar adjacente no mapa compilado e recalcular o offset da conexão cardinal pelo par de mapas. R01 conserva os próprios caps, ainda desabilitados no desenho.
- Não transplantar a porta antiga da estação (11,11)/(11,12): a estação desenhada ocupa [6,34,16,7]. Medir o limiar real e atualizar ida e volta junto ao interior 7023. Fixar o ator inicial no quintal do Hop/Leon, ao lado do ramal x42; (27,18)/(27,19) é do ensaio antigo. R02 (55,5) e Weald (0,30) ficam vedadas no lote das costuras; ativar apenas nos ensaios próprios do roteiro.
- A [testemunha antiga do inicial](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/cffa4b21b65af77abb6282668c4752c504e15ed0/qa/mapid_lab/galar_b01e_starter_scratch.rb) guarda a sequência no processo de teste, não constitui save de release. Se salvar antes da escolha for permitido, provar Continue depois de conhecer Leon e antes da oferta; depois salvar/reabrir novamente após receber exatamente um inicial.

## Contrato de montagem por cena

| Campo | Regra e checagem |
|---|---|
| Arte | Preservar proporções, portas, árvores inteiras, degraus, desníveis e fachadas ¾. Grade de 32 px; nearest-neighbor em escala inteira. As casas de inspiração Hoenn em Postwick e Spikemuth usam tiles de Kanto: não descrevê-las como pixels nativos de Hoenn nem trocar sem revisão. Separar chão, água, passabilidade, altura e objetos; nada de PNG achatado como mapa. |
| Grama | Usar grama alta clássica de Kanto apenas nas máscaras reais de encontro aprovadas (atlas pela identidade, crop do tile 391 apenas em versão autenticada). Grama decorativa e textura dos campos não mudam. Não ativar encontro só porque o tile é verde. |
| MapID e condições | Chave estável, MapInfos e donos da revisão; decidir se pranchas compõem uma planta ou áreas separadas pela colisão e fluxo. Cada saída guarda MapID/evento, gatilho, aproximação, coordenada de chegada, direção, altura e condição. Provar trecho nos dois sentidos, salvo mão única legítima com retorno por outro caminho. |
| NPCs e times | Aproximação livre ortogonal, direção, zona de visão/patrulha, página pré/pós, sprite autorizado e vínculo com variante PBS. Se o NPC está em desnível, não o alcance por outra camada. Treinador não bloqueia a única saída após derrotar o jogador. Testar recusa, luta, derrota, retry/revanche e prêmio único. |
| Itens | Registrar evento, classe (coleta, oculto, presente, renovável), chave PBS, aproximação, capítulo e persistência. Um item obrigatório não fica atrás do portão que ele libera. Não usar o número da TM como identidade sem conferir o golpe. Testar inventário cheio, cancelamento e reentrada. |
| Encontros | Máscara local, altura, método, versão e clima. Visíveis não são emboscadas; usar grupos diferentes. Água navegável, margem de pesca, árvores de berry, grama, areia e piso de caverna separados. Força de spawn e nível não substituem limite de captura vigente. |
| Áudio | BGM por trecho e ambiente, com direitos e fallback. Provar entrada, combate, retorno e Continuar. Não redistribuir áudio comercial sem permissão. |
| Recibo | Chave, ID conferido, versões Windows/Android separadas, hash da arte e pré-imagem, dimensões, tileset, tabelas, gates, caminhos, sprites, áudio, versão de PBS, resultado dos negativos e teste nativo. |

**Posição válida:** medir a partir das entradas com a colisão real, altura e direção, com e sem cada habilidade. Para portas, conferir aproximação e pouso livres de outro gatilho; para itens e NPCs, testar alcance com o ator no mapa; para encontros, positivo dentro da máscara e negativo no limite. Não copiar o ponto onde um ícone aparece na prancha. Não reutilizar uma coordenada só porque o MapID não mudou. Autorizar visualmente qualquer diferença de arte.

## Sequência jogável: eventos e gates

| Lote | Montagem e eventos | Aceite e negativo obrigatório |
|---|---|---|
| A · Postwick–Magnolia | Casa/rua/quintal, primeiro Hop, Weald inicial, R01, Wedgehurst, Sonia, Centro Pokémon, R02/Magnolia; Hop e carta do lado de fora. | Um inicial por save; derrota e retorno sem duplicação; primeiro encontro da névoa narrativo; sem abrir altar profundo. |
| B · Wild Area–Motostoke | Endosso, trem Wedgehurst→Estação Wild Area, Meetup Spot→corredor seco→Motostoke, elevador, Budew Drop Inn/Team Yell e cerimônia. | Entrada por trem e volta legítima, critério do ingresso/táxi, Kabu não fica acessível na primeira visita. Passagens altas não conectam ao chão inferior. |
| C · Milo e Nessa | R03 → Galar Mine e Bede → R04 → Turffield/Wooloo/Milo; R05/creche, médico e Team Yell (Rotom Bike terrestre); Hulbury/válvulas/Nessa e Captain’s Table. | Bede não vira vencedor por fala, Wooloo e válvulas resetam corretamente, derrota não dá insígnia, bicicleta terrestre não vai à água, restaurante não quebra o retorno. |
| D · Kabu e Hammerlocke | Mina 2, Bede/Team Yell/Kabu, Outskirts, volta a Motostoke; missão de capturas e Fogo; Hammerlocke e Vault apenas depois, visita sem adiantar Raihan. | Pontuação da tarefa, desmaio/confirmação e tentativas. Vulpix/Litwick/Sizzlipede são encontros da missão, não do lobby. Sem Hammerlocke pelo atalho sob a ponte. |
| E · Stow-on-Side e Ballonlea | R06/Cara Liss/Team Yell, subida de Stow, xícaras e variante Bea/Allister; incidente do mural tem Bede; Glimwood e Opal, quiz e sucessão. | Em cada variante uma quarta insígnia; mural não é passagem cômoda; saída segura de todas as salas e Bede sucessor sem nova insígnia. |
| F · Circhester, Spikemuth e Raihan | R07/Hop, R08 (inclui Steamdrift Way) e Circhester; armadilhas/variante, Bob’s Your Uncle/Sonia/Hop; R09 com três setores, médico/Water Mode, Marnie e entrada que funciona; rua/Team Yell/Piers; túnel de volta e Raihan em duplas. | Bloqueio de baía sem Water Mode, túnel antes/depois, portão cenográfico continua fechado, Spikemuth sem Power Spot. Oito chaves locais distintas e nenhum título com 7. |
| G · Wyndon e a Copa | Trem Hammerlocke→White Hill; R10→Wyndon. Semifinais Marnie e Hop; hotel; chave/caça e estação, monotrilho, Rose Tower, elevador/Oleana; Wyndon, Bede e finais Nessa, Bea/Allister e Raihan; anúncio interrompe a decisão. | Copa é torneio, não Elite Four. Atualizar fase só por resultado real. Não promover título ao vencer finalista da chave ou Bede. Tremer, recarregar ou voltar ao hotel não duplica etapas. |
| H · Darkest Day e Leon | Volta a Postwick/altar profundo, artefatos; Energy Plant com catwalk, Rose e ida ao cume; Eternatus e apoio dos heróis; voltar à final real de Leon em Wyndon. | Vitória/Captura de Eternatus não é Liga, não registra captura dos heróis; título de Galar em mesmo save só após Leon. Confirmar os três times de Leon por inicial do jogador. |
| I · Par, pós-jogo e opcionais | Volta ao mesmo cume para o herói complementar sob contrato Blue; reconstruir arco de Hop/Sordward/Shielbert sem dar ao jogador o mesmo indivíduo duas vezes. Battle Tower substitui Rose Tower como fase; dlcs e revanches em módulos. | Segundo slot fechado antes do título local; batalha do oposto e assistências não contam; cancelar/fugir/Box cheio não consome; reload com duas capturas reais e único título. |

Referência oficial: [Galar](https://swordshield.pokemon.com/en-us/story/the-galar-region/), [início e personagens](https://swordshield.pokemon.com/en-us/people-galar-region/), [Gym Challenge e Champion Cup](https://swordshield.pokemon.com/en-us/story/strive-to-become-next-champion/), [exclusividades](https://swordshield.pokemon.com/en-us/gameplay/version-exclusives/).

### Oito insígnias, treinadores e recompensas

| Slot | Local / oponente | Missão e prêmio de referência a conferir no PBS |
|---:|---|---|
| 1 | Turffield / Milo (Planta) | Conduzir Wooloo por cercas e desvios; Grass, Magical Leaf. |
| 2 | Hulbury / Nessa (Água) | Válvulas e quedas d’água, sequência reversível; Water, Whirlpool. |
| 3 | Motostoke / Kabu (Fogo) | Pontuação de encontros dedicados, não grama comum; Fire, Will-O-Wisp. |
| 4 | Stow-on-Side / Bea (Sword) ou Allister (Shield) | Xícaras/puzzle da variante; Fighting ou Ghost (mesmo slot); Revenge ou Hex. |
| 5 | Ballonlea / Opal (Fada) | Perguntas e efeitos da prova; Fairy, Draining Kiss. Bede não dá segunda insígnia. |
| 6 | Circhester / Gordie (Sword) ou Melony (Shield) | Detector e armadilhas da variante; Rock ou Ice (mesmo slot); Rock Tomb ou Icy Wind. |
| 7 | Spikemuth / Piers (Sombrio) | Rua, Team Yell e saída; Dark, Snarl; não liberar Dynamax. |
| 8 | Hammerlocke / Raihan (Dragão) | Treinadores e clima; Raihan em dupla; Dragon, Breaking Swipe. |

Premiar primeira vitória legítima com uma esmeralda se o contrato regional incluir a adaptação; separado de Gym badge, TM e uniforme. Retornos/revanches não reaplicam prêmios. No motor, validar Dynamax ou a adaptação aprovada só em arena autorizada, com duração/expiração, desmaio/sair/Continuar. Se o motor não suportar a mecânica, não fingir equivalência. Usar o catálogo de batalhas ao final como referência de variantes/equipes, nunca como evento instalado.

### Itens, mobilidade e presentes

| Item ou habilidade | Origem, colocação e falha negativa |
|---|---|
| Inicial e Pokédex | Quintal Postwick e arco de Sonia, separados. Não duplicar presentes ao visitar a casa de Hop ou entrar por NPC regional. |
| Endosso e Carta | R02/Magnolia: conversa dentro; duelo com Hop e endosso pelo lado de fora. Provar recusa, derrota e nova conversa; sem teleportar a estação. |
| Fishing Rod | Função disponível desde cedo no original. Se o motor exigir item, dar no setup aprovado sem antecipar bicicleta aquática. Só pescar de margem compatível, nunca no piso do estádio. |
| Flying Taxi | Pós-cerimônia conforme fluxo da adaptação, só destinos descobertos e aceitos. Não usar como viagem interregional e não liberar DLC, Wyndon ou Hammerlocke pelo menu cedo. |
| Rotom Bike | Médico na R05, após Team Yell, somente terra na primeira entrega. Water Mode é outra chave, pelo médico na R09; exigir aproximação e retorno de margem; sem Water Mode fechar ilhas e caminhos aquáticos da Wild Area. |
| Toxel, creche e fósseis | Toxel é presente da Nursery na R05, não selvagem no corredor. Cuidador e portas fora do eixo. Cara Liss na R06 é evento de restauração com consumo/validação do par de fósseis, sem spawn na grama. |
| Outros presentes e artefatos | Charmander na casa de Hop/Leon após título quando implementado; Type: Null na Battle Tower pós-jogo, nunca nas ruas. Rusted Sword/Shield correspondem ao herói e ao script; altar, assistência e captura são flags diferentes. |
| Coletas e NPCs opcionais | Conferir itens visíveis/ocultos por setor: margem da R02/R09, trilhos das minas, nichos de R06 e plataformas da R08, presentes, árvores de berries e Watts. Não deduzir item ou posição pelo ícone no desenho. Um nicho alcançável deve existir na etapa certa e seu retorno não pode atravessar altura indevida. |

### Cume, Rose e os dois lendários: guardas especiais

O [contrato B10/X01](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/8e23827a62469a6f4c4e720fb23a05cbbf913290/docs/galar/LENDARIOS_VARIANTES_UNIFICADAS_B10_X01.md) propõe primeira captura após Darkest Day e antes de Leon; a ordem é uma proposta Blue, não igual ao jogo original. No original, o herói da versão é capturado no pós-jogo ([referência oficial dos lendários](https://swordshield.pokemon.com/pt-pt/pokemon-galar-region/legendary-pokemon/); sequência especificada no contrato). Manter a escolha Zacian/Zamazenta e capturar o outro **no mesmo lugar** depois do título, independentemente da versão de ginásio escolhida. Adiar o primeiro não impede jogar a final ou voltar depois para concluir os slots na ordem.

- 7035 é referência da instalação Energy Plant, não prova de identidade do cume. A chegada/passarela (24×25), a plataforma inferior de Rose (36×24) e o cume aberto (44×34) são pranchas diferentes. Ancorar a captura no mesmo **evento autenticado de rooftop** em ambas as fases; planta inferior e Weald ficam negadas. Se forem áreas de runtime distintas, usar IDs próprios autorizados ou uma identidade local comprovável, nunca três mapas com um número duplicado.
- Geometrias interiores repetem âncoras decorativas: 27 registros → 5 distintos para a chegada, 24 → 2 para Rose; zero warps nativos nesses JSONs. Deduplicar metadados, não criar saídas e nem copiar porcentagens para tiles. Provar um acesso recíproco com chegada seca no cume.
- A prova exige título após o **Leon da final de Wyndon**, captura real e gravação do indivíduo novo no time/Box. Um trade, velho exemplar, auxílio em Eternatus ou vitória/fuga não conta. Testar cancelamento, perda, Box cheio, repetição, cada escolha e preservação no mesmo save após Continue. O título de outra região não serve.

## Selvagens: política de mapas, clima e métodos

- Usar as referências por edição, local e clima mais abaixo; o apêndice não contém as probabilidades oficiais. Os dados de legalidade registram espécies possíveis, níveis, tipos de slot e máscaras de condição, não frequência, posição, canto de porta, evento ou autorização para instalar. Buscar pesos em extração auditada à parte; não usar pesos iguais como se fossem da Game Freak. Desabilitar condições sem suporte no motor.
- Preservar visível, oculto, pescaria, árvore, voo, superfície aquática e spawns fortes fixos como sistemas distintos. Provar a forma regional certa e identidade do time; não spawnar criaturas na cidade só porque um visível pode cruzar a borda no jogo original. Não converter Max Raid, strong wanderer, presente ou estático em encontro de grama.
- Wild Area: relógio/clima com recibo no save e por zona, neblina e variantes por capítulo quando suportadas. A referência PKHeX reconhece ajuste pós-jogo para mínimo 60 na Wild Area; não aplicar retroativamente às rotas. Separar nível de spawn do limite de captura e apresentar mensagem de recusa. Raids/Dens, Watts e multiplayer não são pré-requisitos de campanha; sem implementação, manter suas interações fechadas.
- Travessia visual: sequência sul pela estação/Meetup Spot e áreas baixas até Motostoke; ponto ao nível do chão East Lake Axewell ↔ Motostoke Riverbank na planta aprovada, com gate da história. Ponte da R05 e de Outskirts cruzam por cima e não geram portais para a Wild Area. Axew’s Eye e Lake of Outrage exigem rota aquática de ida/volta.
- Para cada PBS corrigido, provar pelo menos uma amostra real por método ativo, negativos em tiles vizinhos e restauração após save frio. No site registrar só como original/referência enquanto a mesma revisão do jogo não demonstrar a localização.

### DLCs planejadas, fora da primeira entrega

- **Isle of Armor:** estação de Wedgehurst → Armor Station → Fields of Honor → Master Dojo; prova que leva a Kubfu e escolha entre Tower of Waters e Tower of Darkness. Reservas de áreas 7056–7075 são referências. Entrada, litoral e ilha precisam de próprias provas de mobilidade; não abrir os dois ramos por duplicação, nem usar um DLC para passar o sexto ginásio.
- **Crown Tundra:** estação → Slippery Slope/Freezington → trilhas/ruínas → Crown Shrine; separar Calyrex, a escolha de montaria, ruínas dos Regis, aves e Max Lair. Reservas 7076–7097 não cobrem automaticamente todos os setores, interiores ou processos de captura. Não importar arte de Paldea ou encontros do jogo base como substituto silencioso.
- Entregar só depois de inventário e aprovação visual próprios, máscaras/encounters v2 por edição e, por fim, prova isolada de entrada/retorno. Não aumentar a contagem de 93 desenhos ou de 10 rotas com essas reservas.

## Aceite para o instalador

1. Iniciar em cópia descartável com mod limitado a Galar; usar manifesto transacional com identidade/versão de assets e proteger IDs das demais regiões. Checar instalação limpa, delta sem repetir download, repetição idempotente, digest inválido, espaço insuficiente, restauração e save antigo em caminho protegido.
2. Provar fluxo real do Novo Jogo até o título num único save, sem seeds de ginásio nem teleportes; regressões nos três iniciais, variantes de ginásio, equipes de Hop/Leon e dois ramos do par. Testar os hubs por NPC de viagem nos dois sentidos, com retorno seguro e sem emprestar chaves de região. Insígnias, título, etapas e capturas individuais persistem após sair e reabrir.
3. Cada rota conta na métrica final apenas com arte exata, passagens e alturas dos setores pretendidos, teste negativo de gate e travessia ida e volta no motor Windows da mesma build; usar política de retorno legítimo para segmentos de mão única. Validar estações e travessia aquática à parte. Atualizar relatório e site com evidência, não só por QA verde.
4. Não carregar posição antiga na arte nova para provar Continuar. Usar save novo na geometria aprovada e validar migração legada em outro ensaio, com equivalência, backup e falha segura. Rollback e equipe/Box/itens não podem mudar outras regiões.
5. Só então separar receita Android/JoiPlay; confirmar limites e remapeamento, camadas, áudio, viagens, fresh Continue e atualizações. Não empacotar a cópia de testes ou declarar Android completo por equivalência com Windows.

## Inventário de arte: 43 exteriores

“ID ref.” é referência do catálogo, não alocação em runtime. A rota pode abrigar mais de um setor. Use as referências de fauna no apêndice, não a aparência da prancha.

| # | Área e revisões aprovadas | ID ref. | Montagem e aceitação |
|---:|---|---:|---|
| 01 | Rota 1 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/01-rota-01-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/01-rota-01-v2.json) | 7011 | Postwick↔Wedgehurst; Wooloo/eventos de abertura, estrada seca oeste e faixa leste com encontros. Pontos da V2 ver primeiro lote. |
| 02 | Rota 2 V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/02-rota-02-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/02-rota-02-v3.json) | 7012 | Wedgehurst↔Magnolia; dupla orientação de saída, Hop/endosso no exterior, lago só com Water Mode; pescaria nas margens permitidas. |
| 03 | Rota 3 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/03-rota-03-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/03-rota-03-v2.json) | 7013 | Motostoke↔Galar Mine, bolsões de treinadores e parada fora da via principal; sem caminho direto para Turffield. |
| 04 | Rota 4 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/04-rota-04-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/04-rota-04-v2.json) | 7014 | Mina↔Turffield, campos, cercas, nichos de itens e treinador; levar ao estádio sem passagem pelo geoglifo. |
| 05 | Rota 5 V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/05-rota-05-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/05-rota-05-v3.json) | 7015 | Turffield↔Hulbury; Nursery, Hop/Team Yell/médico, ponte elevada sem saída para Bridge Field. |
| 06 | Rota 6 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/06-rota-06-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/06-rota-06-v2.json) | 7016 | Hammerlocke↔Stow-on-Side, terraços/escadas, Team Yell e Cara Liss; separar encostas decorativas e áreas de encontros. |
| 07 | Rota 7 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/07-rota-07-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/07-rota-07-v2.json) | 7017 | Hammerlocke↔R08, Hop/Marnie conforme a fase, ponte e boca de Route 9 Tunnel com gate; chegada rolável no nível certo. |
| 08 | Rota 8 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/08-rota-08-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/08-rota-08-v2.json) | 7018 | Ruínas e Steamdrift Way separados por altura/subárea. Escadas, itens e treinadores não podem travar acesso a Circhester. |
| 09 | Rota 9 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/09-rota-09-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/09-rota-09-v2.json) | 7019 | Circhester→baía→Outer Spikemuth; médico dá Water Mode, margem só após chave; Marnie no acesso real, sem neve falsa no setor leste, túnel em boca comprovada. |
| 10 | Rota 10 V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/10-rota-10-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/10-rota-10-v2.json) | 7020 | White Hill Station↔Wyndon; pouso de trem, nevasca, desníveis, treinadores e regresso seco. Sem transferência direta de Hammerlocke. |
| 11 | Postwick V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/11-postwick-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/11-postwick-v3.json) | 7000 | Casa do jogador, casa Hop/Leon, quintal dos iniciais e saída Weald; agente regional em ponto verificável, sem enfrentar evento automaticamente. |
| 12 | Wedgehurst V1 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/12-wedgehurst-v1.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/12-wedgehurst-v1.json) | 7001 | Centro, laboratório e estação, costurar R01↔R02. Conferir entrada de cada interior na revisão aprovada. |
| 13 | Motostoke V1 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/13-motostoke-v1.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/13-motostoke-v1.json) | 7002 | Portão sul da Wild Area, elevador, Inn, estádio, R03 e Outskirts; sem atalho para Kabu. |
| 14 | Turffield V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/14-turffield-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/14-turffield-v3.json) | 7003 | Campos, geoglifo, fachada V3, R04↔R05 e entrada do estádio. Geoglifo não é porta. |
| 15 | Hulbury V1 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/15-hulbury-v1.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/15-hulbury-v1.json) | 7004 | Porto e desembarque, farol, restaurante, estádio e saída da Mina 2; barcos decorativos. |
| 16 | Hammerlocke V1 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/16-hammerlocke-v1.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/16-hammerlocke-v1.json) | 7005 | Estação, Vault, estádio, Wild Area, R06/R07 e entrada narrativa da usina. Raihan não ativa na primeira visita. |
| 17 | Stow-on-Side V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/17-stow-on-side-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/17-stow-on-side-v3.json) | 7006 | Escadas, praça, mural, R06, variante de estádio e Glimwood. Pós-mural com retorno, sem portal novo. |
| 18 | Ballonlea V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/18-ballonlea-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/18-ballonlea-v3.json) | 7007 | Clareira/cogumelos, estádio de Opal/Bede e retorno pela floresta. Portas das casas decorativas fechadas quando não mapeadas. |
| 19 | Circhester V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/19-circhester-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/19-circhester-v3.json) | 7008 | Saídas R08/R09, fontes, incidente/Sonia e ginásio de variante. Vincular armadilha e variante sem duplicar cidade. |
| 20 | Spikemuth V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/20-spikemuth-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/20-spikemuth-v3.json) | 7009 | Entrada por Marnie, Centro e palco na rua. Conserva casas V3, nada de Power Spot. |
| 21 | Wyndon V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/21-wyndon-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/21-wyndon-v3.json) | 7010 | Wyndon Station, hotel, praça, estádio e monotrilho/Rose Tower. Copa e Darkest Day mudam páginas, não destino-base. |
| 22 | Slumbering Weald V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/22-slumbering-weald-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/22-slumbering-weald-v2.json) | 7022 | Separar trilha inicial, fundo/altar e estados de história. Névoa não libera captura e o altar não substitui o cume. |
| 23 | Motostoke Outskirts V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/23-motostoke-outskirts-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/23-motostoke-outskirts-v2.json) | 7028 | Mina 2↔Motostoke; ponte é acima da Wild Area, encontros só na área baixa legítima/local. |
| 24 | Glimwood Tangle V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/24-glimwood-tangle-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/24-glimwood-tangle-v2.json) | 7029 | Floresta coberta Stow-on-Side↔Ballonlea, cogumelos e máscaras próprias; sem saída para R07. |
| 25 | Tower Summit V1 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/25-tower-summit-v1.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/25-tower-summit-v1.json) | — | Grande escada e plataforma descoberta, entrada de Energy Plant verificada; captura só por evento autenticado do rooftop. |
| 26 | Meetup Spot V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/26-meetup-spot-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/26-meetup-spot-v2.json) | 7038 | Estação→Rolling Fields, NPC de orientação/troca se adotado; dens e portas não figuram como atalhos. |
| 27 | Rolling Fields V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/27-rolling-fields-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/27-rolling-fields-v2.json) | 7039 | Corredor inicial pelo campo, separar o terreno de spawns, saídas ao sul e laterais aprovadas. |
| 28 | Dappled Grove V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/28-dappled-grove-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/28-dappled-grove-v2.json) | 7040 | Bosque com trilha, grama e possível Den independente; saída recíproca e visual dos limites. |
| 29 | Watchtower Ruins V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/29-watchtower-ruins-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/29-watchtower-ruins-v2.json) | 7041 | Ruínas e grama só onde válida; achados, sombras e encontros fortes como objetos separados. |
| 30 | West Lake Axewell V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/30-west-lake-axewell-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/30-west-lake-axewell-v2.json) | 7043 | Margens e caminhos de água, viagem pela borda não abre passagem a outra altura. |
| 31 | East Lake Axewell V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/31-east-lake-axewell-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/31-east-lake-axewell-v2.json) | 7042 | Costurar corredor sul, margens e passagem baixa de três células ao Riverbank com condição; nenhum portal pela ponte alta. |
| 32 | Axew’s Eye V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/32-axews-eye-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/32-axews-eye-v2.json) | 7044 | Ilha com chegada real e volta Water Mode; impedir descer na água sem transporte. |
| 33 | South Lake Miloch V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/33-south-lake-miloch-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/33-south-lake-miloch-v2.json) | 7045 | Área sul com terra/água distintas; evitar cruzar por falsa margem. |
| 34 | North Lake Miloch V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/34-north-lake-miloch-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/34-north-lake-miloch-v2.json) | 7047 | Conferir encontro aquático e acesso por terra; não inventar travessia ao setor norte a partir da margem. |
| 35 | Giant’s Seat V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/35-giants-seat-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/35-giants-seat-v2.json) | 7046 | Encosta, fauna forte por estado e rampas; não cair de patamar em transferência. |
| 36 | Motostoke Riverbank V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/36-motostoke-riverbank-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/36-motostoke-riverbank-v2.json) | 7048 | Topo/baixo não se misturam; passagem baixa para East Lake e ligação a Bridge somente pelas saídas aceitas. |
| 37 | Bridge Field V3 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/37-bridge-field-v3.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/37-bridge-field-v3.json) | 7049 | Casa V3 mantém posição da porta; ponte de R05 acima; verificar acesso baixo e cupons/Watts se suportados. |
| 38 | Stony Wilderness V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/38-stony-wilderness-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/38-stony-wilderness-v2.json) | 7050 | Gramados e pedras, entradas múltiplas com setores e clima locais; árvores renováveis são evento. |
| 39 | Dusty Bowl V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/39-dusty-bowl-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/39-dusty-bowl-v2.json) | 7051 | Bacia e encostas, grades de passagem e máscara climática; sem atalho através de falésia. |
| 40 | Giant’s Mirror V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/40-giants-mirror-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/40-giants-mirror-v2.json) | 7052 | Bolsões de grama e encontro por clima; costuras com compatibilidade de alturas. |
| 41 | Giant’s Cap V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/41-giants-cap-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/41-giants-cap-v2.json) | 7053 | Anteparo de rocha, Gates do terreno, rotas de retirada segura. Não pintar área jogável além do tilemap. |
| 42 | Hammerlocke Hills V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/42-hammerlocke-hills-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/42-hammerlocke-hills-v2.json) | 7055 | Conectar entrada da cidade só no capítulo permitido e conservar caminho de volta. |
| 43 | Lake of Outrage V2 · [Mapa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/43-lake-of-outrage-v2.png) · [Geometria](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/galar/exteriores-v3/43-lake-of-outrage-v2.json) | 7054 | Travessia de água para bolsões e ilhota; ausência de acesso inicial é intencional, não contornar com táxi. |

## Inventário de arte: 28 complexos internos, 50 pranchas

As imagens do mesmo prédio não exigem IDs próprios. Se a planta sugerir duas vistas do mesmo ambiente, deduplicar o espaço antes de ligar eventos.

| # | Complexo V1 | Montagem e aceitação |
|---:|---|---|
| 01 | Casa do protagonista em Postwick · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/01-postwick-casa-protagonista-v1.png) | Mom e saída/retorno; cena de início e ponto de save sem duplicar presente. |
| 02 | Postwick casa de Hop/Leon (térreo; iniciárias no quintal já aprovado) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/02-hop-leon-v1.png) | Térreo de Hop/Leon; ligar ao exterior verificado. Starters só no quintal, Charmander só como presente pós-título. |
| 03 | Wedgehurst laboratório Pokémon (Pokédex) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/03-laboratorio-v1.png) | Sonia, Pokédex e passagens recíprocas, poses e balcão. Duas vistas não significam dois laboratórios. |
| 04 | Wedgehurst Centro Pokémon (primeiro tutorial Hop) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/04-centro-pokemon-v1.png) | Enfermeira, Mart e PC; tutorial de Hop e retorno de desmaio sem ficar no balcão. |
| 05 | Rota 2: casa da Professora Magnolia — cozinha/sala da conversa com Leon sobre o endosso (batalha com Hop e carta do lado de fora) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/05-magnolia-v1.png) | Sala/cozinha, conversa com Leon; duelo/endosso fora. Preservar cadeiras, porta e aproximação. |
| 06 | Wedgehurst estação (embarque) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/06-wedgehurst-estacao-v1.png) | Entrada e plataforma, embarque e volta no estado correto, não gerar estação de DLC no início. |
| 07 | Estação Wild Area (desembarque/Meetup Spot) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/07-wild-area-estacao-v1.png) | Desembarque e Meetup Spot, bilhete/narrativa sem transferir na volta sobre o gatilho. |
| 08 | Motostoke Stadium (lobby, prova de capturas, arena; cerimônia e Kabu) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/08-motostoke-lobby-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/08-motostoke-arena-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/08-motostoke-mission-v1.png) | Lobby, arena e missão de Kabu; separar cerimônia de depois; regra de pontuação e spawns exclusivos do teste. |
| 09 | Budew Drop Inn (lobby com estátua e Team Yell) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/09-budew-drop-v1.png) | Lobby e estátua; Team Yell e descanso, repetir contato sem relutar contra inimigo já vencido. |
| 10 | Galar Mine (Rota 3–4/Bede) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/10-galar-mine-v1.png) | R03↔R04, trilhos, cristais e Bede em recuo; terreno de mina não herda encontros da R03. |
| 11 | Turffield Stadium (lobby/Wooloo/Milo) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/11-turffield-lobby-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/11-turffield-mission-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/11-turffield-arena-v1.png) | Lobby, corredores Wooloo e arena Milo. Sem prêmio antes da missão, derrota libera saída. |
| 12 | Hulbury Stadium (lobby/válvulas/Nessa) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/12-hulbury-lobby-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/12-hulbury-mission-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/12-hulbury-arena-v1.png) | Lobby, válvulas, dois estados de água e arena Nessa. Nenhuma válvula bloqueia sua própria aproximação. |
| 13 | Hulbury The Captain's Table (Rose/Sonia) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/13-captains-table-v1.png) | Mesas, cozinha e escada no lugar; Rose/Sonia e prêmio somente após etapa correta. |
| 14 | Galar Mine nº 2 (Bede, Team Yell, Kabu) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/14-galar-mine2-v1.png) | Hulbury↔Outskirts com Bede, Team Yell/Kabu; separar pesca e chão da mineração. |
| 15 | Hammerlocke Stadium (lobby de Rose; Raihan) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/15-hammerlocke-estadio-recepcao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/15-hammerlocke-estadio-arena-v1.png) | Lobby de Rose e arena de Raihan; início fechado, última prova com regras de dupla/clima. |
| 16 | Hammerlocke Vault (tapeçarias/prova Raihan) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/16-hammerlocke-vault-tapecarias-v1.png) | Tapeçarias e cena de Sonia; mesma sala para o conjunto; controlar posição de fala e voltar à cidade. |
| 17 | Stow-on-Side Stadium (lobby/xícaras/Bea ou Allister) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/17-stow-on-side-estadio-recepcao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/17-stow-on-side-estadio-missao-sword-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/17-stow-on-side-estadio-missao-shield-v1.png) · [4](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/17-stow-on-side-estadio-arena-v1.png) | Dois puzzles de variante no mesmo slot; lobby comum e arena conforme o recibo de edição. |
| 18 | Ballonlea Stadium (lobby/quiz e palco da Opal) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/18-ballonlea-estadio-recepcao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/18-ballonlea-estadio-quiz-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/18-ballonlea-estadio-arena-v1.png) | Lobby, quiz e arena Opal; responder errado não cria softlock; sucessão é pós-cena. |
| 19 | Circhester Stadium (lobby/armadilhas/Gordie ou Melony) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/19-circhester-estadio-recepcao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/19-circhester-estadio-missao-sword-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/19-circhester-estadio-missao-shield-v1.png) · [4](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/19-circhester-estadio-arena-sword-v1.png) · [5](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/19-circhester-estadio-arena-shield-v1.png) | Lobby, missões e arenas Sword/Shield; detector, penalidades e retorno, não misturar armadilhas. |
| 20 | Bob's Your Uncle (Sonia/Hop/tapeçaria) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/20-circhester-bobs-your-uncle-v1.png) | Sonia/Hop e tapeçaria no restaurante; não duplicar encontro por diálogo recorrente. |
| 21 | Túnel da Rota 9 para Rota 7 · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/21-route-9-tunnel-v1.png) | R07↔Outer Spikemuth; corredor curto e evento só quando previsto. Validar a porta oeste. |
| 22 | Hammerlocke Station · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/22-hammerlocke-station-v1.png) | Catraca, Mart, Hop e Raihan; embarque para White Hill só após a oitava. |
| 23 | White Hill Station · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/23-white-hill-station-v1.png) | Desembarque, catracas e lado do Mart, saída para R10 e volta legítima de trem. |
| 24 | Wyndon Stadium (lobby/vestiário/arena da Copa e Leon) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/24-wyndon-estadio-saguao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/24-wyndon-estadio-vestiario-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/24-wyndon-estadio-arena-v1.png) | Saguão, vestiário, arena: Marnie/Hop, Bede/finais/Leon com fase persistente, várias lutas no mesmo espaço. |
| 25 | Rose of the Rondelands (lobby do hotel em Wyndon) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/25-wyndon-hotel-saguao-v1.png) | Saguão do hotel após semifinal e reuniões; a porta não pula estação ou batalha. |
| 26 | Wyndon Station (Piers/monotrilho) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/26-wyndon-estacao-saguao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/26-wyndon-estacao-monotrilho-v1.png) | Piers e eventos na estação/monotrilho; saída à Rose Tower e volta quando a fase permitir. |
| 27 | Rose Tower (1F/elevador/andar Oleana) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/27-rose-tower-recepcao-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/27-rose-tower-elevador-v1.png) · [3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/27-rose-tower-oleana-v1.png) | Recepção, elevador, Oleana; Battle Tower é outra fase com troca controlada, não uma cópia paralela do lugar. |
| 28 | Energy Plant (subsolo Rose/elevador/acesso ao Tower Summit) · [1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/28-hammerlocke-usina-chegada-v1.png) · [2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/217bed1d079259139c46f735fc409262acee48a6/docs/galar/interiores-v1/28-hammerlocke-usina-rose-v1.png) | Chegada e plataforma inferior; deduplicar âncoras; saída ao Tower Summit autenticada, sem captura na plataforma de Rose. |

## Apêndice: encontros de referência, Sword e Shield

Extração por edição, local original, método, condição e intervalo de nível dos recursos de legalidade do PKHeX (**37 locais/subáreas** do jogo base com tabela, incluindo as **10 rotas** e os **17 setores com tabela da Wild Area**; Meetup Spot não entra como tabela própria). **2438 entradas na fonte antes de agrupar**: Sword 1219, Shield 1219. Não inclui DLCs, raids, itens ou slots de captura de história. Os números entre parênteses dos títulos são **IDs do jogo original no conjunto de dados**, não MapIDs. “Forma 1”, por exemplo, é índice da forma no jogo original, a resolver para espécie/forma no PBS de Blue. Não serve para inferir um nome simplificado automaticamente.

Fontes fixas: [Sword visível](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Resources/legality/wild/Gen8/encounter_sw_symbol.pkl) · [Sword oculto](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Resources/legality/wild/Gen8/encounter_sw_hidden.pkl) · [Shield visível](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Resources/legality/wild/Gen8/encounter_sh_symbol.pkl) · [Shield oculto](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Resources/legality/wild/Gen8/encounter_sh_hidden.pkl). Leitura segundo [o formato original](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Legality/Encounters/Templates/Gen8/EncounterArea8.cs), [métodos](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Legality/Encounters/Templates/Gen8/SlotType8.cs) e [máscaras de clima](https://github.com/kwsch/PKHeX/blob/86d58edd5280da16f0bd7d2b9db105b36eadccb4/PKHeX.Core/Legality/Encounters/Templates/Gen8/AreaWeather8.cs). As tabelas são **conjuntos de possibilidades**, não proporções, frequência nem superfícies de spawn. Não exportar para PBS como pesos iguais. A mesma espécie pode aparecer em linhas diferentes por clima, método ou nível. Uma linha comum só junta Sword/Shield se todo o conjunto coincidir.

### Acesso rápido

[Slumbering Weald](#dados-8) · [Route 1](#dados-12) · [Route 2](#dados-18) · [Motostoke](#dados-20) · [Route 3](#dados-28) · [Galar Mine](#dados-30) · [Route 4](#dados-32) · [Route 5](#dados-40) · [Hulbury](#dados-44) · [Motostoke Outskirts](#dados-52) · [Galar Mine No. 2](#dados-54) · [Route 6](#dados-68) · [Glimwood Tangle](#dados-76) · [Route 7](#dados-84) · [Route 8](#dados-86) · [Route 8 / Steamdrift Way](#dados-88) · [Route 9](#dados-90) · [Route 9 / Circhester Bay](#dados-92) · [Route 9 / Outer Spikemuth](#dados-94) · [Route 10](#dados-106) · [Rolling Fields](#dados-122) · [Dappled Grove](#dados-124) · [Watchtower Ruins](#dados-126) · [East Lake Axewell](#dados-128) · [West Lake Axewell](#dados-130) · [Axew’s Eye](#dados-132) · [South Lake Miloch](#dados-134) · [Giant’s Seat](#dados-136) · [North Lake Miloch](#dados-138) · [Motostoke Riverbank](#dados-140) · [Bridge Field](#dados-142) · [Stony Wilderness](#dados-144) · [Dusty Bowl](#dados-146) · [Giant’s Mirror](#dados-148) · [Hammerlocke Hills](#dados-150) · [Giant’s Cap](#dados-152) · [Lake of Outrage](#dados-154)

### Dados 8

**Slumbering Weald** (local original 8).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 2–3 | Ambas | Hoothoot, Grubbin, Skwovet, Rookidee, Blipbug |
| oculto · Oculto 2 (ver condição) | Normal | 45–47 | Ambas | Butterfree, Weezing (forma 1), Munna, Stunfisk (forma 1), Corviknight, Orbeetle |
| oculto · Oculto 2 (ver condição) | Pesca | 45–47 | Ambas | Magikarp, Barboach, Whiscash |
| visível · Campo visível 1 | Normal | 2–3 | Ambas | Grubbin, Skwovet, Rookidee, Blipbug |
| visível · Campo visível 2 | Normal | 45–47 | Ambas | Weezing (forma 1), Munna, Corviknight, Orbeetle |

### Dados 12

**Route 1** (local original 12).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 2–5 | Ambas | Caterpie, Hoothoot, Grubbin, Skwovet, Blipbug |
| visível · Campo visível 1 | Normal | 3–6 | Ambas | Skwovet, Rookidee, Nickit, Wooloo |

### Dados 18

**Route 2** (local original 18).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 4–6 | Sword | Hoothoot, Seedot, Purrloin, Rookidee, Blipbug |
| oculto · Oculto 1 (ver condição) | Normal | 4–6 | Shield | Hoothoot, Lotad, Purrloin, Rookidee, Blipbug |
| oculto · Oculto 1 (ver condição) | Pesca | 4–6 | Ambas | Magikarp, Chewtle, Arrokuda |
| oculto · Oculto 2 (ver condição) | Normal | 37–40 | Sword | Seedot, Purrloin, Blipbug, Gossifleur |
| oculto · Oculto 2 (ver condição) | Normal | 37–40 | Shield | Lotad, Purrloin, Blipbug, Gossifleur |
| oculto · Oculto 2 (ver condição) | Pesca | 37–40 | Ambas | Magikarp, Feebas |
| oculto · Oculto 2 (ver condição) | Normal / Pesca | 37–40 | Ambas | Chewtle |
| visível · Campo visível 1 | Normal | 5–7 | Ambas | Zigzagoon (forma 1), Skwovet, Rookidee, Nickit, Chewtle, Yamper |
| visível · Campo visível 2 | Normal | 40–43 | Ambas | Zigzagoon (forma 1), Blipbug, Nickit, Yamper |
| visível · Água visível 1 | Normal | 38–40 | Ambas | Gyarados, Arrokuda, Barraskewda |

### Dados 20

**Motostoke** (local original 20).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Só pesca | Pesca | 7–11 | Ambas | Magikarp, Barboach, Chewtle |

### Dados 28

**Route 3** (local original 28).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 8–13 | Ambas | Machop, Klink, Pancham, Mudbray, Rookidee, Sizzlipede |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 8–13 | Ambas | Cherubi, Skwovet |
| visível · Campo visível 1 | Normal | 10–14 | Sword | Vulpix, Tyrogue, Zigzagoon (forma 1), Stunky, Trubbish, Gossifleur |
| visível · Campo visível 1 | Normal | 10–14 | Shield | Growlithe, Tyrogue, Zigzagoon (forma 1), Stunky, Trubbish, Gossifleur |
| visível · Solo visível 1 | Normal | 10–13 | Ambas | Trubbish, Rolycoly |

### Dados 30

**Galar Mine** (local original 30).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 11–15 | Ambas | Diglett, Roggenrola, Woobat, Drilbur, Timburr, Rolycoly |
| visível · Campo visível 1 | Normal | 11–14 | Ambas | Diglett, Roggenrola, Woobat, Drilbur, Timburr, Rolycoly |

### Dados 32

**Route 4** (local original 32).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 13–15 | Ambas | Meowth (forma 2), Budew, Joltik, Ferroseed, Cutiefly, Wooloo, Milcery |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 13–15 | Ambas | Skwovet |
| oculto · Oculto 1 (ver condição) | Pesca | 13–15 | Ambas | Goldeen, Magikarp, Chewtle |
| visível · Campo visível 1 | Normal | 14–16 | Ambas | Pikachu, Meowth (forma 2), Eevee, Electrike, Pumpkaboo, Pumpkaboo (forma 1), Pumpkaboo (forma 2), Pumpkaboo (forma 3), Yamper |

### Dados 40

**Route 5** (local original 40).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 16–18 | Sword | Nuzleaf, Nincada, Espurr, Swirlix, Dewpider, Dottler, Applin |
| oculto · Oculto 1 (ver condição) | Normal | 16–18 | Shield | Lombre, Nincada, Espurr, Spritzee, Dewpider, Dottler, Applin |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 16–18 | Ambas | Skwovet |
| oculto · Oculto 1 (ver condição) | Pesca | 16–18 | Ambas | Goldeen, Magikarp, Chewtle |
| visível · Campo visível 1 | Normal | 19–21 | Sword | Farfetch’d (forma 1), Wobbuffet, Drifloon, Minccino, Swirlix, Stufful |
| visível · Campo visível 1 | Normal | 19–21 | Shield | Wobbuffet, Drifloon, Minccino, Spritzee, Stufful |

### Dados 44

**Hulbury** (local original 44).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Só pesca | Pesca | 20–24 | Sword | Chinchou, Basculin, Wishiwashi, Chewtle, Arrokuda |
| oculto · Só pesca | Pesca | 20–24 | Shield | Chinchou, Basculin (forma 1), Wishiwashi, Chewtle, Arrokuda |

### Dados 52

**Motostoke Outskirts** (local original 52).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 21–24 | Sword | Roggenrola, Scraggy, Pawniard, Chewtle, Impidimp |
| oculto · Oculto 1 (ver condição) | Normal | 21–24 | Shield | Croagunk, Roggenrola, Pawniard, Chewtle, Impidimp |
| visível · Campo visível 1 | Normal | 22–26 | Sword | Koffing, Noctowl, Sudowoodo, Sawk, Hatenna |
| visível · Campo visível 1 | Normal | 22–26 | Shield | Koffing, Noctowl, Sudowoodo, Throh, Salandit, Hatenna |

### Dados 54

**Galar Mine No. 2** (local original 54).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 20–24 | Sword | Shuckle, Shellos (forma 1), Scraggy, Stunfisk (forma 1), Binacle, Noibat, Wimpod |
| oculto · Oculto 1 (ver condição) | Normal | 20–24 | Shield | Shuckle, Shellos (forma 1), Croagunk, Stunfisk (forma 1), Noibat, Wimpod |
| oculto · Oculto 1 (ver condição) | Pesca | 20–24 | Ambas | Barboach, Corphish |
| oculto · Oculto 1 (ver condição) | Normal / Pesca | 20–24 | Ambas | Chewtle |
| visível · Campo visível 1 | Normal | 20–24 | Sword | Shuckle, Shellos (forma 1), Scraggy, Binacle, Noibat, Wimpod, Chewtle |
| visível · Campo visível 1 | Normal | 20–24 | Shield | Shuckle, Shellos (forma 1), Croagunk, Binacle, Noibat, Wimpod, Chewtle |

### Dados 68

**Route 6** (local original 68).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Sol forte | 28–30 | Ambas | Torkoal, Duskull, Hippopotas, Skorupi, Heatmor, Durant, Hawlucha, Silicobra |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 28–30 | Ambas | Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 28–30 | Ambas | Goldeen, Magikarp, Drednaw |
| visível · Campo visível 1 | Sol forte | 29–33 | Ambas | Dugtrio, Trapinch, Maractus, Yamask (forma 1), Axew, Helioptile |

### Dados 76

**Glimwood Tangle** (local original 76).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 34–36 | Sword | Swirlix, Phantump, Shiinotic, Passimian, Sinistea, Sinistea (forma 1), Hattrem, Morgrem, Indeedee |
| oculto · Oculto 1 (ver condição) | Normal | 34–36 | Shield | Ponyta (forma 1), Spritzee, Phantump, Shiinotic, Oranguru, Sinistea, Sinistea (forma 1), Hattrem, Morgrem, Indeedee (forma 1) |

### Dados 84

**Route 7** (local original 84).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 36–40 | Sword | Liepard, Seismitoad, Karrablast, Shelmet, Meowstic, Corviknight, Toxel |
| oculto · Oculto 1 (ver condição) | Normal | 36–40 | Shield | Liepard, Seismitoad, Karrablast, Shelmet, Meowstic (forma 1), Corviknight, Toxel |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 36–40 | Ambas | Greedent |
| visível · Campo visível 1 | Normal | 37–41 | Ambas | Liepard, Galvantula, Inkay, Thievul, Perrserker, Morpeko |

### Dados 86

**Route 8** (local original 86).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 38–40 | Ambas | Haunter, Rhyhorn, Dusclops, Bronzong, Hippowdon, Drapion, Sandaconda, Falinks |
| visível · Campo visível 1 | Normal | 39–41 | Sword | Solrock, Boldore, Gurdurr, Golett, Pawniard, Rufflet, Togedemaru |
| visível · Campo visível 1 | Normal | 39–41 | Shield | Lunatone, Boldore, Gurdurr, Golett, Pawniard, Vullaby, Togedemaru |

### Dados 88

**Route 8 / Steamdrift Way** (local original 88).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Neve | 38–41 | Sword | Sneasel, Delibird, Snover, Darumaka (forma 1), Snom |
| oculto · Oculto 1 (ver condição) | Neve | 38–41 | Shield | Sneasel, Delibird, Snover, Snom |
| visível · Campo visível 1 | Neve | 39–43 | Sword | Sneasel, Snorunt, Sawk, Vanillish, Snom |
| visível · Campo visível 1 | Neve | 39–43 | Shield | Sneasel, Snorunt, Throh, Vanillish, Snom |

### Dados 90

**Route 9** (local original 90).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Neve | 38–42 | Ambas | Kingler, Cramorant, Pincurchin |
| oculto · Oculto 1 (ver condição) | Pesca | 38–42 | Ambas | Wishiwashi, Pyukumuku |
| oculto · Oculto 1 (ver condição) | Neve / Pesca | 38–42 | Ambas | Octillery |
| visível · Campo visível 1 | Neve | 41–44 | Ambas | Pelipper, Gastrodon (forma 1), Jellicent, Mareanie, Pyukumuku |
| visível · Água visível 1 | Neve | 39–43 | Ambas | Qwilfish, Pelipper, Mantyke, Jellicent |

### Dados 92

**Route 9 / Circhester Bay** (local original 92).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Neve | 39–43 | Ambas | Gastrodon (forma 1), Inkay, Cramorant, Pincurchin |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 39–43 | Ambas | Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 39–43 | Ambas | Lapras, Mantine, Wailmer, Wailord, Mantyke |
| visível · Campo visível 1 | Neve | 39–43 | Ambas | Octillery, Barbaracle, Bergmite, Toxapex, Dhelmise, Clobbopus |
| visível · Água visível 1 | Neve | 39–43 | Ambas | Remoraid, Mantine, Wailmer, Mantyke |

### Dados 94

**Route 9 / Outer Spikemuth** (local original 94).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Nublado | 40–44 | Ambas | Liepard, Thievul, Perrserker, Morpeko |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 40–44 | Ambas | Greedent |
| visível · Campo visível 1 | Nublado | 40–44 | Ambas | Jellicent, Bergmite, Mareanie, Dhelmise, Clobbopus |

### Dados 106

**Route 10** (local original 106).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Nevasca | 43–46 | Sword | Rhydon, Darumaka (forma 1), Vanillish, Klang, Snom |
| oculto · Oculto 1 (ver condição) | Nevasca | 44–46 | Sword | Abomasnow, Darumaka (forma 1), Vanillish, Beartic, Snom, Stonjourner |
| oculto · Oculto 1 (ver condição) | Nevasca | 44–46 | Shield | Abomasnow, Vanillish, Beartic, Snom, Eiscue |
| oculto · Oculto 1 (ver condição) | Nevasca | 44–49 | Shield | Rhydon, Vanillish, Klang, Snom |
| visível · Campo visível 1 | Nevasca | 45–48 | Ambas | Mr. Mime (forma 1), Sneasel, Glalie, Snover, Vanilluxe, Cubchoo, Duraludon |

### Dados 122

**Rolling Fields** (local original 122).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 7–9 | Sword | Bounsweet |
| oculto · Oculto 1 (ver condição) | Normal | 7–10 | Shield | Bounsweet |
| oculto · Oculto 1 (ver condição) | Nublado | 7–9 | Sword | Oddish, Budew |
| oculto · Oculto 1 (ver condição) | Nublado | 7–10 | Shield | Oddish, Budew |
| oculto · Oculto 1 (ver condição) | Chuva | 7–9 | Sword | Nuzleaf, Wingull |
| oculto · Oculto 1 (ver condição) | Chuva | 7–10 | Shield | Lotad, Wingull |
| oculto · Oculto 1 (ver condição) | Tempestade | 7–9 | Sword | Electrike, Joltik |
| oculto · Oculto 1 (ver condição) | Tempestade | 7–10 | Shield | Electrike, Joltik |
| oculto · Oculto 1 (ver condição) | Sol forte | 7–9 | Sword | Vulpix, Mudbray |
| oculto · Oculto 1 (ver condição) | Sol forte | 7–10 | Shield | Growlithe, Mudbray |
| oculto · Oculto 1 (ver condição) | Neve | 7–9 | Sword | Vanillite |
| oculto · Oculto 1 (ver condição) | Neve | 7–10 | Shield | Vanillite |
| oculto · Oculto 1 (ver condição) | Normal / Neve | 7–9 | Sword | Minccino |
| oculto · Oculto 1 (ver condição) | Normal / Neve | 7–10 | Shield | Minccino |
| oculto · Oculto 1 (ver condição) | Nevasca | 7–9 | Sword | Delibird, Snorunt |
| oculto · Oculto 1 (ver condição) | Nevasca | 7–10 | Shield | Delibird, Snorunt |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 7–9 | Sword | Swinub |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 7–10 | Shield | Swinub |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 7–9 | Sword | Dwebble, Golett |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 7–10 | Shield | Dwebble, Golett |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 7–9 | Sword | Baltoy |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 7–10 | Shield | Baltoy |
| oculto · Oculto 1 (ver condição) | Neblina | 7–9 | Sword | Natu, Munna |
| oculto · Oculto 1 (ver condição) | Neblina | 7–10 | Shield | Natu, Munna |
| oculto · Oculto 1 (ver condição) | Nublado / Chuva / Tempestade / Neblina | 7–10 | Shield | Metapod |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Neblina | 7–9 | Sword | Metapod |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 7–9 | Sword | Bunnelby |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 7–10 | Shield | Bunnelby |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 7–10 | Ambas | Cherubi, Skwovet |
| visível · Campo visível 1 | Normal | 7–10 | Ambas | Combee |
| visível · Campo visível 1 | Tempestade | 7–10 | Ambas | Electrike |
| visível · Campo visível 1 | Chuva / Tempestade | 7–10 | Ambas | Wingull |
| visível · Campo visível 1 | Sol forte | 7–10 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 7–10 | Shield | Growlithe |
| visível · Campo visível 1 | Nevasca | 7–10 | Ambas | Delibird |
| visível · Campo visível 1 | Neve / Nevasca | 7–10 | Ambas | Vanillite |
| visível · Campo visível 1 | Tempestade de areia | 7–10 | Ambas | Baltoy |
| visível · Campo visível 1 | Nublado / Neblina | 7–10 | Ambas | Ralts |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Sol forte / Neve / Tempestade de areia / Neblina | 7–10 | Ambas | Bunnelby |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 7–10 | Ambas | Metapod, Tyrogue |
| visível · Campo visível 2 | Normal | 7–10 | Ambas | Combee |
| visível · Campo visível 2 | Chuva | 7–10 | Ambas | Wingull |
| visível · Campo visível 2 | Tempestade | 7–10 | Ambas | Electrike |
| visível · Campo visível 2 | Sol forte | 7–10 | Sword | Vulpix |
| visível · Campo visível 2 | Sol forte | 7–10 | Shield | Growlithe |
| visível · Campo visível 2 | Neve / Nevasca | 7–10 | Ambas | Vanillite |
| visível · Campo visível 2 | Tempestade de areia | 7–10 | Ambas | Baltoy |
| visível · Campo visível 2 | Nublado / Neblina | 7–10 | Ambas | Ralts |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 7–10 | Ambas | Metapod, Tyrogue, Pancham |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 7–10 | Ambas | Butterfree, Pidove |
| visível · Solo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 8–10 | Ambas | Diglett, Roggenrola |

### Dados 124

**Dappled Grove** (local original 124).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Nublado | 11–15 | Ambas | Stunky, Stufful |
| oculto · Oculto 1 (ver condição) | Chuva | 11–15 | Ambas | Tympole |
| oculto · Oculto 1 (ver condição) | Tempestade | 11–15 | Ambas | Joltik |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 11–15 | Ambas | Grubbin |
| oculto · Oculto 1 (ver condição) | Sol forte | 11–15 | Sword | Vulpix, Mudbray |
| oculto · Oculto 1 (ver condição) | Sol forte | 11–15 | Shield | Growlithe, Mudbray |
| oculto · Oculto 1 (ver condição) | Neve | 11–15 | Ambas | Snover |
| oculto · Oculto 1 (ver condição) | Nevasca | 11–15 | Ambas | Klink |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 11–15 | Ambas | Snorunt, Vanillite |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 11–15 | Ambas | Baltoy, Golett |
| oculto · Oculto 1 (ver condição) | Normal / Tempestade de areia | 11–15 | Ambas | Bounsweet |
| oculto · Oculto 1 (ver condição) | Normal / Sol forte / Neve / Nevasca / Tempestade de areia | 11–15 | Ambas | Bunnelby |
| oculto · Oculto 1 (ver condição) | Neblina | 11–15 | Ambas | Ralts, Purrloin |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Neblina | 11–15 | Sword | Seedot |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Neblina | 11–15 | Shield | Lotad |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neblina | 11–15 | Ambas | Budew |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 11–15 | Ambas | Cherubi, Skwovet |
| visível · Campo visível 1 | Nublado | 13–15 | Ambas | Tyrogue |
| visível · Campo visível 1 | Tempestade | 13–15 | Ambas | Electrike |
| visível · Campo visível 1 | Chuva / Tempestade | 13–15 | Ambas | Tympole |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade | 13–15 | Ambas | Oddish |
| visível · Campo visível 1 | Sol forte | 13–15 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 13–15 | Shield | Growlithe |
| visível · Campo visível 1 | Nevasca | 13–15 | Ambas | Vanillite |
| visível · Campo visível 1 | Neve / Nevasca | 13–15 | Ambas | Delibird |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 13–15 | Ambas | Baltoy |
| visível · Campo visível 1 | Normal / Chuva / Sol forte / Neve / Nevasca / Tempestade de areia | 13–15 | Ambas | Bunnelby |
| visível · Campo visível 1 | Neblina | 13–15 | Ambas | Ralts, Purrloin |
| visível · Campo visível 1 | Normal / Nublado / Neve / Tempestade de areia / Neblina | 13–15 | Ambas | Hoothoot |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 13–15 | Sword | Nuzleaf |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 13–15 | Shield | Lombre |

### Dados 126

**Watchtower Ruins** (local original 126).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Nublado | 11–14 | Ambas | Machop, Gastly |
| oculto · Oculto 1 (ver condição) | Normal / Nublado | 11–14 | Ambas | Bounsweet |
| oculto · Oculto 1 (ver condição) | Chuva | 11–14 | Ambas | Wingull, Tympole |
| oculto · Oculto 1 (ver condição) | Tempestade | 11–14 | Ambas | Electrike, Grubbin |
| oculto · Oculto 1 (ver condição) | Sol forte | 11–14 | Sword | Vulpix |
| oculto · Oculto 1 (ver condição) | Sol forte | 11–14 | Shield | Growlithe |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 11–14 | Ambas | Snorunt, Snover |
| oculto · Oculto 1 (ver condição) | Normal / Sol forte / Neve / Nevasca | 11–14 | Ambas | Drifloon |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 11–14 | Ambas | Dwebble |
| oculto · Oculto 1 (ver condição) | Normal / Sol forte / Tempestade de areia | 11–14 | Ambas | Golett |
| oculto · Oculto 1 (ver condição) | Neblina | 11–14 | Ambas | Purrloin |
| oculto · Oculto 1 (ver condição) | Normal / Chuva / Tempestade / Tempestade de areia / Neblina | 11–14 | Ambas | Pidove |
| oculto · Oculto 1 (ver condição) | Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 11–14 | Ambas | Duskull |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 11–14 | Ambas | Cherubi, Skwovet |
| visível · Campo visível 1 | Normal | 26–29 | Ambas | Golett |
| visível · Campo visível 1 | Nublado | 26–29 | Ambas | Oddish |
| visível · Campo visível 1 | Chuva | 26–29 | Ambas | Wingull |
| visível · Campo visível 1 | Sol forte | 26–29 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 26–29 | Shield | Growlithe |
| visível · Campo visível 1 | Normal / Nublado / Tempestade / Sol forte / Neve | 26–29 | Ambas | Drifloon |
| visível · Campo visível 1 | Neve / Nevasca | 26–29 | Ambas | Delibird |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 26–29 | Ambas | Shuckle |
| visível · Campo visível 1 | Neblina | 26–29 | Ambas | Ralts |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Neblina | 26–29 | Ambas | Duskull |
| visível · Campo visível 1 | Chuva / Tempestade / Nevasca / Tempestade de areia / Neblina | 26–29 | Ambas | Purrloin |
| visível · Campo visível 1 | Nublado / Chuva / Tempestade / Nevasca / Tempestade de areia / Neblina | 26–29 | Ambas | Gastly |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 26–29 | Ambas | Woobat, Noibat |

### Dados 128

**East Lake Axewell** (local original 128).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 8–12 | Ambas | Pidove, Bunnelby |
| oculto · Oculto 1 (ver condição) | Nublado | 8–12 | Ambas | Budew |
| oculto · Oculto 1 (ver condição) | Chuva | 8–12 | Ambas | Wingull, Grubbin |
| oculto · Oculto 1 (ver condição) | Tempestade | 8–12 | Ambas | Electrike, Joltik |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade | 8–12 | Ambas | Oddish |
| oculto · Oculto 1 (ver condição) | Sol forte | 8–12 | Sword | Vulpix, Mudbray |
| oculto · Oculto 1 (ver condição) | Sol forte | 8–12 | Shield | Growlithe, Mudbray |
| oculto · Oculto 1 (ver condição) | Neve | 8–12 | Ambas | Snorunt |
| oculto · Oculto 1 (ver condição) | Nevasca | 8–12 | Ambas | Vanillite |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 8–12 | Ambas | Snover |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 8–12 | Ambas | Baltoy, Dwebble |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 8–12 | Ambas | Onix |
| oculto · Oculto 1 (ver condição) | Neblina | 8–12 | Ambas | Purrloin, Munna |
| oculto · Oculto 1 (ver condição) | Nublado / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 8–12 | Ambas | Minccino |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 8–12 | Ambas | Stufful |
| oculto · Oculto 1 (ver condição) | Pesca | 8–12 | Ambas | Shellder, Goldeen, Magikarp, Wishiwashi |
| visível · Campo visível 1 | Normal | 10–15 | Ambas | Bounsweet |
| visível · Campo visível 1 | Chuva | 10–15 | Ambas | Wingull, Grubbin |
| visível · Campo visível 1 | Tempestade | 10–15 | Ambas | Electrike |
| visível · Campo visível 1 | Sol forte | 10–15 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 10–15 | Shield | Growlithe |
| visível · Campo visível 1 | Neve | 10–15 | Ambas | Snover |
| visível · Campo visível 1 | Neve / Nevasca | 10–15 | Ambas | Snorunt |
| visível · Campo visível 1 | Tempestade de areia | 10–15 | Ambas | Baltoy |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 10–15 | Ambas | Mudbray |
| visível · Campo visível 1 | Nublado / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia | 10–15 | Ambas | Pancham |
| visível · Campo visível 1 | Neblina | 10–15 | Ambas | Munna |
| visível · Campo visível 1 | Normal / Nublado / Tempestade / Neblina | 10–15 | Ambas | Oddish |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 10–15 | Ambas | Stufful |
| visível · Água visível 1 | Tempestade | 40–43 | Ambas | Chinchou |
| visível · Água visível 1 | Neve / Nevasca | 40–43 | Ambas | Vanillite |
| visível · Água visível 1 | Normal / Nublado / Chuva / Sol forte / Neve / Tempestade de areia / Neblina | 40–43 | Ambas | Frillish |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Nevasca / Tempestade de areia / Neblina | 40–43 | Ambas | Goldeen |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 40–43 | Ambas | Shellder, Wingull |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 12–15 | Ambas | Butterfree, Pidove |
| visível · Voo 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 8–11 | Ambas | Butterfree, Pidove |

### Dados 130

**West Lake Axewell** (local original 130).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 7–11 | Ambas | Bounsweet |
| oculto · Oculto 1 (ver condição) | Nublado | 7–11 | Ambas | Tyrogue |
| oculto · Oculto 1 (ver condição) | Tempestade | 7–11 | Ambas | Electrike, Joltik |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 7–11 | Ambas | Tympole |
| oculto · Oculto 1 (ver condição) | Sol forte | 7–11 | Sword | Vulpix |
| oculto · Oculto 1 (ver condição) | Sol forte | 7–11 | Shield | Growlithe |
| oculto · Oculto 1 (ver condição) | Nublado / Sol forte | 7–11 | Ambas | Pancham |
| oculto · Oculto 1 (ver condição) | Neve | 7–11 | Ambas | Snorunt |
| oculto · Oculto 1 (ver condição) | Nevasca | 7–11 | Ambas | Klink |
| oculto · Oculto 1 (ver condição) | Sol forte / Nevasca | 7–11 | Ambas | Bunnelby |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 7–11 | Ambas | Delibird, Vanillite |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 7–11 | Ambas | Nincada, Mudbray |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade de areia | 7–11 | Ambas | Wooper |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 7–11 | Ambas | Baltoy |
| oculto · Oculto 1 (ver condição) | Neblina | 7–11 | Ambas | Natu, Ralts |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Neblina | 7–11 | Ambas | Krabby |
| oculto · Oculto 1 (ver condição) | Normal / Chuva / Neve / Neblina | 7–11 | Ambas | Wingull |
| oculto · Oculto 1 (ver condição) | Pesca | 7–11 | Ambas | Goldeen, Magikarp, Remoraid, Wishiwashi |
| visível · Campo visível 1 | Nublado | 8–14 | Sword | Seedot, Budew |
| visível · Campo visível 1 | Nublado | 8–14 | Shield | Lotad, Budew |
| visível · Campo visível 1 | Tempestade | 8–14 | Ambas | Electrike |
| visível · Campo visível 1 | Chuva / Tempestade | 8–14 | Ambas | Wingull |
| visível · Campo visível 1 | Sol forte | 8–14 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 8–14 | Shield | Growlithe |
| visível · Campo visível 1 | Neve | 8–14 | Ambas | Snorunt |
| visível · Campo visível 1 | Nevasca | 8–14 | Ambas | Klink |
| visível · Campo visível 1 | Normal / Chuva / Nevasca | 8–14 | Ambas | Krabby |
| visível · Campo visível 1 | Neve / Nevasca | 8–14 | Ambas | Vanillite |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 8–14 | Ambas | Dwebble, Bunnelby |
| visível · Campo visível 1 | Neblina | 8–14 | Ambas | Natu |
| visível · Campo visível 1 | Normal / Chuva / Tempestade / Neblina | 8–14 | Ambas | Wooper |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Neve / Nevasca / Neblina | 8–14 | Ambas | Tympole |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Neve / Tempestade de areia / Neblina | 8–14 | Ambas | Purrloin |
| visível · Água visível 1 | Tempestade | 38–40 | Ambas | Chinchou |
| visível · Água visível 1 | Neve | 38–40 | Ambas | Shellder |
| visível · Água visível 1 | Neve / Nevasca | 38–40 | Ambas | Vanillite |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Tempestade de areia / Neblina | 38–40 | Ambas | Remoraid |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Nevasca / Tempestade de areia / Neblina | 38–40 | Ambas | Goldeen |
| visível · Água visível 1 | Normal / Nublado / Chuva / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 38–40 | Ambas | Frillish |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 38–40 | Ambas | Magikarp |

### Dados 132

**Axew’s Eye** (local original 132).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 35–40 | Ambas | Bewear, Steenee |
| oculto · Oculto 1 (ver condição) | Nublado | 35–40 | Ambas | Gloom, Roselia |
| oculto · Oculto 1 (ver condição) | Chuva | 35–40 | Ambas | Pelipper, Charjabug |
| oculto · Oculto 1 (ver condição) | Tempestade | 35–40 | Ambas | Manectric, Crawdaunt |
| oculto · Oculto 1 (ver condição) | Sol forte | 35–40 | Sword | Vulpix |
| oculto · Oculto 1 (ver condição) | Sol forte | 35–40 | Shield | Growlithe |
| oculto · Oculto 1 (ver condição) | Neve | 35–40 | Ambas | Vanillish |
| oculto · Oculto 1 (ver condição) | Nevasca | 35–40 | Ambas | Delibird, Klink |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 35–40 | Ambas | Snover |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 35–40 | Ambas | Baltoy, Crustle |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 35–40 | Ambas | Mudsdale |
| oculto · Oculto 1 (ver condição) | Neblina | 35–40 | Ambas | Liepard, Munna |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Neblina | 35–40 | Ambas | Unfezant |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 35–40 | Ambas | Diggersby |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 35–40 | Ambas | Cherubi, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 35–40 | Ambas | Magikarp, Gyarados, Octillery, Wishiwashi |
| visível · Campo visível 1 | Normal / Nublado | 36–40 | Ambas | Machoke |
| visível · Campo visível 1 | Normal / Nublado / Tempestade | 36–40 | Ambas | Kingler |
| visível · Campo visível 1 | Chuva / Tempestade | 36–40 | Ambas | Crawdaunt, Seismitoad |
| visível · Campo visível 1 | Sol forte | 36–40 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 36–40 | Shield | Growlithe |
| visível · Campo visível 1 | Neve | 36–40 | Ambas | Delibird |
| visível · Campo visível 1 | Nevasca | 36–40 | Ambas | Bronzong |
| visível · Campo visível 1 | Neve / Nevasca | 36–40 | Ambas | Snover, Vanillish |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 36–40 | Ambas | Crustle, Mudsdale |
| visível · Campo visível 1 | Neblina | 36–40 | Ambas | Drifblim |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Neblina | 36–40 | Ambas | Axew |
| visível · Campo visível 1 | Tempestade de areia / Neblina | 36–40 | Ambas | Claydol |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 36–40 | Ambas | Bewear |

### Dados 134

**South Lake Miloch** (local original 134).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Nublado | 11–13 | Ambas | Tyrogue |
| oculto · Oculto 1 (ver condição) | Normal / Chuva | 11–13 | Ambas | Wingull |
| oculto · Oculto 1 (ver condição) | Tempestade | 11–13 | Ambas | Electrike, Joltik |
| oculto · Oculto 1 (ver condição) | Sol forte | 11–13 | Sword | Vulpix |
| oculto · Oculto 1 (ver condição) | Sol forte | 11–13 | Shield | Growlithe |
| oculto · Oculto 1 (ver condição) | Nublado / Sol forte | 11–13 | Ambas | Roselia |
| oculto · Oculto 1 (ver condição) | Neve | 11–13 | Ambas | Snorunt, Vanillite |
| oculto · Oculto 1 (ver condição) | Nevasca | 11–13 | Ambas | Snover, Klink |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 11–13 | Ambas | Wooper |
| oculto · Oculto 1 (ver condição) | Normal / Chuva / Tempestade de areia | 11–13 | Ambas | Tympole |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 11–13 | Ambas | Nincada, Baltoy |
| oculto · Oculto 1 (ver condição) | Neblina | 11–13 | Ambas | Natu, Ralts |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Neve / Nevasca / Neblina | 11–13 | Ambas | Machop, Corphish |
| oculto · Oculto 1 (ver condição) | Pesca | 11–13 | Ambas | Magikarp, Remoraid, Barboach, Pyukumuku |
| visível · Campo visível 1 | Normal | 14–15 | Shield | Machop, Krabby, Lombre, Corphish, Stunky |
| visível · Campo visível 1 | Nublado | 14–16 | Shield | Lombre |
| visível · Campo visível 1 | Normal / Nublado | 14–16 | Sword | Nuzleaf |
| visível · Campo visível 1 | Chuva | 14–16 | Ambas | Magikarp |
| visível · Campo visível 1 | Tempestade | 14–16 | Ambas | Joltik, Pyukumuku |
| visível · Campo visível 1 | Chuva / Tempestade | 14–16 | Ambas | Tympole |
| visível · Campo visível 1 | Sol forte | 14–16 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 14–16 | Shield | Growlithe |
| visível · Campo visível 1 | Neve | 14–16 | Ambas | Snover |
| visível · Campo visível 1 | Nublado / Chuva / Tempestade / Neve | 14–16 | Shield | Krabby |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Neve | 14–16 | Sword | Krabby |
| visível · Campo visível 1 | Nevasca | 14–16 | Ambas | Delibird, Klink |
| visível · Campo visível 1 | Neve / Nevasca | 14–16 | Ambas | Vanillite |
| visível · Campo visível 1 | Tempestade de areia | 14–16 | Ambas | Dwebble |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 14–16 | Ambas | Mudbray |
| visível · Campo visível 1 | Nublado / Sol forte / Tempestade de areia | 14–16 | Shield | Stunky |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Tempestade de areia | 14–16 | Sword | Stunky |
| visível · Campo visível 1 | Nublado / Chuva / Sol forte / Neve / Nevasca / Tempestade de areia | 14–16 | Shield | Machop |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Sol forte / Neve / Nevasca / Tempestade de areia | 14–16 | Sword | Machop |
| visível · Campo visível 1 | Neblina | 14–16 | Ambas | Ralts, Drifloon, Bronzor |
| visível · Campo visível 1 | Nublado / Chuva / Tempestade / Neve / Neblina | 14–16 | Shield | Corphish |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Neve / Neblina | 14–16 | Sword | Corphish |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade | 14–16 | Ambas | Stunky |
| visível · Campo visível 2 | Sol forte | 14–16 | Sword | Vulpix |
| visível · Campo visível 2 | Sol forte | 14–16 | Shield | Growlithe |
| visível · Campo visível 2 | Neve / Nevasca | 14–16 | Ambas | Snover |
| visível · Campo visível 2 | Tempestade de areia | 14–16 | Ambas | Dwebble |
| visível · Campo visível 2 | Neblina | 14–16 | Ambas | Bronzor |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 14–16 | Ambas | Machop, Tyrogue |
| visível · Água visível 1 | Neve / Nevasca | 41–44 | Ambas | Vanillite |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Tempestade de areia / Neblina | 41–44 | Ambas | Wingull |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 41–44 | Ambas | Goldeen, Barboach, Drifloon |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 14–16 | Ambas | Wingull, Drifloon |

### Dados 136

**Giant’s Seat** (local original 136).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 30–35 | Ambas | Tranquill, Diggersby |
| oculto · Oculto 1 (ver condição) | Nublado | 30–35 | Ambas | Machoke, Haunter |
| oculto · Oculto 1 (ver condição) | Chuva | 30–35 | Sword | Quagsire, Nuzleaf |
| oculto · Oculto 1 (ver condição) | Chuva | 30–35 | Shield | Quagsire, Lombre |
| oculto · Oculto 1 (ver condição) | Tempestade | 30–35 | Ambas | Manectric, Crawdaunt |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 30–35 | Ambas | Swinub, Delibird |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 30–35 | Ambas | Dwebble, Mudsdale |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Sol forte / Tempestade de areia | 30–35 | Ambas | Onix |
| oculto · Oculto 1 (ver condição) | Neblina | 30–35 | Ambas | Xatu, Liepard |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 30–35 | Ambas | Bronzor, Bewear |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 30–35 | Ambas | Cherubi, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 30–35 | Ambas | Shellder, Cloyster, Gyarados, Pyukumuku |
| visível · Campo visível 1 | Normal | 33–38 | Sword | Machoke |
| visível · Campo visível 1 | Nublado | 33–38 | Ambas | Tyrogue |
| visível · Campo visível 1 | Chuva | 33–38 | Ambas | Wooper |
| visível · Campo visível 1 | Normal / Chuva | 33–38 | Sword | Nuzleaf |
| visível · Campo visível 1 | Normal / Chuva | 33–38 | Shield | Lombre |
| visível · Campo visível 1 | Tempestade | 33–38 | Ambas | Electrike, Palpitoad |
| visível · Campo visível 1 | Sol forte | 33–38 | Sword | Vulpix, Mudbray |
| visível · Campo visível 1 | Sol forte | 33–38 | Shield | Growlithe, Mudbray |
| visível · Campo visível 1 | Nevasca | 33–38 | Ambas | Delibird |
| visível · Campo visível 1 | Neve / Nevasca | 33–38 | Ambas | Snorunt, Snover |
| visível · Campo visível 1 | Tempestade de areia | 33–38 | Ambas | Golett |
| visível · Campo visível 1 | Normal / Tempestade de areia | 33–38 | Ambas | Stufful |
| visível · Campo visível 1 | Nublado / Neve / Tempestade de areia | 33–38 | Sword | Machop |
| visível · Campo visível 1 | Normal / Nublado / Neve / Tempestade de areia | 33–38 | Shield | Machop |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia | 33–38 | Ambas | Bronzor |
| visível · Campo visível 1 | Neblina | 33–38 | Ambas | Natu, Duskull, Munna |
| visível · Campo visível 1 | Nublado / Chuva / Sol forte / Neblina | 33–38 | Ambas | Gastly |

### Dados 138

**North Lake Miloch** (local original 138).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 14–16 | Ambas | Pidove, Diggersby |
| oculto · Oculto 1 (ver condição) | Nublado | 14–16 | Ambas | Machop, Gastly |
| oculto · Oculto 1 (ver condição) | Chuva | 14–16 | Ambas | Tympole |
| oculto · Oculto 1 (ver condição) | Tempestade | 14–16 | Ambas | Joltik |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 14–16 | Ambas | Grubbin |
| oculto · Oculto 1 (ver condição) | Neve | 14–16 | Sword | Snorunt, Snover |
| oculto · Oculto 1 (ver condição) | Nevasca | 14–15 | Sword | Delibird, Snorunt, Stunky, Snover |
| oculto · Oculto 1 (ver condição) | Nevasca | 14–16 | Shield | Delibird |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 14–16 | Shield | Snorunt, Snover |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 14–16 | Ambas | Dwebble |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 14–16 | Ambas | Baltoy, Mudbray |
| oculto · Oculto 1 (ver condição) | Neblina | 14–16 | Ambas | Natu, Ralts |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Neblina | 14–16 | Ambas | Stufful |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Tempestade de areia / Neblina | 14–16 | Sword | Stunky |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 14–16 | Shield | Stunky |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 14–16 | Ambas | Cherubi, Skwovet |
| oculto · Oculto 1 (ver condição) | Pesca | 14–16 | Sword | Magikarp, Barboach, Basculin |
| oculto · Oculto 1 (ver condição) | Pesca | 14–16 | Shield | Magikarp, Barboach, Basculin (forma 1) |
| visível · Campo visível 1 | Chuva / Tempestade | 26–28 | Ambas | Palpitoad |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade | 26–28 | Ambas | Gloom |
| visível · Campo visível 1 | Sol forte | 26–28 | Sword | Vulpix |
| visível · Campo visível 1 | Sol forte | 26–28 | Shield | Growlithe |
| visível · Campo visível 1 | Neve | 26–28 | Ambas | Delibird |
| visível · Campo visível 1 | Nevasca | 26–28 | Ambas | Klink |
| visível · Campo visível 1 | Neve / Nevasca | 26–28 | Ambas | Snorunt, Vanillite |
| visível · Campo visível 1 | Tempestade de areia | 26–28 | Ambas | Golett |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 26–28 | Ambas | Dwebble |
| visível · Campo visível 1 | Normal / Sol forte / Tempestade de areia | 26–28 | Ambas | Bunnelby |
| visível · Campo visível 1 | Neblina | 26–28 | Ambas | Ralts, Drifloon |
| visível · Campo visível 1 | Nublado / Chuva / Tempestade / Neve / Nevasca / Neblina | 26–28 | Ambas | Purrloin |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Tempestade de areia / Neblina | 26–28 | Ambas | Stunky |
| visível · Água visível 1 | Neve / Nevasca | 42–45 | Ambas | Vanillite |
| visível · Água visível 1 | Chuva / Tempestade / Tempestade de areia | 42–45 | Ambas | Goldeen |
| visível · Água visível 1 | Normal / Nublado / Chuva / Sol forte / Neve / Neblina | 42–45 | Ambas | Wingull |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Nevasca / Tempestade de areia / Neblina | 42–45 | Ambas | Barboach |
| visível · Água visível 1 | Normal / Nublado / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 42–45 | Ambas | Drifloon |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 42–45 | Ambas | Frillish |

### Dados 140

**Motostoke Riverbank** (local original 140).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 26–28 | Ambas | Eldegoss |
| oculto · Oculto 1 (ver condição) | Nublado | 26–28 | Ambas | Skorupi |
| oculto · Oculto 1 (ver condição) | Normal / Nublado | 26–28 | Ambas | Dubwool |
| oculto · Oculto 1 (ver condição) | Chuva | 26–28 | Ambas | Karrablast, Shelmet, Binacle |
| oculto · Oculto 1 (ver condição) | Tempestade | 26–28 | Ambas | Shellos (forma 1), Wimpod, Boltund |
| oculto · Oculto 1 (ver condição) | Sol forte | 26–28 | Ambas | Litwick |
| oculto · Oculto 1 (ver condição) | Neve | 26–28 | Ambas | Vanillite |
| oculto · Oculto 1 (ver condição) | Nevasca | 26–28 | Ambas | Ferroseed, Pawniard |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 26–28 | Ambas | Sneasel |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Ambas | Onix |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 26–28 | Ambas | Rhyhorn |
| oculto · Oculto 1 (ver condição) | Neblina | 26–28 | Ambas | Elgyem, Espurr |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Sol forte / Neve / Tempestade de areia / Neblina | 26–28 | Ambas | Noctowl |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 26–28 | Ambas | Sigilyph, Corvisquire |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 26–28 | Ambas | Cherubi, Skwovet, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 26–28 | Sword | Basculin, Mareanie, Arrokuda, Barraskewda |
| oculto · Oculto 1 (ver condição) | Pesca | 26–28 | Shield | Basculin (forma 1), Mareanie, Arrokuda, Barraskewda |
| visível · Campo visível 1 | Normal | 26–28 | Sword | Munchlax, Gossifleur |
| visível · Campo visível 1 | Normal | 28–30 | Shield | Munchlax, Gossifleur |
| visível · Campo visível 1 | Nublado | 26–28 | Sword | Koffing, Sawk, Rookidee |
| visível · Campo visível 1 | Nublado | 28–30 | Shield | Koffing, Throh, Rookidee |
| visível · Campo visível 1 | Chuva | 26–28 | Sword | Dewpider, Wimpod, Chewtle |
| visível · Campo visível 1 | Chuva | 28–30 | Shield | Dewpider, Wimpod |
| visível · Campo visível 1 | Tempestade | 26–28 | Sword | Mareanie, Yamper, Toxel |
| visível · Campo visível 1 | Tempestade | 28–30 | Shield | Yamper, Toxel |
| visível · Campo visível 1 | Chuva / Tempestade | 28–30 | Shield | Chewtle |
| visível · Campo visível 1 | Sol forte | 26–28 | Sword | Torkoal |
| visível · Campo visível 1 | Sol forte | 28–30 | Shield | Torkoal, Salandit |
| visível · Campo visível 1 | Normal / Neve | 26–28 | Sword | Wooloo |
| visível · Campo visível 1 | Normal / Neve | 28–30 | Shield | Wooloo |
| visível · Campo visível 1 | Nevasca | 26–28 | Sword | Pawniard |
| visível · Campo visível 1 | Nevasca | 28–30 | Shield | Pawniard |
| visível · Campo visível 1 | Neve / Nevasca | 26–28 | Sword | Sneasel, Vanillite |
| visível · Campo visível 1 | Neve / Nevasca | 28–30 | Shield | Sneasel, Vanillite |
| visível · Campo visível 1 | Tempestade de areia | 26–28 | Sword | Sudowoodo |
| visível · Campo visível 1 | Tempestade de areia | 28–30 | Shield | Sudowoodo |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 26–28 | Sword | Rhyhorn, Rolycoly |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 28–30 | Shield | Rhyhorn, Rolycoly |
| visível · Campo visível 1 | Normal / Chuva / Tempestade / Sol forte / Tempestade de areia | 26–28 | Sword | Skorupi |
| visível · Campo visível 1 | Normal / Chuva / Tempestade / Sol forte / Tempestade de areia | 28–30 | Shield | Skorupi |
| visível · Campo visível 1 | Neblina | 26–28 | Sword | Clefairy, Wobbuffet, Duskull |
| visível · Campo visível 1 | Neblina | 28–30 | Shield | Clefairy, Wobbuffet, Duskull |
| visível · Campo visível 1 | Nublado / Neve / Nevasca / Neblina | 26–28 | Sword | Cutiefly |
| visível · Campo visível 1 | Nublado / Neve / Nevasca / Neblina | 28–30 | Shield | Cutiefly |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 26–28 | Sword | Purrloin |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Shield | Purrloin |
| visível · Água visível 1 | Neve / Nevasca | 40–43 | Ambas | Vanillite |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 40–43 | Sword | Mantyke, Basculin, Arrokuda |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 40–43 | Shield | Mantyke, Basculin (forma 1), Arrokuda |

### Dados 142

**Bridge Field** (local original 142).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 26–28 | Ambas | Wobbuffet, Liepard |
| oculto · Oculto 1 (ver condição) | Nublado | 26–28 | Ambas | Karrablast, Shelmet, Diggersby |
| oculto · Oculto 1 (ver condição) | Chuva | 26–28 | Ambas | Wimpod |
| oculto · Oculto 1 (ver condição) | Tempestade | 26–28 | Ambas | Noibat |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 26–28 | Ambas | Shellos (forma 1), Binacle |
| oculto · Oculto 1 (ver condição) | Sol forte | 26–28 | Ambas | Carkol |
| oculto · Oculto 1 (ver condição) | Neve | 26–28 | Sword | Vanillite |
| oculto · Oculto 1 (ver condição) | Nevasca | 26–28 | Sword | Mawile, Cubchoo |
| oculto · Oculto 1 (ver condição) | Nevasca | 26–28 | Shield | Vanillite |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 26–28 | Sword | Sneasel |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 26–28 | Shield | Sneasel, Cubchoo |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Sword | Rhyhorn, Sudowoodo, Rufflet |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Shield | Rhyhorn, Sudowoodo, Vullaby |
| oculto · Oculto 1 (ver condição) | Normal / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia | 26–28 | Ambas | Inkay |
| oculto · Oculto 1 (ver condição) | Neblina | 26–28 | Ambas | Elgyem, Milcery |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Neblina | 26–28 | Ambas | Togepi |
| oculto · Oculto 1 (ver condição) | Sol forte / Neblina | 26–28 | Ambas | Litwick |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Sol forte / Neve / Neblina | 26–28 | Ambas | Thievul |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 26–28 | Ambas | Palpitoad, Ferroseed |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 26–28 | Ambas | Cherubi, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 26–28 | Ambas | Magikarp, Gyarados, Lanturn, Qwilfish, Drednaw |
| visível · Campo visível 1 | Nublado | 27–29 | Sword | Sawk |
| visível · Campo visível 1 | Nublado | 27–29 | Shield | Throh |
| visível · Campo visível 1 | Chuva | 27–29 | Ambas | Cramorant |
| visível · Campo visível 1 | Tempestade | 27–29 | Ambas | Frillish |
| visível · Campo visível 1 | Chuva / Tempestade | 27–29 | Ambas | Bronzor |
| visível · Campo visível 1 | Normal / Chuva / Tempestade | 27–29 | Ambas | Toxel |
| visível · Campo visível 1 | Sol forte | 27–29 | Ambas | Maractus |
| visível · Campo visível 1 | Normal / Sol forte | 27–29 | Ambas | Wobbuffet |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Nevasca | 27–29 | Ambas | Cufant |
| visível · Campo visível 1 | Neve / Nevasca | 27–29 | Ambas | Sneasel, Cubchoo |
| visível · Campo visível 1 | Tempestade de areia | 27–29 | Ambas | Bonsly |
| visível · Campo visível 1 | Nublado / Tempestade de areia | 27–29 | Sword | Scraggy |
| visível · Campo visível 1 | Nublado / Tempestade de areia | 27–29 | Shield | Croagunk |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 27–29 | Ambas | Baltoy |
| visível · Campo visível 1 | Neblina | 27–29 | Ambas | Munna |
| visível · Campo visível 1 | Normal / Nublado / Neblina | 27–29 | Ambas | Elgyem |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Neblina | 27–29 | Ambas | Cutiefly |
| visível · Campo visível 1 | Chuva / Tempestade / Neve / Tempestade de areia / Neblina | 27–29 | Ambas | Stufful |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 27–29 | Ambas | Zigzagoon (forma 1), Noibat |
| visível · Água visível 1 | Neve / Nevasca | 40–43 | Ambas | Vanillite |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 40–43 | Ambas | Goldeen, Qwilfish, Inkay |
| visível · Voo 1 | Neve / Nevasca | 27–29 | Ambas | Vanillite |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 27–29 | Ambas | Tranquill, Woobat, Noibat |

### Dados 144

**Stony Wilderness** (local original 144).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 27–29 | Sword | Gurdurr, Eldegoss |
| oculto · Oculto 1 (ver condição) | Normal | 27–29 | Shield | Boldore, Eldegoss |
| oculto · Oculto 1 (ver condição) | Nublado | 27–29 | Sword | Cottonee, Swirlix |
| oculto · Oculto 1 (ver condição) | Nublado | 27–29 | Shield | Cottonee, Spritzee |
| oculto · Oculto 1 (ver condição) | Normal / Nublado | 27–29 | Ambas | Ribombee, Impidimp |
| oculto · Oculto 1 (ver condição) | Chuva | 26–28 | Ambas | Pikachu, Barboach, Shellos (forma 1) |
| oculto · Oculto 1 (ver condição) | Tempestade | 26–28 | Ambas | Applin, Toxel |
| oculto · Oculto 1 (ver condição) | Sol forte | 26–28 | Ambas | Carkol |
| oculto · Oculto 1 (ver condição) | Tempestade / Sol forte / Neve | 26–28 | Sword | Gurdurr |
| oculto · Oculto 1 (ver condição) | Nevasca | 26–28 | Ambas | Pawniard |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 26–28 | Ambas | Sneasel, Cubchoo |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Sword | Rhyhorn, Shuckle, Boldore |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Shield | Rhyhorn, Shuckle |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 26–28 | Ambas | Drilbur |
| oculto · Oculto 1 (ver condição) | Tempestade / Sol forte / Neve / Tempestade de areia | 26–28 | Shield | Boldore |
| oculto · Oculto 1 (ver condição) | Neblina | 26–28 | Ambas | Togetic, Dottler, Thievul |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade / Sol forte / Neve / Nevasca / Neblina | 26–28 | Ambas | Impidimp |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 26–28 | Ambas | Cherubi, Greedent |
| visível · Campo visível 1 | Normal | 28–30 | Ambas | Tyrogue |
| visível · Campo visível 1 | Nublado | 28–30 | Sword | Machoke, Scraggy |
| visível · Campo visível 1 | Nublado | 28–30 | Shield | Machoke, Croagunk |
| visível · Campo visível 1 | Chuva | 28–30 | Ambas | Cramorant |
| visível · Campo visível 1 | Normal / Chuva | 28–30 | Ambas | Ninjask |
| visível · Campo visível 1 | Tempestade | 28–30 | Ambas | Pikachu, Yamper, Toxel |
| visível · Campo visível 1 | Chuva / Tempestade | 28–30 | Ambas | Dewpider |
| visível · Campo visível 1 | Sol forte | 28–30 | Ambas | Maractus, Salandit |
| visível · Campo visível 1 | Nevasca | 28–30 | Ambas | Ferroseed |
| visível · Campo visível 1 | Neve / Nevasca | 28–30 | Ambas | Sneasel, Cubchoo |
| visível · Campo visível 1 | Tempestade de areia | 28–30 | Ambas | Bonsly, Dwebble |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Tempestade de areia | 28–30 | Shield | Baltoy |
| visível · Campo visível 1 | Neblina | 28–30 | Ambas | Munna, Nickit, Hatenna |
| visível · Campo visível 1 | Chuva / Tempestade / Neve / Nevasca / Neblina | 28–30 | Shield | Bronzor |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Zigzagoon (forma 1) |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Sword | Baltoy, Golett |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Shield | Golett |
| visível · Campo visível 2 | Normal | 28–30 | Ambas | Tyrogue |
| visível · Campo visível 2 | Nublado | 28–30 | Sword | Machoke, Scraggy |
| visível · Campo visível 2 | Nublado | 28–30 | Shield | Machoke, Toxicroak |
| visível · Campo visível 2 | Normal / Chuva | 28–30 | Ambas | Ninjask |
| visível · Campo visível 2 | Tempestade | 28–30 | Ambas | Pikachu, Yamper, Toxel |
| visível · Campo visível 2 | Chuva / Tempestade | 28–30 | Ambas | Dewpider |
| visível · Campo visível 2 | Sol forte | 28–30 | Sword | Maractus |
| visível · Campo visível 2 | Sol forte | 28–30 | Shield | Maractus, Salandit |
| visível · Campo visível 2 | Nevasca | 28–30 | Ambas | Ferroseed |
| visível · Campo visível 2 | Neve / Nevasca | 28–30 | Ambas | Sneasel, Cubchoo |
| visível · Campo visível 2 | Tempestade de areia | 28–30 | Sword | Bonsly |
| visível · Campo visível 2 | Tempestade de areia | 28–30 | Shield | Bonsly, Roggenrola |
| visível · Campo visível 2 | Sol forte / Tempestade de areia | 28–30 | Sword | Roggenrola |
| visível · Campo visível 2 | Neblina | 28–30 | Ambas | Munna, Nickit, Hatenna |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Dwebble |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Sword | Rufflet |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Shield | Vullaby |
| visível · Campo visível 3 | Normal | 28–30 | Ambas | Tyrogue |
| visível · Campo visível 3 | Nublado | 28–30 | Sword | Scraggy |
| visível · Campo visível 3 | Nublado | 28–30 | Shield | Croagunk |
| visível · Campo visível 3 | Normal / Nublado | 28–30 | Ambas | Machop |
| visível · Campo visível 3 | Chuva | 28–30 | Ambas | Cramorant |
| visível · Campo visível 3 | Tempestade | 28–30 | Ambas | Pikachu, Toxel |
| visível · Campo visível 3 | Chuva / Tempestade | 28–30 | Ambas | Dewpider |
| visível · Campo visível 3 | Sol forte | 28–30 | Ambas | Maractus, Salandit |
| visível · Campo visível 3 | Nevasca | 28–30 | Ambas | Ferroseed |
| visível · Campo visível 3 | Neve / Nevasca | 28–30 | Ambas | Sneasel, Cubchoo |
| visível · Campo visível 3 | Tempestade de areia | 28–30 | Ambas | Bonsly, Dwebble |
| visível · Campo visível 3 | Neblina | 28–30 | Ambas | Munna, Nickit, Hatenna |
| visível · Campo visível 3 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Bounsweet |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Tranquill, Sigilyph |

### Dados 146

**Dusty Bowl** (local original 146).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 40–45 | Ambas | Dubwool, Applin |
| oculto · Oculto 1 (ver condição) | Nublado | 40–45 | Ambas | Roselia, Skuntank |
| oculto · Oculto 1 (ver condição) | Chuva | 40–45 | Ambas | Pelipper, Barbaracle |
| oculto · Oculto 1 (ver condição) | Tempestade | 40–45 | Ambas | Charjabug, Drednaw, Boltund |
| oculto · Oculto 1 (ver condição) | Sol forte | 40–45 | Ambas | Rhydon, Stunfisk (forma 1), Mudsdale, Coalossal |
| oculto · Oculto 1 (ver condição) | Neve | 40–45 | Ambas | Piloswine, Abomasnow, Gurdurr, Corviknight |
| oculto · Oculto 1 (ver condição) | Nevasca | 40–45 | Ambas | Bronzong, Ferrothorn, Klang |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 40–45 | Ambas | Dugtrio, Sudowoodo |
| oculto · Oculto 1 (ver condição) | Neblina | 40–45 | Sword | Gardevoir, Meowstic |
| oculto · Oculto 1 (ver condição) | Neblina | 40–45 | Shield | Gardevoir, Meowstic (forma 1) |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Tempestade de areia / Neblina | 40–45 | Ambas | Eldegoss |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Nevasca / Tempestade de areia / Neblina | 40–45 | Ambas | Hattrem |
| oculto · Oculto 1 (ver condição) | Pesca | 40–45 | Ambas | Gyarados, Lanturn, Qwilfish, Barraskewda |
| visível · Campo visível 1 | Nublado | 42–47 | Sword | Hitmonlee |
| visível · Campo visível 1 | Nublado | 42–47 | Shield | Hitmonchan |
| visível · Campo visível 1 | Normal / Nublado | 42–47 | Sword | Scraggy |
| visível · Campo visível 1 | Normal / Nublado | 42–47 | Shield | Croagunk |
| visível · Campo visível 1 | Normal / Chuva | 42–47 | Ambas | Koffing |
| visível · Campo visível 1 | Chuva / Tempestade | 42–47 | Ambas | Electrike, Palpitoad |
| visível · Campo visível 1 | Sol forte | 42–47 | Sword | Growlithe |
| visível · Campo visível 1 | Sol forte | 42–47 | Shield | Vulpix |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte | 42–47 | Ambas | Nickit |
| visível · Campo visível 1 | Neve | 42–47 | Ambas | Sneasel, Delibird, Vanillish |
| visível · Campo visível 1 | Nevasca | 42–47 | Sword | Mawile, Snover |
| visível · Campo visível 1 | Nevasca | 42–47 | Shield | Swinub, Snover |
| visível · Campo visível 1 | Neve / Nevasca | 42–47 | Ambas | Cubchoo |
| visível · Campo visível 1 | Tempestade de areia | 42–47 | Ambas | Shuckle |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 42–47 | Ambas | Hippopotas, Drilbur |
| visível · Campo visível 1 | Neblina | 42–47 | Sword | Wobbuffet, Duskull, Gothorita |
| visível · Campo visível 1 | Neblina | 42–47 | Shield | Wobbuffet, Sableye, Duosion |
| visível · Água visível 1 | Neve | 41–45 | Ambas | Vanillite, Inkay |
| visível · Água visível 1 | Nevasca | 41–42 | Ambas | Shellos (forma 1), Vanillite, Frillish |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Tempestade de areia / Neblina | 41–45 | Ambas | Frillish |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Tempestade de areia / Neblina | 41–45 | Ambas | Shellos (forma 1) |
| visível · Voo 1 | Neblina | 54 | Ambas | Togekiss |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 54 | Sword | Braviary |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 54 | Shield | Mandibuzz |

### Dados 148

**Giant’s Mirror** (local original 148).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 27–29 | Ambas | Budew |
| oculto · Oculto 1 (ver condição) | Nublado | 27–29 | Ambas | Roselia |
| oculto · Oculto 1 (ver condição) | Normal / Nublado | 27–29 | Ambas | Machop, Koffing, Skorupi, Dottler |
| oculto · Oculto 1 (ver condição) | Chuva | 26–28 | Ambas | Shellos (forma 1) |
| oculto · Oculto 1 (ver condição) | Tempestade | 26–28 | Ambas | Joltik, Applin |
| oculto · Oculto 1 (ver condição) | Sol forte | 26–28 | Ambas | Diglett, Torkoal |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade / Sol forte | 26–28 | Ambas | Skorupi |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 26–28 | Ambas | Swinub, Snover, Cubchoo |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Ambas | Hippowdon, Diggersby |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade de areia | 26–28 | Ambas | Dottler |
| oculto · Oculto 1 (ver condição) | Neblina | 26–28 | Ambas | Mimikyu, Impidimp, Milcery |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 26–28 | Ambas | Machop, Koffing |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 26–28 | Ambas | Cherubi, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 26–28 | Ambas | Gyarados, Chinchou, Mareanie, Drednaw |
| visível · Campo visível 1 | Normal | 28–30 | Ambas | Woobat, Pumpkaboo, Pumpkaboo (forma 1), Pumpkaboo (forma 2), Pumpkaboo (forma 3), Nickit |
| visível · Campo visível 1 | Nublado | 28–30 | Sword | Butterfree, Farfetch’d (forma 1), Sawk |
| visível · Campo visível 1 | Nublado | 28–30 | Shield | Butterfree, Corsola (forma 1), Throh |
| visível · Campo visível 1 | Chuva | 28–30 | Ambas | Palpitoad, Wimpod, Chewtle |
| visível · Campo visível 1 | Tempestade | 28–30 | Ambas | Joltik, Helioptile, Yamper |
| visível · Campo visível 1 | Sol forte | 28–30 | Ambas | Heatmor, Durant |
| visível · Campo visível 1 | Neve | 28–30 | Ambas | Delibird |
| visível · Campo visível 1 | Nevasca | 28–30 | Ambas | Pawniard |
| visível · Campo visível 1 | Neve / Nevasca | 28–30 | Ambas | Vanillite, Cubchoo |
| visível · Campo visível 1 | Tempestade de areia | 28–30 | Ambas | Rhyhorn, Drilbur |
| visível · Campo visível 1 | Normal / Nublado / Sol forte / Tempestade de areia | 28–30 | Ambas | Tranquill |
| visível · Campo visível 1 | Neblina | 28–30 | Sword | Swirlix, Cutiefly, Morelull |
| visível · Campo visível 1 | Neblina | 28–30 | Shield | Spritzee, Cutiefly, Morelull |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neblina | 28–30 | Ambas | Gloom |
| visível · Campo visível 1 | Chuva / Tempestade / Neve / Nevasca / Neblina | 28–30 | Ambas | Natu |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Tranquill, Corvisquire |
| visível · Solo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 31–34 | Ambas | Dugtrio, Boldore, Excadrill |

### Dados 150

**Hammerlocke Hills** (local original 150).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 28–30 | Ambas | Corvisquire, Dubwool |
| oculto · Oculto 1 (ver condição) | Nublado | 28–30 | Ambas | Machoke, Hawlucha, Thievul |
| oculto · Oculto 1 (ver condição) | Chuva | 28–30 | Sword | Pelipper, Shelmet |
| oculto · Oculto 1 (ver condição) | Chuva | 28–30 | Shield | Pelipper, Karrablast |
| oculto · Oculto 1 (ver condição) | Tempestade | 28–30 | Ambas | Charjabug, Toxel |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 28–30 | Sword | Karrablast |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 28–30 | Shield | Shelmet |
| oculto · Oculto 1 (ver condição) | Sol forte | 28–30 | Sword | Growlithe, Baltoy |
| oculto · Oculto 1 (ver condição) | Sol forte | 28–30 | Shield | Vulpix, Baltoy |
| oculto · Oculto 1 (ver condição) | Neve | 28–30 | Ambas | Swinub, Delibird |
| oculto · Oculto 1 (ver condição) | Nevasca | 28–30 | Ambas | Snorunt, Vanillite, Honedge |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 28–30 | Ambas | Dugtrio, Drilbur, Dwebble |
| oculto · Oculto 1 (ver condição) | Neblina | 28–30 | Ambas | Hatenna, Impidimp |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Sol forte / Neve / Nevasca / Neblina | 28–30 | Ambas | Inkay |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Tempestade / Sol forte / Neve / Tempestade de areia / Neblina | 28–30 | Ambas | Espurr |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Klink |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 28–30 | Ambas | Cherubi, Greedent |
| visível · Campo visível 1 | Normal / Nublado | 29–31 | Ambas | Stufful |
| visível · Campo visível 1 | Chuva | 29–31 | Ambas | Palpitoad |
| visível · Campo visível 1 | Tempestade | 29–31 | Ambas | Wimpod |
| visível · Campo visível 1 | Sol forte | 29–31 | Ambas | Maractus |
| visível · Campo visível 1 | Neve | 29–31 | Ambas | Cubchoo |
| visível · Campo visível 1 | Neve / Nevasca | 29–31 | Ambas | Sneasel, Snorunt |
| visível · Campo visível 1 | Tempestade de areia | 29–31 | Sword | Axew |
| visível · Campo visível 1 | Tempestade de areia | 29–31 | Shield | Trapinch |
| visível · Campo visível 1 | Normal / Sol forte / Tempestade de areia | 29–31 | Ambas | Sudowoodo |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Nevasca / Tempestade de areia | 29–31 | Ambas | Machoke |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia | 29–31 | Ambas | Wobbuffet |
| visível · Campo visível 1 | Neblina | 29–31 | Ambas | Gastly, Honedge, Morelull |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 29–31 | Ambas | Pumpkaboo, Pumpkaboo (forma 1), Pumpkaboo (forma 2), Pumpkaboo (forma 3) |
| visível · Voo 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 36–39 | Ambas | Unfezant, Corvisquire |

### Dados 152

**Giant’s Cap** (local original 152).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 27–29 | Sword | Nuzleaf, Stunky |
| oculto · Oculto 1 (ver condição) | Normal | 27–29 | Shield | Lombre, Stunky |
| oculto · Oculto 1 (ver condição) | Nublado | 27–29 | Sword | Munna, Karrablast |
| oculto · Oculto 1 (ver condição) | Nublado | 27–29 | Shield | Munna, Shelmet |
| oculto · Oculto 1 (ver condição) | Normal / Nublado | 27–29 | Ambas | Dottler, Eldegoss |
| oculto · Oculto 1 (ver condição) | Chuva | 26–28 | Ambas | Palpitoad |
| oculto · Oculto 1 (ver condição) | Tempestade | 26–28 | Ambas | Joltik, Toxel |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade | 26–28 | Ambas | Shellos (forma 1) |
| oculto · Oculto 1 (ver condição) | Sol forte | 26–28 | Ambas | Dugtrio, Baltoy |
| oculto · Oculto 1 (ver condição) | Neve | 26–28 | Ambas | Snover |
| oculto · Oculto 1 (ver condição) | Nevasca | 26–28 | Ambas | Pawniard |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 26–28 | Ambas | Delibird, Snorunt |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 26–28 | Ambas | Mudbray |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 26–28 | Ambas | Drilbur, Golett |
| oculto · Oculto 1 (ver condição) | Neblina | 26–28 | Ambas | Duskull, Munna |
| oculto · Oculto 1 (ver condição) | Chuva / Neblina | 26–28 | Ambas | Eldegoss |
| oculto · Oculto 1 (ver condição) | Chuva / Tempestade / Neve / Nevasca / Tempestade de areia / Neblina | 26–28 | Ambas | Dottler |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 26–28 | Ambas | Cherubi, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 26–28 | Ambas | Krabby, Goldeen, Gyarados, Corphish |
| visível · Campo visível 1 | Normal | 28–30 | Ambas | Liepard |
| visível · Campo visível 1 | Nublado | 28–30 | Ambas | Gloom |
| visível · Campo visível 1 | Normal / Nublado | 28–30 | Sword | Scraggy |
| visível · Campo visível 1 | Normal / Nublado | 28–30 | Shield | Croagunk |
| visível · Campo visível 1 | Tempestade | 28–30 | Ambas | Manectric |
| visível · Campo visível 1 | Chuva / Tempestade | 28–30 | Ambas | Quagsire, Drednaw |
| visível · Campo visível 1 | Sol forte | 28–30 | Ambas | Torkoal |
| visível · Campo visível 1 | Nevasca | 28–30 | Ambas | Riolu |
| visível · Campo visível 1 | Neve / Nevasca | 28–30 | Ambas | Sneasel, Vanillite |
| visível · Campo visível 1 | Tempestade de areia | 28–30 | Ambas | Shuckle |
| visível · Campo visível 1 | Sol forte / Tempestade de areia | 28–30 | Ambas | Diggersby, Carkol |
| visível · Campo visível 1 | Neblina | 28–30 | Sword | Clefairy, Gothita |
| visível · Campo visível 1 | Neblina | 28–30 | Shield | Clefairy, Solosis |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Neve / Nevasca / Neblina | 28–30 | Ambas | Linoone (forma 1) |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Tempestade de areia / Neblina | 28–30 | Ambas | Noctowl |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Minccino |
| visível · Campo visível 2 | Normal | 28–30 | Ambas | Blipbug |
| visível · Campo visível 2 | Nublado | 28–30 | Ambas | Gloom |
| visível · Campo visível 2 | Normal / Nublado | 28–30 | Sword | Scraggy |
| visível · Campo visível 2 | Normal / Nublado | 28–30 | Shield | Croagunk |
| visível · Campo visível 2 | Chuva / Tempestade | 28–30 | Ambas | Wooper, Chewtle |
| visível · Campo visível 2 | Sol forte | 28–30 | Ambas | Torkoal, Rolycoly |
| visível · Campo visível 2 | Nevasca | 28–30 | Ambas | Riolu |
| visível · Campo visível 2 | Neve / Nevasca | 28–30 | Ambas | Sneasel, Vanillite |
| visível · Campo visível 2 | Tempestade de areia | 28–30 | Ambas | Shuckle, Bunnelby |
| visível · Campo visível 2 | Neblina | 28–30 | Sword | Clefairy, Gothita |
| visível · Campo visível 2 | Neblina | 28–30 | Shield | Clefairy, Solosis |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Tempestade de areia / Neblina | 28–30 | Ambas | Hoothoot |
| visível · Campo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 28–30 | Ambas | Dottler |
| visível · Campo visível 3 | Normal | 29–32 | Ambas | Blipbug |
| visível · Campo visível 3 | Normal / Nublado | 29–32 | Sword | Scraggy |
| visível · Campo visível 3 | Normal / Nublado | 29–32 | Shield | Croagunk |
| visível · Campo visível 3 | Chuva / Tempestade | 29–32 | Ambas | Wooper |
| visível · Campo visível 3 | Nublado / Chuva / Tempestade | 29–32 | Ambas | Gloom |
| visível · Campo visível 3 | Sol forte | 29–32 | Ambas | Torkoal, Rolycoly |
| visível · Campo visível 3 | Nevasca | 29–32 | Ambas | Riolu |
| visível · Campo visível 3 | Neve / Nevasca | 29–32 | Ambas | Sneasel, Vanillite |
| visível · Campo visível 3 | Tempestade de areia | 29–32 | Ambas | Shuckle, Bunnelby |
| visível · Campo visível 3 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Tempestade de areia | 29–32 | Shield | Zigzagoon (forma 1) |
| visível · Campo visível 3 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia | 29–32 | Shield | Chewtle |
| visível · Campo visível 3 | Neblina | 28–32 | Shield | Clefairy, Zigzagoon (forma 1), Solosis, Chewtle |
| visível · Campo visível 3 | Neblina | 29–32 | Sword | Clefairy, Gothorita |
| visível · Campo visível 3 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Tempestade de areia / Neblina | 29–32 | Sword | Zigzagoon (forma 1) |
| visível · Campo visível 3 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 29–32 | Sword | Chewtle |
| visível · Solo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 31–34 | Ambas | Rhyhorn, Boldore, Rolycoly |
| visível · Solo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 41–44 | Sword | Solrock |
| visível · Solo visível 2 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 41–44 | Shield | Lunatone |

### Dados 154

**Lake of Outrage** (local original 154).

| Tabela / método | Clima ou condição | Nv. | Edição | Espécies possíveis |
|---|---|---|---|---|
| oculto · Oculto 1 (ver condição) | Normal | 50–52 | Ambas | Ditto, Bewear, Orbeetle |
| oculto · Oculto 1 (ver condição) | Nublado | 50–52 | Ambas | Skuntank, Pangoro, Grimmsnarl, Falinks |
| oculto · Oculto 1 (ver condição) | Chuva | 50–52 | Sword | Quagsire, Pelipper, Deino, Barbaracle, Cramorant |
| oculto · Oculto 1 (ver condição) | Chuva | 50–52 | Shield | Quagsire, Pelipper, Barbaracle, Goomy, Cramorant |
| oculto · Oculto 1 (ver condição) | Tempestade | 50–52 | Sword | Jellicent, Zweilous, Hakamo-o, Drednaw, Boltund |
| oculto · Oculto 1 (ver condição) | Tempestade | 50–52 | Shield | Jellicent, Sliggoo, Drampa, Drednaw, Boltund |
| oculto · Oculto 1 (ver condição) | Sol forte | 50–52 | Sword | Rhydon, Turtonator, Coalossal, Sandaconda |
| oculto · Oculto 1 (ver condição) | Sol forte | 50–52 | Shield | Rhydon, Coalossal, Sandaconda |
| oculto · Oculto 1 (ver condição) | Nublado / Sol forte | 50–52 | Sword | Jangmo-o |
| oculto · Oculto 1 (ver condição) | Nublado / Sol forte | 50–52 | Shield | Larvitar |
| oculto · Oculto 1 (ver condição) | Neve | 50–52 | Ambas | Mr. Mime (forma 1), Piloswine, Snom |
| oculto · Oculto 1 (ver condição) | Normal / Neve | 50–52 | Sword | Obstagoon |
| oculto · Oculto 1 (ver condição) | Nevasca | 50–52 | Ambas | Doublade, Togedemaru, Perrserker, Duraludon |
| oculto · Oculto 1 (ver condição) | Neve / Nevasca | 50–52 | Shield | Eiscue |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 50–52 | Sword | Dugtrio, Hippowdon, Stunfisk (forma 1) |
| oculto · Oculto 1 (ver condição) | Tempestade de areia | 50–52 | Shield | Dugtrio, Pupitar, Hippowdon, Stunfisk (forma 1) |
| oculto · Oculto 1 (ver condição) | Normal / Tempestade de areia | 50–52 | Shield | Obstagoon |
| oculto · Oculto 1 (ver condição) | Sol forte / Tempestade de areia | 50–52 | Sword | Stonjourner |
| oculto · Oculto 1 (ver condição) | Neblina | 50–52 | Sword | Gardevoir, Claydol, Bronzong, Indeedee |
| oculto · Oculto 1 (ver condição) | Neblina | 50–52 | Shield | Gardevoir, Claydol, Bronzong, Indeedee (forma 1) |
| oculto · Oculto 1 (ver condição) | Nublado / Tempestade / Neblina | 50–52 | Ambas | Dreepy |
| oculto · Oculto 1 (ver condição) | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 50–52 | Ambas | Corviknight |
| oculto · Oculto 1 (ver condição) | Árvore sacudida | 50–52 | Ambas | Cherubi, Greedent |
| oculto · Oculto 1 (ver condição) | Pesca | 50–52 | Ambas | Gyarados, Lanturn, Qwilfish, Barraskewda |
| visível · Campo visível 1 | Normal | 55–58 | Sword | Sigilyph, Beheeyem, Braviary |
| visível · Campo visível 1 | Normal | 55–58 | Shield | Sigilyph, Beheeyem, Mandibuzz |
| visível · Campo visível 1 | Nublado | 55–58 | Ambas | Weezing (forma 1), Hitmontop, Drapion, Garbodor |
| visível · Campo visível 1 | Chuva | 55–58 | Ambas | Seismitoad, Araquanid, Golisopod |
| visível · Campo visível 1 | Tempestade | 55–58 | Ambas | Galvantula, Haxorus, Noivern, Morpeko |
| visível · Campo visível 1 | Chuva / Tempestade | 55–58 | Ambas | Rotom |
| visível · Campo visível 1 | Sol forte | 55–58 | Sword | Ninetales, Flygon, Lampent, Heatmor, Durant |
| visível · Campo visível 1 | Sol forte | 55–58 | Shield | Arcanine, Flygon, Lampent, Heatmor, Durant |
| visível · Campo visível 1 | Neve | 55–58 | Ambas | Glalie, Abomasnow, Bergmite |
| visível · Campo visível 1 | Nevasca | 55–58 | Ambas | Klinklang, Bisharp, Copperajah |
| visível · Campo visível 1 | Neve / Nevasca | 55–58 | Ambas | Vanilluxe |
| visível · Campo visível 1 | Tempestade de areia | 55–58 | Sword | Boldore, Excadrill, Zweilous |
| visível · Campo visível 1 | Tempestade de areia | 55–58 | Shield | Pupitar, Boldore, Excadrill |
| visível · Campo visível 1 | Neblina | 55–58 | Sword | Wobbuffet, Gothitelle, Hatterene |
| visível · Campo visível 1 | Neblina | 55–58 | Shield | Wobbuffet, Reuniclus, Hatterene |
| visível · Campo visível 1 | Nublado / Chuva / Tempestade / Neblina | 55–58 | Ambas | Drakloak |
| visível · Campo visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 55–58 | Ambas | Ditto, Golurk |
| visível · Água visível 1 | Neve / Nevasca | 40–43 | Ambas | Vanillite |
| visível · Água visível 1 | Normal / Nublado / Chuva / Tempestade / Sol forte / Neve / Nevasca / Tempestade de areia / Neblina | 40–43 | Ambas | Mantine, Mantyke, Barraskewda |

## Apêndice: catálogo de treinadores, líderes e Copa

**167 fichas** do [catálogo do projeto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/site/public/data/planned-battles-galar.json) (blob a89a05ef2c5ecf530ebe6518b8d3a0a0daa737a9). Registro de referência de equipe, área de jogo original e variantes, não prova de posição ou comportamento no MapID. Resolver tipos e golpes com o PBS do jogo, confirmar a variante/estágio, revisar recepção, arena e slot dos eventos. Não instalar “local não verificado” ou time incompleto por aproximação. A marca Gigantamax é parte da ficha de referência, não confirmação de que a mecânica está habilitada.

### Fontes do catálogo

- S01: [Pokémon Sword / Shield](https://www.serebii.net/swordshield/championcup.shtml)
- S02: [Pokémon Shield](https://www.serebii.net/swordshield/championcup.shtml)
- S03: [Pokémon Shield](https://www.serebii.net/swordshield/championcuprematch.shtml)
- S04: [Pokémon Sword](https://www.serebii.net/swordshield/championcup.shtml)
- S05: [Pokémon Sword](https://www.serebii.net/swordshield/championcuprematch.shtml)
- S06: [Pokémon Sword / Shield](https://www.serebii.net/swordshield/championcuprematch.shtml)
- S07: [Pokémon Shield](https://www.serebii.net/swordshield/gyms.shtml)
- S08: [Pokémon Sword](https://www.serebii.net/swordshield/gyms.shtml)
- S09: [Pokémon Sword / Shield](https://www.serebii.net/swordshield/gyms.shtml)
- S10: [Pokémon Sword / Shield](https://www.serebii.net/swordshield/bede.shtml)
- S11: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route2.shtml)
- S12: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route5.shtml)
- S13: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route7.shtml)
- S14: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route9.shtml)
- S15: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/energyplant.shtml)
- S16: [Pokémon Sword / Shield](https://www.serebii.net/swordshield/legendary.shtml)
- S17: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/rosetower.shtml)
- S18: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route6.shtml)
- S19: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route8.shtml)
- S20: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route10.shtml)
- S21: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route3.shtml)
- S22: [Pokémon Sword / Shield](https://www.serebii.net/pokearth/galar/route4.shtml)
- S23: [Pokémon Sword](https://game.airis0.com/posts/pokemon-swsh-play12/)
- S24: [Pokémon Shield](https://hoshi-dachi3.hatenadiary.jp/entry/2019/12/29/194457)

| Área | Oponente e variante | Edição / fonte | Time de referência | Ressalva |
|---|---|---|---|---|
| Ballonlea | Opal | Pokémon Sword / Shield · S09 | WEEZING 36 (Galar); MAWILE 36; TOGEKISS 37; ALCREMIE 38 | Confronto conferido em Sword; este registro não comprova integração no Blue. |
| Circhester | Gordie | Pokémon Sword · S08 | BARBARACLE 40; SHUCKLE 40; STONJOURNER 41; COALOSSAL 42 | Ocupa este ginásio em Sword; Melony em Shield. Confronto conferido em Sword; este registro não comprova integração no Blue. |
| Circhester | Melony | Pokémon Shield · S07 | FROSMOTH 40; DARMANITAN 40 (Galar); EISCUE 41; LAPRAS 42 | Ocupa este ginásio em Shield; Gordie em Sword. Conferência do projeto parcial; os dados restantes seguem como referência da edição original. |
| Energy Plant | Shielbert (Chefe de história · pós-Liga) | Pokémon Shield · S24 | Conferir ficha | Na usina após Leon. O confronto foi confirmado, mas o elenco completo e os níveis não foram verificados. |
| Energy Plant | Sordward (Chefe de história · pós-Liga) | Pokémon Sword · S23 | Conferir ficha | Na usina após Leon. Sirfetch’d, Bisharp, Doublade e Golisopod foram observados, sem níveis confirmados. |
| Galar Mine No. 2 | Bede | Pokémon Sword / Shield · S10 | SOLOSIS 21; GOTHITA 22; PONYTA 22 (Galar); HATENNA 23 | — |
| Hammerlocke | Raihan | Pokémon Sword / Shield · S09 | GIGALITH 46; FLYGON 47; SANDACONDA 46; DURALUDON 48 | Combate em duplas. Conferência do projeto parcial; os dados restantes seguem como referência da edição original. |
| Hammerlocke · Energy Plant | Chairman Rose | Pokémon Sword / Shield · S15 | ESCAVALIER 55; FERROTHORN 55; PERRSERKER 55; KLINKLANG 56; COPPERAJAH 57 | Macro Cosmos. |
| Hammerlocke · Energy Plant | Eternatus | Pokémon Sword / Shield · S16 | ETERNATUS 60 | Primeiro combate de história, antes de Eternamax. |
| Hammerlocke · Energy Plant | Eternatus Eternamax | Pokémon Sword / Shield · S16 | ETERNATUS 60 (Eternamax) | Segunda fase do encontro de história; não é um treinador. |
| Hulbury | Nessa | Pokémon Sword / Shield · S09 | GOLDEEN 22; ARROKUDA 23; DREDNAW 24 | Confronto conferido em Sword; este registro não comprova integração no Blue. |
| Motostoke | Kabu · Primeira luta · missão de 5 pontos | Pokémon Sword / Shield · S09 | NINETALES 25; ARCANINE 25; CENTISKORCH 27 (Gigantamax) | A missão de 5 pontos libera a etapa de admissão para a batalha. Ninetales, Arcanine e Centiskorch Gigantamax foram corroborados em Sword. |
| Rose Tower | Oleana | Pokémon Sword / Shield · S17 | FROSLASS 50; TSAREENA 50; SALAZZLE 50; MILOTIC 51; GARBODOR 52 | Macro Cosmos. |
| Rota 10 | Cabbie Geoffrey | Pokémon Sword / Shield · S20 | CORVIKNIGHT 45; FLYGON 46 | — |
| Rota 10 | Cameraman Cam | Pokémon Sword / Shield · S20 | KLINKLANG 46; TOGEDEMARU 47 | — |
| Rota 10 | Doctor Graham | Pokémon Sword / Shield · S20 | GARDEVOIR 45 | — |
| Rota 10 | Gentleman Glenn | Pokémon Sword / Shield · S20 | DARMANITAN 46 (Galar); FALINKS 46; GRAPPLOCT 46 | — |
| Rota 10 | Hiker Donald | Pokémon Sword / Shield · S20 | GIGALITH 46; RHYDON 46 | — |
| Rota 10 | Hiker Douglas | Pokémon Sword / Shield · S20 | STEELIX 45; MUDSDALE 45 | — |
| Rota 10 | Office Worker Ronald | Pokémon Sword / Shield · S20 | WEAVILE 45; CLAYDOL 45 | — |
| Rota 10 | Postman Harper | Pokémon Sword / Shield · S20 | PELIPPER 46; NOCTOWL 46 | — |
| Rota 10 | Reporter Gillian | Pokémon Sword / Shield · S20 | HELIOLISK 46; NOIVERN 47 | — |
| Rota 2 | Hop | Pokémon Sword / Shield · S11 | WOOLOO 6; ROOKIDEE 5; SOBBLE 8 | Inicial do jogador: Grookey |
| Rota 2 | Hop | Pokémon Sword / Shield · S11 | WOOLOO 6; ROOKIDEE 5; GROOKEY 8 | Inicial do jogador: Scorbunny |
| Rota 2 | Hop | Pokémon Sword / Shield · S11 | WOOLOO 6; ROOKIDEE 5; SCORBUNNY 8 | Inicial do jogador: Sobble |
| Rota 2 | Lass Lauren | Pokémon Sword / Shield · S11 | CHEWTLE 6 | — |
| Rota 2 | Youngster Benjamin | Pokémon Sword / Shield · S11 | BLIPBUG 5; NICKIT 7 | — |
| Rota 2 | Youngster Jake | Pokémon Sword / Shield · S11 | SKWOVET 6 | — |
| Rota 3 | Lass Rei | Pokémon Sword / Shield · S21 | VULPIX 12 | — |
| Rota 3 | Postman Tad | Pokémon Sword / Shield · S21 | DELIBIRD 14 | — |
| Rota 3 | Schoolboy Marvin | Pokémon Sword / Shield · S21 | BUDEW 12; GOSSIFLEUR 12 | — |
| Rota 3 | Schoolboy Peter | Pokémon Sword / Shield · S21 | SIZZLIPEDE 13; DOTTLER 14 | — |
| Rota 3 | Schoolgirl Hannah | Pokémon Sword / Shield · S21 | PANCHAM 13 | — |
| Rota 3 | Schoolgirl Kayleigh | Pokémon Sword / Shield · S21 | PURRLOIN 12; SKWOVET 13 | — |
| Rota 4 | Poké Kid Mia | Pokémon Sword / Shield · S22 | EEVEE 15 | — |
| Rota 4 | Poké Kid Rhys | Pokémon Sword / Shield · S22 | JOLTIK 14; GRUBBIN 14 | — |
| Rota 4 | Poké Kid Shane | Pokémon Sword / Shield · S22 | PIKACHU 15 | — |
| Rota 4 | Poké Kid Sunny | Pokémon Sword / Shield · S22 | MILCERY 15 | — |
| Rota 4 | Pokémon Breeder Bradley | Pokémon Sword / Shield · S22 | ELECTRIKE 15; LOTAD 15 | — |
| Rota 4 | Pokémon Breeder Jaime | Pokémon Sword / Shield · S22 | MEOWTH 14 (Galar); SEEDOT 14; BUTTERFREE 15 | — |
| Rota 5 | Hop | Pokémon Sword / Shield · S12 | WOOLOO 18; CORVISQUIRE 19; DRIZZILE 21 | Inicial do jogador: Grookey. |
| Rota 5 | Hop | Pokémon Sword / Shield · S12 | WOOLOO 18; CORVISQUIRE 19; THWACKEY 21 | Inicial do jogador: Scorbunny. |
| Rota 5 | Hop | Pokémon Sword / Shield · S12 | WOOLOO 18; CORVISQUIRE 19; RABOOT 21 | Inicial do jogador: Sobble. |
| Rota 5 | Team Yell Grunt | Pokémon Sword / Shield · S12 | ZIGZAGOON 17 (Galar); THIEVUL 18 | — |
| Rota 5 | Team Yell Grunt | Pokémon Sword / Shield · S12 | SABLEYE 18 | — |
| Rota 5 | Cameraman Cam | Pokémon Sword / Shield · S12 | KLINK 18 | — |
| Rota 5 | Cook Stuart | Pokémon Sword / Shield · S12 | APPLIN 20 | — |
| Rota 5 | Office Worker Gabrielle | Pokémon Sword / Shield · S12 | CROAGUNK 19 | — |
| Rota 5 | Pokémon Breeder Adrian | Pokémon Sword / Shield · S12 | STUFFUL 17; CUTIEFLY 18; RALTS 19 | — |
| Rota 5 | Pokémon Breeder Debra | Pokémon Sword / Shield · S12 | MINCCINO 17; STEENEE 19 | — |
| Rota 5 | Pokémon Breeder Denise | Pokémon Sword / Shield · S12 | CHERUBI 18; WOOBAT 19 | — |
| Rota 5 | Reporter Gillian | Pokémon Sword / Shield · S12 | HELIOPTILE 18 | — |
| Rota 6 | Team Yell Grunt | Pokémon Sword / Shield · S18 | STUNKY 29; LINOONE 30 (Galar) | — |
| Rota 6 | Team Yell Grunt | Pokémon Sword / Shield · S18 | LIEPARD 30 | — |
| Rota 6 | Artist Duncan | Pokémon Sword / Shield · S18 | KOFFING 29; SUDOWOODO 31 | — |
| Rota 6 | Backpacker Diane | Pokémon Sword / Shield · S18 | SAWK 31 | — |
| Rota 6 | Backpacker Ruth | Pokémon Sword / Shield · S18 | THROH 31 | — |
| Rota 6 | Beauty Anita | Pokémon Sword / Shield · S18 | CLEFAIRY 29; CLEFABLE 30 | — |
| Rota 6 | Doctor Evelyn | Pokémon Sword / Shield · S18 | TOGETIC 31 | — |
| Rota 6 | Doctor Iwan | Pokémon Sword / Shield · S18 | PAWNIARD 31 | — |
| Rota 6 | Model Nicola | Pokémon Sword / Shield · S18 | SKORUPI 30; PAWNIARD 30 | — |
| Rota 7 | Hop | Pokémon Sword / Shield · S13 | TREVENANT 34; HEATMOR 34; SNORLAX 35; BOLTUND 35; INTELEON 37 | Inicial do jogador: Grookey. |
| Rota 7 | Hop | Pokémon Sword / Shield · S13 | TREVENANT 34; HEATMOR 34; SNORLAX 35; BOLTUND 35; RILLABOOM 37 | Inicial do jogador: Scorbunny. |
| Rota 7 | Hop | Pokémon Sword / Shield · S13 | TREVENANT 34; HEATMOR 34; SNORLAX 35; BOLTUND 35; CINDERACE 37 | Inicial do jogador: Sobble. |
| Rota 7 | Cabbie Bruce | Pokémon Sword / Shield · S13 | CORVISQUIRE 35; RUFFLET 36 | — |
| Rota 7 | Gentleman Caden | Pokémon Sword / Shield · S13 | DOUBLADE 44; PASSIMIAN 44; POLTEAGEIST 44 | — |
| Rota 7 | Model Mila | Pokémon Sword / Shield · S13 | RIBOMBEE 35; VESPIQUEN 36 | — |
| Rota 8 | Backpacker Barbara | Pokémon Sword / Shield · S19 | DREEPY 36; VULLABY 37 | — |
| Rota 8 | Doctor Joanna | Pokémon Sword / Shield · S19 | ROSELIA 36; HATTREM 36 | — |
| Rota 8 | Musician Charles | Pokémon Sword / Shield · S19 | TOGEDEMARU 37 | — |
| Rota 8 | Office Worker Alison | Pokémon Sword / Shield · S19 | HIPPOWDON 36; PERRSERKER 37 | — |
| Rota 8 | Office Worker Jordan | Pokémon Sword / Shield · S19 | EXCADRILL 36; LUCARIO 37 | — |
| Rota 8 · Steamdrift Way | Police Officer Bobby | Pokémon Sword / Shield · S19 | ARCANINE 37; BOLTUND 37 | — |
| Rota 9 | Dancer Zoe | Pokémon Sword / Shield · S14 | DARUMAKA 39 (Galar); BELLOSSOM 39 | — |
| Rota 9 | Fisher Harriet | Pokémon Sword / Shield · S14 | BARRASKEWDA 39; LANTURN 39 | — |
| Rota 9 · Circhester Bay | Team Yell Grunt | Pokémon Sword / Shield · S14 | LINOONE 39 (Galar); PANGORO 40 | — |
| Rota 9 · Circhester Bay | Black Belt Carter | Pokémon Sword / Shield · S14 | GRAPPLOCT 41 | — |
| Rota 9 · Circhester Bay | Black Belt Reece | Pokémon Sword / Shield · S14 | SAWK 41; THROH 41 | — |
| Rota 9 · Circhester Bay | Fisher Marina | Pokémon Sword / Shield · S14 | QWILFISH 39; PYUKUMUKU 40 | — |
| Rota 9 · Circhester Bay | Swimmer Jacob | Pokémon Sword / Shield · S14 | CLOYSTER 39 | — |
| Rota 9 · Circhester Bay | Swimmer Layla | Pokémon Sword / Shield · S14 | TOXAPEX 39 | — |
| Rota 9 · Circhester Bay | Swimmer Logan | Pokémon Sword / Shield · S14 | WISHIWASHI 40; WAILORD 40 | — |
| Rota 9 · Circhester Bay | Swimmer Scarlett | Pokémon Sword / Shield · S14 | REMORAID 39; OCTILLERY 40; MANTINE 40 | — |
| Rota 9 · Outer Spikemuth | Marnie | Pokémon Sword / Shield · S14 | LIEPARD 42; TOXICROAK 43; SCRAFTY 43; MORPEKO 44 | — |
| Rota 9 · Outer Spikemuth | Dancer Andrea | Pokémon Sword / Shield · S14 | MARACTUS 41 | — |
| Rota 9 · Outer Spikemuth | Musician Owen | Pokémon Sword / Shield · S14 | TOXTRICITY 41 | — |
| Spikemuth | Piers | Pokémon Sword / Shield · S09 | SCRAFTY 44; MALAMAR 45; SKUNTANK 45; OBSTAGOON 46 | Combate sem Dynamax. Confronto conferido em Sword; este registro não comprova integração no Blue. |
| Stow-on-Side | Allister | Pokémon Shield · S07 | YAMASK 34 (Galar); MIMIKYU 34; CURSOLA 35; GENGAR 36 | Ocupa este ginásio em Shield; Bea em Sword. Conferência do projeto parcial; os dados restantes seguem como referência da edição original. |
| Stow-on-Side | Bea | Pokémon Sword · S08 | HITMONTOP 34; PANGORO 34; SIRFETCHD 35; MACHAMP 36 | Ocupa este ginásio em Sword; Allister em Shield. Confronto conferido em Sword; este registro não comprova integração no Blue. |
| Turffield | Milo | Pokémon Sword / Shield · S09 | GOSSIFLEUR 19; ELDEGOSS 20 | Confronto conferido em Sword; este registro não comprova integração no Blue. |
| Wyndon Stadium | Leon · Final da Copa · jogador com Grookey (Campeão de Galar) | Pokémon Sword / Shield · S01 | AEGISLASH 62; DRAGAPULT 62; HAXORUS 63; SEISMITOAD 64; CINDERACE 64; CHARIZARD 65 (Gigantamax) | Inicial do jogador: Grookey. Elenco e níveis corroborados em Sword; sem validação equivalente em Shield. |
| Wyndon Stadium | Leon · Final da Copa · jogador com Scorbunny (Campeão de Galar) | Pokémon Sword / Shield · S01 | AEGISLASH 62; DRAGAPULT 62; HAXORUS 63; MRRIME 64; INTELEON 64; CHARIZARD 65 (Gigantamax) | Inicial do jogador: Scorbunny. Elenco e níveis corroborados em Sword; sem validação equivalente em Shield. |
| Wyndon Stadium | Leon · Final da Copa · jogador com Sobble (Campeão de Galar) | Pokémon Sword / Shield · S01 | AEGISLASH 62; DRAGAPULT 62; HAXORUS 63; RHYPERIOR 64; RILLABOOM 64; CHARIZARD 65 (Gigantamax) | Inicial do jogador: Sobble. Níveis mantidos da fonte de referência; conferência independente incompleta. |
| Wyndon Stadium | Allister (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | DUSKNOIR 60; CHANDELURE 60; CURSOLA 61; RUNERIGUS 61; GENGAR 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Allister (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | DUSKNOIR 72; CHANDELURE 72; CURSOLA 73; RUNERIGUS 73; GENGAR 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Allister · Final · 2º confronto em Shield (Copa dos Campeões) | Pokémon Shield · S02 | DUSKNOIR 52; CHANDELURE 52; CURSOLA 53; POLTEAGEIST 53; GENGAR 54 | Final exclusiva de Shield. Galar não tem Elite Four. |
| Wyndon Stadium | Bea (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | HAWLUCHA 60; GRAPPLOCT 60; SIRFETCHD 61; FALINKS 61; MACHAMP 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Bea (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | HAWLUCHA 72; GRAPPLOCT 72; SIRFETCHD 73; FALINKS 73; MACHAMP 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Bea · Final · 2º confronto em Sword (Copa dos Campeões) | Pokémon Sword · S04 | HAWLUCHA 52; GRAPPLOCT 52; SIRFETCHD 53; FALINKS 53; MACHAMP 54 | Final exclusiva de Sword. Galar não tem Elite Four. |
| Wyndon Stadium | Bede (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | MAWILE 61; GARDEVOIR 61; RAPIDASH 62 (Galar); SYLVEON 62; HATTERENE 63 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Bede (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | MAWILE 72; GARDEVOIR 72; RAPIDASH 73 (Galar); SYLVEON 73; HATTERENE 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Bede · Desafio antes das finais (Copa dos Campeões) | Pokémon Sword / Shield · S01 | MAWILE 51; GARDEVOIR 51; RAPIDASH 52 (Galar); HATTERENE 53 | Interrompe as finais para desafiar o jogador. Galar não tem Elite Four. |
| Wyndon Stadium | Cher (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | GIGALITH 56; STONJOURNER 56; SHUCKLE 57; SUDOWOODO 57; BARBARACLE 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Cher (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | GIGALITH 68; STONJOURNER 68; SHUCKLE 69; SUDOWOODO 69; BARBARACLE 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Corvin (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | BOLTUND 56; RAICHU 56; LANTURN 57; TOXTRICITY 57; DRACOZOLT 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Corvin (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | BOLTUND 68; RAICHU 68; LANTURN 69; TOXTRICITY 69; DRACOZOLT 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Deneb (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | FALINKS 56; GRAPPLOCT 56; HAWLUCHA 57; LUCARIO 57; SIRFETCHD 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Deneb (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | FALINKS 68; GRAPPLOCT 68; HAWLUCHA 69; LUCARIO 69; SIRFETCHD 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Dunne (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SANDACONDA 56; DUGTRIO 56; CLAYDOL 57; MUDSDALE 57; FLYGON 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Dunne (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SANDACONDA 68; DUGTRIO 68; CLAYDOL 69; MUDSDALE 69; FLYGON 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Gordie (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | BARBARACLE 60; SHUCKLE 60; STONJOURNER 61; TYRANITAR 61; COALOSSAL 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Gordie (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | BARBARACLE 72; SHUCKLE 72; STONJOURNER 73; TYRANITAR 73; COALOSSAL 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Hop (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | DUBWOOL 69; SNORLAX 68; INTELEON 70; CORVIKNIGHT 70; ZACIAN 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Grookey. |
| Wyndon Stadium | Hop (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | DUBWOOL 69; SNORLAX 68; RILLABOOM 70; CORVIKNIGHT 70; ZACIAN 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Scorbunny. |
| Wyndon Stadium | Hop (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | DUBWOOL 69; SNORLAX 68; CINDERACE 70; CORVIKNIGHT 70; ZACIAN 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Sobble. |
| Wyndon Stadium | Hop (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | DUBWOOL 69; SNORLAX 68; INTELEON 70; CORVIKNIGHT 70; ZAMAZENTA 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Grookey. |
| Wyndon Stadium | Hop (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | DUBWOOL 69; SNORLAX 68; RILLABOOM 70; CORVIKNIGHT 70; ZAMAZENTA 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Scorbunny. |
| Wyndon Stadium | Hop (Revanche da Copa dos Campeões) | Pokémon Sword · S05 | DUBWOOL 69; SNORLAX 68; CINDERACE 70; CORVIKNIGHT 70; ZAMAZENTA 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Sobble. |
| Wyndon Stadium | Hop · Semifinal 2 (Copa dos Campeões) | Pokémon Sword / Shield · S01 | DUBWOOL 48; CORVIKNIGHT 48; PINCURCHIN 47; SNORLAX 47; INTELEON 49 | Semifinal. Inicial do jogador: Grookey. Galar não tem Elite Four. |
| Wyndon Stadium | Hop · Semifinal 2 (Copa dos Campeões) | Pokémon Sword / Shield · S01 | DUBWOOL 48; CORVIKNIGHT 48; PINCURCHIN 47; SNORLAX 47; RILLABOOM 49 | Semifinal. Inicial do jogador: Scorbunny. Galar não tem Elite Four. |
| Wyndon Stadium | Hop · Semifinal 2 (Copa dos Campeões) | Pokémon Sword / Shield · S01 | DUBWOOL 48; CORVIKNIGHT 48; PINCURCHIN 47; SNORLAX 47; CINDERACE 49 | Semifinal. Inicial do jogador: Sobble. Galar não tem Elite Four. |
| Wyndon Stadium | Icla (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TOXICROAK 56; DRAPION 56; GARBODOR 57; WEEZING 57 (Galar); TOXAPEX 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Icla (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TOXICROAK 68; DRAPION 68; GARBODOR 69; WEEZING 69 (Galar); TOXAPEX 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Izar (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | VANILLUXE 56; FROSMOTH 56; BEARTIC 57; MRRIME 57; MAMOSWINE 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Izar (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | VANILLUXE 68; FROSMOTH 68; BEARTIC 69; MRRIME 69; MAMOSWINE 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Kabu (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TORKOAL 60; NINETALES 60; ARCANINE 61; SALAZZLE 61; CENTISKORCH 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Kabu (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TORKOAL 72; NINETALES 72; ARCANINE 73; SALAZZLE 73; CENTISKORCH 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Kent (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SIGILYPH 56; UNFEZANT 56; MANDIBUZZ 57; CRAMORANT 57; BRAVIARY 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Kent (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SIGILYPH 68; UNFEZANT 68; MANDIBUZZ 69; CRAMORANT 69; BRAVIARY 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Leon (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | AEGISLASH 70; DRAGAPULT 68; SEISMITOAD 69; CINDERACE 70; CHARIZARD 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Grookey. |
| Wyndon Stadium | Leon (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | AEGISLASH 70; DRAGAPULT 68; MRRIME 69; INTELEON 70; CHARIZARD 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Scorbunny. |
| Wyndon Stadium | Leon (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | AEGISLASH 70; DRAGAPULT 68; RHYPERIOR 69; RILLABOOM 70; CHARIZARD 70 | Revanche da Copa dos Campeões no pós-jogo. Inicial do jogador: Sobble. |
| Wyndon Stadium | Leon (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | AEGISLASH 80; DRAGAPULT 78; SEISMITOAD 79; CINDERACE 80; CHARIZARD 80 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. Inicial do jogador: Grookey. |
| Wyndon Stadium | Leon (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | AEGISLASH 80; DRAGAPULT 78; MRRIME 79; INTELEON 80; CHARIZARD 80 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. Inicial do jogador: Scorbunny. |
| Wyndon Stadium | Leon (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | AEGISLASH 80; DRAGAPULT 78; RHYPERIOR 79; RILLABOOM 80; CHARIZARD 80 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. Inicial do jogador: Sobble. |
| Wyndon Stadium | Marnie (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | LIEPARD 59; TOXICROAK 59; SCRAFTY 59; MORPEKO 60; GRIMMSNARL 60 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Marnie (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | LIEPARD 73; TOXICROAK 72; SCRAFTY 72; MORPEKO 73; GRIMMSNARL 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Marnie · Semifinal 1 (Copa dos Campeões) | Pokémon Sword / Shield · S01 | LIEPARD 47; TOXICROAK 47; SCRAFTY 47; MORPEKO 48; GRIMMSNARL 49 | Semifinal. Galar não tem Elite Four. |
| Wyndon Stadium | Melony (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | FROSMOTH 60; MRRIME 60; EISCUE 61; DARMANITAN 61 (Galar); LAPRAS 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Melony (Revanche da Copa dos Campeões) | Pokémon Shield · S03 | FROSMOTH 72; MRRIME 72; EISCUE 73; DARMANITAN 73 (Galar); LAPRAS 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Milo (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SHIFTRY 60; ELDEGOSS 60; BELLOSSOM 61; CHERRIM 61; FLAPPLE 62 | Revanche da Copa dos Campeões no pós-jogo. Variante Flapple. |
| Wyndon Stadium | Milo (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | LUDICOLO 60; ELDEGOSS 60; BELLOSSOM 61; CHERRIM 61; APPLETUN 62 | Revanche da Copa dos Campeões no pós-jogo. Variante Appletun. |
| Wyndon Stadium | Milo (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SHIFTRY 72; ELDEGOSS 72; TSAREENA 73; CHERRIM 73; FLAPPLE 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. Variante Flapple. |
| Wyndon Stadium | Nessa (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | GOLISOPOD 60; PELIPPER 60; QUAGSIRE 61; TOXAPEX 61; DREDNAW 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Nessa (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | GOLISOPOD 72; PELIPPER 72; QUAGSIRE 73; TOXAPEX 73; DREDNAW 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Nessa · Final · 1º confronto (Copa dos Campeões) | Pokémon Sword / Shield · S01 | GOLISOPOD 51; PELIPPER 51; BARRASKEWDA 52; SEAKING 52; DREDNAW 53 | Final. Galar não tem Elite Four. |
| Wyndon Stadium | Phoebus (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TORKOAL 56; HEATMOR 56; ROTOM 57 (Heat); CHANDELURE 57; ARCANINE 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Phoebus (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TORKOAL 68; HEATMOR 68; ROTOM 69 (Heat); CHANDELURE 69; ARCANINE 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Pia (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SHIINOTIC 56; ELDEGOSS 56; FERROTHORN 57; VILEPLUME 57; TSAREENA 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Pia (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SHIINOTIC 68; ELDEGOSS 68; FERROTHORN 69; VILEPLUME 69; TSAREENA 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Piers (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SCRAFTY 60; MALAMAR 60; SKUNTANK 61; TOXTRICITY 61; OBSTAGOON 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Piers (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | SCRAFTY 72; MALAMAR 72; SKUNTANK 73; TOXTRICITY 73; OBSTAGOON 74 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Polaire (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | RIBOMBEE 56; GOLISOPOD 56; CRUSTLE 57; ORBEETLE 57; VIKAVOLT 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Polaire (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | RIBOMBEE 68; GOLISOPOD 68; CRUSTLE 69; ORBEETLE 69; VIKAVOLT 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Raihan (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TORKOAL 60; GOODRA 60; TURTONATOR 61; FLYGON 61; DURALUDON 62 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Raihan (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | TORKOAL 74; GOODRA 74; TURTONATOR 75; FLYGON 75; DURALUDON 76 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Raihan · Final · 3º confronto (Copa dos Campeões) | Pokémon Sword / Shield · S01 | TORKOAL 53; GOODRA 54; TURTONATOR 54; FLYGON 54; DURALUDON 55 | Final. Time diferente do ginásio. Galar não tem Elite Four. |
| Wyndon Stadium | Terry (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | DRAMPA 56; NOIVERN 56; TURTONATOR 57; DRACOVISH 57; HAXORUS 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Terry (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | DRAMPA 68; NOIVERN 68; TURTONATOR 69; DRACOVISH 69; HAXORUS 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Theemin (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | PERRSERKER 56; MAWILE 56; BRONZONG 57; STEELIX 57; COPPERAJAH 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Theemin (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | PERRSERKER 68; MAWILE 68; BRONZONG 69; STEELIX 69; COPPERAJAH 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Vega (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | PELIPPER 56; BARRASKEWDA 56; SEISMITOAD 57; ARAQUANID 57; GYARADOS 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Vega (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | PELIPPER 68; BARRASKEWDA 68; SEISMITOAD 69; ARAQUANID 69; GYARADOS 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Wei (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | POLTEAGEIST 56; FROSLASS 56; TREVENANT 57; GOLURK 57; JELLICENT 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Wei (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | POLTEAGEIST 68; FROSLASS 68; TREVENANT 69; GOLURK 69; JELLICENT 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |
| Wyndon Stadium | Yue (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | GREEDENT 56; CINCCINO 56; DIGGERSBY 57; DUBWOOL 57; SNORLAX 58 | Revanche da Copa dos Campeões no pós-jogo. |
| Wyndon Stadium | Yue (Revanche da Copa dos Campeões) | Pokémon Sword / Shield · S06 | GREEDENT 68; CINCCINO 68; DIGGERSBY 69; DUBWOOL 69; SNORLAX 70 | Revanche da Copa dos Campeões no pós-jogo. Time após o Torneio das Estrelas de Galar. |

## Checklist da próxima rodada

- [ ] Selecionar revisão e direitos de cada PNG, confirmar MapInfos e pré-imagem.
- [ ] Montar a primeira dupla de portas, sem sobrescrever save antigo.
- [ ] Validar personagem/inicial físico, recusa, batalha e Continue em cópia.
- [ ] Montar dossiê por capítulo: façanhas, episódios, recompensas, equipe, retornos.
- [ ] Conferir máscaras/condições, itens e pontos reais. Validar a história inteira, a Copa e os dois heróis.
- [ ] Provar NPC regional, instalador incremental e rollback no Windows antes de Android.
