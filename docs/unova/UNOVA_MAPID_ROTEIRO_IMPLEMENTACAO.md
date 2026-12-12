# Unova no instalador principal do MapID
**Roteiro de implementação · Pokémon Blue: Desastre Paradoxal · Windows primeiro · 11/12/2026**

## Estado e decisões

- **Arte:** 125 cenas ou pranchas aprovadas: 18 rotas, 33 outros exteriores e 74 interiores (27 + 47). Não são 125 MapIDs. Rota 1 V5 teve ajuste de escada; o clique posterior também aprovou V3. Conservar as duas; V5 é a proposta inicial por incorporar as correções, mas o acervo não resolveu qual integrar. Registrar a escolha antes de substituir qualquer mapa.
- **QA histórico:** 12/12 fases UN00–UN11 passaram em recortes no Windows, alguns com requisitos preparados. O [relatório consolidado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/744cba24208f31b055ba481609fea886bbb05734/docs/unova/RELATORIO_CONSOLIDADO_UNOVA.md) registra as provas. Esse número não avalia as 18 rotas redesenhadas no instalador principal.
- **Instalador principal:** a campanha integral com a arte nova ainda precisa de recibo na mesma build que será entregue. Exibir contagem de rotas validadas /18 só após testar cada uma ida e volta com a revisão aprovada, gates, segmentos e habitats habilitados. Não atribuir 0 a testes não auditados nem 100% à coleção de arte.
- **Referência:** White BW1, com Iris, Opelucid White, White Forest e Cold Storage. Black é comparação de encontros, não fonte para misturar as duas campanhas. BW2, Black City, Plasma Frigate e rotas 19–23 ficam fora. A escolha do dragão e a captura complementar são regras do Desastre Paradoxal.
- **Limites:** este documento prepara a integração. Não aciona Codex, não instala, não publica e não usa o celular. Windows antes de Android.

## Primeiro lote executável

1. Reusar checkout/base de QA e caches com SHA-256. Conferir manifesto, MapInfos, registro estendido, PBS compilados e provedor de viagens. Buscar só deltas, não baixar a base inteira a cada ensaio.
2. Montar em cópia isolada **Nuvema → R01 → Accumula → R02 → Striaton**. Referências de QA: 4002 Nuvema, 4004 R01, 4047 R02, 4078 casa de Bianca. Confirmar identidade e propriedade na base alvo; não gravar pelo nome do mapa. Reaproveitar os [recibos do prólogo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47652623964) e do [agente até R02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47546631422).
3. Converter as plantas novas em tiles RGSS: R01 V5 com escadas orientadas leste → oeste na subida; R02 V2 com rocha arredondada e encaixe no lado sul. Preservar ida seca nos dois sentidos sem HM. R01–R17 é ligação aquática pendente, não atalho já habilitado.
4. Novo Jogo no modo história, personagem e nome; escolha dos três iniciais, dois duelos, mãe, Juniper, Pokédex, Bianca, N, tênis e volta. Salvar pela interface e usar Continuar depois de fechar o jogo. Com outro save descartável, usar agente: entrar em Nuvema, voltar à origem, regressar sem reset nem duplicação.
5. Em seguida, agrupar duas frentes do mesmo lote: Striaton/Dreamyard (ginásio/Cut) e R03/Wellspring (montagem em fonte). Só abrir o segundo trecho depois das provas nativas do primeiro.

### Pré-voo da Rota 1 V5: não herdar as coordenadas antigas

A [geometria V5 fixada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/60d4a4075edf31434bea01484cb6f36227880109/qa/mapid_lab/unova-r01-v5-geometry.json) tem os 720 tiles da antiga área 30×24 fora da nova planta. Mesmo 4004, outra geometria. Na primeira transação, preservar 4004 e alterar com pré-imagens verificadas Nuvema 4002/e3 → (53,62) com checked_in?, Accumula 4005/e1 → (55,1), e limiares R01 e1/e2 (53,63)/(55,0). Canal e3 passa a (47,38), mantendo read_gauge, com aproximações secas (48,38)/(47,39). Se Nuvema ou Accumula também mudar, revalidar o receptor recíproco. R17 permanece fechada. Ensaiar fixture antigo em negativo; provar Continuar positivo com save novo na V5, não com coordenada antiga reciclada.

## Contrato por mapa

| Campo | Regra de implementação e aceite |
|---|---|
| Arte | PNG limpo e geometria aprovada são gabaritos, não fundo achatado. Montar chão, paredes, objetos, elevações, passabilidade direcional e eventos. Não esticar pixel art; escala inteira e nearest-neighbor. Preservar árvores inteiras, proporções, escadas, entradas, bordas e sombras. Usar tiles de Unova da revisão aprovada, com origem/crédito/licença; não redistribuir atlas de terceiros sem permissão. |
| MapID | Unova estendida: 4000–4999. As 78 entradas 4000–4077 são reservas e mapas de piloto históricos, não garantia de instalação. 4022 (Elite), 4040 (Castelo), 4045 (pátio) e 4070 (Baía/Dive) são referências do QA; uma prancha pode representar mais de um mapa, ou ser um setor de um único complexo. Conciliar chaves com registro, MapInfos, passagens existentes e IDs do instalador. O [registro antigo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/MAPIDS_REGISTRO_CENTRAL.md) registra colisões em 276–282 e 518–599: não reutilizar essas faixas antigas. |
| Passagens | Registrar A(MapID, x, y, altura, evento, rumo) ↔ B e células de pouso. Provar ida, volta e condição negativa. Não pousar em outro gatilho. Queda, escorregador e elevador podem ser de mão única só com retorno legítimo por outro caminho. Vedar bordas e portas decorativas. |
| NPCs | Célula e aproximação acessíveis, direção, sprite autorizado, página antes/depois e identidade do evento. NPC não bloqueia a única passagem. Para treinador: PBS por tipo/chave/variante, composição, níveis, formas, golpes, habilidades e regra single/double; validar vitória, derrota, retomada e diálogo pós-luta. |
| Itens | Distinguir chão, oculto, presente e renovável, com posição, aproximação, origem e gate. Usar símbolo resolvido no PBS, não número de TM por semelhança. Provar mochila cheia/cancelamento, coleta única e persistência. Item obrigatório nunca fica atrás do obstáculo que ele próprio libera. |
| Selvagens | Máscara por mapa, segmento, altura e método; apenas nos tiles correspondentes e alcançáveis. Não spawnar em escada, transferência, cidade pavimentada, interior residencial ou grama decorativa. Pesca exige margem válida; Surf exige pouso e retorno. Regra específica para poeira, sombra e grama agitada/escura. |
| Áudio | BGM por local e transição, com alternativa autorizada. Testar entrada, batalha, retorno e Continuar. Não redistribuir trilha de terceiros sem autorização. |
| Evidência | Chave, revisão, hash, dimensões, tileset, portas, condições, NPCs, itens, habitats, áudio, teste negativo e recibo nativo. Não promover por prova estrutural ou PNG. |

### Como fixar posições que funcionam no jogo

Calcular alcance a partir de cada entrada com a colisão e as elevações reais, com e sem cada HM/insígnia e em cada estado de puzzle ou estação suportado. Guardar tile de interação e de aproximação, rumo, ponto de chegada e volta. Valer-se dos painéis só como referência visual; ícones e letras não são coordenadas. Simular bloqueio de NPC e patrulha. Testar **dentro** de cada máscara de encontro e no tile vizinho **fora** dela. Não marcar estimativas como posições finais. Resultado no motor tem prioridade sobre teste geométrico.

Ficha mínima: chave da cena; MapIDs Windows e Android; revisão/PNG SHA; direitos; dimensões/tileset; saídas com coordenadas e flags; atores com aproximação/PBS; itens com símbolo/origem; polígonos com método e gate; BGM; recibo de geometria, gameplay e Continuar; campo “pendências”.

## Campanha por lote

| Lote | Mapas, acontecimentos e itens | Teste de aceitação |
|---|---|---|
| A · Nuvema/Accumula | Quarto, térreo, sala de Bianca, laboratório, centro, R01–02. Caixa com Snivy/Tepig/Oshawott; Bianca e Cheren, mãe/Xtransceiver, Juniper/Pokédex, mapa, tutorial de captura, Plasma/N em Accumula, tênis na R02. | Três escolhas, derrota/revanche, recompensas únicas, volta sem reiniciar e Continuar. |
| B · Striaton/Dreamyard | Escola/Cheren, ginásio do Trio, cortinas e placas; macaco presente (Snivy → Panpour; Tepig → Pansage; Oshawott → Pansear); Cut, Fennel, árvore, Munna, Dream Mist, Plasma, C-Gear offline se suportado. | Antes de Cut, árvore fechada; resgate e retorno sem duplicar prêmio. [QA](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47685023288). |
| C · Nacrene/Castelia | R03/Cheren, Wellspring/Plasma, Hawes, Museu/Biblioteca/Lenora, roubo da caveira, perseguição em Pinwheel e devolução; Skyarrow, Bianca/Iris/Burgh e esconderijo Plasma; arlequins/puzzle do ginásio. | Queda de progresso em derrota não pode adiantar capítulo; portas e retorno. [Wellspring](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704096698) · [Lenora](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47704499176). |
| D · Nimbasa/Driftveil | R04/Bianca/Cheren/Ultra Balls de Juniper; Desert/Relic como desvio; portaria, Plasma/bicicleta, N/roda, trilhos/Elesa; R05/Alder, Cheren e dupla, ponte levadiça, Cold Storage/Zinzolin, custódia e Ghetsis; poço, elevadores e Clay. | Não abrir ponte cedo; gelo tem saída; Clay dá Quake e Bulldoze fica no contato posterior na R06. [Ponte](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47712381128) · [Clay](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47713028296). |
| E · Chargestone/Skyla/Brycen | R06, Chargestone, Bianca/Juniper/N; Mistralton/Cedric, R07 e sino de Celestial, hangar/Skyla; Fly por Bianca; Cheren e Surf por Alder na R07; Twist Mountain, Icirrus/Brycen. | Provar escadas e duas variantes de neve antes de ativar calendário. Não confundir Fly com prêmio de Skyla ou Surf com destino de pouso seguro. [Chargestone](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47718579716) · [Twist](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47718047147). |
| F · Dragonspiral/Opelucid | Sete plantas de Dragonspiral/N/Plasma, retorno a Relic e script da custódia de Lenora; R08/Tubeline/R09, Opelucid de White, Drayden narrativo e Iris líder. | Pedra não marca captura nem determina a escolha da adaptação. Derrota de Iris não abre Legend/R10, e passagem previsível na ponte. [QA](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47723914089). |
| G · R10/Liga | Master Ball por Juniper, Cheren, 3 Max Revives de Bianca, oito portões, Victory Road, pátio, recepção, quatro câmaras e câmara inferior. | Cada portão bloqueia pela insígnia certa; escadas/escorregões não pulam andares; quatro vitórias únicas em ordem livre, sem título/Alder. [R10](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47723421910) · [Elite](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47724853828). |
| H · Castelo | Depois da primeira Elite; Anthea/Concordia, guardas, quarto de N e trono. Escolher Reshiram OU Zekrom; somente captura real registra. N usa o outro, Ghetsis vem depois e créditos são únicos. | Ensaiar as duas escolhas, cancelamento/fuga/nocaute/Box cheio, derrota dos chefes e Continuar. QA usou 4040/54,10; remedir ponto na arte. [Finale](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47735651470). |
| I · Pós-jogo | Nova tentativa com Elite e Alder; depois, retornar ao **mesmo ponto** do Castelo para capturar o dragão complementar. Looker/seis sábios, circuito leste, opcionais e revanches. | Sair/derrota encerra tentativa; sem Alder, segundo dragão bloqueado. Capturas, Box e título persistem no mesmo save. [Alder](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47739417243) · [Dois dragões](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47741965874). |

### Líderes, Elite e chefes: objetivo BW1 para reconciliar com PBS

As equipes são referências de campanha, não escala já aplicada. Conferir golpes, itens, habilidades e níveis por variante no PBS. Ida, derrota, retorno e recompensa são provas diferentes. A esmeralda por insígnia é adaptação do projeto e deve ser única.

| Ordem | Oponente | Núcleo de equipe (níveis de referência) | Prêmio |
|---|---|---|---|
| 1 | Cilan/Chili/Cress, Striaton | Lillipup 12 + Pansage/Pansear/Panpour 14. Oshawott → Cilan, Snivy → Chili, Tepig → Cress. | Trio / Work Up |
| 2 | Lenora | Herdier 18; Watchog 20 | Basic / Retaliate |
| 3 | Burgh | Whirlipede 21; Dwebble 21; Leavanny 23 | Insect / Struggle Bug |
| 4 | Elesa | Emolga 25 ×2; Zebstrika 27 | Bolt / Volt Switch |
| 5 | Clay | Krokorok 29; Palpitoad 29; Excadrill 31 | Quake; Bulldoze na R06 depois |
| 6 | Skyla | Swoobat 33; Unfezant 33; Swanna 35 | Jet / Acrobatics |
| 7 | Brycen | Vanillish 37; Cryogonal 37; Beartic 39 | Freeze / Frost Breath |
| 8 | Iris, White | Fraxure 41; Druddigon 41; Haxorus 43 | Legend / Dragon Tail |

- Primeira Elite: Shauntal (Cofagrigus, Jellicent, Golurk, Chandelure), Grimsley (Scrafty, Krookodile, Liepard, Bisharp), Caitlin (Reuniclus, Musharna, Sigilyph, Gothitelle), Marshal (Throh, Sawk, Conkeldurr, Mienshao). Por membro: 48/48/48/50; não tomar a ordem escrita como ordem de saída. [Ficha de QA da Elite](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/744cba24208f31b055ba481609fea886bbb05734/docs/unova/UN08_FIRST_ELITE_REFERENCE.md).
- N: equipes por capítulo (Accumula, Nimbasa, Chargestone e Castelo), não réplicas da equipe final. Ghetsis BW1: Cofagrigus, Bouffalant, Seismitoad, Bisharp, Eelektross, Hydreigon. Alder: Accelgor, Bouffalant, Druddigon, Vanilluxe, Escavalier, Volcarona. Registrar equipes de revanche separadas; não dar segunda insígnia/título original.
- Bianca/Cheren por inicial e capítulo, Plasma por encontro, treinadores da Biblioteca, arlequins, trilhos, mineiros, hangar, patinadores e dracônicos. A [Victory Road de QA tem oito treinadores, 20 posições e um duelo duplo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/744cba24208f31b055ba481609fea886bbb05734/docs/unova/UN07_VICTORY_ROAD_TRAINERS_REFERENCE.md). Personagem comum sem equipe localizada fica pendente, não vira treinador genérico obrigatório.

### HMs, itens, especiais e lacunas

| Elemento | Onde colocar e validar |
|---|---|
| Cut / Fly / Surf / Strength | Cut no arco Striaton/Dreamyard; Fly por Bianca após o arco de Skyla; Surf por Alder após Cheren na R07. Strength em NPC de Nimbasa; rocha R02 V2 só se mexe no estado correto e não prende jogador. Receber HM não implica uso de campo liberado. |
| Waterfall / Dive / Super Rod | Waterfall na R18, alcançável com Surf sem exigir a própria Waterfall. Dive por NPC de Undella e retorno à superfície; Super Rod pelo arco pós-jogo do Looker. QA 4070 prova duas camadas, não o labirinto das ruínas. |
| Seis sábios | Gorm em Dreamyard, Ryoku em Relic, Zinzolin no Cold Storage, Bronius em Chargestone, Rood na R18, Giallo na R14. Seis chaves independentes. Usar aliases regionais onde a TM stock divergir (TM01 Focus Punch ≠ Hone Claws). |
| Estáticos/ambulantes | Virizion/Rumination Field, Cobalion/Guidance Chamber em Mistralton Cave, Terrakion/Trial Chamber em Victory Road, Volcarona/Relic, Kyurem/Cratera Gigante, Landorus/Santuário com requisito de time testado. Thundurus ambulante em White; não importar Tornadus como selvagem White. Não distribuir míticos por padrão nem trocar o dragão complementar por Kyurem. |
| Desvios sem planta individual confirmada | Wellspring B1F, Chargestone B2F, subsolo Dreamyard, Mistralton Cave, Challenger’s Cave, câmaras especiais, profundezas da Cratera e labirinto Abyssal. Deixar lacunas bloqueadas até prova; não usar arte de um andar no outro. Royal Unova, Gear Station/Subway, P2, Unity Tower e Liberty Garden são apartados. Não criar casas de NPCs irrelevantes. |
| Coletas | Revisar itens visíveis e ocultos por setor; conferir registro de TM/HM, Quick Balls/Ultra Balls, itens das cavernas/praias, pedras, fósseis, presentes e itens ligados à estação. Colocar em nicho alcançável do lado correto. Não deduzir o conteúdo pelo ícone ou premiar duas vezes. |

## Encontros: como transformar referência em jogo

- Usar White como padrão. Cada registro indica espécie, intervalo de nível, método, chance do slot e condições declaradas; não indica tile, capítulo nem frequência de iniciar combate. Black fica separado. Não publicar como localização ativa no site antes do aceite nativo.
- Separar grama normal/escura/agitada, poeira de caverna, sombra de ponte, Surf normal/ondulação e pesca normal/ondulação. Piso walk de caverna não é grama. Ponte pode render item ou encontro; sombra não significa encontro em todo tabuleiro.
- Respeitar nível, versão, estação, enxame e todas as condições declaradas. Pesos só somam dentro da mesma tabela que de fato pode ocorrer. Sem taxa de início ou método suportado, deixar pendente; jamais copiar uma taxa aleatória. Não promover uma lista incompleta só porque foi normalizada para 100%.
- Presente, ovo, estático e ambulante têm evento/guarda próprios. Por exemplo, iniciais não pertencem à grama. Ruínas, castelos e cavernas por andar exigem subárea e máscara exatas. Conferir conflito com encontros/pós-jogo e formas do PBS.
- Rodar inspeção de todos os slots, coleta controlada de pelo menos um encontro real por método ativo e negativos em cada borda; no save frio, confirmar fase narrativa e condição iguais.

## Aceite do instalador

1. Montar em cópia de QA, com mesma revisão identificável. Registro de pré/pós-imagem, instalação limpa, atualização incremental, retomada e rollback; simular disco cheio e digest inválido. Nunca levar observadores, entradas de debug, dumps de RAM ou saves ao pacote.
2. Nova campanha num único perfil: quarto → oito ginásios → primeira Elite → Castelo/N/Ghetsis → créditos → nova Elite/Alder → segundo dragão. Nada de vitória forçada, warp de teste ou seed de capítulo nessa prova. Fazer Continuar em novo processo no prólogo, em um ginásio, após Castelo e após Alder.
3. Testar viagem por NPC para Unova **e de volta** no instalador principal; origem/alternativa segura, regiões realmente instaladas, cancelamento, confirmações de depósito regional de itens/time/Box, pelo menos um Pokémon apto e rollback atômico em erro. Não usar viagem para burlar eventos.
4. Testar atualização com save descartável de outra região e com save de Unova em mapa antigo. Evidências de posição, inventário, time, registros, Box, Centro e flags sobrevivem. Nunca migrar um MapID sem identidade/coordenadas equivalentes, backup e recuperação; se faltar certeza, preservar arquivo e bloquear migração.
5. Verificar estabilidade de uma região não tocada e BGM das transições. Aceitar a build Windows só com comprovantes da mesma revisão/pacote e contagem de rotas separada de arte/QA antigo. Somente depois preparar paridade Android/JoiPlay com indexação própria e autorização aplicável.


## Inventário aprovado, cena por cena

[Índice das 78 primeiras pranchas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/README.md) · [Índice do lote de 47](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/README.md). Os links levam à arte ou à pasta original. Os MapIDs anotados precedem a integração. Coordenadas devem sair da geometria aprovada e do teste no motor.


### 18 rotas

| # | Cena / revisão | Montagem proposta e ponto de validação |
|---:|---|---|
| 01 | [Rota 1 de Unova V5](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r01-v5/Unova-Rota-1-V5-mapa-32px.png) · [selvagens](#dados-unova-route-1) · [V3 no índice](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/README.md) | Eixo Nuvema–Accumula, tutoriais e saída de Nuvema; norte/sul secos, grama dos lados e conexão para R17 somente por água quando habilitada. V5 corrige escadas; orientar leste→oeste. Map4004 histórico. |
| 02 | [Rota 2 de Unova V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r02-v2/Unova-Rota-2-V2-mapa-32px.png) · [selvagens](#dados-unova-route-2) | Accumula–Striaton; tênis da mãe no corredor sem obstruí-lo, treinadores em recuos, nichos de itens e pedra Strength V2 independente do caminho seco. Map4047 histórico. |
| 03 | [Rota 3 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r03-v1/Unova-Rota-3-V1-mapa-32px.png) · [selvagens](#dados-unova-route-3) | Striaton–Nacrene; Cheren, entrada de Wellspring e resgate, desvio da creche, grama/água separados. Preservar bifurcação e tampa oeste até pós-Dreamyard. Map4048 histórico. |
| 04 | [Rota 4 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r04-v1/Unova-Rota-4-V1-mapa-32px.png) · [selvagens](#dados-unova-route-4) | Castelia–Nimbasa; areia BW1, entradas separadas para Desert Resort, duelos de Bianca/Cheren e Juniper no trecho correto. Testar areia profunda vs via segura. Map4049 histórico. |
| 05 | [Rota 5 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r05-v1/Unova-Rota-5-V1-mapa-32px.png) · [selvagens](#dados-unova-route-5) | Nimbasa–Ponte Levadiça; trailer, Cheren/Alder, dupla e guarda da ponte, grama normal/escura nas laterais. Não liberar ponte por visita. Map4050 histórico. |
| 06 | [Rota 6 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r06-v1/Unova-Rota-6-V1-mapa-32px.png) · [selvagens](#dados-unova-route-6) | Driftveil–Chargestone; Bulldoze de Clay no contato posterior, cinco pontes visualmente aprovadas, laboratório de estações e casa de descanso separados; margens dos ramais aquáticos e Mistralton Cave são opcionais. Map4051 histórico. |
| 07 | [Rota 7 de Unova V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r07-v2/Unova-Rota-7-V2-mapa-32px.png) · [selvagens](#dados-unova-route-7) | Mistralton–Twist Mountain; acessos laterais à Torre Celestial, passarelas altas e grama no chão, Cheren/Alder/Surf e aviso de tempestade onde o andar permite. Reusar casas V2. Map4052 histórico. |
| 08 | [Rota 8 de Unova V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r08-v2/Unova-Rota-8-V2-mapa-32px.png) · [selvagens](#dados-unova-route-8) | Icirrus–Tubeline; pântano e saída distinta para Moor of Icirrus, proporções V2, água e limo por máscara, verificar inverno. A conexão com Tubeline não pode nascer no brejo. Map4053 histórico. |
| 09 | [Rota 9 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r09-v1/Unova-Rota-9-V1-mapa-32px.png) · [selvagens](#dados-unova-route-9) | Tubeline–Opelucid; Shopping Mall Nine e acesso opcional de Challenger’s Cave só se houver cenário próprio; separar calçada e grama, testar a guarda de Opelucid. Map4054 histórico. |
| 10 | [Rota 10 de Unova V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r10-v2/Unova-Rota-10-V2-mapa-32px.png) · [selvagens](#dados-unova-route-10) | Opelucid–portões/Victory Road; Juniper, Cheren e Bianca nos setores próprios; pontes e grama V2 não substituem oito gates de insígnia. Map4055 histórico. |
| 11 | [Rota 11 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r11-v1/Unova-Rota-11-V1-mapa-32px.png) · [selvagens](#dados-unova-route-11) | Opelucid–Village Bridge, circuito leste pós-jogo; margens Surf/pesca e regresso pela portaria sem contornar a guarda. Map4056 histórico. |
| 12 | [Rota 12 de Unova V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r12-v2/Unova-Rota-12-V2-mapa-32px.png) · [selvagens](#dados-unova-route-12) | Village Bridge–Lacunosa; prados e grupos de treinadores preservando proporções V2; borda não equivale a passagem e grama decorativa não é spawn. Map4057 histórico. |
| 13 | [Rota 13 de Unova V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r13-v2/Unova-Rota-13-V2-mapa-32px.png) · [selvagens](#dados-unova-route-13) | Lacunosa–Undella; praias, costa/escadas, ramos de Giant Chasm e acessos aquáticos por setor. Testar pousos com Surf e pós-jogo. Map4058 histórico. |
| 14 | [Rota 14 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r14-v1/Unova-Rota-14-V1-mapa-32px.png) · [selvagens](#dados-unova-route-14) | Undella–White Forest; água, cachoeiras e desvio real para Santuário, Giallo no ponto pós-jogo. Checar acesso e volta com Waterfall, sem atalho para outra versão. Map4059 histórico. |
| 15 | [Rota 15 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r15-v1/Unova-Rota-15-V1-mapa-32px.png) · [selvagens](#dados-unova-route-15) | White Forest–Marvelous; patamares/grama e item de nicho, Poke Transfer isolado do circuito principal. Não ligar a Black City. Map4060 histórico. |
| 16 | [Rota 16 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r16-v1/Unova-Rota-16-V1-mapa-32px.png) · [selvagens](#dados-unova-route-16) | Marvelous–Nimbasa; ramal a Lostlorn, passagem limpa nos dois sentidos; grama só nos setores de campo. Map4061 histórico. |
| 17 | [Rota 17 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r17-v1/Unova-Rota-17-V1-mapa-32px.png) · [selvagens](#dados-unova-route-17) | Canal marítimo R01–R18; zonas Surf, ondulações e Super Rod, correntezas direcionais levam a pousos alcançáveis; ligar P2 só com área própria. Map4062 histórico. |
| 18 | [Rota 18 de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/routes/r18-v1/Unova-Rota-18-V1-mapa-32px.png) · [selvagens](#dados-unova-route-18) | Ilha ao oeste; Rood e HM Waterfall, rotas de correnteza e retorno para R17. Usar praia/patamar seco para NPC/itens; não exigir Waterfall para pegar Waterfall. |

### 33 exteriores além das rotas

| # | Cena / revisão | Montagem proposta e ponto de validação |
|---:|---|---|
| 01 | [Nuvema V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/nuvema-v1/Unova-Nuvema-V1-mapa-32px.png) | Casa do jogador, casa de Bianca, laboratório e saída R01. NPC regional em chão seguro com retorno sem avançar prólogo. |
| 02 | [Accumula V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/accumula-v1/Unova-Accumula-V1-mapa-32px.png) | Plaza para anúncio e N sem bloquear entradas; Centro de Accumula e passagens R01/R02. |
| 03 | [Striaton V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/striaton-v1/Unova-Striaton-V1-mapa-32px.png) | Acessos de escola, ginásio, Fennel, R02/R03 e Dreamyard; verificar guarda da saída oeste. |
| 04 | [Nacrene V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/nacrene-v1/Unova-Nacrene-V1-mapa-32px.png) | Museu/Biblioteca na entrada certa, R03 e Pinwheel; Hawes no corredor que não bloqueia a rua. |
| 05 | [Exterior da Floresta Pinwheel V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/pinwheel-exterior-v1/Unova-Pinwheel-Exterior-V1-mapa-32px.png) | Lado externo com bolsões de campo e separação da floresta interna; desafio opcional não substitui perseguição. |
| 06 | [Ponte Skyarrow V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/skyarrow-v1/Unova-Skyarrow-V1-mapa-32px.png) | Ponte de travessia seca nos dois rumos; portarias dos dois lados e chegada em Castelia sem encontro comum no tabuleiro. |
| 07 | [Castelia V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/castelia-v1/Unova-Castelia-V1-mapa-32px.png) | Píeres e ruas de Castelia, acesso Burgh, esconderijo e portaria norte; não duplicar interior do barco. |
| 08 | [Desert Resort V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/desert-resort-v1/Unova-Desert-Resort-V1-mapa-32px.png) | Distinguir portaria R04, áreas de areia e entrada de Relic; Poeira/areia só se possuir máscara e método corretos. |
| 09 | [Entrada do Castelo Relic V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/relic-exterior-v1/Unova-Castelo-Relic-Exterior-V1-mapa-32px.png) | Boca de Relic separada do deserto; mapear os pisos da história e impedir acesso prematuro aos fundos. |
| 10 | [Nimbasa V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/nimbasa-v1/Unova-Nimbasa-V1-mapa-32px.png) | Plasma, bicicleta, roda-gigante e N, Elesa, R05 e R16; Gear Station opcional. |
| 11 | [Ponte Levadiça de Driftveil V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/driftveil-drawbridge-v1/Unova-Ponte-Driftveil-V1-mapa-32px.png) | Ponte em estado levantado/baixado; Driftveil não acessível antes do evento no caminho normal. Sombra tem rolagem própria. |
| 12 | [Driftveil V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/driftveil-city-v1/Unova-Driftveil-Cidade-V1-mapa-32px.png) | Ponte, R06, acesso Cold Storage e ginásio; marcar pontos de retorno de derrota e saída regional. |
| 13 | [Pátio de Cold Storage V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/cold-storage-yard-v1/Unova-Cold-Storage-Patio-V1-mapa-32px.png) | Pátio, entrada do galpão e pessoas sem respawn de Plasma no exterior após a resolução. |
| 14 | [Mistralton V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/mistralton-v1/Unova-Mistralton-V1-mapa-32px.png) | Aeroporto de fundo, hangar de Skyla e saídas Chargestone/R07; pista não precisa ser navegável inteira. |
| 15 | [Terraços de Twist Mountain V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/twist-mountain-terraces-v1/Unova-Twist-Mountain-Terracos-V1-mapa-32px.png) | Patamares externos entre galerias; entradas por altura e estado da neve; não unir túneis só pela proximidade visual. |
| 16 | [Icirrus V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/icirrus-v1/Unova-Icirrus-V1-mapa-32px.png) | Ginásio Brycen, entrada Dragonspiral, R08 e saída de Twist; brejo sazonal separado da praça. |
| 17 | [Entorno da Torre Dragonspiral V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/dragonspiral-tower-exterior-v1/Unova-Dragonspiral-Entorno-V1-aproximacao-32px.png) | Boca da torre e setores externos com água/grama; sem tocar o evento de N antes do topo. |
| 18 | [Ponte Tubeline V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/tubeline-bridge-v1/Unova-Tubeline-V1-mapa-32px.png) | Trilho inferior não é passagem; R08–R09 com portarias/pedestres e o evento de Ghetsis do capítulo correto. |
| 19 | [Opelucid White V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/opelucid-white-v2/Unova-Opelucid-White-V2-mapa-32px.png) | Arte White V2 com Centro revisado; ginásio Iris e Drayden em papéis distintos, R09/R10/R11. |
| 20 | [Exterior da Victory Road V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/victory-road-exterior-v1/Unova-Victory-Road-Exterior-V1-mapa-32px.png) | Escorregões externos e portas por altura, sem pulo da entrada ao pátio da Liga; ligações por 1F–7F. |
| 21 | [Pátio da Liga de Unova V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/pokemon-league-courtyard-v1/Unova-Liga-Patio-V1-mapa-32px.png) | Chegada Victory Road, recepção e volta. Não usar o mesmo contexto para sala da Elite e 2ª tentativa. |
| 22 | [Ruínas externas de Dreamyard V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/dreamyard-exterior-v1/Unova-Dreamyard-Ruinas-Externas-V1-mapa-32px.png) | Árvore Cut, presente/missão Munna e Fennel; separar ruínas externas do subsolo opcional. |
| 23 | [Lostlorn Forest V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/lostlorn-forest-v1/Unova-Lostlorn-Forest-V1-mapa-32px.png) | Desvio pavimentado e mata; Zoroark não vira encontro comum nem é liberado sem política de distribuição. |
| 24 | [Pântano de Icirrus V2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/icirrus-moor-v2/Unova-Pantano-de-Icirrus-V2-mapa-32px.png) | Contornos V2, árvores inteiras e margem R08; conservar zonas de brejo sazonal e retorno. |
| 25 | [Ponte da Vila V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/village-bridge-v1/Unova-Ponte-da-Vila-V1-mapa-32px.png) | Travessia R11↔R12; separar pista, margens e interior de casas se forem usados; sem spawn genérico no tabuleiro. |
| 26 | [Lacunosa V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/lacunosa-town-v1/Unova-Lacunosa-V1-mapa-32px.png) | Cidade com R12/R13; porta da Cratera fica no ramal confirmado, não inventar uma. |
| 27 | [Undella V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/undella-town-v1/Unova-Undella-V1-mapa-32px.png) | R13/R14/baía; NPC de Dive em rua ou aproximação válida; demais casas opcionais. |
| 28 | [Baía de Undella V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/undella-bay-v1/Unova-Baia-de-Undella-V1-mapa-32px.png) | Surf, pesca e água profunda Dive com volta; manter encontros de superfície fora do labirinto. |
| 29 | [Cratera Gigante V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/giant-chasm-exterior-v1/Unova-Cratera-Gigante-V1-mapa-32px.png) | Camadas exteriores e bosque; câmara Kyurem distinta; impedir passagem de altitude por conta da vista. |
| 30 | [Ponte Marvelous V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/marvelous-bridge-v1/Unova-Ponte-Marvelous-V1-mapa-32px.png) | R15↔R16; sombra opcional em ponto válido. Evento de história/pós-jogo não significa portal de outro mapa. |
| 31 | [Floresta Branca V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/white-forest-v1/Unova-Floresta-Branca-V1-mapa-32px.png) | Configuração White; ocupar estruturas e spawns só se o sistema de população for implementado. Nada de Black City/BW2. |
| 32 | [Anville V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/anville-town-v1/Unova-Anville-V1-mapa-32px.png) | Brown Line via Gear Station, chegada/retorno no passeio aprovado; trilhos são cenografia até prova. |
| 33 | [Santuário da Abundância V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/exteriors/abundant-shrine-v1/Unova-Santuario-Abundancia-V1-mapa-32px.png) | Desvio da R14 com Waterfall, terra e santuário claramente separados; Landorus por evento. |

### 27 primeiros interiores

| # | Cena / revisão | Montagem proposta e ponto de validação |
|---:|---|---|
| 01 | [Quarto de Nuvema V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nuvema-bedroom-v1/Unova-Quarto-de-Nuvema-V1-mapa-32px.png) | Caixa inicial e rivais; acesso à escada depois da cena, sem batalha duplicada. |
| 02 | [Térreo de Nuvema V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nuvema-ground-v1/Unova-Terreo-de-Nuvema-V1-mapa-32px.png) | Mãe, Xtransceiver, entrada/volta com rua e escada; Blackout não inventa checkpoint. |
| 03 | [Sala da Bianca V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nuvema-bianca-v1/Unova-Sala-da-Bianca-V1-mapa-32px.png) | Bianca/pai conforme a cena; posição dos três atores, alternativa de saída e retomada. |
| 04 | [Laboratório de Juniper V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nuvema-juniper-v1/Unova-Laboratorio-de-Juniper-V1-mapa-32px.png) | Juniper entrega uma Pokédex; bancada e saída livres; escolha de inicial é no quarto. |
| 05 | [Centro Pokémon de Accumula V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/accumula-center-v1/Unova-Centro-de-Accumula-V1-mapa-32px.png) | Enfermeira, Mart e PC; pouso de Blackout confirmado sem travar retorno. |
| 06 | [Escola dos Treinadores de Striaton V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/striaton-school-v1/Unova-Escola-de-Striaton-V1-mapa-32px.png) | Cheren/treino e recompensa somente com variante registrada; corredor livre para revisita. |
| 07 | [Ginásio de Striaton V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/striaton-gym-v1/Unova-Ginasio-Striaton-V1-mapa-32px.png) | Puzzle do tipo, líder por inicial e Trio; não colocar Cut em posição que contorne a missão. |
| 08 | [Laboratório da Fennel V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/striaton-fennel-v1/Unova-Lab-Fennel-Striaton-V1-mapa-32px.png) | Fennel e Dream Mist/C-Gear offline em etapas separadas, acesso antes/depois do resgate. |
| 09 | [Caverna Wellspring 1F V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/wellspring-1f-v1/Unova-Wellspring-1F-V1-mapa-32px.png) | Plasma/Cheren e saídas 1F; não duplicar 1F no B1F. Separar piso, água e poeira. |
| 10 | [Museu de Nacrene V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nacrene-museum-v1/Unova-Museu-Nacrene-V1-mapa-32px.png) | Hawes, exposição e cena da caveira; passagem reversível à biblioteca. |
| 11 | [Biblioteca de Nacrene V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nacrene-library-v1/Unova-Biblioteca-Nacrene-V1-mapa-32px.png) | Puzzle de estantes, leituras e treinadores; escada de Lenora não abre por colisão aproximada. |
| 12 | [Arena da Lenora V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nacrene-lenora-v1/Unova-Arena-Lenora-V1-mapa-32px.png) | Lenora, Basic/Retaliate e cena depois; retorno livre após derrota. |
| 13 | [Interior da Floresta Pinwheel V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/pinwheel-interior-v1/unova-pinwheel-interior-v1-mapa-32px.png) | Perseguição Plasma e entrega de caveira; ramal de Virizion opcional não substitui roteiro. |
| 14 | [Esconderijo da Team Plasma em Castelia V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/castelia-plasma-v1/Unova-Esconderijo-Plasma-Castelia-V1-mapa-32px.png) | Bianca/Iris/Burgh e resgate; portas da rua certas, evento não é encontro selvagem. |
| 15 | [Ginásio de Castelia V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/castelia-gym-v1/Unova-Ginasio-Castelia-V1-mapa-32px.png) | Arlequins, chaves e mel; checar bloqueios antes de Burgh e retorno com Insect. |
| 16 | [Portaria Sul de Nimbasa V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nimbasa-south-gate-v1/Unova-Portaria-Sul-de-Nimbasa-V1-mapa-32px.png) | R04↔Nimbasa; travessia na faixa e pousos de ambos os lados. |
| 17 | [Ginásio da Elesa V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/nimbasa-gym-v1/Unova-Ginasio-de-Nimbasa-V1-mapa-32px.png) | Trilhos/carrinhos e Elesa; após queda/derrota, rota de volta sem clique invisível. |
| 18 | [Galpão do Cold Storage V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/cold-storage-warehouse-v1/Unova-Cold-Storage-Galpao-V1-mapa-32px.png) | Gelo, contêiner e caminhos secos; o portão não deve abrir por raio do NPC. |
| 19 | [Contêiner da Team Plasma V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/cold-storage-plasma-container-v1/Unova-Cold-Storage-Container-Plasma-V1-mapa-32px.png) | Zinzolin e Plasma, luta separada da de Cheren, custódia/liberação em ordem. Única saída sul. |
| 20 | [Poço do Ginásio do Clay V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/driftveil-clay-shaft-v1/Unova-Driftveil-Poco-do-Ginasio-do-Clay-V1-mapa-32px.png) | Sete estruturas de elevação aprovadas; preservar ascensão e descida final, testar desníveis e volta. |
| 21 | [Saguão do Ginásio do Clay V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/driftveil-clay-lobby-v1/Unova-Driftveil-Saguao-do-Ginasio-do-Clay-V1-mapa-32px.png) | Saguão com sul exterior e norte elevador, andar real e caminho de retorno confirmados. |
| 22 | [Arena Inferior do Clay V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/driftveil-clay-arena-v1/Unova-Driftveil-Arena-Inferior-do-Clay-V1-mapa-32px.png) | Clay / Quake; arena baixa, saída legítima se perder, Bulldoze somente no contato R06. |
| 23 | [Caverna Chargestone 1F V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/chargestone-1f-v1/Unova-Chargestone-1F-V1-mapa-32px.png) | Duas conexões externas, três bocas B1F e ponte; história de Bianca/Juniper/N na zona correta. |
| 24 | [Caverna Chargestone B1F V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/chargestone-b1f-v1/Unova-Chargestone-B1F-V1-mapa-32px.png) | Três escadas de 1F e ramo B2F; não inventar saída exterior nem assumir B2F pronto. |
| 25 | [Torre Celestial 1F V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/celestial-tower-1f-v1/Unova-Torre-Celestial-1F-V1-mapa-32px.png) | Entrada sul, escada oeste e oito pares de memoriais; não aplicar encontros por herança da R07. |
| 26 | [Torre Celestial 2F V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/celestial-tower-2f-v1/Unova-Torre-Celestial-2F-V1-mapa-32px.png) | Passagem de 1F/3F, 23 memoriais e abordagem de treinadores sem deixar degrau bloqueado. |
| 27 | [Torre Celestial 3F V1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/lotes-iniciais/interiors-initial-27/celestial-tower-3f-v1/Unova-Torre-Celestial-3F-V1-mapa-32px.png) | Escadas de 2F/4F, 15 memoriais, validar posições nas quatro faixas. |

### Outros 47 interiores da história

Toda entrada tem PNG limpo. São 46 geometrias visuais, nenhuma colisão, porta ou ID final aprovado neste lote. As fichas de portões e complexos não exigem um único mapa por prancha.

| # | Cena V1 | Montagem proposta e ponto de validação |
|---:|---|---|
| 01 | [Portaria Norte de Castelia](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/01-unova-castelia-north-gate/map-v1.png) | Castelia↔R04, mesmo acesso nos dois lados; placas não bloqueiam o tapete. |
| 02 | [Torre Celestial 4F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/02-unova-celestial-tower-4f/map-v1.png) | Escadas de 3F/terraço, treino e memoriais sem pôr evento no degrau. |
| 03 | [Terraço do Sino](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/03-unova-celestial-tower-roof/map-v1.png) | Sino com interação e volta ao 4F; Skyla só reage ao estado real. |
| 04 | [Ginásio da Skyla](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/04-unova-mistralton-gym-skyla/map-v1.png) | Hangar, canhões, chão/altura, pilotos e Skyla; aterrissagens dão retorno. |
| 05 | [Twist Mountain 3F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/05-unova-twist-mountain-3f/map-v1.png) | Entradas em patamar alto; confirmar conexão/queda, não duplicar exterior. |
| 06 | [Twist Mountain 2F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/06-unova-twist-mountain-2f/map-v1.png) | Galerias intermediárias, neve e caminhos alternativos; medir pontos de retorno. |
| 07 | [Twist Mountain 1F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/07-unova-twist-mountain-1f/map-v1.png) | Galerias baixas, saída para Icirrus e ramais com gate independente. |
| 08 | [Ginásio do Brycen](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/08-unova-icirrus-gym-brycen/map-v1.png) | Gelo, curva/rampa, treinadores e Brycen; validar paradas, derrota e Freeze. |
| 09 | [Torre Dragonspiral 1F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/09-unova-torre-dragonspiral-1f/map-v1.png) | Porta exterior e ligação 2F, terreno de caverna só se tabela combinar. |
| 10 | [Torre Dragonspiral 2F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/10-unova-torre-dragonspiral-2f/map-v1.png) | Travessia de destroços/pilares, acesso ao piso superior na altura certa. |
| 11 | [Torre Dragonspiral 3F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/11-unova-torre-dragonspiral-3f/map-v1.png) | Passarela/caminho em espiral e pousos orientados. |
| 12 | [Torre Dragonspiral 4F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/12-unova-torre-dragonspiral-4f/map-v1.png) | Confronto Plasma em setor livre; vitória não substitui o próximo andar. |
| 13 | [Torre Dragonspiral 5F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/13-unova-torre-dragonspiral-5f/map-v1.png) | Rampas/pulos direcionais com volta legítima; sem atalho pelo vazio. |
| 14 | [Torre Dragonspiral 6F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/14-unova-torre-dragonspiral-6f/map-v1.png) | Última aproximação e eventos Plasma por estado; acesso ao topo só depois. |
| 15 | [Torre Dragonspiral 7F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/15-unova-torre-dragonspiral-7f/map-v1.png) | Encontro narrativo com N no topo, sem captura do par nesta etapa. |
| 16 | [Castelo Relic 1F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/16-unova-castelo-relic-1f/map-v1.png) | Entrada de Desert Resort e areia movediça; descer e retornar por caminhos reais. |
| 17 | [Castelo Relic B1F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/17-unova-castelo-relic-b1f/map-v1.png) | Escadas, guardas e areia; testar queda com saída. |
| 18 | [Castelo Relic B2F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/18-unova-castelo-relic-b2f/map-v1.png) | Painel individual, elevador/escada e pouso abaixo quando a referência indicar. |
| 19 | [Castelo Relic B3F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/19-unova-castelo-relic-b3f/map-v1.png) | Setores com areia e desvios; sem inventar acesso aberto de pós-jogo. |
| 20 | [Castelo Relic B4F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/20-unova-castelo-relic-b4f/map-v1.png) | Conexões da missão de Lenora/Ghetsis; usar o script com o portão correto. |
| 21 | [Castelo Relic B5F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/21-unova-castelo-relic-b5f/map-v1.png) | Checar setor profundo e o ramal de Volcarona separadamente; não liberar tudo. |
| 22 | [Ginásio da Iris (White)](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/22-unova-opelucid-gym-iris/map-v1.png) | Puzzle de pontes e treinadores Dracônicos; Iris no estado White. |
| 23 | [Sala de Drayden](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/23-unova-drayden-story-room/map-v1.png) | Cena de Drayden; parte fora do quadro estimada. Confirmar porta e limites antes de runtime. |
| 24 | [Portões das Insígnias](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/24-unova-badge-check-gates/map-v1.png) | Prancha composta; modelar oito gates individuais, teste negativo para cada badge. |
| 25 | [Victory Road 1F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/25-unova-victory-road-1f/map-v1.png) | Entrada após R10, ligações/água de 1F e saída/pouso corretos. |
| 26 | [Victory Road 2F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/26-unova-victory-road-2f/map-v1.png) | Treinadores e escadas; confrontar inventário e separar exterior. |
| 27 | [Victory Road 3F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/27-unova-victory-road-3f/map-v1.png) | Passagem entre níveis, quedas e retornos por altura. |
| 28 | [Victory Road 4F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/28-unova-victory-road-4f/map-v1.png) | Treinadores e rampas, conectar somente portas comprovadas. |
| 29 | [Victory Road 5F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/29-unova-victory-road-5f/map-v1.png) | Patamares de transição; vedar bordas falsas. |
| 30 | [Victory Road 6F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/30-unova-victory-road-6f/map-v1.png) | Treinadores e acesso alto; ramo Terrakion requer Trial Chamber confirmada. |
| 31 | [Victory Road 7F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/31-unova-victory-road-7f/map-v1.png) | Último patamar/saída ao pátio; não teleportar a recepção. |
| 32 | [Recepção da Liga](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/32-unova-liga-recepcao/map-v1.png) | Balcão, PC e venda; porta/limites parcialmente estimados, conferir no motor. |
| 33 | [Câmara de Shauntal](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/33-unova-elite-shauntal/map-v1.png) | Shauntal: entrada, tabuleiro de combate e saída; uma vitória por tentativa. |
| 34 | [Câmara de Grimsley](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/34-unova-elite-grimsley/map-v1.png) | Grimsley: entrada, tabuleiro de combate e saída; sem duplicar vitória. |
| 35 | [Câmara de Caitlin](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/35-unova-elite-caitlin/map-v1.png) | Caitlin: entrada, tabuleiro de combate e saída; sem liberar título na primeira Liga. |
| 36 | [Câmara de Marshal](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/36-unova-elite-marshal/map-v1.png) | Marshal: entrada, tabuleiro de combate e saída; ordem livre. |
| 37 | [Câmara sob a praça](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/37-unova-liga-camara-sob-praca/map-v1.png) | Câmara inferior conecta a próxima cena do roteiro; sem abrir Alder na primeira Liga. |
| 38 | [Templo do Campeão](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/38-unova-liga-templo-alder/map-v1.png) | Arena de Alder só na tentativa pós-jogo; falta geometria arquivada, medir antes de implementar. |
| 39 | [Castelo de N 1F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/39-unova-castelo-de-n-1f/map-v1.png) | Entrada do Castelo pelo fluxo da primeira Elite, saída segura e estado após créditos. |
| 40 | [Castelo de N 2F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/40-unova-castelo-de-n-2f/map-v1.png) | Passagens e guardas na posição certa; sem reiniciar requisito em revisita. |
| 41 | [Castelo de N 3F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/41-unova-castelo-de-n-3f/map-v1.png) | Conferir escada, laboratório do mesmo pavimento e ligações sem duplicação. |
| 42 | [Castelo de N 4F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/42-unova-castelo-de-n-4f/map-v1.png) | Descida/subida, guardas e portas acessíveis; não inventar atalhos. |
| 43 | [Castelo de N 5F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/43-unova-castelo-de-n-5f/map-v1.png) | Aproximação final, separar ponto de salvar e trono. |
| 44 | [Castelo de N: Anthea e Concordia](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/44-unova-castelo-de-n-anthea-e-concordia/map-v1.png) | Anthea e Concordia; cura e diálogo sem duplicar eventos obrigatórios. |
| 45 | [Castelo de N: Laboratório 3F](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/45-unova-castelo-de-n-laboratorio-3f/map-v1.png) | Laboratório lateral, não são dois terceiros andares; saída para o corredor correto. |
| 46 | [Castelo de N: Quarto de N](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/46-unova-castelo-de-n-quarto-de-n/map-v1.png) | Quarto de N; diálogo/interação sem disparar trono ou curar indevidamente. |
| 47 | [Castelo de N: Sala do Trono](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/afba0a498a201e47988aae85801aac0c7731a019/docs/mapas-aprovados/unova/interiores-lote-47-v1/maps/47-unova-castelo-de-n-sala-do-trono/map-v1.png) | Captura inicial, N, Ghetsis, créditos e retorno pós-Alder no mesmo ponto; proteger retomada de cada estado. |

## Apêndice de dados BW1: Pokémon selvagens por local

**5.390 registros brutos**, White: 2.695; Black: 2.695; **51 locais oficiais da base**, com **18/18 rotas**. Parte dos locais de referência não tem mapa aprovado; incluir no inventário não libera spawn. Os dados vêm dos [CSV públicos do PokéAPI](https://github.com/PokeAPI/pokeapi/tree/5787c890a4d0650e4c624bf1d17e5e7286b4500c/data/v2/csv), filtrados por região 5 e versões 18 (White) e 17 (Black); chaves originais de subárea, método e condições preservadas. Referência primária da edição: [manual do Pokémon White](https://csassets.nintendo.com/noaext/image/private/t_KA_PDF/DS_Pokemon_White). O guia da implementação e as referências de equipes e itens por capítulo estão no relatório consolidado. As probabilidades são insumos de planejamento, não resultados do jogo.

**Leitura:** Pokémon nível @peso. Dois slots idênticos aparecem como “×2”; a chance agregada seria a soma dentro da mesma tabela aplicável. “—” = dado ausente, não 0. A taxa de início é a coluna à parte do peso. Um “sem condição no CSV” não substitui regras de desbloqueio e pode significar cobertura incompleta do dataset.

### Acesso rápido

[R1](#dados-unova-route-1) | [R2](#dados-unova-route-2) | [R3](#dados-unova-route-3) | [R4](#dados-unova-route-4) | [R5](#dados-unova-route-5) | [R6](#dados-unova-route-6) | [R7](#dados-unova-route-7) | [R8](#dados-unova-route-8) | [R9](#dados-unova-route-9) | [R10](#dados-unova-route-10) | [R11](#dados-unova-route-11) | [R12](#dados-unova-route-12) | [R13](#dados-unova-route-13) | [R14](#dados-unova-route-14) | [R15](#dados-unova-route-15) | [R16](#dados-unova-route-16) | [R17](#dados-unova-route-17) | [R18](#dados-unova-route-18) | [abundant-shrine](#dados-abundant-shrine) | [castelia-city](#dados-castelia-city) | [celestial-tower](#dados-celestial-tower) | [challengers-cave](#dados-challengers-cave) | [chargestone-cave](#dados-chargestone-cave) | [cold-storage](#dados-cold-storage) | [desert-resort](#dados-desert-resort) | [dragonspiral-tower](#dados-dragonspiral-tower) | [dreamyard](#dados-dreamyard) | [driftveil-city](#dados-driftveil-city) | [driftveil-drawbridge](#dados-driftveil-drawbridge) | [giant-chasm](#dados-giant-chasm) | [guidance-chamber](#dados-guidance-chamber) | [icirrus-city](#dados-icirrus-city) | [liberty-garden](#dados-liberty-garden) | [lostlorn-forest](#dados-lostlorn-forest) | [marvelous-bridge](#dados-marvelous-bridge) | [mistralton-cave](#dados-mistralton-cave) | [moor-of-icirrus](#dados-moor-of-icirrus) | [nacrene-city](#dados-nacrene-city) | [ns-castle](#dados-ns-castle) | [nuvema-town](#dados-nuvema-town) | [p2-laboratory](#dados-p2-laboratory) | [pinwheel-forest](#dados-pinwheel-forest) | [relic-castle](#dados-relic-castle) | [striaton-city](#dados-striaton-city) | [trial-chamber](#dados-trial-chamber) | [twist-mountain](#dados-twist-mountain) | [undella-bay](#dados-undella-bay) | [undella-town](#dados-undella-town) | [unova-victory-road](#dados-unova-victory-road) | [village-bridge](#dados-village-bridge) | [wellspring-cave](#dados-wellspring-cave)

### Dados: unova-route-1

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (623) | walk | White | — | 8% | patrat 2 @20%; lillipup 2 @20%; patrat 3 @10%; lillipup 3 @10%; patrat 4 @10%; lillipup 4 @10%; patrat 4 @5%; lillipup 4 @5%; patrat 4 @4%; lillipup 4 @4%; patrat 4 @1%; lillipup 4 @1% |
| setor sem nome (623) | walk | Black | — | 8% | patrat 2 @20%; lillipup 2 @20%; patrat 3 @10%; lillipup 3 @10%; patrat 4 @10%; lillipup 4 @10%; patrat 4 @5%; lillipup 4 @5%; patrat 4 @4%; lillipup 4 @4%; patrat 4 @1%; lillipup 4 @1% |
| setor sem nome (623) | super-rod | White | — | 50% | basculin-blue-striped 35–55 @40% ×2; basculin-blue-striped 35–55 @15%; feebas 35–55 @4%; feebas 35–55 @1% |
| setor sem nome (623) | super-rod | Black | — | 50% | basculin-red-striped 35–55 @40% ×2; basculin-red-striped 35–55 @15%; feebas 35–55 @4%; feebas 35–55 @1% |
| setor sem nome (623) | surf | White | — | 3% | basculin-blue-striped 5–15 @60%; basculin-blue-striped 5–15 @30%; basculin-blue-striped 5–15 @5%; basculin-blue-striped 5–15 @4%; basculin-blue-striped 5–15 @1% |
| setor sem nome (623) | surf | Black | — | 3% | basculin-red-striped 5–15 @60%; basculin-red-striped 5–15 @30%; basculin-red-striped 5–15 @5%; basculin-red-striped 5–15 @4%; basculin-red-striped 5–15 @1% |
| setor sem nome (623) | dark-grass | White | — | — | watchog 32 @20%; herdier 32 @20%; watchog 33 @10%; herdier 33 @10%; scraggy 32 @10%; scraggy 33 @10%; watchog 34 @5%; herdier 34 @5%; scraggy 34 @4%; herdier 34 @4%; watchog 35 @1%; scraggy 35 @1% |
| setor sem nome (623) | dark-grass | Black | — | — | watchog 32 @20%; herdier 32 @20%; watchog 33 @10%; herdier 33 @10%; scraggy 32 @10%; scraggy 33 @10%; watchog 34 @5%; herdier 34 @5%; scraggy 34 @4%; herdier 34 @4%; watchog 35 @1%; scraggy 35 @1% |
| setor sem nome (623) | grass-spots | White | — | — | audino 2 @20% ×2; audino 3 @10% ×2; audino 4 @10% ×2; audino 4 @5% ×2; audino 4 @4% ×2; audino 4 @1% ×2 |
| setor sem nome (623) | grass-spots | Black | — | — | audino 2 @20% ×2; audino 3 @10% ×2; audino 4 @10% ×2; audino 4 @5% ×2; audino 4 @4% ×2; audino 4 @1% ×2 |
| setor sem nome (623) | super-rod-spots | White | — | — | feebas 35–60 @40%; basculin-red-striped 35–60 @40%; basculin-red-striped 35–70 @15%; milotic 45–70 @4%; milotic 45–70 @1% |
| setor sem nome (623) | super-rod-spots | Black | — | — | feebas 35–60 @40%; basculin-blue-striped 35–60 @40%; basculin-blue-striped 35–70 @15%; milotic 45–70 @4%; milotic 45–70 @1% |
| setor sem nome (623) | surf-spots | White | — | — | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| setor sem nome (623) | surf-spots | Black | — | — | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |

### Dados: unova-route-2

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (624) | walk | White | — | 8% | patrat 4 @20%; lillipup 4 @20%; patrat 5 @10%; lillipup 5 @10%; purrloin 4 @10%; purrloin 5 @10%; patrat 6 @5%; lillipup 6 @5%; patrat 7 @4%; lillipup 7 @4%; patrat 7 @1%; lillipup 7 @1% |
| setor sem nome (624) | walk | Black | — | 8% | patrat 4 @20%; lillipup 4 @20%; patrat 5 @10%; lillipup 5 @10%; purrloin 4 @10%; purrloin 5 @10%; patrat 6 @5%; lillipup 6 @5%; patrat 7 @4%; lillipup 7 @4%; patrat 7 @1%; lillipup 7 @1% |
| setor sem nome (624) | grass-spots | White | — | — | audino 4 @20% ×2; audino 5 @10% ×2; audino 6 @10%; audino 7 @10%; audino 7 @5% ×2; audino 7 @4% ×2; audino 7 @1% ×2 |
| setor sem nome (624) | grass-spots | Black | — | — | audino 4 @20% ×2; audino 5 @10% ×2; audino 6 @10%; audino 7 @10%; audino 7 @5% ×2; audino 7 @4% ×2; audino 7 @1% ×2 |

### Dados: unova-route-3

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (625) | walk | White | — | 8% | patrat 8 @20%; pidove 8 @20%; blitzle 8 @10%; pidove 9 @10%; lillipup 9 @10%; purrloin 9 @10%; blitzle 9 @5%; pidove 10 @5%; blitzle 10 @4%; pidove 11 @4%; blitzle 11 @1%; pidove 11 @1% |
| setor sem nome (625) | walk | Black | — | 8% | patrat 8 @20%; pidove 8 @20%; blitzle 8 @10%; pidove 9 @10%; lillipup 9 @10%; purrloin 9 @10%; blitzle 9 @5%; pidove 10 @5%; blitzle 10 @4%; pidove 11 @4%; blitzle 11 @1%; pidove 11 @1% |
| setor sem nome (625) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (625) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (625) | surf | White | — | 3% | basculin-blue-striped 5–15 @60%; basculin-blue-striped 5–15 @30%; basculin-blue-striped 5–15 @5%; basculin-blue-striped 5–15 @4%; basculin-blue-striped 5–15 @1% |
| setor sem nome (625) | surf | Black | — | 3% | basculin-red-striped 5–15 @60%; basculin-red-striped 5–15 @30%; basculin-red-striped 5–15 @5%; basculin-red-striped 5–15 @4%; basculin-red-striped 5–15 @1% |
| setor sem nome (625) | dark-grass | White | — | — | patrat 10 @20%; pidove 10 @20%; blitzle 10 @10%; pidove 11 @10%; lillipup 11 @10%; purrloin 11 @10%; blitzle 11 @5%; pidove 12 @5%; blitzle 12 @4%; pidove 13 @4%; blitzle 13 @1%; pidove 13 @1% |
| setor sem nome (625) | dark-grass | Black | — | — | patrat 10 @20%; pidove 10 @20%; blitzle 10 @10%; pidove 11 @10%; lillipup 11 @10%; purrloin 11 @10%; blitzle 11 @5%; pidove 12 @5%; blitzle 12 @4%; pidove 13 @4%; blitzle 13 @1%; pidove 13 @1% |
| setor sem nome (625) | grass-spots | White | — | — | audino 8 @20% ×2; audino 9 @10% ×2; audino 10 @10%; audino 11 @10%; audino 11 @5% ×2; audino 11 @4% ×2; audino 11 @1% ×2 |
| setor sem nome (625) | grass-spots | Black | — | — | audino 8 @20% ×2; audino 9 @10% ×2; audino 10 @10%; audino 11 @10%; audino 11 @5% ×2; audino 11 @4% ×2; audino 11 @1% ×2 |
| setor sem nome (625) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (625) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (625) | surf-spots | White | — | — | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| setor sem nome (625) | surf-spots | Black | — | — | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |

### Dados: unova-route-4

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (627) | walk | White | — | 3% | sandile 15 @20%; darumaka 15 @20%; sandile 16 @10%; darumaka 16 @10%; scraggy 16 @10%; scraggy 17 @10%; sandile 17 @5%; darumaka 17 @5%; sandile 18 @4%; darumaka 18 @4%; sandile 18 @1%; darumaka 18 @1% |
| setor sem nome (627) | walk | Black | — | 3% | sandile 15 @20%; darumaka 15 @20%; sandile 16 @10%; darumaka 16 @10%; scraggy 16 @10%; scraggy 17 @10%; sandile 17 @5%; darumaka 17 @5%; sandile 18 @4%; darumaka 18 @4%; sandile 18 @1%; darumaka 18 @1% |
| setor sem nome (627) | super-rod | White | — | 50% | krabby 35–55 @40%; clamperl 35–55 @40%; krabby 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (627) | super-rod | Black | — | 50% | krabby 35–55 @40%; clamperl 35–55 @40%; krabby 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (627) | surf | White | — | 3% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (627) | surf | Black | — | 3% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (627) | super-rod-spots | White | — | — | relicanth 35–60 @40%; luvdisc 35–60 @40%; kingler 35–70 @15%; gorebyss 45–70 @4%; gorebyss 45–70 @1% |
| setor sem nome (627) | super-rod-spots | Black | — | — | relicanth 35–60 @40%; luvdisc 35–60 @40%; kingler 35–70 @15%; huntail 45–70 @4%; huntail 45–70 @1% |
| setor sem nome (627) | surf-spots | White | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |
| setor sem nome (627) | surf-spots | Black | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |

### Dados: unova-route-5

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (628) | walk | White | — | 8% | solosis 19 @20%; minccino 19 @20%; trubbish 19 @10%; trubbish 21 @10%; liepard 20 @10%; liepard 22 @10%; minccino 20 @5%; solosis 20 @5%; minccino 21 @4%; solosis 21 @4%; minccino 22 @1%; solosis 22 @1% |
| setor sem nome (628) | walk | Black | — | 8% | gothita 19 @20%; minccino 19 @20%; trubbish 19 @10%; trubbish 21 @10%; liepard 20 @10%; liepard 22 @10%; minccino 20 @5%; gothita 20 @5%; minccino 21 @4%; gothita 21 @4%; minccino 22 @1%; gothita 22 @1% |
| setor sem nome (628) | dark-grass | White | — | — | solosis 22 @20%; minccino 22 @20%; trubbish 22 @10%; trubbish 24 @10%; liepard 23 @10%; liepard 25 @10%; minccino 23 @5%; solosis 23 @5%; minccino 24 @4%; solosis 24 @4%; minccino 25 @1%; solosis 25 @1% |
| setor sem nome (628) | dark-grass | Black | — | — | gothita 22 @20%; minccino 22 @20%; trubbish 22 @10%; trubbish 24 @10%; liepard 23 @10%; liepard 25 @10%; minccino 23 @5%; gothita 23 @5%; minccino 24 @4%; gothita 24 @4%; minccino 25 @1%; gothita 25 @1% |
| setor sem nome (628) | grass-spots | White | — | — | audino 19 @20% ×2; emolga 20 @10%; audino 20 @10%; audino 21 @10%; audino 22 @10%; audino 22 @5% ×2; cinccino 22 @4%; audino 22 @4%; cinccino 22 @1%; audino 22 @1% |
| setor sem nome (628) | grass-spots | Black | — | — | audino 19 @20% ×2; emolga 20 @10%; audino 20 @10%; audino 21 @10%; audino 22 @10%; audino 22 @5% ×2; cinccino 22 @4%; audino 22 @4%; cinccino 22 @1%; audino 22 @1% |

### Dados: unova-route-6

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (629) | walk | White | — | — | deerling 22 @20%; karrablast 22 @20%; foongus 23 @10%; deerling 23 @10%; swadloon 23 @10%; deerling 24 @5%; karrablast 24 @5%; foongus 25 @4%; foongus 25 @1% |
| setor sem nome (629) | walk | White | season-autumn | — | tranquill 23 @10%; tranquill 25 @4%; tranquill 25 @1% |
| setor sem nome (629) | walk | White | season-spring | — | tranquill 23 @10%; tranquill 25 @4%; tranquill 25 @1% |
| setor sem nome (629) | walk | White | season-summer | — | tranquill 23 @10%; tranquill 25 @4%; tranquill 25 @1% |
| setor sem nome (629) | walk | White | season-winter | — | vanillite 23 @10%; vanillite 25 @4%; vanillite 25 @1% |
| setor sem nome (629) | walk | Black | — | — | deerling 22 @20%; karrablast 22 @20%; foongus 23 @10%; deerling 23 @10%; swadloon 23 @10%; deerling 24 @5%; karrablast 24 @5%; foongus 25 @4%; foongus 25 @1% |
| setor sem nome (629) | walk | Black | season-autumn | — | tranquill 23 @10%; tranquill 25 @4%; tranquill 25 @1% |
| setor sem nome (629) | walk | Black | season-spring | — | tranquill 23 @10%; tranquill 25 @4%; tranquill 25 @1% |
| setor sem nome (629) | walk | Black | season-summer | — | tranquill 23 @10%; tranquill 25 @4%; tranquill 25 @1% |
| setor sem nome (629) | walk | Black | season-winter | — | vanillite 23 @10%; vanillite 25 @4%; vanillite 25 @1% |
| setor sem nome (629) | super-rod | White | — | — | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| setor sem nome (629) | super-rod | Black | — | — | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| setor sem nome (629) | surf | White | — | — | basculin-blue-striped 10–25 @60%; basculin-blue-striped 10–25 @30%; basculin-blue-striped 10–25 @5%; basculin-blue-striped 10–25 @4%; basculin-blue-striped 10–25 @1% |
| setor sem nome (629) | surf | Black | — | — | basculin-red-striped 10–25 @60%; basculin-red-striped 10–25 @30%; basculin-red-striped 10–25 @5%; basculin-red-striped 10–25 @4%; basculin-red-striped 10–25 @1% |
| setor sem nome (629) | dark-grass | White | — | — | deerling 26 @20%; karrablast 26 @20%; foongus 27 @10%; deerling 27 @10%; swadloon 27 @10%; deerling 28 @5%; karrablast 28 @5%; foongus 29 @4%; foongus 29 @1% |
| setor sem nome (629) | dark-grass | White | season-autumn | — | tranquill 27 @10%; tranquill 29 @4%; tranquill 29 @1% |
| setor sem nome (629) | dark-grass | White | season-spring | — | tranquill 27 @10%; tranquill 29 @4%; tranquill 29 @1% |
| setor sem nome (629) | dark-grass | White | season-summer | — | tranquill 27 @10%; tranquill 29 @4%; tranquill 29 @1% |
| setor sem nome (629) | dark-grass | White | season-winter | — | vanillite 27 @10%; vanillite 29 @4%; vanillite 29 @1% |
| setor sem nome (629) | dark-grass | Black | — | — | deerling 26 @20%; karrablast 26 @20%; foongus 27 @10%; deerling 27 @10%; swadloon 27 @10%; deerling 28 @5%; karrablast 28 @5%; foongus 29 @4%; foongus 29 @1% |
| setor sem nome (629) | dark-grass | Black | season-autumn | — | tranquill 27 @10%; tranquill 29 @4%; tranquill 29 @1% |
| setor sem nome (629) | dark-grass | Black | season-spring | — | tranquill 27 @10%; tranquill 29 @4%; tranquill 29 @1% |
| setor sem nome (629) | dark-grass | Black | season-summer | — | tranquill 27 @10%; tranquill 29 @4%; tranquill 29 @1% |
| setor sem nome (629) | dark-grass | Black | season-winter | — | vanillite 27 @10%; vanillite 29 @4%; vanillite 29 @1% |
| setor sem nome (629) | grass-spots | White | — | — | audino 22 @20%; audino 23 @20%; emolga 23 @10%; emolga 25 @10%; audino 24 @10%; audino 25 @10%; audino 25 @5% ×2; leavanny 25 @4%; leavanny 25 @1% |
| setor sem nome (629) | grass-spots | White | season-autumn | — | unfezant 25 @4%; unfezant 25 @1% |
| setor sem nome (629) | grass-spots | White | season-spring | — | unfezant 25 @4%; unfezant 25 @1% |
| setor sem nome (629) | grass-spots | White | season-summer | — | unfezant 25 @4%; unfezant 25 @1% |
| setor sem nome (629) | grass-spots | White | season-winter | — | audino 25 @4%; audino 25 @1% |
| setor sem nome (629) | grass-spots | Black | — | — | audino 22 @20%; audino 23 @20%; emolga 23 @10%; emolga 25 @10%; audino 24 @10%; audino 25 @10%; audino 25 @5% ×2; leavanny 25 @4%; leavanny 25 @1% |
| setor sem nome (629) | grass-spots | Black | season-autumn | — | unfezant 25 @4%; unfezant 25 @1% |
| setor sem nome (629) | grass-spots | Black | season-spring | — | unfezant 25 @4%; unfezant 25 @1% |
| setor sem nome (629) | grass-spots | Black | season-summer | — | unfezant 25 @4%; unfezant 25 @1% |
| setor sem nome (629) | grass-spots | Black | season-winter | — | audino 25 @4%; audino 25 @1% |
| setor sem nome (629) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 35–70 @15%; politoed 45–70 @4%; politoed 45–70 @1% |
| setor sem nome (629) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 35–70 @15%; politoed 45–70 @4%; politoed 45–70 @1% |
| setor sem nome (629) | surf-spots | White | — | — | basculin-red-striped 10–30 @60%; basculin-red-striped 10–30 @30%; basculin-red-striped 10–30 @5%; basculin-red-striped 10–30 @4%; basculin-red-striped 10–30 @1% |
| setor sem nome (629) | surf-spots | Black | — | — | basculin-blue-striped 10–30 @60%; basculin-blue-striped 10–30 @30%; basculin-blue-striped 10–30 @5%; basculin-blue-striped 10–30 @4%; basculin-blue-striped 10–30 @1% |
| setor sem nome (629) | static | White | — | — | foongus 20 @100% ×2 |
| setor sem nome (629) | static | Black | — | — | foongus 20 @100% ×2 |

### Dados: unova-route-7

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (632) | walk | White | — | — | deerling 26 @20%; watchog 27 @10%; zebstrika 27 @10%; zebstrika 29 @10%; watchog 28 @5%; foongus 27 @5%; watchog 29 @4%; foongus 29 @4%; watchog 29 @1%; foongus 29 @1% |
| setor sem nome (632) | walk | White | season-autumn | — | tranquill 26 @20%; tranquill 28 @10% |
| setor sem nome (632) | walk | White | season-spring | — | tranquill 26 @20%; tranquill 28 @10% |
| setor sem nome (632) | walk | White | season-summer | — | tranquill 26 @20%; tranquill 28 @10% |
| setor sem nome (632) | walk | White | season-winter | — | cubchoo 26 @20%; cubchoo 28 @10% |
| setor sem nome (632) | walk | Black | — | — | deerling 26 @20%; watchog 27 @10%; zebstrika 27 @10%; zebstrika 29 @10%; watchog 28 @5%; foongus 27 @5%; watchog 29 @4%; foongus 29 @4%; watchog 29 @1%; foongus 29 @1% |
| setor sem nome (632) | walk | Black | season-autumn | — | tranquill 26 @20%; tranquill 28 @10% |
| setor sem nome (632) | walk | Black | season-spring | — | tranquill 26 @20%; tranquill 28 @10% |
| setor sem nome (632) | walk | Black | season-summer | — | tranquill 26 @20%; tranquill 28 @10% |
| setor sem nome (632) | walk | Black | season-winter | — | cubchoo 26 @20%; cubchoo 28 @10% |
| setor sem nome (632) | dark-grass | White | — | — | deerling 30 @20%; watchog 31 @10%; zebstrika 31 @10%; zebstrika 33 @10%; watchog 32 @5%; foongus 31 @5%; watchog 33 @4%; foongus 33 @4%; watchog 33 @1%; foongus 33 @1% |
| setor sem nome (632) | dark-grass | White | season-autumn | — | tranquill 30 @20%; tranquill 32 @10% |
| setor sem nome (632) | dark-grass | White | season-spring | — | tranquill 30 @20%; tranquill 32 @10% |
| setor sem nome (632) | dark-grass | White | season-summer | — | tranquill 30 @20%; tranquill 32 @10% |
| setor sem nome (632) | dark-grass | White | season-winter | — | cubchoo 30 @20%; cubchoo 32 @10% |
| setor sem nome (632) | dark-grass | Black | — | — | deerling 30 @20%; watchog 31 @10%; zebstrika 31 @10%; zebstrika 33 @10%; watchog 32 @5%; foongus 31 @5%; watchog 33 @4%; foongus 33 @4%; watchog 33 @1%; foongus 33 @1% |
| setor sem nome (632) | dark-grass | Black | season-autumn | — | tranquill 30 @20%; tranquill 32 @10% |
| setor sem nome (632) | dark-grass | Black | season-spring | — | tranquill 30 @20%; tranquill 32 @10% |
| setor sem nome (632) | dark-grass | Black | season-summer | — | tranquill 30 @20%; tranquill 32 @10% |
| setor sem nome (632) | dark-grass | Black | season-winter | — | cubchoo 30 @20%; cubchoo 32 @10% |
| setor sem nome (632) | grass-spots | White | — | — | audino 26 @20% ×2; emolga 27 @10%; audino 27 @10%; audino 28 @10%; audino 29 @10%; audino 29 @5% ×2; audino 29 @4%; audino 29 @1% |
| setor sem nome (632) | grass-spots | White | season-autumn | — | unfezant 29 @4%; unfezant 29 @1% |
| setor sem nome (632) | grass-spots | White | season-spring | — | unfezant 29 @4%; unfezant 29 @1% |
| setor sem nome (632) | grass-spots | White | season-summer | — | unfezant 29 @4%; unfezant 29 @1% |
| setor sem nome (632) | grass-spots | White | season-winter | — | audino 29 @4%; audino 29 @1% |
| setor sem nome (632) | grass-spots | Black | — | — | audino 26 @20% ×2; emolga 27 @10%; audino 27 @10%; audino 28 @10%; audino 29 @10%; audino 29 @5% ×2; audino 29 @4%; audino 29 @1% |
| setor sem nome (632) | grass-spots | Black | season-autumn | — | unfezant 29 @4%; unfezant 29 @1% |
| setor sem nome (632) | grass-spots | Black | season-spring | — | unfezant 29 @4%; unfezant 29 @1% |
| setor sem nome (632) | grass-spots | Black | season-summer | — | unfezant 29 @4%; unfezant 29 @1% |
| setor sem nome (632) | grass-spots | Black | season-winter | — | audino 29 @4%; audino 29 @1% |
| setor sem nome (632) | npc-trade | White | trade-boldore | — | emolga 30 @100% |
| setor sem nome (632) | npc-trade | Black | trade-boldore | — | emolga 30 @100% |

### Dados: unova-route-8

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (637) | walk | White | season-autumn | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (637) | walk | White | season-spring | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (637) | walk | White | season-summer | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (637) | walk | Black | season-autumn | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (637) | walk | Black | season-spring | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (637) | walk | Black | season-summer | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (637) | super-rod | White | — | — | barboach 35–55 @40%; stunfisk 35–55 @40%; barboach 35–55 @15%; barboach 35–55 @4%; barboach 35–55 @1% |
| setor sem nome (637) | super-rod | Black | — | — | barboach 35–55 @40%; stunfisk 35–55 @40%; barboach 35–55 @15%; barboach 35–55 @4%; barboach 35–55 @1% |
| setor sem nome (637) | surf | White | — | — | stunfisk 15–35 @60%; stunfisk 15–35 @30%; stunfisk 15–35 @5%; stunfisk 15–35 @4%; stunfisk 15–35 @1% |
| setor sem nome (637) | surf | Black | — | — | stunfisk 15–35 @60%; stunfisk 15–35 @30%; stunfisk 15–35 @5%; stunfisk 15–35 @4%; stunfisk 15–35 @1% |
| setor sem nome (637) | super-rod-spots | White | — | — | barboach 35–60 @40%; stunfisk 35–60 @40%; whiscash 35–70 @15%; whiscash 45–70 @4%; whiscash 45–70 @1% |
| setor sem nome (637) | super-rod-spots | Black | — | — | barboach 35–60 @40%; stunfisk 35–60 @40%; whiscash 35–70 @15%; whiscash 45–70 @4%; whiscash 45–70 @1% |
| setor sem nome (637) | surf-spots | White | — | — | stunfisk 15–40 @60%; stunfisk 15–40 @30%; stunfisk 15–40 @5%; seismitoad 15–40 @4%; seismitoad 15–40 @1% |
| setor sem nome (637) | surf-spots | Black | — | — | stunfisk 15–40 @60%; stunfisk 15–40 @30%; stunfisk 15–40 @5%; seismitoad 15–40 @4%; seismitoad 15–40 @1% |

### Dados: unova-route-9

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (639) | walk | White | — | 8% | duosion 31 @20%; minccino 32 @20%; garbodor 31 @10%; garbodor 33 @10%; pawniard 31 @10%; liepard 33 @10%; pawniard 32 @5%; duosion 32 @5%; pawniard 33 @4%; duosion 33 @4%; pawniard 34 @1%; duosion 34 @1% |
| setor sem nome (639) | walk | Black | — | 8% | gothorita 31 @20%; minccino 32 @20%; garbodor 31 @10%; garbodor 33 @10%; pawniard 31 @10%; liepard 33 @10%; pawniard 32 @5%; gothorita 32 @5%; pawniard 33 @4%; gothorita 33 @4%; pawniard 34 @1%; gothorita 34 @1% |
| setor sem nome (639) | dark-grass | White | — | — | duosion 36 @20%; minccino 37 @20%; garbodor 36 @10%; garbodor 38 @10%; pawniard 36 @10%; liepard 38 @10%; pawniard 37 @5%; duosion 37 @5%; pawniard 38 @4%; duosion 38 @4%; pawniard 39 @1%; duosion 39 @1% |
| setor sem nome (639) | dark-grass | Black | — | — | gothorita 36 @20%; minccino 37 @20%; garbodor 36 @10%; garbodor 38 @10%; pawniard 31 @10%; liepard 38 @10%; pawniard 37 @5%; gothorita 37 @5%; pawniard 38 @4%; gothorita 38 @4%; pawniard 39 @1%; gothorita 39 @1% |
| setor sem nome (639) | grass-spots | White | — | — | audino 31 @20% ×2; emolga 32 @10%; audino 32 @10%; audino 33 @10%; audino 34 @10%; audino 34 @5% ×2; cinccino 34 @4%; reuniclus 34 @4%; cinccino 34 @1%; reuniclus 34 @1% |
| setor sem nome (639) | grass-spots | Black | — | — | audino 31 @20% ×2; emolga 32 @10%; audino 32 @10%; audino 33 @10%; audino 34 @10%; audino 34 @5% ×2; cinccino 34 @4%; gothitelle 34 @4%; cinccino 34 @1%; gothitelle 34 @1% |

### Dados: unova-route-10

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (643) | walk | White | — | 8% | herdier 33 @20%; rufflet 34 @20%; herdier 34 @10%; rufflet 36 @10%; bouffalant 34 @10%; bouffalant 35 @10%; foongus 34 @5%; throh 33 @5%; foongus 34 @4%; throh 36 @4%; foongus 35 @1%; throh 36 @1% |
| setor sem nome (643) | walk | Black | — | 8% | herdier 33 @20%; vullaby 34 @20%; herdier 34 @10%; vullaby 36 @10%; bouffalant 34 @10%; bouffalant 35 @10%; foongus 34 @5%; sawk 33 @5%; foongus 34 @4%; sawk 36 @4%; foongus 35 @1%; sawk 36 @1% |
| setor sem nome (643) | dark-grass | White | — | — | herdier 38 @20%; rufflet 39 @20%; herdier 39 @10%; rufflet 41 @10%; bouffalant 39 @10%; bouffalant 40 @10%; amoonguss 39 @5%; throh 38 @5%; amoonguss 39 @4%; throh 41 @4%; amoonguss 40 @1%; throh 41 @1% |
| setor sem nome (643) | dark-grass | Black | — | — | herdier 38 @20%; vullaby 39 @20%; herdier 39 @10%; vullaby 41 @10%; bouffalant 39 @10%; bouffalant 40 @10%; amoonguss 39 @5%; sawk 38 @5%; amoonguss 39 @4%; sawk 41 @4%; amoonguss 40 @1%; sawk 41 @1% |
| setor sem nome (643) | grass-spots | White | — | — | audino 33 @20% ×2; emolga 34 @10%; audino 34 @10%; audino 35 @10%; audino 36 @10%; audino 36 @5% ×2; stoutland 36 @4%; sawk 36 @4%; stoutland 36 @1%; sawk 36 @1% |
| setor sem nome (643) | grass-spots | Black | — | — | audino 33 @20% ×2; emolga 34 @10%; audino 34 @10%; audino 35 @10%; audino 36 @10%; audino 36 @5% ×2; stoutland 36 @4%; throh 36 @4%; stoutland 36 @1%; throh 36 @1% |
| setor sem nome (643) | static | White | — | — | foongus 30 @100% ×2; amoonguss 40 @100% ×2 |
| setor sem nome (643) | static | Black | — | — | foongus 30 @100% ×2; amoonguss 40 @100% ×2 |
| victory-road-gate (644) | walk | White | — | 8% | herdier 33 @20%; rufflet 34 @20%; herdier 34 @10%; rufflet 36 @10%; bouffalant 34 @10%; bouffalant 35 @10%; foongus 33 @5%; throh 33 @5%; foongus 34 @4%; throh 36 @4%; foongus 35 @1%; throh 36 @1% |
| victory-road-gate (644) | walk | Black | — | 8% | herdier 33 @20%; vullaby 34 @20%; herdier 34 @10%; vullaby 36 @10%; bouffalant 34 @10%; bouffalant 35 @10%; foongus 33 @5%; sawk 33 @5%; foongus 34 @4%; sawk 36 @4%; foongus 35 @1%; sawk 36 @1% |
| victory-road-gate (644) | dark-grass | White | — | — | herdier 38 @20%; rufflet 39 @20%; herdier 39 @10%; rufflet 41 @10%; bouffalant 39 @10%; bouffalant 40 @10%; amoonguss 38 @5%; throh 38 @5%; amoonguss 39 @4%; throh 41 @4%; amoonguss 40 @1%; throh 41 @1% |
| victory-road-gate (644) | dark-grass | Black | — | — | herdier 38 @20%; vullaby 39 @20%; herdier 39 @10%; vullaby 41 @10%; bouffalant 39 @10%; bouffalant 40 @10%; amoonguss 38 @5%; sawk 38 @5%; amoonguss 39 @4%; sawk 41 @4%; amoonguss 40 @1%; sawk 41 @1% |
| victory-road-gate (644) | grass-spots | White | — | — | audino 33 @20% ×2; emolga 34 @10%; audino 34 @10%; audino 35 @10%; audino 36 @10%; audino 36 @5% ×2; stoutland 36 @4%; sawk 36 @4%; stoutland 36 @1%; sawk 36 @1% |
| victory-road-gate (644) | grass-spots | Black | — | — | audino 33 @20% ×2; emolga 34 @10%; audino 34 @10%; audino 35 @10%; audino 36 @10%; audino 36 @5% ×2; stoutland 36 @4%; throh 36 @4%; stoutland 36 @1%; throh 36 @1% |

### Dados: unova-route-11

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (645) | walk | White | — | 8% | rufflet 48 @20%; golduck 47 @20%; gligar 47 @10%; amoonguss 48 @10%; zangoose 48 @10%; seviper 48 @10%; karrablast 49 @5%; pawniard 50 @5%; gligar 50 @4%; rufflet 50 @4%; gligar 50 @1%; rufflet 50 @1% |
| setor sem nome (645) | walk | Black | — | 8% | vullaby 48 @20%; golduck 47 @20%; gligar 47 @10%; amoonguss 48 @10%; zangoose 48 @10%; seviper 48 @10%; karrablast 49 @5%; pawniard 50 @5%; gligar 50 @4%; vullaby 50 @4%; gligar 50 @1%; vullaby 50 @1% |
| setor sem nome (645) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (645) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (645) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; buizel 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| setor sem nome (645) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; buizel 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| setor sem nome (645) | dark-grass | White | — | — | braviary 58 @20%; golduck 57 @20%; gligar 57 @10%; amoonguss 58 @10%; zangoose 58 @10%; seviper 58 @10%; karrablast 59 @5%; bisharp 60 @5%; gligar 60 @4%; braviary 60 @4%; gligar 60 @1%; braviary 60 @1% |
| setor sem nome (645) | dark-grass | Black | — | — | mandibuzz 58 @20%; golduck 57 @20%; gligar 57 @10%; amoonguss 58 @10%; zangoose 58 @10%; seviper 58 @10%; karrablast 59 @5%; bisharp 60 @5%; gligar 60 @4%; mandibuzz 60 @4%; gligar 60 @1%; mandibuzz 60 @1% |
| setor sem nome (645) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; gliscor 50 @4%; audino 50 @4%; gliscor 50 @1%; audino 50 @1% |
| setor sem nome (645) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; gliscor 50 @4%; audino 50 @4%; gliscor 50 @1%; audino 50 @1% |
| setor sem nome (645) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (645) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (645) | surf-spots | White | — | — | buizel 25–60 @60%; basculin-red-striped 25–60 @30%; floatzel 35–70 @5%; floatzel 35–70 @4%; floatzel 35–70 @1% |
| setor sem nome (645) | surf-spots | Black | — | — | buizel 25–60 @60%; basculin-blue-striped 25–60 @30%; floatzel 35–70 @5%; floatzel 35–70 @4%; floatzel 35–70 @1% |

### Dados: unova-route-12

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (646) | walk | White | — | 8% | combee 47 @20%; sunkern 47 @20%; rapidash 49 @10%; tranquill 48 @10%; cherrim 48 @10%; metapod 48 @10%; heracross 50 @5%; pinsir 50 @5%; dunsparce 48 @4%; tranquill 50 @4%; dunsparce 48 @1%; tranquill 50 @1% |
| setor sem nome (646) | walk | Black | — | 8% | combee 47 @20%; sunkern 47 @20%; rapidash 49 @10%; tranquill 48 @10%; cherrim 48 @10%; kakuna 48 @10%; heracross 50 @5%; pinsir 50 @5%; dunsparce 48 @4%; tranquill 50 @4%; dunsparce 48 @1%; tranquill 50 @1% |
| setor sem nome (646) | dark-grass | White | — | — | combee 57 @20%; sunkern 57 @20%; rapidash 59 @10%; tranquill 58 @10%; cherrim 58 @10%; metapod 59 @10%; heracross 60 @5%; pinsir 60 @5%; dunsparce 59 @4%; tranquill 60 @4%; dunsparce 59 @1%; tranquill 60 @1% |
| setor sem nome (646) | dark-grass | Black | — | — | combee 57 @20%; sunkern 57 @20%; rapidash 59 @10%; tranquill 58 @10%; cherrim 58 @10%; kakuna 59 @10%; heracross 60 @5%; pinsir 60 @5%; dunsparce 59 @4%; tranquill 60 @4%; dunsparce 59 @1%; tranquill 60 @1% |
| setor sem nome (646) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; unfezant 50 @5%; butterfree 50 @5%; vespiquen 50 @4%; sunflora 50 @4%; vespiquen 50 @1%; sunflora 50 @1% |
| setor sem nome (646) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; unfezant 50 @5%; beedrill 50 @5%; vespiquen 50 @4%; sunflora 50 @4%; vespiquen 50 @1%; sunflora 50 @1% |

### Dados: unova-route-13

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (647) | walk | White | — | 8% | tangela 47 @20%; swellow 47 @20%; golbat 48 @10%; lunatone 48 @10%; solrock 48 @10%; drifblim 49 @10%; absol 48 @5%; absol 50 @5%; tangela 49 @4%; golbat 50 @4%; tangela 49 @1%; golbat 50 @1% |
| setor sem nome (647) | walk | Black | — | 8% | tangela 47 @20%; swellow 47 @20%; golbat 48 @10%; lunatone 48 @10%; solrock 48 @10%; drifblim 49 @10%; absol 48 @5%; absol 50 @5%; tangela 49 @4%; golbat 50 @4%; tangela 49 @1%; golbat 50 @1% |
| setor sem nome (647) | super-rod | White | — | 50% | krabby 35–55 @40%; shellder 35–55 @40%; krabby 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (647) | super-rod | Black | — | 50% | krabby 35–55 @40%; shellder 35–55 @40%; krabby 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (647) | surf | White | — | 3% | wingull 25–55 @60%; staryu 25–55 @30%; pelipper 25–55 @5%; pelipper 25–55 @4%; pelipper 25–55 @1% |
| setor sem nome (647) | surf | Black | — | 3% | wingull 25–55 @60%; staryu 25–55 @30%; pelipper 25–55 @5%; pelipper 25–55 @4%; pelipper 25–55 @1% |
| setor sem nome (647) | dark-grass | White | — | — | tangela 57 @20%; swellow 57 @20%; golbat 58 @10%; lunatone 58 @10%; solrock 58 @10%; drifblim 59 @10%; absol 58 @5%; absol 60 @5%; tangela 59 @4%; golbat 60 @4%; tangela 59 @1%; golbat 60 @1% |
| setor sem nome (647) | dark-grass | Black | — | — | tangela 57 @20%; swellow 57 @20%; golbat 58 @10%; lunatone 58 @10%; solrock 58 @10%; drifblim 59 @10%; absol 58 @5%; absol 60 @5%; tangela 59 @4%; golbat 60 @4%; tangela 59 @1%; golbat 60 @1% |
| setor sem nome (647) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; crobat 50 @4%; tangrowth 50 @4%; crobat 50 @1%; tangrowth 50 @1% |
| setor sem nome (647) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; crobat 50 @4%; tangrowth 50 @4%; crobat 50 @1%; tangrowth 50 @1% |
| setor sem nome (647) | super-rod-spots | White | — | — | shellder 35–60 @40%; luvdisc 35–60 @40%; kingler 35–70 @15%; cloyster 45–70 @4%; cloyster 45–70 @1% |
| setor sem nome (647) | super-rod-spots | Black | — | — | shellder 35–60 @40%; luvdisc 35–60 @40%; kingler 35–70 @15%; cloyster 45–70 @4%; cloyster 45–70 @1% |
| setor sem nome (647) | surf-spots | White | — | — | staryu 25–60 @60%; corsola 25–60 @30%; starmie 35–70 @5%; starmie 35–70 @4%; starmie 35–70 @1% |
| setor sem nome (647) | surf-spots | Black | — | — | staryu 25–60 @60%; corsola 25–60 @30%; starmie 35–70 @5%; starmie 35–70 @4%; starmie 35–70 @1% |

### Dados: unova-route-14

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (648) | walk | White | — | 8% | golduck 47 @20%; jigglypuff 48 @20%; tropius 48 @10%; mienfoo 49 @10%; altaria 49 @10%; drifblim 49 @10%; shuckle 49 @5%; beheeyem 48 @5%; tropius 50 @4%; beheeyem 50 @4%; tropius 50 @1%; beheeyem 50 @1% |
| setor sem nome (648) | walk | Black | — | 8% | golduck 47 @20%; jigglypuff 48 @20%; tropius 48 @10%; mienfoo 49 @10%; altaria 49 @10%; drifblim 49 @10%; shuckle 49 @5%; beheeyem 48 @5%; tropius 50 @4%; beheeyem 50 @4%; tropius 50 @1%; beheeyem 50 @1% |
| setor sem nome (648) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (648) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (648) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; buizel 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| setor sem nome (648) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; buizel 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| setor sem nome (648) | dark-grass | White | — | — | golduck 57 @20%; jigglypuff 58 @20%; tropius 58 @10%; mienshao 59 @10%; altaria 59 @10%; drifblim 59 @10%; shuckle 59 @5%; beheeyem 58 @5%; tropius 60 @4%; beheeyem 60 @4%; tropius 60 @1%; beheeyem 60 @1% |
| setor sem nome (648) | dark-grass | Black | — | — | golduck 57 @20%; jigglypuff 58 @20%; tropius 58 @10%; mienshao 59 @10%; altaria 59 @10%; drifblim 59 @10%; shuckle 59 @5%; beheeyem 58 @5%; tropius 60 @4%; beheeyem 60 @4%; tropius 60 @1%; beheeyem 60 @1% |
| setor sem nome (648) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; wigglytuff 50 @4%; audino 50 @4%; wigglytuff 50 @1%; audino 50 @1% |
| setor sem nome (648) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; wigglytuff 50 @4%; audino 50 @4%; wigglytuff 50 @1%; audino 50 @1% |
| setor sem nome (648) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (648) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (648) | surf-spots | White | — | — | buizel 25–60 @60%; basculin-red-striped 25–60 @30%; floatzel 35–70 @5%; floatzel 35–70 @4%; floatzel 35–70 @1% |
| setor sem nome (648) | surf-spots | Black | — | — | buizel 25–60 @60%; basculin-blue-striped 25–60 @30%; floatzel 35–70 @5%; floatzel 35–70 @4%; floatzel 35–70 @1% |

### Dados: unova-route-15

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (650) | walk | White | — | 8% | marowak 47 @20%; fearow 48 @20%; gligar 47 @10%; kangaskhan 49 @10%; fearow 50 @10%; throh 48 @10%; pupitar 48 @5%; throh 49 @5%; pupitar 50 @4%; gligar 49 @4%; pupitar 50 @1%; gligar 49 @1% |
| setor sem nome (650) | walk | Black | — | 8% | marowak 47 @20%; fearow 48 @20%; gligar 47 @10%; kangaskhan 49 @10%; fearow 50 @10%; sawk 48 @10%; pupitar 48 @5%; sawk 49 @5%; pupitar 50 @4%; gligar 49 @4%; pupitar 50 @1%; gligar 49 @1% |
| setor sem nome (650) | dark-grass | White | — | — | marowak 57 @20%; fearow 58 @20%; gligar 57 @10%; kangaskhan 59 @10%; fearow 60 @10%; throh 58 @10%; pupitar 58 @5%; throh 59 @5%; watchog 60 @4%; pupitar 59 @4%; watchog 60 @1%; pupitar 59 @1% |
| setor sem nome (650) | dark-grass | Black | — | — | marowak 57 @20%; fearow 58 @20%; gligar 57 @10%; kangaskhan 59 @10%; fearow 60 @10%; sawk 58 @10%; pupitar 58 @5%; sawk 59 @5%; watchog 60 @4%; pupitar 59 @4%; watchog 60 @1%; pupitar 59 @1% |
| setor sem nome (650) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5%; sawk 50 @5%; gliscor 50 @4%; tyranitar 50 @4%; gliscor 50 @1%; tyranitar 50 @1% |
| setor sem nome (650) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5%; throh 50 @5%; gliscor 50 @4%; tyranitar 50 @4%; gliscor 50 @1%; tyranitar 50 @1% |
| setor sem nome (650) | npc-trade | White | trade-ditto | — | rotom 60 @100% |
| setor sem nome (650) | npc-trade | Black | trade-ditto | — | rotom 60 @100% |

### Dados: unova-route-16

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (651) | walk | White | — | 8% | solosis 19 @20%; minccino 19 @20%; trubbish 19 @10%; trubbish 21 @10%; liepard 20 @10%; liepard 22 @10%; minccino 20 @5%; solosis 20 @5%; minccino 21 @4%; solosis 21 @4%; minccino 22 @1%; solosis 22 @1% |
| setor sem nome (651) | walk | Black | — | 8% | gothita 19 @20%; minccino 19 @20%; trubbish 19 @10%; trubbish 21 @10%; liepard 20 @10%; liepard 22 @10%; minccino 20 @5%; gothita 20 @5%; minccino 21 @4%; gothita 21 @4%; minccino 22 @1%; gothita 22 @1% |
| setor sem nome (651) | dark-grass | White | — | — | solosis 22 @20%; minccino 22 @20%; trubbish 22 @10%; trubbish 24 @10%; liepard 23 @10%; liepard 25 @10%; minccino 23 @5%; solosis 23 @5%; minccino 24 @4%; solosis 24 @4%; minccino 25 @1%; solosis 25 @1% |
| setor sem nome (651) | dark-grass | Black | — | — | gothita 22 @20%; minccino 22 @20%; trubbish 22 @10%; trubbish 24 @10%; liepard 23 @10%; liepard 25 @10%; minccino 23 @5%; gothita 23 @5%; minccino 24 @4%; gothita 24 @4%; minccino 25 @1%; gothita 25 @1% |
| setor sem nome (651) | grass-spots | White | — | — | audino 19 @20% ×2; emolga 20 @10%; audino 20 @10%; audino 21 @10%; audino 22 @10%; audino 22 @5% ×2; cinccino 22 @4%; audino 22 @4%; cinccino 22 @1%; audino 22 @1% |
| setor sem nome (651) | grass-spots | Black | — | — | audino 19 @20% ×2; emolga 20 @10%; audino 20 @10%; audino 21 @10%; audino 22 @10%; audino 22 @5% ×2; cinccino 22 @4%; audino 22 @4%; cinccino 22 @1%; audino 22 @1% |

### Dados: unova-route-17

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (655) | super-rod | White | — | 80% | finneon 35–55 @40%; horsea 35–55 @40%; horsea 35–55 @15%; finneon 35–55 @4%; finneon 35–55 @1% |
| setor sem nome (655) | super-rod | Black | — | 80% | finneon 35–55 @40%; horsea 35–55 @40%; horsea 35–55 @15%; finneon 35–55 @4%; finneon 35–55 @1% |
| setor sem nome (655) | surf | White | — | 5% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (655) | surf | Black | — | 5% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (655) | super-rod-spots | White | — | — | seadra 35–60 @40%; qwilfish 35–60 @40%; lumineon 35–70 @15%; kingdra 45–70 @4%; kingdra 45–70 @1% |
| setor sem nome (655) | super-rod-spots | Black | — | — | seadra 35–60 @40%; qwilfish 35–60 @40%; lumineon 35–70 @15%; kingdra 45–70 @4%; kingdra 45–70 @1% |
| setor sem nome (655) | surf-spots | White | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |
| setor sem nome (655) | surf-spots | Black | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |

### Dados: unova-route-18

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (653) | walk | White | — | 8% | scraggy 28 @20%; dwebble 30 @20%; watchog 28 @10%; dwebble 31 @10%; scraggy 29 @10%; watchog 30 @10%; scraggy 30 @5%; throh 29 @5%; scraggy 31 @4%; throh 31 @4%; scraggy 31 @1%; throh 31 @1% |
| setor sem nome (653) | walk | Black | — | 8% | scraggy 28 @20%; dwebble 30 @20%; watchog 28 @10%; dwebble 31 @10%; scraggy 29 @10%; watchog 30 @10%; scraggy 30 @5%; sawk 29 @5%; scraggy 31 @4%; sawk 31 @4%; scraggy 31 @1%; sawk 31 @1% |
| setor sem nome (653) | super-rod | White | — | 50% | finneon 35–55 @40%; horsea 35–55 @40%; horsea 35–55 @15%; finneon 35–55 @4%; chinchou 35–55 @1% |
| setor sem nome (653) | super-rod | Black | — | 50% | finneon 35–55 @40%; horsea 35–55 @40%; horsea 35–55 @15%; finneon 35–55 @4%; chinchou 35–55 @1% |
| setor sem nome (653) | surf | White | — | 3% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (653) | surf | Black | — | 3% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (653) | dark-grass | White | — | — | scraggy 32 @20%; crustle 34 @20%; watchog 32 @10%; crustle 35 @10%; scraggy 33 @10%; watchog 34 @10%; scraggy 34 @5%; throh 33 @5%; scraggy 35 @4%; throh 35 @4%; scraggy 35 @1%; throh 35 @1% |
| setor sem nome (653) | dark-grass | Black | — | — | scraggy 32 @20%; crustle 34 @20%; watchog 32 @10%; crustle 35 @10%; scraggy 33 @10%; watchog 34 @10%; scraggy 34 @5%; sawk 33 @5%; scraggy 35 @4%; sawk 35 @4%; scraggy 35 @1%; sawk 35 @1% |
| setor sem nome (653) | grass-spots | White | — | — | audino 28 @20% ×2; audino 29 @10% ×2; audino 30 @10%; audino 31 @10%; audino 31 @5% ×2; audino 31 @4%; sawk 31 @4%; audino 31 @1%; sawk 31 @1% |
| setor sem nome (653) | grass-spots | Black | — | — | audino 28 @20% ×2; audino 29 @10% ×2; audino 30 @10%; audino 31 @10%; audino 31 @5% ×2; audino 31 @4%; throh 31 @4%; audino 31 @1%; throh 31 @1% |
| setor sem nome (653) | super-rod-spots | White | — | — | seadra 35–60 @40%; qwilfish 35–60 @40%; lumineon 35–70 @15%; kingdra 45–70 @4%; kingdra 45–70 @1% |
| setor sem nome (653) | super-rod-spots | Black | — | — | seadra 35–60 @40%; qwilfish 35–60 @40%; lumineon 35–70 @15%; kingdra 45–70 @4%; kingdra 45–70 @1% |
| setor sem nome (653) | surf-spots | White | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |
| setor sem nome (653) | surf-spots | Black | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |
| setor sem nome (653) | gift-egg | White | — | — | larvesta 1 @100% |
| setor sem nome (653) | gift-egg | Black | — | — | larvesta 1 @100% |

### Dados: abundant-shrine

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (649) | walk | White | — | 8% | vulpix 47 @20%; chimecho 47 @20%; petilil 48 @10%; chimecho 49 @10%; stantler 48 @10%; noctowl 48 @10%; misdreavus 48 @5%; bronzong 48 @5%; noctowl 50 @4%; bronzong 50 @4%; noctowl 50 @1%; bronzong 50 @1% |
| setor sem nome (649) | walk | Black | — | 8% | vulpix 47 @20%; chimecho 47 @20%; cottonee 48 @10%; chimecho 49 @10%; stantler 48 @10%; noctowl 48 @10%; murkrow 48 @5%; bronzong 48 @5%; noctowl 50 @4%; bronzong 50 @4%; noctowl 50 @1%; bronzong 50 @1% |
| setor sem nome (649) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (649) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (649) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; slowpoke 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| setor sem nome (649) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; slowpoke 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| setor sem nome (649) | dark-grass | White | — | — | vulpix 57 @20%; chimecho 57 @20%; petilil 58 @10%; chimecho 59 @10%; stantler 58 @10%; noctowl 58 @10%; misdreavus 58 @5%; bronzong 58 @5%; noctowl 60 @4%; bronzong 60 @4%; noctowl 60 @1%; bronzong 60 @1% |
| setor sem nome (649) | dark-grass | Black | — | — | vulpix 57 @20%; chimecho 57 @20%; cottonee 58 @10%; chimecho 59 @10%; stantler 58 @10%; noctowl 58 @10%; murkrow 58 @5%; bronzong 58 @5%; noctowl 60 @4%; bronzong 60 @4%; noctowl 60 @1%; bronzong 60 @1% |
| setor sem nome (649) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; mismagius 50 @5%; lilligant 50 @5%; audino 50 @4%; ninetales 50 @4%; audino 50 @1%; ninetales 50 @1% |
| setor sem nome (649) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; honchkrow 50 @5%; whimsicott 50 @5%; audino 50 @4%; ninetales 50 @4%; audino 50 @1%; ninetales 50 @1% |
| setor sem nome (649) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (649) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (649) | surf-spots | White | — | — | slowpoke 25–60 @60%; basculin-red-striped 25–60 @30%; slowbro 35–70 @5%; slowking 35–70 @4%; slowking 35–70 @1% |
| setor sem nome (649) | surf-spots | Black | — | — | slowpoke 25–60 @60%; basculin-blue-striped 25–60 @30%; slowbro 35–70 @5%; slowking 35–70 @4%; slowking 35–70 @1% |
| setor sem nome (649) | static | White | — | — | landorus-incarnate 70 @100% |
| setor sem nome (649) | static | Black | special-encounter-couldnt-capture-before | — | landorus-incarnate 70 @100% |

### Dados: castelia-city

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| game-freak-hq-1f (775) | gift | White | — | — | zorua 10 @100% |
| game-freak-hq-1f (775) | gift | Black | — | — | zorua 10 @100% |

### Dados: celestial-tower

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| 2f (633) | walk | White | — | 3% | litwick 26 @20% ×2; litwick 27 @10% ×2; litwick 28 @10% ×2; litwick 28 @5% ×2; litwick 29 @4% ×2; litwick 29 @1% ×2 |
| 2f (633) | walk | Black | — | 3% | litwick 26 @20% ×2; litwick 27 @10% ×2; litwick 28 @10% ×2; litwick 28 @5% ×2; litwick 29 @4% ×2; litwick 29 @1% ×2 |
| 3f (634) | walk | White | — | 3% | litwick 26 @20% ×2; litwick 27 @10% ×2; litwick 28 @10%; elgyem 26 @10%; litwick 28 @5% ×2; litwick 29 @4%; elgyem 27 @4%; litwick 29 @1%; elgyem 28 @1% |
| 3f (634) | walk | Black | — | 3% | litwick 26 @20% ×2; litwick 27 @10% ×2; litwick 28 @10%; elgyem 26 @10%; litwick 28 @5% ×2; litwick 29 @4%; elgyem 27 @4%; litwick 29 @1%; elgyem 28 @1% |
| 4f (635) | walk | White | — | 3% | litwick 26 @20%; litwick 27 @20%; litwick 26 @10%; elgyem 26 @10%; litwick 28 @10%; elgyem 27 @10%; litwick 28 @5%; elgyem 28 @5%; litwick 29 @4%; elgyem 29 @4%; litwick 29 @1%; elgyem 29 @1% |
| 4f (635) | walk | Black | — | 3% | litwick 26 @20%; litwick 27 @20%; litwick 26 @10%; elgyem 26 @10%; litwick 28 @10%; elgyem 27 @10%; litwick 28 @5%; elgyem 28 @5%; litwick 29 @4%; elgyem 29 @4%; litwick 29 @1%; elgyem 29 @1% |
| 5f (636) | walk | White | — | 3% | litwick 26 @20%; elgyem 26 @20%; litwick 27 @10%; elgyem 27 @10%; litwick 28 @10%; elgyem 28 @10%; litwick 28 @5%; elgyem 28 @5%; litwick 29 @4%; elgyem 29 @4%; litwick 29 @1%; elgyem 29 @1% |
| 5f (636) | walk | Black | — | 3% | litwick 26 @20%; elgyem 26 @20%; litwick 27 @10%; elgyem 27 @10%; litwick 28 @10%; elgyem 28 @10%; litwick 28 @5%; elgyem 28 @5%; litwick 29 @4%; elgyem 29 @4%; litwick 29 @1%; elgyem 29 @1% |

### Dados: challengers-cave

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| 1f (640) | walk | White | — | 3% | boldore 48 @20%; woobat 47 @20%; graveler 47 @10%; graveler 49 @10%; sableye 49 @10%; lickitung 49 @10%; mawile 49 @5%; lickitung 50 @5%; mawile 49 @4%; lickitung 50 @4%; mawile 49 @1%; lickitung 49 @1% |
| 1f (640) | walk | Black | — | 3% | boldore 48 @20%; woobat 47 @20%; graveler 47 @10%; graveler 49 @10%; sableye 49 @10%; lickitung 49 @10%; mawile 49 @5%; lickitung 50 @5%; mawile 49 @4%; lickitung 50 @4%; mawile 49 @1%; lickitung 49 @1% |
| 1f (640) | cave-spots | White | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| 1f (640) | cave-spots | Black | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| b1f (641) | walk | White | — | 3% | boldore 48 @20%; woobat 47 @20%; graveler 47 @10%; graveler 49 @10%; sableye 49 @10%; lickitung 49 @10%; mawile 49 @5%; lickitung 50 @5%; mawile 49 @4%; riolu 50 @4%; mawile 49 @1%; riolu 49 @1% |
| b1f (641) | walk | Black | — | 3% | boldore 48 @20%; woobat 47 @20%; graveler 47 @10%; graveler 49 @10%; sableye 49 @10%; lickitung 49 @10%; mawile 49 @5%; lickitung 50 @5%; mawile 49 @4%; riolu 50 @4%; mawile 49 @1%; riolu 49 @1% |
| b1f (641) | cave-spots | White | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| b1f (641) | cave-spots | Black | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| b2f (642) | walk | White | — | 3% | boldore 48 @20%; woobat 47 @20%; graveler 47 @10%; graveler 49 @10%; sableye 49 @10%; lickitung 49 @10%; mawile 49 @5%; riolu 50 @5%; mawile 49 @4%; riolu 50 @4%; mawile 49 @1%; riolu 49 @1% |
| b2f (642) | walk | Black | — | 3% | boldore 48 @20%; woobat 47 @20%; graveler 47 @10%; graveler 49 @10%; sableye 49 @10%; lickitung 49 @10%; mawile 49 @5%; riolu 50 @5%; mawile 49 @4%; riolu 50 @4%; mawile 49 @1%; riolu 49 @1% |
| b2f (642) | super-rod | White | — | 50% | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| b2f (642) | super-rod | Black | — | 50% | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| b2f (642) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; basculin-blue-striped 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| b2f (642) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; basculin-red-striped 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| b2f (642) | cave-spots | White | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| b2f (642) | cave-spots | Black | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| b2f (642) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| b2f (642) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| b2f (642) | surf-spots | White | — | — | basculin-red-striped 25–70 @60%; basculin-red-striped 25–70 @30%; basculin-red-striped 25–70 @5%; basculin-red-striped 25–70 @4%; basculin-red-striped 25–70 @1% |
| b2f (642) | surf-spots | Black | — | — | basculin-blue-striped 25–70 @60%; basculin-blue-striped 25–70 @30%; basculin-blue-striped 25–70 @5%; basculin-blue-striped 25–70 @4%; basculin-blue-striped 25–70 @1% |

### Dados: chargestone-cave

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| 1f (590) | walk | White | — | 3% | joltik 24 @20%; klink 25 @20%; joltik 25 @10%; boldore 24 @10%; ferroseed 24 @10%; ferroseed 25 @10%; joltik 26 @5%; klink 26 @5%; joltik 27 @4%; klink 27 @4%; tynamo 27 @1% ×2 |
| 1f (590) | walk | Black | — | 3% | joltik 24 @20%; klink 25 @20%; joltik 25 @10%; boldore 24 @10%; ferroseed 24 @10%; ferroseed 25 @10%; joltik 26 @5%; klink 26 @5%; joltik 27 @4%; klink 27 @4%; tynamo 27 @1% ×2 |
| 1f (590) | cave-spots | White | — | — | drilbur 24 @20% ×2; drilbur 25 @10% ×2; drilbur 26 @10% ×2; drilbur 27 @5% ×2; drilbur 27 @4% ×2; drilbur 27 @1% ×2 |
| 1f (590) | cave-spots | Black | — | — | drilbur 24 @20% ×2; drilbur 25 @10% ×2; drilbur 26 @10% ×2; drilbur 27 @5% ×2; drilbur 27 @4% ×2; drilbur 27 @1% ×2 |
| b1f (591) | walk | White | — | 3% | joltik 24 @20%; klink 25 @20%; joltik 25 @10%; boldore 24 @10%; ferroseed 25 @10%; ferroseed 26 @10%; joltik 26 @5%; klink 26 @5%; joltik 27 @4%; klink 27 @4%; tynamo 27 @1% ×2 |
| b1f (591) | walk | Black | — | 3% | joltik 24 @20%; klink 25 @20%; joltik 25 @10%; boldore 24 @10%; ferroseed 25 @10%; ferroseed 26 @10%; joltik 26 @5%; klink 26 @5%; joltik 27 @4%; klink 27 @4%; tynamo 27 @1% ×2 |
| b1f (591) | cave-spots | White | — | — | drilbur 24 @20% ×2; drilbur 25 @10% ×2; drilbur 26 @10% ×2; drilbur 27 @5% ×2; drilbur 27 @4% ×2; drilbur 27 @1% ×2 |
| b1f (591) | cave-spots | Black | — | — | drilbur 24 @20% ×2; drilbur 25 @10% ×2; drilbur 26 @10% ×2; drilbur 27 @5% ×2; drilbur 27 @4% ×2; drilbur 27 @1% ×2 |
| b2f (592) | walk | White | — | 3% | joltik 24 @20%; klink 25 @20%; joltik 25 @10%; boldore 24 @10%; ferroseed 26 @10%; ferroseed 27 @10%; joltik 26 @5%; klink 26 @5%; tynamo 27 @4% ×2; joltik 27 @1%; klink 27 @1% |
| b2f (592) | walk | Black | — | 3% | joltik 24 @20%; klink 25 @20%; joltik 25 @10%; boldore 24 @10%; ferroseed 26 @10%; ferroseed 27 @10%; joltik 26 @5%; klink 26 @5%; tynamo 27 @4% ×2; joltik 27 @1%; klink 27 @1% |
| b2f (592) | cave-spots | White | — | — | drilbur 24 @20% ×2; drilbur 25 @10% ×2; drilbur 26 @10% ×2; drilbur 27 @5% ×2; drilbur 27 @4% ×2; drilbur 27 @1% ×2 |
| b2f (592) | cave-spots | Black | — | — | drilbur 24 @20% ×2; drilbur 25 @10% ×2; drilbur 26 @10% ×2; drilbur 27 @5% ×2; drilbur 27 @4% ×2; drilbur 27 @1% ×2 |

### Dados: cold-storage

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (589) | walk | White | — | 8% | herdier 21 @20%; minccino 20 @20%; herdier 22 @10%; timburr 21 @10%; vanillite 20 @10%; vanillite 21 @10%; timburr 22 @5%; vanillite 22 @5%; herdier 23 @4%; vanillite 23 @4%; herdier 23 @1%; vanillite 23 @1% |
| setor sem nome (589) | walk | Black | — | 8% | herdier 21 @20%; minccino 20 @20%; herdier 22 @10%; timburr 21 @10%; vanillite 20 @10%; vanillite 21 @10%; timburr 22 @5%; vanillite 22 @5%; herdier 23 @4%; vanillite 23 @4%; herdier 23 @1%; vanillite 23 @1% |
| setor sem nome (589) | dark-grass | White | — | — | herdier 25 @20%; minccino 24 @20%; herdier 26 @10%; timburr 25 @10%; vanillite 24 @10%; vanillite 25 @10%; timburr 26 @5%; vanillite 26 @5%; herdier 27 @4%; vanillite 27 @4%; herdier 27 @1%; vanillite 27 @1% |
| setor sem nome (589) | dark-grass | Black | — | — | herdier 25 @20%; minccino 24 @20%; herdier 26 @10%; timburr 25 @10%; vanillite 24 @10%; vanillite 25 @10%; timburr 26 @5%; vanillite 26 @5%; herdier 27 @4%; vanillite 27 @4%; herdier 27 @1%; vanillite 27 @1% |
| setor sem nome (589) | grass-spots | White | — | — | audino 20 @20% ×2; audino 21 @10% ×2; audino 22 @10%; audino 23 @10%; audino 23 @5% ×2; cinccino 23 @4%; stoutland 23 @4%; cinccino 23 @1%; stoutland 23 @1% |
| setor sem nome (589) | grass-spots | Black | — | — | audino 20 @20% ×2; audino 21 @10% ×2; audino 22 @10%; audino 23 @10%; audino 23 @5% ×2; cinccino 23 @4%; stoutland 23 @4%; cinccino 23 @1%; stoutland 23 @1% |

### Dados: desert-resort

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| entrance (583) | walk | White | — | 3% | sandile 19 @20%; darumaka 19 @20%; sandile 20 @10%; darumaka 20 @10%; maractus 20 @10%; scraggy 20 @10%; sandile 21 @5%; dwebble 20 @5%; sandile 22 @4%; dwebble 22 @4%; sandile 22 @1%; dwebble 22 @1% |
| entrance (583) | walk | Black | — | 3% | sandile 19 @20%; darumaka 19 @20%; sandile 20 @10%; darumaka 20 @10%; maractus 20 @10%; scraggy 20 @10%; sandile 21 @5%; dwebble 20 @5%; sandile 22 @4%; dwebble 22 @4%; sandile 22 @1%; dwebble 22 @1% |
| setor sem nome (584) | walk | White | — | 3% | sandile 19 @20%; darumaka 19 @20%; sandile 20 @10%; darumaka 20 @10%; maractus 20 @10%; sigilyph 20 @10%; sandile 21 @5%; dwebble 20 @5%; sandile 22 @4%; dwebble 22 @4%; sandile 22 @1%; dwebble 22 @1% |
| setor sem nome (584) | walk | Black | — | 3% | sandile 19 @20%; darumaka 19 @20%; sandile 20 @10%; darumaka 20 @10%; maractus 20 @10%; sigilyph 20 @10%; sandile 21 @5%; dwebble 20 @5%; sandile 22 @4%; dwebble 22 @4%; sandile 22 @1%; dwebble 22 @1% |

### Dados: dragonspiral-tower

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| entrance (594) | walk | White | — | — | mienfoo 30 @10%; deerling 32 @10%; mienfoo 31 @10%; mienfoo 32 @5%; mienfoo 33 @4%; mienfoo 33 @1% |
| entrance (594) | walk | White | season-autumn | — | tranquill 30 @20%; deerling 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| entrance (594) | walk | White | season-spring | — | tranquill 30 @20%; deerling 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| entrance (594) | walk | White | season-summer | — | tranquill 30 @20%; deerling 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| entrance (594) | walk | White | season-winter | — | vanillite 31 @20%; deerling 30 @20%; cubchoo 33 @10%; vanillite 31 @5%; vanillite 32 @4%; vanillite 33 @1% |
| entrance (594) | walk | Black | — | — | mienfoo 30 @10%; deerling 32 @10%; mienfoo 31 @10%; mienfoo 32 @5%; mienfoo 33 @4%; mienfoo 33 @1% |
| entrance (594) | walk | Black | season-autumn | — | tranquill 30 @20%; deerling 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| entrance (594) | walk | Black | season-spring | — | tranquill 30 @20%; deerling 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| entrance (594) | walk | Black | season-summer | — | tranquill 30 @20%; deerling 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| entrance (594) | walk | Black | season-winter | — | vanillite 31 @20%; deerling 30 @20%; cubchoo 33 @10%; vanillite 31 @5%; vanillite 32 @4%; vanillite 33 @1% |
| entrance (594) | dark-grass | White | season-winter | — | vanillish 35 @20%; sawsbuck 34 @20%; mienfoo 34 @10%; sawsbuck 36 @10%; mienfoo 35 @10%; beartic 37 @10%; mienfoo 36 @5%; vanillish 35 @5%; mienfoo 37 @4%; vanillish 36 @4%; mienfoo 37 @1%; vanillish 37 @1% |
| entrance (594) | dark-grass | Black | season-winter | — | vanillish 35 @20%; sawsbuck 34 @20%; mienfoo 34 @10%; sawsbuck 36 @10%; mienfoo 35 @10%; beartic 37 @10%; mienfoo 36 @5%; vanillish 35 @5%; mienfoo 37 @4%; vanillish 36 @4%; mienfoo 37 @1%; vanillish 37 @1% |
| entrance (594) | grass-spots | White | — | — | audino 30 @20% ×2; emolga 31 @10%; audino 31 @10%; audino 32 @10%; audino 33 @10%; audino 33 @5% ×2; audino 33 @4%; audino 33 @1% |
| entrance (594) | grass-spots | White | season-autumn | — | unfezant 33 @4%; unfezant 33 @1% |
| entrance (594) | grass-spots | White | season-spring | — | unfezant 33 @4%; unfezant 33 @1% |
| entrance (594) | grass-spots | White | season-summer | — | unfezant 33 @4%; unfezant 33 @1% |
| entrance (594) | grass-spots | White | season-winter | — | audino 33 @4%; audino 33 @1% |
| entrance (594) | grass-spots | Black | — | — | audino 30 @20% ×2; emolga 31 @10%; audino 31 @10%; audino 32 @10%; audino 33 @10%; audino 33 @5% ×2; audino 33 @4%; audino 33 @1% |
| entrance (594) | grass-spots | Black | season-autumn | — | unfezant 33 @4%; unfezant 33 @1% |
| entrance (594) | grass-spots | Black | season-spring | — | unfezant 33 @4%; unfezant 33 @1% |
| entrance (594) | grass-spots | Black | season-summer | — | unfezant 33 @4%; unfezant 33 @1% |
| entrance (594) | grass-spots | Black | season-winter | — | audino 33 @4%; audino 33 @1% |
| outside (595) | walk | White | — | — | deerling 30 @20%; mienfoo 30 @10%; deerling 32 @10%; mienfoo 31 @10%; mienfoo 32 @5%; mienfoo 33 @4%; mienfoo 33 @1% |
| outside (595) | walk | White | season-autumn | — | tranquill 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| outside (595) | walk | White | season-spring | — | tranquill 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| outside (595) | walk | White | season-summer | — | tranquill 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| outside (595) | walk | White | season-winter | — | vanillite 31 @20%; cubchoo 33 @10%; vanillite 32 @5%; vanillite 32 @4%; vanillite 33 @1% |
| outside (595) | walk | Black | — | — | deerling 30 @20%; mienfoo 30 @10%; deerling 32 @10%; mienfoo 31 @10%; mienfoo 32 @5%; mienfoo 33 @4%; mienfoo 33 @1% |
| outside (595) | walk | Black | season-autumn | — | tranquill 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| outside (595) | walk | Black | season-spring | — | tranquill 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| outside (595) | walk | Black | season-summer | — | tranquill 31 @20%; tranquill 32 @10%; druddigon 31 @5%; druddigon 32 @4%; druddigon 33 @1% |
| outside (595) | walk | Black | season-winter | — | vanillite 31 @20%; cubchoo 33 @10%; vanillite 32 @5%; vanillite 32 @4%; vanillite 33 @1% |
| outside (595) | super-rod | White | — | — | dratini 35–55 @40%; basculin-blue-striped 35–55 @40%; dratini 35–55 @15%; dragonair 35–55 @4%; dragonair 35–55 @1% |
| outside (595) | super-rod | Black | — | — | dratini 35–55 @40%; basculin-red-striped 35–55 @40%; dratini 35–55 @15%; dragonair 35–55 @4%; dragonair 35–55 @1% |
| outside (595) | surf | White | — | — | basculin-blue-striped 15–35 @60%; basculin-blue-striped 15–35 @30%; basculin-blue-striped 15–35 @5%; basculin-blue-striped 15–35 @4%; basculin-blue-striped 15–35 @1% |
| outside (595) | surf | Black | — | — | basculin-red-striped 15–35 @60%; basculin-red-striped 15–35 @30%; basculin-red-striped 15–35 @5%; basculin-red-striped 15–35 @4%; basculin-red-striped 15–35 @1% |
| outside (595) | dark-grass | White | — | — | sawsbuck 34 @20%; mienfoo 34 @10%; sawsbuck 36 @10%; mienfoo 35 @10%; mienfoo 36 @5%; mienfoo 37 @4%; mienfoo 37 @1% |
| outside (595) | dark-grass | White | season-autumn | — | tranquill 35 @20%; tranquill 36 @10%; druddigon 35 @5%; druddigon 36 @4%; druddigon 37 @1% |
| outside (595) | dark-grass | White | season-spring | — | tranquill 35 @20%; tranquill 36 @10%; druddigon 35 @5%; druddigon 36 @4%; druddigon 37 @1% |
| outside (595) | dark-grass | White | season-summer | — | tranquill 35 @20%; tranquill 36 @10%; druddigon 35 @5%; druddigon 36 @4%; druddigon 37 @1% |
| outside (595) | dark-grass | White | season-winter | — | vanillish 35 @20%; beartic 37 @10%; vanillish 36 @5%; vanillish 36 @4%; vanillish 37 @1% |
| outside (595) | dark-grass | Black | — | — | sawsbuck 34 @20%; mienfoo 34 @10%; sawsbuck 36 @10%; mienfoo 35 @10%; mienfoo 36 @5%; mienfoo 37 @4%; mienfoo 37 @1% |
| outside (595) | dark-grass | Black | season-autumn | — | tranquill 35 @20%; tranquill 36 @10%; druddigon 35 @5%; druddigon 36 @4%; druddigon 37 @1% |
| outside (595) | dark-grass | Black | season-spring | — | tranquill 35 @20%; tranquill 36 @10%; druddigon 35 @5%; druddigon 36 @4%; druddigon 37 @1% |
| outside (595) | dark-grass | Black | season-summer | — | tranquill 35 @20%; tranquill 36 @10%; druddigon 35 @5%; druddigon 36 @4%; druddigon 37 @1% |
| outside (595) | dark-grass | Black | season-winter | — | vanillish 35 @20%; beartic 37 @10%; vanillish 36 @5%; vanillish 36 @4%; vanillish 37 @1% |
| outside (595) | grass-spots | White | — | — | audino 30 @20% ×2; emolga 31 @10%; audino 31 @10%; audino 32 @10%; audino 33 @10%; audino 33 @5% ×2; audino 33 @4%; audino 33 @1% |
| outside (595) | grass-spots | White | season-autumn | — | unfezant 33 @4%; unfezant 33 @1% |
| outside (595) | grass-spots | White | season-spring | — | unfezant 33 @4%; unfezant 33 @1% |
| outside (595) | grass-spots | White | season-summer | — | unfezant 33 @4%; unfezant 33 @1% |
| outside (595) | grass-spots | White | season-winter | — | audino 33 @4%; audino 33 @1% |
| outside (595) | grass-spots | Black | — | — | audino 30 @20% ×2; emolga 31 @10%; audino 31 @10%; audino 32 @10%; audino 33 @10%; audino 33 @5% ×2; audino 33 @4%; audino 33 @1% |
| outside (595) | grass-spots | Black | season-autumn | — | unfezant 33 @4%; unfezant 33 @1% |
| outside (595) | grass-spots | Black | season-spring | — | unfezant 33 @4%; unfezant 33 @1% |
| outside (595) | grass-spots | Black | season-summer | — | unfezant 33 @4%; unfezant 33 @1% |
| outside (595) | grass-spots | Black | season-winter | — | audino 33 @4%; audino 33 @1% |
| outside (595) | super-rod-spots | White | — | — | dratini 35–60 @40%; basculin-red-striped 35–60 @40%; dragonair 35–70 @15%; dragonair 45–70 @4%; dragonite 50–70 @1% |
| outside (595) | super-rod-spots | Black | — | — | dratini 35–60 @40%; basculin-blue-striped 35–60 @40%; dragonair 35–70 @15%; dragonair 45–70 @4%; dragonite 50–70 @1% |
| outside (595) | surf-spots | White | — | — | basculin-red-striped 15–40 @60%; basculin-red-striped 15–40 @30%; basculin-red-striped 15–40 @5%; basculin-red-striped 15–40 @4%; basculin-red-striped 15–40 @1% |
| outside (595) | surf-spots | Black | — | — | basculin-blue-striped 15–40 @60%; basculin-blue-striped 15–40 @30%; basculin-blue-striped 15–40 @5%; basculin-blue-striped 15–40 @4%; basculin-blue-striped 15–40 @1% |
| 1f (596) | walk | White | — | 3% | golett 30 @20%; mienfoo 33 @20%; golett 31 @10%; druddigon 30 @10%; golett 32 @10%; druddigon 31 @10%; golett 32 @5%; druddigon 32 @5%; golett 33 @4%; druddigon 33 @4%; golett 33 @1%; druddigon 33 @1% |
| 1f (596) | walk | Black | — | 3% | golett 30 @20%; mienfoo 33 @20%; golett 31 @10%; druddigon 30 @10%; golett 32 @10%; druddigon 31 @10%; golett 32 @5%; druddigon 32 @5%; golett 33 @4%; druddigon 33 @4%; golett 33 @1%; druddigon 33 @1% |
| 2f (597) | walk | White | — | 3% | golett 30 @20% ×2; golett 31 @10% ×2; golett 32 @10% ×2; golett 32 @5% ×2; golett 33 @4% ×2; golett 33 @1% ×2 |
| 2f (597) | walk | Black | — | 3% | golett 30 @20% ×2; golett 31 @10% ×2; golett 32 @10% ×2; golett 32 @5% ×2; golett 33 @4% ×2; golett 33 @1% ×2 |
| 7f (1171) | static | White | — | — | zekrom 50 @100% |
| 7f (1171) | static | Black | special-encounter-couldnt-capture-before | — | reshiram 50 @100% |

### Dados: dreamyard

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (579) | walk | White | — | 8% | patrat 8 @20%; purrloin 8 @20%; patrat 9 @10%; purrloin 9 @10%; munna 8 @10%; munna 10 @10%; patrat 10 @5%; purrloin 10 @5%; patrat 11 @4%; purrloin 11 @4%; patrat 11 @1%; purrloin 11 @1% |
| setor sem nome (579) | walk | Black | — | 8% | patrat 8 @20%; purrloin 8 @20%; patrat 9 @10%; purrloin 9 @10%; munna 8 @10%; munna 10 @10%; patrat 10 @5%; purrloin 10 @5%; patrat 11 @4%; purrloin 11 @4%; patrat 11 @1%; purrloin 11 @1% |
| setor sem nome (579) | dark-grass | White | — | — | watchog 47 @20%; liepard 47 @20%; raticate 48 @10%; munna 48 @10%; ledian 49 @10%; ariados 49 @10%; kricketune 48 @5%; venomoth 48 @5%; kricketune 50 @4%; venomoth 50 @4%; kricketune 50 @1%; venomoth 50 @1% |
| setor sem nome (579) | dark-grass | Black | — | — | watchog 47 @20%; liepard 47 @20%; raticate 48 @10%; munna 48 @10%; ledian 49 @10%; ariados 49 @10%; kricketune 48 @5%; venomoth 48 @5%; kricketune 50 @4%; venomoth 50 @4%; kricketune 50 @1%; venomoth 50 @1% |
| setor sem nome (579) | grass-spots | White | — | — | audino 8 @20% ×2; audino 9 @10% ×2; audino 10 @10%; audino 11 @10%; audino 11 @5% ×2; audino 11 @4%; musharna 11 @4%; audino 11 @1%; musharna 11 @1% |
| setor sem nome (579) | grass-spots | Black | — | — | audino 8 @20% ×2; audino 9 @10% ×2; audino 10 @10%; audino 11 @10%; audino 11 @5% ×2; audino 11 @4%; musharna 11 @4%; audino 11 @1%; musharna 11 @1% |
| setor sem nome (579) | gift | White | — | — | pansage 10 @100%; pansear 10 @100%; panpour 10 @100% |
| setor sem nome (579) | gift | Black | — | — | pansage 10 @100%; pansear 10 @100%; panpour 10 @100% |
| setor sem nome (579) | static | White | defeated-ghetsis, weekday-friday | — | musharna 50 @100% |
| setor sem nome (579) | static | Black | defeated-ghetsis, weekday-friday | — | musharna 50 @100% |
| b1f (580) | dark-grass | White | — | — | raticate 47 @20%; kricketune 47 @20%; munna 48 @10%; raticate 48 @10%; kricketune 48 @10%; munna 49 @10%; ariados 49 @5%; ledian 49 @5%; raticate 50 @4%; kricketune 50 @4%; raticate 50 @1%; kricketune 50 @1% |
| b1f (580) | dark-grass | Black | — | — | raticate 47 @20%; kricketune 47 @20%; munna 48 @10%; raticate 48 @10%; kricketune 48 @10%; munna 49 @10%; ariados 49 @5%; ledian 49 @5%; raticate 50 @4%; kricketune 50 @4%; raticate 50 @1%; kricketune 50 @1% |
| b1f (580) | static | White | — | — | musharna 50 @100% |
| b1f (580) | static | Black | — | — | musharna 50 @100% |

### Dados: driftveil-city

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (577) | super-rod | White | — | 50% | krabby 35–55 @40%; chinchou 35–55 @40%; krabby 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (577) | super-rod | Black | — | 50% | krabby 35–55 @40%; chinchou 35–55 @40%; krabby 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (577) | surf | White | — | 3% | frillish-male 10–25 @60%; frillish-male 10–25 @30%; frillish-male 10–25 @5%; frillish-male 10–25 @4%; frillish-male 10–25 @1% |
| setor sem nome (577) | surf | Black | — | 3% | frillish-male 10–25 @60%; frillish-male 10–25 @30%; frillish-male 10–25 @5%; frillish-male 10–25 @4%; frillish-male 10–25 @1% |
| setor sem nome (577) | super-rod-spots | White | — | — | chinchou 35–60 @40%; luvdisc 35–60 @40%; kingler 35–70 @15%; lanturn 45–70 @4%; lanturn 45–70 @1% |
| setor sem nome (577) | super-rod-spots | Black | — | — | chinchou 35–60 @40%; luvdisc 35–60 @40%; kingler 35–70 @15%; lanturn 45–70 @4%; lanturn 45–70 @1% |
| setor sem nome (577) | surf-spots | White | — | — | alomomola 10–30 @60%; alomomola 10–30 @30%; alomomola 10–30 @5%; jellicent-male 10–30 @4%; jellicent-male 10–30 @1% |
| setor sem nome (577) | surf-spots | Black | — | — | alomomola 10–30 @60%; alomomola 10–30 @30%; alomomola 10–30 @5%; jellicent-male 10–30 @4%; jellicent-male 10–30 @1% |
| setor sem nome (577) | npc-trade | White | trade-minccino | — | basculin-blue-striped 25 @100% |
| setor sem nome (577) | npc-trade | Black | trade-minccino | — | basculin-red-striped 25 @100% |

### Dados: driftveil-drawbridge

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (620) | bridge-spots | White | — | — | ducklett 22 @20% ×2; ducklett 23 @10% ×2; ducklett 24 @10% ×2; ducklett 25 @5% ×2; ducklett 25 @4% ×2; ducklett 25 @1% ×2 |
| setor sem nome (620) | bridge-spots | Black | — | — | ducklett 22 @20% ×2; ducklett 23 @10% ×2; ducklett 24 @10% ×2; ducklett 25 @5% ×2; ducklett 25 @4% ×2; ducklett 25 @1% ×2 |

### Dados: giant-chasm

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| outside (614) | walk | White | — | 8% | tangela 47 @20%; swellow 47 @20%; golbat 48 @10%; lunatone 48 @10%; solrock 48 @10%; drifblim 49 @10%; absol 48 @5%; absol 50 @5%; tangela 49 @4%; golbat 50 @4%; tangela 49 @1%; golbat 50 @1% |
| outside (614) | walk | Black | — | 8% | tangela 47 @20%; swellow 47 @20%; golbat 48 @10%; lunatone 48 @10%; solrock 48 @10%; drifblim 49 @10%; absol 48 @5%; absol 50 @5%; tangela 49 @4%; golbat 50 @4%; tangela 49 @1%; golbat 50 @1% |
| outside (614) | dark-grass | White | — | — | tangela 57 @20%; swellow 57 @20%; golbat 58 @10%; lunatone 58 @10%; solrock 58 @10%; drifblim 59 @10%; absol 58 @5%; absol 60 @5%; tangela 59 @4%; golbat 60 @4%; tangela 59 @1%; golbat 60 @1% |
| outside (614) | dark-grass | Black | — | — | tangela 57 @20%; swellow 57 @20%; golbat 58 @10%; lunatone 58 @10%; solrock 58 @10%; drifblim 59 @10%; absol 58 @5%; absol 60 @5%; tangela 59 @4%; golbat 60 @4%; tangela 59 @1%; golbat 60 @1% |
| outside (614) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; crobat 50 @4%; tangrowth 50 @4%; crobat 50 @1%; tangrowth 50 @1% |
| outside (614) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; crobat 50 @4%; tangrowth 50 @4%; crobat 50 @1%; tangrowth 50 @1% |
| setor sem nome (615) | walk | White | — | 3% | golbat 47 @20%; piloswine 47 @20%; sneasel 48 @10%; delibird 48 @10%; lunatone 50 @10%; solrock 50 @10%; boldore 49 @5%; jynx 48 @5%; piloswine 49 @4%; jynx 50 @4%; piloswine 49 @1%; jynx 50 @1% |
| setor sem nome (615) | walk | Black | — | 3% | golbat 47 @20%; piloswine 47 @20%; sneasel 48 @10%; delibird 48 @10%; lunatone 50 @10%; solrock 50 @10%; boldore 49 @5%; jynx 48 @5%; piloswine 49 @4%; jynx 50 @4%; piloswine 49 @1%; jynx 50 @1% |
| setor sem nome (615) | super-rod | White | — | 50% | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| setor sem nome (615) | super-rod | Black | — | 50% | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| setor sem nome (615) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; seel 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| setor sem nome (615) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; seel 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| setor sem nome (615) | cave-spots | White | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| setor sem nome (615) | cave-spots | Black | — | — | excadrill 47 @20% ×2; excadrill 48 @10% ×2; excadrill 49 @10% ×2; excadrill 50 @5% ×2; excadrill 50 @4% ×2; excadrill 50 @1% ×2 |
| setor sem nome (615) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| setor sem nome (615) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| setor sem nome (615) | surf-spots | White | — | — | seel 25–60 @60%; basculin-red-striped 25–60 @30%; dewgong 35–70 @5%; dewgong 35–70 @4%; dewgong 35–70 @1% |
| setor sem nome (615) | surf-spots | Black | — | — | seel 25–60 @60%; basculin-blue-striped 25–60 @30%; dewgong 35–70 @5%; dewgong 35–70 @4%; dewgong 35–70 @1% |
| forest (616) | walk | White | — | 8% | clefairy 52 @20%; piloswine 52 @20%; clefairy 54 @10%; ditto 53 @10%; lunatone 55 @10%; solrock 55 @10%; ditto 55 @5%; metang 53 @5%; piloswine 54 @4%; metang 55 @4%; piloswine 54 @1%; metang 55 @1% |
| forest (616) | walk | Black | — | 8% | clefairy 52 @20%; piloswine 52 @20%; clefairy 54 @10%; ditto 53 @10%; lunatone 55 @10%; solrock 55 @10%; ditto 55 @5%; metang 53 @5%; piloswine 54 @4%; metang 55 @4%; piloswine 54 @1%; metang 55 @1% |
| forest (616) | dark-grass | White | — | — | clefairy 62 @20%; piloswine 62 @20%; clefairy 64 @10%; ditto 63 @10%; lunatone 65 @10%; solrock 65 @10%; ditto 65 @5%; metang 63 @5%; piloswine 64 @4%; metang 65 @4%; piloswine 64 @1%; metang 65 @1% |
| forest (616) | dark-grass | Black | — | — | clefairy 62 @20%; piloswine 62 @20%; clefairy 64 @10%; ditto 63 @10%; lunatone 65 @10%; solrock 65 @10%; ditto 65 @5%; metang 63 @5%; piloswine 64 @4%; metang 65 @4%; piloswine 64 @1%; metang 65 @1% |
| forest (616) | grass-spots | White | — | — | audino 52 @20% ×2; audino 53 @10% ×2; audino 54 @10%; audino 55 @10%; audino 55 @5%; mamoswine 55 @5%; clefable 55 @4%; metagross 55 @4%; clefable 55 @1%; metagross 55 @1% |
| forest (616) | grass-spots | Black | — | — | audino 52 @20% ×2; audino 53 @10% ×2; audino 54 @10%; audino 55 @10%; audino 55 @5%; mamoswine 55 @5%; clefable 55 @4%; metagross 55 @4%; clefable 55 @1%; metagross 55 @1% |
| forest-cave (617) | walk | White | — | 3% | golbat 57 @20%; piloswine 57 @20%; sneasel 58 @10%; delibird 58 @10%; lunatone 60 @10%; solrock 60 @10%; boldore 59 @5%; jynx 58 @5%; piloswine 59 @4%; jynx 60 @4%; piloswine 59 @1%; jynx 60 @1% |
| forest-cave (617) | walk | Black | — | 3% | golbat 57 @20%; piloswine 57 @20%; sneasel 58 @10%; delibird 58 @10%; lunatone 60 @10%; solrock 60 @10%; boldore 59 @5%; jynx 58 @5%; piloswine 59 @4%; jynx 60 @4%; piloswine 59 @1%; jynx 60 @1% |
| forest-cave (617) | super-rod | White | — | 50% | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| forest-cave (617) | super-rod | Black | — | 50% | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| forest-cave (617) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; seel 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| forest-cave (617) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; seel 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| forest-cave (617) | cave-spots | White | — | — | excadrill 57 @20% ×2; excadrill 58 @10% ×2; excadrill 59 @10% ×2; excadrill 60 @5% ×2; excadrill 60 @4% ×2; excadrill 60 @1% ×2 |
| forest-cave (617) | cave-spots | Black | — | — | excadrill 57 @20% ×2; excadrill 58 @10% ×2; excadrill 59 @10% ×2; excadrill 60 @5% ×2; excadrill 60 @4% ×2; excadrill 60 @1% ×2 |
| forest-cave (617) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 45–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| forest-cave (617) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 45–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| forest-cave (617) | surf-spots | White | — | — | seel 25–60 @60%; basculin-red-striped 25–60 @30%; dewgong 35–70 @5%; dewgong 35–70 @4%; dewgong 35–70 @1% |
| forest-cave (617) | surf-spots | Black | — | — | seel 25–60 @60%; basculin-blue-striped 25–60 @30%; dewgong 35–70 @5%; dewgong 35–70 @4%; dewgong 35–70 @1% |
| forest-cave (617) | static | White | — | — | kyurem 75 @100% |
| forest-cave (617) | static | Black | — | — | kyurem 75 @100% |

### Dados: guidance-chamber

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (631) | walk | White | — | 3% | boldore 28 @20%; woobat 28 @20%; boldore 29 @10%; woobat 30 @10%; boldore 30 @10%; axew 30 @10%; boldore 30 @5%; axew 31 @5%; boldore 31 @4%; axew 31 @4%; boldore 31 @1%; axew 31 @1% |
| setor sem nome (631) | walk | Black | — | 3% | boldore 28 @20%; woobat 28 @20%; boldore 29 @10%; woobat 30 @10%; boldore 30 @10%; axew 30 @10%; boldore 30 @5%; axew 31 @5%; boldore 31 @4%; axew 31 @4%; boldore 31 @1%; axew 31 @1% |
| setor sem nome (631) | cave-spots | White | — | — | drilbur 28 @20% ×2; drilbur 29 @10% ×2; drilbur 30 @10% ×2; drilbur 31 @5% ×2; drilbur 31 @4% ×2; drilbur 31 @1% ×2 |
| setor sem nome (631) | cave-spots | Black | — | — | drilbur 28 @20% ×2; drilbur 29 @10% ×2; drilbur 30 @10% ×2; drilbur 31 @5% ×2; drilbur 31 @4% ×2; drilbur 31 @1% ×2 |

### Dados: icirrus-city

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (578) | walk | White | season-autumn | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (578) | walk | White | season-spring | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (578) | walk | White | season-summer | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (578) | walk | Black | season-autumn | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (578) | walk | Black | season-spring | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (578) | walk | Black | season-summer | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (578) | super-rod | White | — | — | barboach 35–55 @40%; stunfisk 35–55 @40%; barboach 35–55 @15%; barboach 35–55 @4%; barboach 35–55 @1% |
| setor sem nome (578) | super-rod | Black | — | — | barboach 35–55 @40%; stunfisk 35–55 @40%; barboach 35–55 @15%; barboach 35–55 @4%; barboach 35–55 @1% |
| setor sem nome (578) | surf | White | — | — | stunfisk 15–35 @60%; stunfisk 15–35 @30%; stunfisk 15–35 @5%; stunfisk 15–35 @4%; stunfisk 15–35 @1% |
| setor sem nome (578) | surf | Black | — | — | stunfisk 15–35 @60%; stunfisk 15–35 @30%; stunfisk 15–35 @5%; stunfisk 15–35 @4%; stunfisk 15–35 @1% |
| setor sem nome (578) | super-rod-spots | White | — | — | barboach 35–60 @40%; stunfisk 35–60 @40%; whiscash 35–70 @15%; whiscash 45–70 @4%; whiscash 45–70 @1% |
| setor sem nome (578) | super-rod-spots | Black | — | — | barboach 35–60 @40%; stunfisk 35–60 @40%; whiscash 35–70 @15%; whiscash 45–70 @4%; whiscash 45–70 @1% |
| setor sem nome (578) | surf-spots | White | — | — | stunfisk 15–40 @60%; stunfisk 15–40 @30%; stunfisk 15–40 @5%; seismitoad 15–40 @4%; seismitoad 15–40 @1% |
| setor sem nome (578) | surf-spots | Black | — | — | stunfisk 15–40 @60%; stunfisk 15–40 @30%; stunfisk 15–40 @5%; seismitoad 15–40 @4%; seismitoad 15–40 @1% |

### Dados: liberty-garden

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| lighthouse-basement (1167) | static | White | — | — | victini 15 @100% |
| lighthouse-basement (1167) | static | Black | — | — | victini 15 @100% |

### Dados: lostlorn-forest

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (652) | walk | White | — | 8% | petilil 19 @20%; swadloon 20 @20%; petilil 20 @10%; swadloon 21 @10%; tranquill 21 @10%; venipede 20 @10%; tranquill 22 @5%; venipede 21 @5%; petilil 21 @4%; swadloon 22 @4%; petilil 22 @1%; swadloon 22 @1% |
| setor sem nome (652) | walk | Black | — | 8% | cottonee 19 @20%; swadloon 20 @20%; cottonee 20 @10%; swadloon 21 @10%; tranquill 21 @10%; venipede 20 @10%; tranquill 22 @5%; venipede 21 @5%; cottonee 21 @4%; swadloon 22 @4%; cottonee 22 @1%; swadloon 22 @1% |
| setor sem nome (652) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (652) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (652) | surf | White | — | 3% | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |
| setor sem nome (652) | surf | Black | — | 3% | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| setor sem nome (652) | dark-grass | White | — | — | petilil 22 @20%; swadloon 23 @20%; petilil 23 @10%; swadloon 24 @10%; tranquill 24 @10%; venipede 23 @10%; tranquill 25 @5%; venipede 24 @5%; petilil 24 @4%; swadloon 25 @4%; petilil 25 @1%; swadloon 25 @1% |
| setor sem nome (652) | dark-grass | Black | — | — | cottonee 22 @20%; swadloon 23 @20%; cottonee 23 @10%; swadloon 24 @10%; tranquill 24 @10%; venipede 23 @10%; tranquill 25 @5%; venipede 24 @5%; cottonee 24 @4%; swadloon 25 @4%; cottonee 25 @1%; swadloon 25 @1% |
| setor sem nome (652) | grass-spots | White | — | — | audino 19 @20%; audino 20 @20%; emolga 20 @10%; pansage 20 @10%; pansear 20 @10%; panpour 20 @10%; audino 21 @5%; unfezant 22 @5%; leavanny 22 @4%; lilligant 22 @4%; leavanny 22 @1%; lilligant 22 @1% |
| setor sem nome (652) | grass-spots | Black | — | — | audino 19 @20%; audino 20 @20%; emolga 20 @10%; pansage 20 @10%; pansear 20 @10%; panpour 20 @10%; audino 21 @5%; unfezant 22 @5%; leavanny 22 @4%; whimsicott 22 @4%; leavanny 22 @1%; whimsicott 22 @1% |
| setor sem nome (652) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; goldeen 35–70 @15%; goldeen 35–70 @4%; goldeen 35–70 @1% |
| setor sem nome (652) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; goldeen 35–70 @15%; goldeen 35–70 @4%; goldeen 35–70 @1% |
| setor sem nome (652) | surf-spots | White | — | — | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| setor sem nome (652) | surf-spots | Black | — | — | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |
| setor sem nome (652) | static | White | — | — | zoroark 25 @100% |
| setor sem nome (652) | static | Black | — | — | zoroark 25 @100% |

### Dados: marvelous-bridge

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (622) | bridge-spots | White | — | — | swanna 47 @20% ×2; swanna 48 @10% ×2; swanna 49 @10% ×2; swanna 50 @5% ×2; swanna 50 @4% ×2; swanna 50 @1% ×2 |
| setor sem nome (622) | bridge-spots | Black | — | — | swanna 47 @20% ×2; swanna 48 @10% ×2; swanna 49 @10% ×2; swanna 50 @5% ×2; swanna 50 @4% ×2; swanna 50 @1% ×2 |
| setor sem nome (622) | gift | White | — | — | magikarp 5 @100% |
| setor sem nome (622) | gift | Black | — | — | magikarp 5 @100% |

### Dados: mistralton-cave

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (630) | walk | White | — | 3% | boldore 28 @20%; woobat 28 @20%; boldore 29 @10%; woobat 30 @10%; boldore 30 @10%; axew 30 @10%; boldore 30 @5%; axew 31 @5%; boldore 31 @4%; axew 31 @4%; boldore 31 @1%; axew 31 @1% |
| setor sem nome (630) | walk | Black | — | 3% | boldore 28 @20%; woobat 28 @20%; boldore 29 @10%; woobat 30 @10%; boldore 30 @10%; axew 30 @10%; boldore 30 @5%; axew 31 @5%; boldore 31 @4%; axew 31 @4%; boldore 31 @1%; axew 31 @1% |
| setor sem nome (630) | cave-spots | White | — | — | drilbur 28 @20% ×2; drilbur 29 @10% ×2; drilbur 30 @10% ×2; drilbur 31 @5% ×2; drilbur 31 @4% ×2; drilbur 31 @1% ×2 |
| setor sem nome (630) | cave-spots | Black | — | — | drilbur 28 @20% ×2; drilbur 29 @10% ×2; drilbur 30 @10% ×2; drilbur 31 @5% ×2; drilbur 31 @4% ×2; drilbur 31 @1% ×2 |
| setor sem nome (630) | static | White | — | — | cobalion 42 @100% |
| setor sem nome (630) | static | Black | — | — | cobalion 42 @100% |

### Dados: moor-of-icirrus

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (638) | walk | White | season-autumn | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (638) | walk | White | season-spring | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (638) | walk | White | season-summer | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (638) | walk | Black | season-autumn | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (638) | walk | Black | season-spring | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (638) | walk | Black | season-summer | — | palpitoad 30 @20%; shelmet 30 @20%; palpitoad 31 @10%; shelmet 31 @10%; stunfisk 31 @10%; stunfisk 32 @10%; palpitoad 32 @5%; shelmet 32 @5%; palpitoad 33 @4%; shelmet 33 @4%; palpitoad 33 @1%; shelmet 33 @1% |
| setor sem nome (638) | super-rod | White | — | — | barboach 35–55 @40%; stunfisk 35–55 @40%; barboach 35–55 @15%; barboach 35–55 @4%; barboach 35–55 @1% |
| setor sem nome (638) | super-rod | Black | — | — | barboach 35–55 @40%; stunfisk 35–55 @40%; barboach 35–55 @15%; barboach 35–55 @4%; barboach 35–55 @1% |
| setor sem nome (638) | surf | White | — | — | stunfisk 15–35 @60%; stunfisk 15–35 @30%; stunfisk 15–35 @5%; stunfisk 15–35 @4%; stunfisk 15–35 @1% |
| setor sem nome (638) | surf | Black | — | — | stunfisk 15–35 @60%; stunfisk 15–35 @30%; stunfisk 15–35 @5%; stunfisk 15–35 @4%; stunfisk 15–35 @1% |
| setor sem nome (638) | super-rod-spots | White | — | — | barboach 35–60 @40%; stunfisk 35–60 @40%; whiscash 35–70 @15%; whiscash 45–70 @4%; whiscash 45–70 @1% |
| setor sem nome (638) | super-rod-spots | Black | — | — | barboach 35–60 @40%; stunfisk 35–60 @40%; whiscash 35–70 @15%; whiscash 45–70 @4%; whiscash 45–70 @1% |
| setor sem nome (638) | surf-spots | White | — | — | stunfisk 15–40 @60%; stunfisk 15–40 @30%; stunfisk 15–40 @5%; seismitoad 15–40 @4%; seismitoad 15–40 @1% |
| setor sem nome (638) | surf-spots | Black | — | — | stunfisk 15–40 @60%; stunfisk 15–40 @30%; stunfisk 15–40 @5%; seismitoad 15–40 @4%; seismitoad 15–40 @1% |

### Dados: nacrene-city

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| nacrene-museum (1377) | gift | White | item-armor-fossil | — | shieldon 25 @100% |
| nacrene-museum (1377) | gift | White | item-claw-fossil | — | anorith 25 @100% |
| nacrene-museum (1377) | gift | White | item-cover-fossil | — | tirtouga 25 @100% |
| nacrene-museum (1377) | gift | White | item-dome-fossil | — | kabuto 25 @100% |
| nacrene-museum (1377) | gift | White | item-helix-fossil | — | omanyte 25 @100% |
| nacrene-museum (1377) | gift | White | item-old-amber | — | aerodactyl 25 @100% |
| nacrene-museum (1377) | gift | White | item-plume-fossil | — | archen 25 @100% |
| nacrene-museum (1377) | gift | White | item-root-fossil | — | lileep 25 @100% |
| nacrene-museum (1377) | gift | White | item-skull-fossil | — | cranidos 25 @100% |
| nacrene-museum (1377) | gift | Black | item-armor-fossil | — | shieldon 25 @100% |
| nacrene-museum (1377) | gift | Black | item-claw-fossil | — | anorith 25 @100% |
| nacrene-museum (1377) | gift | Black | item-cover-fossil | — | tirtouga 25 @100% |
| nacrene-museum (1377) | gift | Black | item-dome-fossil | — | kabuto 25 @100% |
| nacrene-museum (1377) | gift | Black | item-helix-fossil | — | omanyte 25 @100% |
| nacrene-museum (1377) | gift | Black | item-old-amber | — | aerodactyl 25 @100% |
| nacrene-museum (1377) | gift | Black | item-plume-fossil | — | archen 25 @100% |
| nacrene-museum (1377) | gift | Black | item-root-fossil | — | lileep 25 @100% |
| nacrene-museum (1377) | gift | Black | item-skull-fossil | — | cranidos 25 @100% |
| dyes-house (1666) | npc-trade | White | trade-petilil | — | cottonee 15 @100% |
| dyes-house (1666) | npc-trade | Black | trade-cottonee | — | petilil 15 @100% |

### Dados: ns-castle

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| throne-room (1170) | static | White | — | — | zekrom 50 @100% |
| throne-room (1170) | static | Black | — | — | reshiram 50 @100% |

### Dados: nuvema-town

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (774) | gift | White | — | — | snivy 5 @100%; tepig 5 @100%; oshawott 5 @100% |
| setor sem nome (774) | gift | Black | — | — | snivy 5 @100%; tepig 5 @100%; oshawott 5 @100% |

### Dados: p2-laboratory

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (618) | walk | White | — | 8% | watchog 28 @20%; herdier 28 @20%; watchog 29 @10%; herdier 29 @10%; klink 29 @10%; scraggy 29 @10%; watchog 30 @5%; herdier 30 @5%; klink 31 @4%; scraggy 31 @4%; watchog 31 @1%; herdier 31 @1% |
| setor sem nome (618) | walk | Black | — | 8% | watchog 28 @20%; herdier 28 @20%; watchog 29 @10%; herdier 29 @10%; klink 29 @10%; scraggy 29 @10%; watchog 30 @5%; herdier 30 @5%; klink 31 @4%; scraggy 31 @4%; watchog 31 @1%; herdier 31 @1% |
| setor sem nome (618) | super-rod | White | — | 80% | finneon 35–55 @40%; horsea 35–55 @40%; horsea 35–55 @15%; finneon 35–55 @4%; finneon 35–55 @1% |
| setor sem nome (618) | super-rod | Black | — | 80% | finneon 35–55 @40%; horsea 35–55 @40%; horsea 35–55 @15%; finneon 35–55 @4%; finneon 35–55 @1% |
| setor sem nome (618) | surf | White | — | 5% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (618) | surf | Black | — | 5% | frillish-male 5–15 @60%; frillish-male 5–15 @30%; frillish-male 5–15 @5%; frillish-male 5–15 @4%; frillish-male 5–15 @1% |
| setor sem nome (618) | grass-spots | White | — | — | audino 28 @20% ×2; audino 29 @10% ×2; audino 30 @10% ×2; audino 31 @5% ×2; audino 31 @4%; stoutland 31 @4%; audino 31 @1%; stoutland 31 @1% |
| setor sem nome (618) | grass-spots | Black | — | — | audino 28 @20% ×2; audino 29 @10% ×2; audino 30 @10% ×2; audino 31 @5% ×2; audino 31 @4%; stoutland 31 @4%; audino 31 @1%; stoutland 31 @1% |
| setor sem nome (618) | super-rod-spots | White | — | — | seadra 35–60 @40%; qwilfish 35–60 @40%; lumineon 35–70 @15%; kingdra 45–70 @4%; kingdra 45–70 @1% |
| setor sem nome (618) | super-rod-spots | Black | — | — | seadra 35–60 @40%; qwilfish 35–60 @40%; lumineon 35–70 @15%; kingdra 45–70 @4%; kingdra 45–70 @1% |
| setor sem nome (618) | surf-spots | White | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |
| setor sem nome (618) | surf-spots | Black | — | — | alomomola 5–20 @60%; alomomola 5–20 @30%; alomomola 5–20 @5%; jellicent-male 5–20 @4%; jellicent-male 5–20 @1% |

### Dados: pinwheel-forest

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| outside (581) | walk | White | — | 8% | tympole 12 @20%; pidove 12 @20%; tympole 13 @10%; pidove 13 @10%; timburr 13 @10%; timburr 14 @10%; tympole 14 @5%; throh 12 @5%; tympole 15 @4%; throh 15 @4%; tympole 15 @1%; throh 15 @1% |
| outside (581) | walk | Black | — | 8% | tympole 12 @20%; pidove 12 @20%; tympole 13 @10%; pidove 13 @10%; timburr 13 @10%; timburr 14 @10%; tympole 14 @5%; sawk 12 @5%; tympole 15 @4%; sawk 15 @4%; tympole 15 @1%; sawk 15 @1% |
| outside (581) | dark-grass | White | — | — | tympole 14 @20%; pidove 14 @20%; tympole 15 @10%; pidove 15 @10%; timburr 15 @10%; timburr 16 @10%; tympole 16 @5%; throh 14 @5%; tympole 17 @4%; throh 17 @4%; tympole 17 @1%; throh 17 @1% |
| outside (581) | dark-grass | Black | — | — | tympole 14 @20%; pidove 14 @20%; tympole 15 @10%; pidove 15 @10%; timburr 15 @10%; timburr 16 @10%; tympole 16 @5%; sawk 14 @5%; tympole 17 @4%; sawk 17 @4%; tympole 17 @1%; sawk 17 @1% |
| outside (581) | grass-spots | White | — | — | audino 12 @20% ×2; audino 13 @10% ×2; audino 14 @10%; audino 15 @10%; audino 15 @5% ×2; audino 15 @4%; sawk 15 @4%; audino 15 @1%; sawk 15 @1% |
| outside (581) | grass-spots | Black | — | — | audino 12 @20% ×2; audino 13 @10% ×2; audino 14 @10%; audino 15 @10%; audino 15 @5% ×2; audino 15 @4%; throh 15 @4%; audino 15 @1%; throh 15 @1% |
| inside (582) | walk | White | — | 8% | petilil 14 @20%; sewaddle 14 @20%; petilil 15 @10%; sewaddle 15 @10%; pidove 15 @10%; venipede 15 @10%; pidove 16 @5%; venipede 16 @5%; petilil 16 @4%; sewaddle 16 @4%; petilil 17 @1%; sewaddle 17 @1% |
| inside (582) | walk | Black | — | 8% | cottonee 14 @20%; sewaddle 14 @20%; cottonee 15 @10%; sewaddle 15 @10%; pidove 15 @10%; venipede 15 @10%; pidove 16 @5%; venipede 16 @5%; cottonee 16 @4%; sewaddle 16 @4%; cottonee 17 @1%; sewaddle 17 @1% |
| inside (582) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| inside (582) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| inside (582) | surf | White | — | 3% | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |
| inside (582) | surf | Black | — | 3% | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| inside (582) | dark-grass | White | — | — | petilil 22 @20%; swadloon 22 @20%; petilil 23 @10%; swadloon 23 @10%; tranquill 23 @10%; whirlipede 23 @10%; tranquill 24 @5%; whirlipede 24 @5%; petilil 24 @4%; swadloon 24 @4%; petilil 25 @1%; swadloon 25 @1% |
| inside (582) | dark-grass | Black | — | — | cottonee 22 @20%; swadloon 22 @20%; cottonee 23 @10%; swadloon 23 @10%; tranquill 23 @10%; whirlipede 23 @10%; tranquill 24 @5%; whirlipede 24 @5%; cottonee 24 @4%; swadloon 24 @4%; cottonee 25 @1%; swadloon 25 @1% |
| inside (582) | grass-spots | White | — | — | audino 14 @20%; audino 15 @20%; pansage 15 @10%; pansear 15 @10%; panpour 15 @10%; audino 17 @10%; audino 17 @5% ×2; audino 17 @4%; lilligant 17 @4%; audino 17 @1%; lilligant 17 @1% |
| inside (582) | grass-spots | Black | — | — | audino 14 @20%; audino 15 @20%; pansage 15 @10%; pansear 15 @10%; panpour 15 @10%; audino 17 @10%; audino 17 @5% ×2; audino 17 @4%; whimsicott 17 @4%; audino 17 @1%; whimsicott 17 @1% |
| inside (582) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| inside (582) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| inside (582) | surf-spots | White | — | — | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| inside (582) | surf-spots | Black | — | — | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |
| rumination-field (1168) | static | White | — | — | virizion 42 @100% |
| rumination-field (1168) | static | Black | — | — | virizion 42 @100% |

### Dados: relic-castle

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| a (585) | walk | White | — | 3% | sandile 19 @20%; yamask 19 @20%; sandile 20 @10%; yamask 20 @10%; sandile 21 @10%; yamask 21 @10%; sandile 21 @5%; yamask 21 @5%; sandile 22 @4%; yamask 22 @4%; sandile 22 @1%; yamask 22 @1% |
| a (585) | walk | Black | — | 3% | sandile 19 @20%; yamask 19 @20%; sandile 20 @10%; yamask 20 @10%; sandile 21 @10%; yamask 21 @10%; sandile 21 @5%; yamask 21 @5%; sandile 22 @4%; yamask 22 @4%; sandile 22 @1%; yamask 22 @1% |
| b (586) | walk | White | — | 3% | krokorok 34 @20%; cofagrigus 34 @20%; krokorok 35 @10%; cofagrigus 35 @10%; krokorok 36 @10%; cofagrigus 36 @10%; krokorok 36 @5%; cofagrigus 36 @5%; krokorok 37 @4%; cofagrigus 37 @4%; krokorok 37 @1%; cofagrigus 37 @1% |
| b (586) | walk | Black | — | 3% | krokorok 34 @20%; cofagrigus 34 @20%; krokorok 35 @10%; cofagrigus 35 @10%; krokorok 36 @10%; cofagrigus 36 @10%; krokorok 36 @5%; cofagrigus 36 @5%; krokorok 37 @4%; cofagrigus 37 @4%; krokorok 37 @1%; cofagrigus 37 @1% |
| c (587) | walk | White | — | 3% | krokorok 47 @20%; sandslash 47 @20%; cofagrigus 48 @10%; onix 48 @10%; krokorok 48 @10%; sandslash 49 @10%; cofagrigus 49 @5%; onix 49 @5%; krokorok 49 @4%; cofagrigus 50 @4%; krokorok 50 @1%; cofagrigus 50 @1% |
| c (587) | walk | Black | — | 3% | krokorok 47 @20%; sandslash 47 @20%; cofagrigus 48 @10%; onix 48 @10%; krokorok 48 @10%; sandslash 49 @10%; cofagrigus 49 @5%; onix 49 @5%; krokorok 49 @4%; cofagrigus 50 @4%; krokorok 50 @1%; cofagrigus 50 @1% |
| d (588) | walk | White | — | 3% | claydol 47 @20% ×2; claydol 48 @10% ×2; claydol 49 @10% ×2; claydol 50 @5% ×2; claydol 50 @4% ×2; claydol 50 @1% ×2 |
| d (588) | walk | Black | — | 3% | claydol 47 @20% ×2; claydol 48 @10% ×2; claydol 49 @10% ×2; claydol 50 @5% ×2; claydol 50 @4% ×2; claydol 50 @1% ×2 |
| d (588) | static | White | — | — | volcarona 70 @100% |
| d (588) | static | Black | — | — | volcarona 70 @100% |

### Dados: striaton-city

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (576) | super-rod | White | — | 50% | goldeen 35–55 @40%; basculin-blue-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (576) | super-rod | Black | — | 50% | goldeen 35–55 @40%; basculin-red-striped 35–55 @40%; goldeen 35–55 @15%; goldeen 35–55 @4%; goldeen 35–55 @1% |
| setor sem nome (576) | surf | White | — | 3% | basculin-blue-striped 5–15 @60%; basculin-blue-striped 5–15 @30%; basculin-blue-striped 5–15 @5%; basculin-blue-striped 5–15 @4%; basculin-blue-striped 5–15 @1% |
| setor sem nome (576) | surf | Black | — | 3% | basculin-red-striped 5–15 @60%; basculin-red-striped 5–15 @30%; basculin-red-striped 5–15 @5%; basculin-red-striped 5–15 @4%; basculin-red-striped 5–15 @1% |
| setor sem nome (576) | super-rod-spots | White | — | — | goldeen 35–60 @40%; basculin-red-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (576) | super-rod-spots | Black | — | — | goldeen 35–60 @40%; basculin-blue-striped 35–60 @40%; seaking 35–70 @15%; seaking 45–70 @4%; seaking 45–70 @1% |
| setor sem nome (576) | surf-spots | White | — | — | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| setor sem nome (576) | surf-spots | Black | — | — | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |

### Dados: trial-chamber

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (613) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| setor sem nome (613) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| setor sem nome (613) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| setor sem nome (613) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |

### Dados: twist-mountain

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| b1f-3f (593) | walk | White | — | — | boldore 30 @10% |
| b1f-3f (593) | walk | White | season-autumn | — | boldore 28 @20%; gurdurr 28 @20%; boldore 29 @10%; gurdurr 30 @10%; cubchoo 28 @10%; boldore 30 @5%; woobat 29 @5%; boldore 31 @4%; woobat 30 @4%; cryogonal 31 @1%; woobat 31 @1% |
| b1f-3f (593) | walk | White | season-spring | — | boldore 28 @20%; gurdurr 28 @20%; boldore 29 @10%; gurdurr 30 @10%; cubchoo 28 @10%; boldore 30 @5%; woobat 29 @5%; boldore 31 @4%; woobat 30 @4%; cryogonal 31 @1%; woobat 31 @1% |
| b1f-3f (593) | walk | White | season-summer | — | boldore 28 @20%; gurdurr 28 @20%; boldore 29 @10%; gurdurr 30 @10%; woobat 28 @10%; boldore 31 @5%; woobat 29 @5%; cubchoo 28 @4%; woobat 30 @4%; cryogonal 28 @1%; woobat 31 @1% |
| b1f-3f (593) | walk | White | season-winter | — | cubchoo 28 @20%; boldore 29 @20%; gurdurr 29 @10%; cubchoo 29 @10%; cubchoo 30 @10%; cubchoo 31 @5%; woobat 28 @5%; cryogonal 31 @4%; woobat 29 @4%; cryogonal 31 @1%; woobat 30 @1% |
| b1f-3f (593) | walk | Black | — | — | boldore 30 @10% |
| b1f-3f (593) | walk | Black | season-autumn | — | boldore 28 @20%; gurdurr 28 @20%; boldore 29 @10%; gurdurr 30 @10%; cubchoo 28 @10%; boldore 30 @5%; woobat 29 @5%; boldore 31 @4%; woobat 30 @4%; cryogonal 31 @1%; woobat 31 @1% |
| b1f-3f (593) | walk | Black | season-spring | — | boldore 28 @20%; gurdurr 28 @20%; boldore 29 @10%; gurdurr 30 @10%; cubchoo 28 @10%; boldore 30 @5%; woobat 29 @5%; boldore 31 @4%; woobat 30 @4%; cryogonal 31 @1%; woobat 31 @1% |
| b1f-3f (593) | walk | Black | season-summer | — | boldore 28 @20%; gurdurr 28 @20%; boldore 29 @10%; gurdurr 30 @10%; woobat 28 @10%; boldore 31 @5%; woobat 29 @5%; cubchoo 28 @4%; woobat 30 @4%; cryogonal 28 @1%; woobat 31 @1% |
| b1f-3f (593) | walk | Black | season-winter | — | cubchoo 28 @20%; boldore 29 @20%; gurdurr 29 @10%; cubchoo 29 @10%; cubchoo 30 @10%; cubchoo 31 @5%; woobat 28 @5%; cryogonal 31 @4%; woobat 29 @4%; cryogonal 31 @1%; woobat 30 @1% |
| b1f-3f (593) | cave-spots | White | — | — | drilbur 28 @20% ×2; drilbur 29 @10% ×2; drilbur 30 @10% ×2; drilbur 31 @5% ×2; drilbur 31 @4% ×2; drilbur 31 @1% ×2 |
| b1f-3f (593) | cave-spots | Black | — | — | drilbur 28 @20% ×2; drilbur 29 @10% ×2; drilbur 30 @10% ×2; drilbur 31 @5% ×2; drilbur 31 @4% ×2; drilbur 31 @1% ×2 |

### Dados: undella-bay

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (619) | super-rod | White | — | — | remoraid 35–55 @40%; shellder 35–55 @40%; remoraid 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (619) | super-rod | Black | — | — | remoraid 35–55 @40%; shellder 35–55 @40%; remoraid 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (619) | surf | White | — | — | wingull 25–55 @60%; pelipper 25–55 @5%; pelipper 25–55 @4%; pelipper 25–55 @1% |
| setor sem nome (619) | surf | White | season-autumn | — | mantyke 25–55 @30% |
| setor sem nome (619) | surf | White | season-spring | — | mantyke 25–55 @30% |
| setor sem nome (619) | surf | White | season-summer | — | mantyke 25–55 @30% |
| setor sem nome (619) | surf | White | season-winter | — | spheal 25–55 @30% |
| setor sem nome (619) | surf | Black | — | — | wingull 25–55 @60%; pelipper 25–55 @5%; pelipper 25–55 @4%; pelipper 25–55 @1% |
| setor sem nome (619) | surf | Black | season-autumn | — | mantyke 25–55 @30% |
| setor sem nome (619) | surf | Black | season-spring | — | mantyke 25–55 @30% |
| setor sem nome (619) | surf | Black | season-summer | — | mantyke 25–55 @30% |
| setor sem nome (619) | surf | Black | season-winter | — | spheal 25–55 @30% |
| setor sem nome (619) | super-rod-spots | White | — | — | shellder 35–60 @40%; luvdisc 35–60 @40%; octillery 35–70 @15%; cloyster 45–70 @4%; cloyster 45–70 @1% |
| setor sem nome (619) | super-rod-spots | Black | — | — | shellder 35–60 @40%; luvdisc 35–60 @40%; octillery 35–70 @15%; cloyster 45–70 @4%; cloyster 45–70 @1% |
| setor sem nome (619) | surf-spots | White | — | — | wailmer 25–60 @60% |
| setor sem nome (619) | surf-spots | White | season-autumn | — | wailmer 25–60 @30%; mantine 35–70 @5%; wailord 35–70 @4%; wailord 35–70 @1% |
| setor sem nome (619) | surf-spots | White | season-spring | — | wailmer 25–60 @30%; mantine 35–70 @5%; wailord 35–70 @4%; wailord 35–70 @1% |
| setor sem nome (619) | surf-spots | White | season-summer | — | wailmer 25–60 @30%; mantine 35–70 @5%; wailord 35–70 @4%; wailord 35–70 @1% |
| setor sem nome (619) | surf-spots | White | season-winter | — | sealeo 25–60 @30%; wailord 35–70 @5%; walrein 35–70 @4%; walrein 35–70 @1% |
| setor sem nome (619) | surf-spots | Black | — | — | wailmer 25–60 @60% |
| setor sem nome (619) | surf-spots | Black | season-autumn | — | wailmer 25–60 @30%; mantine 35–70 @5%; wailord 35–70 @4%; wailord 35–70 @1% |
| setor sem nome (619) | surf-spots | Black | season-spring | — | wailmer 25–60 @30%; mantine 35–70 @5%; wailord 35–70 @4%; wailord 35–70 @1% |
| setor sem nome (619) | surf-spots | Black | season-summer | — | wailmer 25–60 @30%; mantine 35–70 @5%; wailord 35–70 @4%; wailord 35–70 @1% |
| setor sem nome (619) | surf-spots | Black | season-winter | — | sealeo 25–60 @30%; wailord 35–70 @5%; walrein 35–70 @4%; walrein 35–70 @1% |

### Dados: undella-town

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (654) | super-rod | White | — | 50% | remoraid 35–55 @40%; shellder 35–55 @40%; remoraid 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (654) | super-rod | Black | — | 50% | remoraid 35–55 @40%; shellder 35–55 @40%; remoraid 35–55 @15%; luvdisc 35–55 @4%; luvdisc 35–55 @1% |
| setor sem nome (654) | surf | White | — | 3% | wingull 25–55 @60%; mantyke 25–55 @30%; pelipper 25–55 @5%; pelipper 25–55 @4%; pelipper 25–55 @1% |
| setor sem nome (654) | surf | Black | — | 3% | wingull 25–55 @60%; mantyke 25–55 @30%; pelipper 25–55 @5%; pelipper 25–55 @4%; pelipper 25–55 @1% |
| setor sem nome (654) | super-rod-spots | White | — | — | shellder 35–60 @40%; luvdisc 35–60 @40%; octillery 35–70 @15%; cloyster 45–70 @4%; cloyster 45–70 @1% |
| setor sem nome (654) | super-rod-spots | Black | — | — | shellder 35–60 @40%; luvdisc 35–60 @40%; octillery 35–70 @15%; cloyster 45–70 @4%; cloyster 45–70 @1% |
| setor sem nome (654) | surf-spots | White | — | — | wailmer 25–60 @60%; corsola 25–60 @30%; mantine 35–70 @5%; mantine 35–70 @4%; mantine 35–70 @1% |
| setor sem nome (654) | surf-spots | Black | — | — | wailmer 25–60 @60%; corsola 25–60 @30%; mantine 35–70 @5%; mantine 35–70 @4%; mantine 35–70 @1% |
| setor sem nome (654) | npc-trade | White | season-summer, trade-cinccino | — | munchlax 60 @100% |
| setor sem nome (654) | npc-trade | Black | season-summer, trade-cinccino | — | munchlax 60 @100% |

### Dados: unova-victory-road

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| outside (598) | walk | White | — | 8% | rufflet 38 @20%; heatmor 37 @20%; rufflet 40 @10%; heatmor 38 @10%; mienfoo 38 @10%; heatmor 39 @10%; mienfoo 40 @5%; fraxure 40 @5%; rufflet 37 @4%; heatmor 40 @4%; rufflet 39 @1%; heatmor 40 @1% |
| outside (598) | walk | Black | — | 8% | vullaby 38 @20%; heatmor 37 @20%; vullaby 40 @10%; heatmor 38 @10%; mienfoo 38 @10%; heatmor 39 @10%; mienfoo 40 @5%; fraxure 40 @5%; vullaby 37 @4%; heatmor 40 @4%; vullaby 39 @1%; heatmor 40 @1% |
| unknown-area-53 (599) | walk | White | — | 6% | durant 37 @20%; boldore 39 @20%; durant 38 @10%; deino 38 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; deino 38 @5%; durant 40 @4%; deino 39 @4%; durant 40 @1%; deino 40 @1% |
| unknown-area-53 (599) | walk | Black | — | 6% | durant 37 @20%; boldore 39 @20%; durant 38 @10%; deino 38 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; deino 38 @5%; durant 40 @4%; deino 39 @4%; durant 40 @1%; deino 40 @1% |
| unknown-area-53 (599) | super-rod | White | — | 50% | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| unknown-area-53 (599) | super-rod | Black | — | 50% | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| unknown-area-53 (599) | surf | White | — | 3% | basculin-blue-striped 20–45 @60%; basculin-blue-striped 20–45 @30%; basculin-blue-striped 20–45 @5%; basculin-blue-striped 20–45 @4%; basculin-blue-striped 20–45 @1% |
| unknown-area-53 (599) | surf | Black | — | 3% | basculin-red-striped 20–45 @60%; basculin-red-striped 20–45 @30%; basculin-red-striped 20–45 @5%; basculin-red-striped 20–45 @4%; basculin-red-striped 20–45 @1% |
| unknown-area-53 (599) | cave-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-53 (599) | cave-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-53 (599) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| unknown-area-53 (599) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| unknown-area-53 (599) | surf-spots | White | — | — | basculin-red-striped 20–50 @60%; basculin-red-striped 20–50 @30%; basculin-red-striped 20–50 @5%; basculin-red-striped 20–50 @4%; basculin-red-striped 20–50 @1% |
| unknown-area-53 (599) | surf-spots | Black | — | — | basculin-blue-striped 20–50 @60%; basculin-blue-striped 20–50 @30%; basculin-blue-striped 20–50 @5%; basculin-blue-striped 20–50 @4%; basculin-blue-striped 20–50 @1% |
| unknown-area-54 (600) | walk | White | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-54 (600) | walk | Black | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-54 (600) | grass-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-54 (600) | grass-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-55 (601) | walk | White | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-55 (601) | walk | Black | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-55 (601) | grass-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-55 (601) | grass-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| 4f-middle-room (602) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 42 @4%; durant 42 @1%; woobat 42 @1% |
| 4f-middle-room (602) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 42 @4%; durant 42 @1%; woobat 42 @1% |
| 4f-middle-room (602) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| 4f-middle-room (602) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| 4f-middle-room (602) | static | White | — | — | terrakion 42 @100% |
| 4f-middle-room (602) | static | Black | — | — | terrakion 42 @100% |
| unknown-area-57 (603) | walk | White | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-57 (603) | walk | Black | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-57 (603) | grass-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-57 (603) | grass-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| 1f-unknown-room (604) | walk | White | — | 6% | durant 37 @20%; boldore 39 @20%; durant 38 @10%; deino 38 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; deino 38 @5%; durant 40 @4%; deino 39 @4%; durant 40 @1%; deino 40 @1% |
| 1f-unknown-room (604) | walk | Black | — | 6% | durant 37 @20%; boldore 39 @20%; durant 38 @10%; deino 38 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; deino 38 @5%; durant 40 @4%; deino 39 @4%; durant 40 @1%; deino 40 @1% |
| 1f-unknown-room (604) | super-rod | White | — | 50% | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| 1f-unknown-room (604) | super-rod | Black | — | 50% | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| 1f-unknown-room (604) | surf | White | — | 3% | basculin-blue-striped 20–45 @60%; basculin-blue-striped 20–45 @30%; basculin-blue-striped 20–45 @5%; basculin-blue-striped 20–45 @4%; basculin-blue-striped 20–45 @1% |
| 1f-unknown-room (604) | surf | Black | — | 3% | basculin-red-striped 20–45 @60%; basculin-red-striped 20–45 @30%; basculin-red-striped 20–45 @5%; basculin-red-striped 20–45 @4%; basculin-red-striped 20–45 @1% |
| 1f-unknown-room (604) | cave-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| 1f-unknown-room (604) | cave-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| 1f-unknown-room (604) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| 1f-unknown-room (604) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 35–70 @15%; poliwrath 45–70 @4%; poliwrath 45–70 @1% |
| 1f-unknown-room (604) | surf-spots | White | — | — | basculin-red-striped 20–50 @60%; basculin-red-striped 20–50 @30%; basculin-red-striped 20–50 @5%; basculin-red-striped 20–50 @4%; basculin-red-striped 20–50 @1% |
| 1f-unknown-room (604) | surf-spots | Black | — | — | basculin-blue-striped 20–50 @60%; basculin-blue-striped 20–50 @30%; basculin-blue-striped 20–50 @5%; basculin-blue-striped 20–50 @4%; basculin-blue-striped 20–50 @1% |
| unknown-area-59 (605) | walk | White | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-59 (605) | walk | Black | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-59 (605) | grass-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-59 (605) | grass-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-60 (606) | walk | White | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-60 (606) | walk | Black | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-60 (606) | grass-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-60 (606) | grass-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-61 (607) | walk | White | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-61 (607) | walk | Black | — | 3% | durant 37 @20%; boldore 37 @20%; durant 38 @10%; boldore 39 @10%; woobat 37 @10%; mienfoo 39 @10%; durant 39 @5%; woobat 38 @5%; durant 40 @4%; woobat 39 @4%; durant 40 @1%; woobat 40 @1% |
| unknown-area-61 (607) | grass-spots | White | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-61 (607) | grass-spots | Black | — | — | excadrill 37 @20% ×2; excadrill 38 @10% ×2; excadrill 39 @10% ×2; excadrill 40 @5% ×2; excadrill 40 @4% ×2; excadrill 40 @1% ×2 |
| unknown-area-62 (608) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-62 (608) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-62 (608) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-62 (608) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-63 (609) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-63 (609) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-63 (609) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-63 (609) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-64 (610) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-64 (610) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-64 (610) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-64 (610) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-65 (611) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-65 (611) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-65 (611) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-65 (611) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-66 (612) | walk | White | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-66 (612) | walk | Black | — | 3% | durant 39 @20%; boldore 39 @20%; durant 40 @10%; boldore 41 @10%; woobat 39 @10%; mienfoo 41 @10%; durant 41 @5%; woobat 40 @5%; durant 42 @4%; woobat 41 @4%; durant 42 @1%; woobat 42 @1% |
| unknown-area-66 (612) | grass-spots | White | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |
| unknown-area-66 (612) | grass-spots | Black | — | — | excadrill 39 @20% ×2; excadrill 40 @10% ×2; excadrill 41 @10% ×2; excadrill 42 @5% ×2; excadrill 42 @4% ×2; excadrill 42 @1% ×2 |

### Dados: village-bridge

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (621) | walk | White | — | 8% | golduck 47 @20%; bibarel 47 @20%; zangoose 48 @10%; seviper 48 @10%; rufflet 48 @10%; rufflet 50 @10%; golduck 49 @5%; bibarel 49 @5%; zangoose 50 @4%; seviper 50 @4%; zangoose 50 @1%; seviper 50 @1% |
| setor sem nome (621) | walk | Black | — | 8% | golduck 47 @20%; bibarel 47 @20%; zangoose 48 @10%; seviper 48 @10%; vullaby 48 @10%; vullaby 50 @10%; golduck 49 @5%; bibarel 49 @5%; zangoose 50 @4%; seviper 50 @4%; zangoose 50 @1%; seviper 50 @1% |
| setor sem nome (621) | super-rod | White | — | 50% | carvanha 35–55 @40%; basculin-blue-striped 35–55 @40%; carvanha 35–55 @15%; carvanha 35–55 @4%; carvanha 35–55 @1% |
| setor sem nome (621) | super-rod | Black | — | 50% | carvanha 35–55 @40%; basculin-red-striped 35–55 @40%; carvanha 35–55 @15%; carvanha 35–55 @4%; carvanha 35–55 @1% |
| setor sem nome (621) | surf | White | — | 3% | basculin-blue-striped 25–55 @60%; basculin-blue-striped 25–55 @30%; basculin-blue-striped 25–55 @5%; basculin-blue-striped 25–55 @4%; basculin-blue-striped 25–55 @1% |
| setor sem nome (621) | surf | Black | — | 3% | basculin-red-striped 25–55 @60%; basculin-red-striped 25–55 @30%; basculin-red-striped 25–55 @5%; basculin-red-striped 25–55 @4%; basculin-red-striped 25–55 @1% |
| setor sem nome (621) | dark-grass | White | — | — | golduck 57 @20%; bibarel 57 @20%; zangoose 58 @10%; seviper 58 @10%; braviary 58 @10%; braviary 60 @10%; golduck 59 @5%; bibarel 59 @5%; zangoose 60 @4%; seviper 60 @4%; zangoose 60 @1%; seviper 60 @1% |
| setor sem nome (621) | dark-grass | Black | — | — | golduck 57 @20%; bibarel 57 @20%; zangoose 58 @10%; seviper 58 @10%; mandibuzz 58 @10%; mandibuzz 60 @10%; golduck 59 @5%; bibarel 59 @5%; zangoose 60 @4%; seviper 60 @4%; zangoose 60 @1%; seviper 60 @1% |
| setor sem nome (621) | grass-spots | White | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; audino 50 @4% ×2; audino 50 @1% ×2 |
| setor sem nome (621) | grass-spots | Black | — | — | audino 47 @20% ×2; emolga 48 @10%; audino 48 @10%; audino 49 @10%; audino 50 @10%; audino 50 @5% ×2; audino 50 @4% ×2; audino 50 @1% ×2 |
| setor sem nome (621) | super-rod-spots | White | — | — | carvanha 35–60 @40%; basculin-red-striped 35–60 @40%; sharpedo 35–70 @15%; sharpedo 45–70 @4%; sharpedo 45–70 @1% |
| setor sem nome (621) | super-rod-spots | Black | — | — | carvanha 35–60 @40%; basculin-blue-striped 35–60 @40%; sharpedo 35–70 @15%; sharpedo 45–70 @4%; sharpedo 45–70 @1% |
| setor sem nome (621) | surf-spots | White | — | — | basculin-red-striped 25–60 @60%; basculin-red-striped 25–60 @30%; basculin-red-striped 35–70 @5%; lapras 35–70 @4%; lapras 35–70 @1% |
| setor sem nome (621) | surf-spots | Black | — | — | basculin-blue-striped 25–60 @60%; basculin-blue-striped 25–60 @30%; basculin-blue-striped 35–70 @5%; lapras 35–70 @4%; lapras 35–70 @1% |

### Dados: wellspring-cave

| Subárea (ID fonte) | Método | Versão | Condições | Taxa de início | Pokémon, níveis e pesos dos slots |
|---|---|---|---|---:|---|
| setor sem nome (626) | walk | White | — | 3% | roggenrola 10 @20%; woobat 10 @20%; roggenrola 11 @10% ×2; woobat 11 @10% ×2; roggenrola 12 @5%; woobat 12 @5%; roggenrola 13 @4%; woobat 13 @4%; roggenrola 13 @1%; woobat 13 @1% |
| setor sem nome (626) | walk | Black | — | 3% | roggenrola 10 @20%; woobat 10 @20%; roggenrola 11 @10% ×2; woobat 11 @10% ×2; roggenrola 12 @5%; woobat 12 @5%; roggenrola 13 @4%; woobat 13 @4%; roggenrola 13 @1%; woobat 13 @1% |
| setor sem nome (626) | super-rod | White | — | 50% | poliwag 35–55 @40%; basculin-blue-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| setor sem nome (626) | super-rod | Black | — | 50% | poliwag 35–55 @40%; basculin-red-striped 35–55 @40%; poliwhirl 35–55 @15%; poliwag 35–55 @4%; poliwag 35–55 @1% |
| setor sem nome (626) | surf | White | — | 3% | basculin-blue-striped 5–15 @60%; basculin-blue-striped 5–15 @30%; basculin-blue-striped 5–15 @5%; basculin-blue-striped 5–15 @4%; basculin-blue-striped 5–15 @1% |
| setor sem nome (626) | surf | Black | — | 3% | basculin-red-striped 5–15 @60%; basculin-red-striped 5–15 @30%; basculin-red-striped 5–15 @5%; basculin-red-striped 5–15 @4%; basculin-red-striped 5–15 @1% |
| setor sem nome (626) | cave-spots | White | — | — | drilbur 10 @20% ×2; drilbur 11 @10% ×2; drilbur 12 @10% ×2; drilbur 13 @5% ×2; drilbur 13 @4% ×2; drilbur 13 @1% ×2 |
| setor sem nome (626) | cave-spots | Black | — | — | drilbur 10 @20% ×2; drilbur 11 @10% ×2; drilbur 12 @10% ×2; drilbur 13 @5% ×2; drilbur 13 @4% ×2; drilbur 13 @1% ×2 |
| setor sem nome (626) | super-rod-spots | White | — | — | poliwhirl 35–60 @40%; basculin-red-striped 35–60 @40%; poliwhirl 35–60 @15%; poliwrath 35–60 @4%; poliwrath 35–60 @1% |
| setor sem nome (626) | super-rod-spots | Black | — | — | poliwhirl 35–60 @40%; basculin-blue-striped 35–60 @40%; poliwhirl 35–60 @15%; poliwrath 35–60 @4%; poliwrath 35–60 @1% |
| setor sem nome (626) | surf-spots | White | — | — | basculin-red-striped 5–20 @60%; basculin-red-striped 5–20 @30%; basculin-red-striped 5–20 @5%; basculin-red-striped 5–20 @4%; basculin-red-striped 5–20 @1% |
| setor sem nome (626) | surf-spots | Black | — | — | basculin-blue-striped 5–20 @60%; basculin-blue-striped 5–20 @30%; basculin-blue-striped 5–20 @5%; basculin-blue-striped 5–20 @4%; basculin-blue-striped 5–20 @1% |

## Apêndice de treinadores: cruzamento do catálogo existente

O [catálogo de batalhas do projeto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/site/public/data/planned-battles-unova.json) (blob 6cb56ab0e7baeaa078022d8d75b6c60a887ee4b1) tem **615 fichas**, **43 com indicação de local** e **572 sem local verificado**. O catálogo registra times de referência, não fornece evento, coordenada, luta ativa ou disponibilidade por capítulo. Não preencher os 572 por nome ou espécie: nomes se repetem. Cruzar os registros com a cena BW1 e a variante de capítulo/inicial, confirmar método de combate e fala, depois usar apenas aproximações nativas válidas. Variantes Black não entram na campanha White.

Correção de campo BW1: School Kid Al (registro 3) está na [Rota 3](https://altissimo1.github.io/Main-Series/Unova-Locations/route-3.html), não na Rota 2 indicada pelo catálogo bruto. Na [Rota 2](https://serebii.net/pokearth/unova/route2.shtml), os treinadores comuns de referência são Jimmy, Mali e Roland (registro 85).

A tabela abaixo é uma fila de cruzamento: campo “Área” é indicação do catálogo com a correção de Al acima, não prova de coordenada no MapID. Times vazios de Subway são registros internos, não equipes jogáveis. A campanha acima prevalece para o par lendário, rematches e a ordem de Alder.

| Área de referência | Treinador / variante | Versão | Registro | Equipe de referência |
|---|---|---|---|---|
| Accumula Town | N · Primeiro combate · Accumula Town | Pokémon Black / White | Registro 64 | Purrloin Nv. 7 |
| Battle Subway | Emmet · Registro da instalação de batalha | Pokémon Black / White | Registro 614 | A conferir |
| Battle Subway | Ingo · Registro da instalação de batalha | Pokémon Black / White | Registro 406 | A conferir |
| Castelia City | Burgh · Ginásio | Pokémon Black / White | Registro 22 | Whirlipede Nv. 21; Dwebble Nv. 21; Leavanny Nv. 23 |
| Castelia City | Morimoto · Pós-jogo | Pokémon Black / White | Registro 542 | Liepard Nv. 75; Simipour Nv. 75; Simisear Nv. 75; Simisage Nv. 75; Swoobat Nv. 75; Zebstrika Nv. 77 |
| Castelo de N | Ghetsis · Final da história | Pokémon Black / White | Registro 232 | Cofagrigus Nv. 52; Bouffalant Nv. 52; Seismitoad Nv. 52; Bisharp Nv. 52; Eelektross Nv. 52; Hydreigon Nv. 54 |
| Castelo de N | N · Final da história | Pokémon White | Registro 586 | Reshiram Nv. 52; Carracosta Nv. 50; Vanilluxe Nv. 50; Archeops Nv. 50; Zoroark Nv. 50; Klinklang Nv. 50 |
| Castelo de N | N · Final da história | Pokémon Black | Registro 587 | Zekrom Nv. 52; Carracosta Nv. 50; Vanilluxe Nv. 50; Archeops Nv. 50; Zoroark Nv. 50; Klinklang Nv. 50 (excluir da montagem White quando a diferença de edição for aplicável) |
| Chargestone Cave | N · Equipe de referência · Registro 218 | Pokémon Black / White | Registro 218 | Boldore Nv. 28; Ferroseed Nv. 28; Joltik Nv. 28; Klink Nv. 28 |
| Driftveil City | Clay · Ginásio | Pokémon Black / White | Registro 24 | Krokorok Nv. 29; Palpitoad Nv. 29; Excadrill Nv. 31 |
| Icirrus City | Brycen · Ginásio | Pokémon Black / White | Registro 131 | Vanillish Nv. 37; Cryogonal Nv. 37; Beartic Nv. 39 |
| Liga Pokémon | Alder · Pós-jogo | Pokémon Black / White | Registro 407 | Accelgor Nv. 75; Bouffalant Nv. 75; Druddigon Nv. 75; Vanilluxe Nv. 75; Escavalier Nv. 75; Volcarona Nv. 77 |
| Liga Pokémon | Caitlin · Primeiro desafio | Pokémon Black / White | Registro 231 | Reuniclus Nv. 48; Musharna Nv. 48; Sigilyph Nv. 48; Gothitelle Nv. 50 |
| Liga Pokémon | Caitlin · Revanche | Pokémon Black / White | Registro 566 | Musharna Nv. 71; Sigilyph Nv. 71; Bronzong Nv. 71; Reuniclus Nv. 71; Gothitelle Nv. 71; Metagross Nv. 73 |
| Liga Pokémon | Grimsley · Primeiro desafio | Pokémon Black / White | Registro 230 | Scrafty Nv. 48; Liepard Nv. 48; Krookodile Nv. 48; Bisharp Nv. 50 |
| Liga Pokémon | Grimsley · Revanche | Pokémon Black / White | Registro 565 | Sharpedo Nv. 71; Liepard Nv. 71; Scrafty Nv. 71; Drapion Nv. 71; Krookodile Nv. 71; Bisharp Nv. 73 |
| Liga Pokémon | Marshal · Primeiro desafio | Pokémon Black / White | Registro 229 | Throh Nv. 48; Sawk Nv. 48; Conkeldurr Nv. 48; Mienshao Nv. 50 |
| Liga Pokémon | Marshal · Revanche | Pokémon Black / White | Registro 564 | Breloom Nv. 71; Sawk Nv. 71; Throh Nv. 71; Toxicroak Nv. 71; Mienshao Nv. 71; Conkeldurr Nv. 73 |
| Liga Pokémon | Shauntal · Primeiro desafio | Pokémon Black / White | Registro 228 | Cofagrigus Nv. 48; Jellicent Nv. 48; Golurk Nv. 48; Chandelure Nv. 50 |
| Liga Pokémon | Shauntal · Revanche | Pokémon Black / White | Registro 563 | Cofagrigus Nv. 71; Jellicent Nv. 71; Froslass Nv. 71; Drifblim Nv. 71; Golurk Nv. 71; Chandelure Nv. 73 |
| Mistralton City | Skyla · Ginásio | Pokémon Black / White | Registro 25 | Swoobat Nv. 33; Unfezant Nv. 33; Swanna Nv. 35 |
| Nacrene City | Lenora · Ginásio | Pokémon Black / White | Registro 21 | Herdier Nv. 18; Watchog Nv. 20 |
| Nacrene City | N · Equipe de referência · Registro 65 | Pokémon Black / White | Registro 65 | Pidove Nv. 13; Tympole Nv. 13; Timburr Nv. 13 |
| Nimbasa City | Elesa · Ginásio | Pokémon Black / White | Registro 23 | Emolga Nv. 25; Emolga Nv. 25; Zebstrika Nv. 27 |
| Nimbasa City | N · Equipe de referência · Registro 89 | Pokémon Black / White | Registro 89 | Sandile Nv. 22; Darumaka Nv. 22; Scraggy Nv. 22; Sigilyph Nv. 22 |
| Nuvema Town · quarto do protagonista | Bianca · Abertura · jogador com Tepig | Pokémon Black / White | Registro 59 | Oshawott Nv. 5 |
| Nuvema Town · quarto do protagonista | Bianca · Abertura · jogador com Oshawott | Pokémon Black / White | Registro 60 | Snivy Nv. 5 |
| Nuvema Town · quarto do protagonista | Bianca · Abertura · jogador com Snivy | Pokémon Black / White | Registro 61 | Tepig Nv. 5 |
| Nuvema Town · quarto do protagonista | Cheren · Abertura · jogador com Snivy | Pokémon Black / White | Registro 53 | Tepig Nv. 5 |
| Nuvema Town · quarto do protagonista | Cheren · Abertura · jogador com Tepig | Pokémon Black / White | Registro 54 | Oshawott Nv. 5 |
| Nuvema Town · quarto do protagonista | Cheren · Abertura · jogador com Oshawott | Pokémon Black / White | Registro 55 | Snivy Nv. 5 |
| Opelucid City | Drayden · Ginásio | Pokémon Black | Registro 133 | Fraxure Nv. 41; Druddigon Nv. 41; Haxorus Nv. 43 (excluir da montagem White quando a diferença de edição for aplicável) |
| Opelucid City | Iris · Ginásio | Pokémon White | Registro 132 | Fraxure Nv. 41; Druddigon Nv. 41; Haxorus Nv. 43 |
| Rota 3 | Al · Equipe de referência · Registro 3 | Pokémon Black / White | Registro 3 | Blitzle Nv. 13 |
| Rota 2 | Jimmy · Equipe de referência · Registro 1 | Pokémon Black / White | Registro 1 | Patrat Nv. 7 |
| Rota 2 | Mali · Equipe de referência · Registro 2 | Pokémon Black / White | Registro 2 | Purrloin Nv. 7 |
| Rota 2 · entrada de Striaton | Bianca · Rota 2 · jogador com Tepig | Pokémon Black / White | Registro 498 | Lillipup Nv. 6; Oshawott Nv. 7 |
| Rota 2 · entrada de Striaton | Bianca · Rota 2 · jogador com Oshawott | Pokémon Black / White | Registro 499 | Lillipup Nv. 6; Snivy Nv. 7 |
| Rota 2 · entrada de Striaton | Bianca · Rota 2 · jogador com Snivy | Pokémon Black / White | Registro 500 | Lillipup Nv. 6; Tepig Nv. 7 |
| Striaton City | Chili · Ginásio · inicial Snivy | Pokémon Black / White | Registro 11 | Lillipup Nv. 12; Pansear Nv. 14 |
| Striaton City | Cilan · Ginásio · inicial Oshawott | Pokémon Black / White | Registro 12 | Lillipup Nv. 12; Pansage Nv. 14 |
| Striaton City | Cress · Ginásio · inicial Tepig | Pokémon Black / White | Registro 13 | Lillipup Nv. 12; Panpour Nv. 14 |
| Undella Town | Cynthia · Pós-jogo | Pokémon Black / White | Registro 567 | Spiritomb Nv. 75; Eelektross Nv. 75; Milotic Nv. 75; Braviary Nv. 75; Lucario Nv. 75; Garchomp Nv. 77 |

## Checklist por rodada

- [ ] Relação de receitas e arte com revisão fixada, deltas e licenças.
- [ ] Portas ida/volta, guardas negativas e acessos sem travar o jogador.
- [ ] NPCs e itens em tiles de aproximação válidos; combate e coleta persistem após Continuar.
- [ ] Máscaras aprovadas e tabelas White checadas no PBS; nenhum spawn indevido.
- [ ] Campanha completa, segundo dragão, NPC regional e pacote incremental Windows testados.
- [ ] Só então preparar Android e divulgar locais com evidência nativa.
