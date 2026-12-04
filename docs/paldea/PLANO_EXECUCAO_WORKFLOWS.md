# Paldea: execução por workflows

Escopo: campanha base de Pokémon Scarlet/Violet no perfil MapID, com
expansões medidas à parte. Branch de QA independente, sem alteração da
`main`, do Blue-Story, do instalador, do Android, de saves do usuário ou do
registro central. NPC inter-regional é outra entrega. Não usar Codex.
Programação não espera pela validação manual do usuário.

## Ponto de partida e fontes

- [PD02: inventário e progressão](../PALDEA_PD02_INVENTARIO_E_PROGRESSAO.md),
  [PD03: desenho do prólogo](../PALDEA_PD03_DESENHO_E_PRIMEIRO_RECORTE.md),
  [PD04: aceitação](../PALDEA_PD04_VALIDACAO_E_HANDOFF.md) e
  [PD05: atlas visual e tiles de Kanto](../PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md).
- [Cabo Poco C01/8000](../PALDEA_PD06_CABO_POCO_PILOTO_TILESET_KANTO.md):
  [Game.exe CP02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47251389067),
  132 passos, seis bloqueios e retorno. Prova só do terreno; não há
  inicial, batalha, Novo Jogo regional, visita pelo NPC ou jogo publicado.
- [Três histórias e Treasure Hunt (Pokémon, anúncio oficial)](https://press.pokemon.com/en-NZ/NEW-CHARACTERS-POKEMON-AND-FEATURES-REVEALED-FOR-POKEMON-SCARLET-AND-POKEMON-VI)
  e [liberdade de ordem (Nintendo)](https://www.nintendo.com/us/store/products/70010000053966/).
  Para cada mapa, usar vistas de chegada e retorno, bordas, relevo e marcos
  documentados no PD05; para qualquer lacuna, arquivar URL e o trecho
  observado, sem transformar o mapa regional em escala exata.
- Não importar mapas nem embutir mídia de Scarlet/Violet. Desenhar
  originais 2D com o tileset/autotiles de Kanto já montados no projeto.
  Pinçar a paleta pela identidade do mapa-âncora e conferir hashes das
  artes/tabelas, não supor o índice. Não criar interiores para NPCs sem
  história, item, evento ou serviço. Fachadas não contam como interiores.
- Antes de gerar um arquivo, conferir o [registro central](../MAPIDS_REGISTRO_CENTRAL.md),
  o [manifesto de reservas](../../qa/mapid_lab/extended_registry.json)
  e o [catálogo candidato](../../qa/mapid_lab/paldea_lab_candidate.json).
  Cabo Poco, Poco Path, Inlet Grotto e farol inicial já têm 8000, 8028,
  8029 e 8030. Reservado não é montado. Em ausência, divergência ou
  colisão física/lógica, parar só aquele mapa e reportar; nenhum novo
  ID ou promoção será feito por este plano ou por seus geradores.

## Campanha base: 20 portões fixos

A sequência abaixo ordena entregas técnicas, não impõe ordem de jogador.
Após A05, os três arcos podem avançar em paralelo, em arquivos separados;
junções, estados e composição nativa são serializados. Dentro de cada
célula, repetir o gate individual por cidade, prova, rota ou evento.

| Gate | Entrega que fecha o portão | Prova de aceite |
| --- | --- | --- |
| A01 | Cabo Poco exterior original | Windows isolado: duas fachadas, quintal, praia/quadra, duas escadas, ida/volta e saídas inativas. **CP02 aprovado**. |
| A02 | Poco Path, costa e primeira junção 8000↔8028 | Terreno original: partida pelo sul, curva, pasto, mirante e aproximação do farol; dois sentidos no Game.exe e retorno aprovados em [A02b](A02B_CABO_POCO_SEAM_CANDIDATO_QA.md), sem integração. Norte/atalho para praia continuam bloqueados. |
| A03 | Inlet Grotto, praia baixa, farol, prólogo jogável | Casa do jogador e fôlego de prólogo: escolher inicial uma vez, rival e primeiro encontro de montaria, corredor pela caverna, subida/saída ao farol; battle de Arven e cura quando couber. Visitante não perde time e evento não dá montaria à party. |
| A04 | Área Sul 1, Los Platos e Mesagoza/academia | Percurso a pé ida/volta; Centro funcional, acessos sul/leste/oeste e respawn seguro; nenhuma travessia para setores não montados. |
| A05 | Treasure Hunt, três contratos de progresso e serviços iniciais | Abrir os três arcos sem exigir Katy; eventos idempotentes; voo só a pontos já visitados, sem transpor portões narrativos. |
| A06 | Victory Road oeste inicial: Katy/Cortondo e Kofu/Cascarrafa–Porto Marinada | Oliveroll completo; carteira e leilão antes da luta; primeira insígnia/esmeralda uma vez, recompensa sem duplicação. |
| A07 | Victory Road leste: Brassius/Artazon e Iono/Levincia | Sunflora e Mr. Walksabout, equipes e progressão próprias; voltar a cada cidade sem reiniciar prova. |
| A08 | Victory Road interior: Larry/Medali e Tulip/Alfornada | Pedido secreto e prova dos sentimentos; acessos de caverna sem teleporte; Larry de ginásio não compartilha estado com o da Elite. |
| A09 | Victory Road norte: Ryme/Montenevera e Grusha/Glaseado | Batalhas em dupla, descida de neve e passagem de montanha; oito vitórias locais distintas, sem usar medalha de Titã/Star. |
| A10 | Pokémon League/Nemona | Teste de ingresso; Rika, Poppy, Larry Voador, Hassel e Geeta; encerramento contra Nemona e retorno. Conferir derrota, estado e recompensa única. |
| A11 | Path of Legends inicial: Klawf e Bombirdier | Stony Cliff e Open Sky; cenas pós-luta com Arven/Herba liberam DASH e SURF local. Antes delas, os atalhos ficam fechados mesmo com HM externo. |
| A12 | Path of Legends intermediário: Orthworm e Titã do Asado | HIGH_JUMP e GLIDE após suas provas. Great Tusk/Iron Treads conforme edição, um único estado, sem voo livre. |
| A13 | Path of Legends final: Dondozo/Tatsugiri e Arven | Cumprir fases de False Dragon, ganhar CLIMB no momento certo e encerrar a trilha no farol após os cinco. |
| A14 | Starfall Street inicial: Giacomo/Segin e Mela/Schedar | Um portão, prova de Star Barrage, Starmobile, derrota/retorno e saída por base; progresso separado da Liga. |
| A15 | Starfall Street intermediário: Atticus/Navi e Ortega/Ruchbah | Tagtree e Área Norte 3; detectar domínio e travessia próprios, mesmo padrão de bases sem copiar evento. |
| A16 | Starfall Street final: Eri/Caph, Clavell e Penny | Área Norte 2; cinco conclusões únicas, encerramento de Clavell e Cassiopeia, retorno à academia. |
| A17 | Cobertura de setores e serviços base | Conferir as 15 áreas de província nomeadas, caminhos complementares, Centros e encontros aplicáveis. Santuários/estacas e encontros opcionais utilizáveis sem prêmio repetido; áreas sem referência/licença continuam marcadas como lacuna, nunca substituídas por placeholder contado. |
| A18 | The Way Home: Zero Gate, descida e estações 1–4 | Zero Gate só abre com os três arcos encerrados. Quatro estações com marcos persistentes e retorno seguro; nem nado, planar nem viagem furam acesso. |
| A19 | Zero Lab, clímax Sada/Turo e final base | Ordem das estações, confronto da edição e sequência narrativa da montaria, retorno e final único. Forma narrativa não vira liberação antecipada na party. |
| A20 | Pós-jogo base e campanha integrada de QA | Revanche dos oito ginásios, Academy Ace Tournament e respectivos serviços; jogar prólogo→três arcos→final com save de teste, retorno, estados íntegros e regressão de outras regiões. |

## Expansões separadas da campanha base: 5 portões

| Gate | Entrega | Regra |
| --- | --- | --- |
| X01 | Kitakami: Mossui, estrada, Hall, festival e lenda de Ogerpon | Após Treasure Hunt; entradas/saídas próprias, caminho físico e provas de salvamento. |
| X02 | Kitakami: Loyal Three, Carmine/Kieran e ramo Bloodmoon | Provas de encontros e itens; Bloodmoon opcional não é requisito inventado para conclusão base. |
| X03 | Blueberry: academia, Terarium e BB League | Após base + The Teal Mask; biomas distintos, BP/serviços e provas da BB League. Amarys não concede voo livre antes da hora. |
| X04 | Pós-Blueberry: Area Zero Underdepths/Terapagos | Acesso próprio via Zero Lab, profundezas, Stellar e captura/retorno sem alterar o final base. |
| X05 | Epílogo Mochi Mayhem/Pecharunt | Gatilhos auditados de expansão e torneio, distribuição local documentada; nada depende de conta Nintendo/Mystery Gift. |

## Como rodar e corrigir

1. Em cada portão, fixar revisão de entrada, identidade(es) ocupada(s) no
   perfil, saídas, terreno e evento de cada área. Fazer primeiro o lote
   mínimo no ramo Paldea; arte/terreno que depende só do atlas não precisa
   esperar batalha ou UI. Tabelas compartilhadas e instalador ficam fora.
2. CI leve: conferir reservas, colisões, fidelidade do grafo aos marcos,
   ida/volta por cada conexão que declara retorno, caps que não levam a
   mapas ausentes, hashes de paleta, blocos Ruby/Python e testes de estado,
   bloqueios, perda e recompensa repetida. Validação sintética não é Game.exe.
3. Windows nativo somente em fila de um job pesado: precompilar a base
   sem Paldea, fixar os hashes que o compilador legitimamente normalizou,
   montar numa pasta descartável e provar que outras regiões, conexões
   e paletas não mudaram. No Game.exe, caminhar e acionar os eventos sem
   reposição durante a travessia, testar os casos liberado/bloqueado
   e reabrir saves sintéticos quando a fase mexer em estado persistente.
4. Publicar só recibo de teste: SHA, Action/job, mapas, coordenadas,
   percurso, eventos, resultado e o que ficou fora; nunca arquivos do
   jogo, saves reais ou artes-fonte. Ao falhar, registrar primeira causa
   confirmada, desfazer apenas o lote descartável em caso de disco parcial,
   ajustar no ramo dono e repetir gate afetado. Nunca copiar sobre
   instalação real ou usar ID de outra região como saída temporária.
5. Só subir a fase após sua prova; fases independentes continuam no
   ramo, sem encobrir a falha. Ao avançar, usar última revisão aprovada.
   Se for acesso/fonte indisponível, manter o mapa selado, preservar o
   estado aprovado e avisar o bloqueio e a próxima atividade que não depende dele.
   Cadência de status aplicada pelo controlador da fila, não pelo jogo.

## Como medir sem travar o indicador

- **Programação base:** portões com todos os componentes realmente
  codificados / **20**. Dentro do portão atual, relatar também entregas
  objetivas (mapas, portas em dois sentidos, batalhas ou estados)
  concluídas/previstas, sem transformar um subconjunto em porcentagem
  regional. Com CP02, **1/20 = 5%** para o escopo acima.
- **Validado em QA:** portões que também passaram todos os testes
  aplicáveis na revisão certa / **20**. CP02 valida somente A01:
  **1/20 = 5%**. Não é a porcentagem de campanha instalada ou publicada.
- **Mapas jogáveis:** contar por ID, não por eventos ou ficheiros.
  Indicador principal é mapa acessível ao jogador na integração corrente,
  sem depender de seed ou reposição de teste, sobre as **88 referências**
  registradas no catálogo regional (inclui DLC; não representa só a base).
  No início **0/88 integrados**; em separado, **1 terreno caminhável em
  QA** (Cabo Poco). Rascunho da planta ou mapa fechado de propósito não conta
  como acessível. Registrar IDs e evidência de cada acréscimo.
- **Expansões:** programação e validado / **5**, fora dos 20 da base.
  Sem recalcular o histórico quando uma fase é repartida em tarefas.

**Últimos marcos:** o [teste Windows A04d](A04D_AREA_ONE_LOS_PLATOS_CANDIDATO_QA.md)
aprovou três ligações de ida e volta entre Área Sul 1 e Los Platos;
o [teste Windows A04g](A04G_MESAGOZA_NATIVO_APENAS_TERRENO.md) confirmou
172 passos em Mesagoza, incluindo subida/descida da escadaria e quatro
caps bloqueados. São **6 terrenos caminháveis em QA**, não seis mapas
integrados ao jogo. O último gate completo permanece A02b:
**2/20 (10%)** programados e **2/20 (10%)** validados em QA, com
**0/88** integrados ao instalador. A03 ainda depende da gruta e do
farol. A04 ainda exige corredor completo, entrada de Mesagoza com
Nemona, portões/academia, serviços e recuperação segura.

**Regra de versões no mesmo save (adaptação Blue):** ver a [escolha de
Koraidon/Miraidon e revisita após a Liga](VARIANTES_KORAIDON_MIRAIDON_MESMO_SAVE.md).
Os marcos de Liga local, três arcos, The Way Home e Kitakami não são
equivalentes; essa regra não impede a execução da A04 e não altera a
métrica enquanto não houver implementação jogável.

A4l: [aproximação real de Nemona no Windows](A04L_NEMONA_MOVIMENTO_NATIVO_ESTACIONADO.md)
com sprite autenticado e portão bloqueado antes e depois. Não rodou
batalha, não abriu a passagem e não aumentou o total de mapas.

A04m: [dados restaurados da segunda luta de Nemona](A04M_NEMONA_ROSTER_RESTAURADO_SOMENTE_LEITURA.md)
validados por leitura no Game.exe: 4 espécies e 6 slots em 3 times,
sem luta, mapa de Paldea ou save. Não altera o total da região.


A04o: [Los Platos → Nemona → Los Platos validados juntos](A04O_LOS_PLATOS_NEMONA_COMPOSICAO_QA.md) em [Windows 47378489427](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47378489427): 104 passos, 2 transferências internas reais, 1 luta com Terastal, revisita sem duelo e 2 recusas em Mesagoza. Sem inicial histórico A03, instalação, serviços, abertura externa ou nova fase de campanha fechada.


A04p: [cura gratuita da enfermeira de Los Platos](A04P_LOS_PLATOS_ENFERMEIRA_SEM_RESPAWN.md) aprovada em [Windows 47381497323](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47381497323). Dois Pokémon recuperados, recusa não cura, TM/loja inertes, 3 limites fechados e nenhuma mudança de respawn, save, viagem ou publicação. A04 ainda parcial.


A04r: [estradas, Nemona e enfermeira na mesma montagem](A04R_LOS_PLATOS_NEMONA_ENFERMEIRA_COMPOSTOS.md) em [Windows 47383173352](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47383173352). 104 passos reais, duas travessias, Tera de Pawmi, portão externo fechado e recuperação grátis no retorno dos dois PP gastos pelo mesmo Fuecoco. Nenhum save, viagem externa ou fase nova concluída.


A04s: [catálogo e transação de fonte do Poké Mart de Los Platos](A04S_LOS_PLATOS_MERCADO_CATALOGO_FONTE.md), [CI leve 47384877934](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47384877934). 25 IDs/preços, nove níveis de estoque e dois conflitos no PBS cru identificados; caixa, LP nativo e a compra no jogo continuam não ativados. A04r continua intacto; A04 permanece parcial.


A04t/A04u: leitura leve da tabela Decades efetivamente compilada (25 símbolos do caixa, dois incompatíveis como consumíveis no stock cru) e [três saídas reais de MTs](A04U_LOS_PLATOS_MT_SAIDAS_E_MATERIAIS.md) em [CI leve 47385849928](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47385849928). Sem novo atendimento, fábrica, carteira LP ou fase de campanha concluída; A04 segue parcial.

Próxima camada independente A03e: [Farol inicial 8030, base e mirante selados](A03E_FAROL_INICIAL_BASE_E_MIRANTE.md), sem ator ou travessia adicionada; A03 não fecha com maquete estática.

A03f: [proposta fechada de estrada por Farol → Área Sul 1 → Los Platos](A03F_CORREDOR_FAROL_LOS_PLATOS_GEOMETRIA_FECHADA.md), condicionada à Gruta, Arven e à apresentação com Nemona. A03 e A04 continuam parciais.

A03g: [sequência isolada da escada, mirante e retorno](A03G_MIRANTE_NEMONA_ESCADA_SO_FONTE.md). Ainda depende de produtor autêntico de Gruta e Arven e de cena executada no motor; não abre a estrada.

A03h: [patamar de retorno alto em Poco Path](A03H_GRUTA_RETORNO_ALTO_SEM_TRAVESSIA.md), sobreposição inerte com seis células de chegada; não substitui o resgate da Gruta no motor.

A03i: [modelo de descida física sem warp da saliência](A03I_DESCIDA_DA_SALIENCIA_SEM_WARP.md). Não ativa o pouso, o retorno da Gruta ou a estrada; A03 continua parcial.
