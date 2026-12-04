# Johto — plano de execução por workflows

**Revisão:** 04/12/2026 (BRT). **Ramo de trabalho:** `dot/johto-campaign-r45`. **Escopo desta rodada:** programação e checagens hospedadas, sem Codex, PC pessoal, saves reais, instalador, `main`, publicação ou alteração do registro global. O [roadmap J00–J23](../JOHTO_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md) é o catálogo de referência; instruções antigas de Codex/release naquele documento não são autorização para usá-los nesta rodada.

## Ponto de partida e evidência

| Prova | Resultado e limite |
|---|---|
| [Registro central](../MAPIDS_REGISTRO_CENTRAL.md), [contrato OFFLINE12](../../data/regions/johto-stage12-package-contract.json) e [prévia de origem](../../scripts/regions/johto_main_preview.py) | 82 mapas no recorte offline (600–681), 100 previstos no legado (600–699). São 18 acréscimos de contrato e 13 colisões documentadas com Kanto (609–621). A diferença não prova arquivos ou mapas acessíveis. Nada será instalado nessa faixa nem renumerado automaticamente. |
| [J00: censo de contrato](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47306283562) | 100/100 posições declaradas reconciliadas, 18 acréscimos identificados e 13 colisões preservadas. Leitura de fonte: zero bytes de mapas da instalação; não encerra o censo físico J00. |
| [Terrenos MapID do autor](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46880453721) e [NPC inter-regional](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47191916158) | 74 terrenos no recorte MapID experimental (1000–1073); NPC fez Pallet → New Bark → Cherryhill → Pallet, com mesma equipe e Continue descartável. São provas pontuais, não campanha. |
| [Projeção de Johto J16/J19](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47248981988) | 11 identidades do registro, 12 referências de porta de retorno, 3 cabeçalhos PBS e 11 registros dinâmicos internos verificados com fixtures. Mahogany está fora desse recorte. `can_install: false`, `runtime_enabled: false`. |
| [Fonte real e tags nativas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47250602994) | 11/11 terrenos do recorte e zero eventos. 17 pontos recíprocos nas duas bordas autorais (3 Blackthorn/R45; 14 R45/R46). Os 21 pontos antigos do Ice Path não têm direção livre sob a máscara conservadora; não reutilizar. |
| [Candidatos locais novos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47305678009) | 19 pares de ponto/ancoragem **no mesmo mapa**: R44 3, Ice Path 1F 5, R31 9, Dark Cave Oeste 2. As duas relações entre mapas têm **0/2** portas ou bordas autorais encontradas. Sem evento ou destino entre mapas. |

Fontes distintas: a [fonte direta do autor](https://www.eeveeexpo.com/resources/828/) usada pelo laboratório MapID é o 7z de 8.330.075 bytes com SHA-256 `0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2`. O arquivo histórico v1, SHA-256 `5d5697e9c3bf5db6ca7039d4af65697dd8b231f4b1305f14731e35ac324b6715`, tem outro recibo; não reclassificar um como o outro. Ler direto da fonte autorizada, verificar SHA e créditos, não redistribuir arquivos ou pedir pacote ao jogador. Se os direitos ou bytes não forem comprovados, manter bloqueado só o item afetado e prosseguir com as checagens independentes.

## Sequência de entrega

Os gates abaixo são critérios de saída, não declaração de que os lotes passaram. São permitidos lotes em paralelo apenas quando não compartilham mapas, IDs, eventos, dependência de progressão ou slot de compilação. O item em risco vai para `BLOQUEADO` com causa e próximo passo; o restante continua.

| Lote | Programar ou concluir | Workflow e critério de saída |
|---|---|---|
| **J00** | Reconciliar 82 → 100; listar 18 acréscimos, fontes/identidades e faltas; isolar 609–621 | Inventário sem motor: 100 identidades de contrato ou faltas discriminadas, 18 acréscimos nomeados, todas as 13 colisões bloqueadas e zero sobrescrita. Inventário físico é prova separada. |
| **J01** | Ligar catálogo ao MapID Johto 1000–1999, sem reciclar IDs ou inferir alias de save | Prova de propriedade por chave/fonte/hash e censos de arquivo/índice; reserva nova só no registro central aprovado. Migração legada exige recibo próprio e teste negativo com Kanto, Hoenn e Decades. |
| **J02** | Catalogar interiores essenciais/dungeons e ativos; excluir casas irrelevantes antes de reservar IDs | Inventário com mapa, proprietário, fontes/atribuição/permite uso, função, tileset, entradas e retornos; ao menos um interior piloto encaixado em cópia isolada. |
| **J03** | Montagem, atualização idempotente e rollback | Fixture isolada: instalação limpa, repetição sem duplicação, falha em cada etapa e rollback byte a byte das partes tocadas; compilação do runtime real depois, em rodada separada. Sem tocar instalador compartilhado nesta rodada. |
| **J04** | New Bark: quarto/casa/lab, Elm, um inicial, rival por escolha | Fluxo novo e reinício; 3 iniciais, reentrada, nenhum inicial extra ou recompensa repetida; preservar estados e logs de teste isolados. |
| **J05** | R29–31, Cherrygrove, Sr. Pokémon, Silver e partida para Violet | Idas/voltas, captura, entrega e variantes de Silver, derrota/retry, nada duplica; portas e retorno com identidade real. |
| **J06** | Violet, Sprout Tower, Elder Li, Falkner e ZEPHYR | Jornada contínua desde New Bark; puzzle/portas, equipes Normal/Master, derrota sem badge e Rock Smash local, sem substituição por badge de Kanto. |
| **J07** | R32–33, Union Cave, Azalea, Slowpoke Well, Rocket e Bugsy | Ida/volta física; ginásio fechado até missão legítima, derrota/retry e resgate persistente, HIVE concedida uma vez. |
| **J08** | Ilex, Farfetch'd, Cut/Headbutt, R34 e creche | Cortar árvore fisicamente, volta, depósito/retirada/ovo quando no escopo, party cheia sem prender o jogador. |
| **J09** | Goldenrod, rádio/quiz/serviços, Whitney e PLAIN | Quiz e eventos persistentes, badge/TM únicos, portas e transição à R35, derrota não avança. |
| **J10** | R35–37, National Park e Sudowoodo | Ida/volta seca e física, requisito e item/estado de Sudowoodo uma vez; não abrir a rota via flag substituta. |
| **J11** | Ecruteak, Burned Tower, Morty, roaming, FOG e Surf | Evento lendário persistente, portão exige badge local + ferramenta + situação, Surf/retorno em prova própria, falhas sem avançar. |
| **J12** | Olivine, farol, Cianwood, farmácia, Chuck/STORM | Travessia real de ida e volta, medicina não consumida cedo, derrota/retry, saída antes/depois e persistência. |
| **J13** | Ampharos, Jasmine/MINERAL, Whirl Islands | Cura/item/badge sem repetição, quatro guardas e Whirlpool com requisitos, não liberar guardião antes da história. |
| **J14** | Mahogany, Lake of Rage, Gyarados, Rocket HQ e Pryce | Captura/fuga/retry, três Electrode distintos, entrada/saída no HQ, GLACIER única e retorno a Goldenrod. |
| **J15** | Radio Tower/Underground, credencial, sequências Rocket e libertação | Chaves autênticas, vitórias específicas, estado antes/durante/depois, sem autorun infinito e sem prêmio/limpeza duplicados. |
| **J16** | R44/Ice Path/Blackthorn/Clair/Dragon’s Den, RISING e Waterfall | **Em trabalho.** Revisar pares físicos de ponto e direção, pisos de gelo, trilhas de rocha e retornos; produzir overlays/recibos de eventos e PBS. Não transplantar os 21 pontos antigos. Derrota/retry; insígnia só após o Dragon Master; Waterfall com e sem requisitos. |
| **J17** | Kimono Girls, Bell Tower/Whirl Islands, Ho-Oh/Lugia e roaming | Definir variante HG/SS/Crystal ou regra combinada antes de ativar itens/Sinos. Batalhas, captura/fuga/retry, persistência; sem presentear para pular missões. |
| **J18** | R27/Tohjo/R26/Victory Road, Silver, oito insígnias, Will–Lance e Hall da Fama | Percurso, Surf/Waterfall legítimos, derrotas reiniciam tentativa, Hall gravado uma vez; não impor Liga ao NPC de viagem. |
| **J19** | Ruins/Unown, Union, Dark Cave, Mt. Mortar, Whirl, Bell, R45–48, Cliff Gate/Cave, Safari, R28/Mt. Silver e demais saídas essenciais do catálogo | **Em paralelo com J16:** analisar geometria/eventos sem mexer em bordas de outros lotes. Mapa acessível só conta com via física ou porta revisada, ida/volta e requisitos. Conservar leste/oeste de Dark Cave sem atalho; nenhum ponto local é porta entre mapas. |
| **J20** | Pós-jogo e sistemas regionais | Sublotes abaixo. Cada sistema tem estados, recompensa/cooldown, requisito, saída e regressão própria. Não ocultar exclusão no percentual. |
| **J21** | PBS, encontros, itens/lojas, treinadores, idiomas, sprites, áudio e portal | Validar cada linha catalogada, áreas/métodos/pesos/escalas e versões de times, créditos; música 42 BGM + 11 ME do plano ou alternativas aprovadas. Portal reflete provas, não fabrica números ou times canônicos. |
| **J22** | QA integral, migração segura, regressões entre regiões e plataformas | Mais tarde: matriz Windows/JoiPlay distinta; saves sintéticos/descartáveis, migração idempotente/rollback, viagem, inventário/Box/slots intactos. QA física e uso de PC pessoal não foram autorizados nesta rodada. |
| **J23** | Aceite/entrega unificada quando autorizada, com rollback | Aguardar gates, autorização de publicação e provas reais; mesma revisão funcional Windows e Android, hashes/concorrência/delta, instalação e upgrade válidos. Não publicar nada nesta frente sem nova coordenação. |

**J20A–H (8 sublotes propostos):** A, PokéGear/telefone/rematches/dia-noite/swarm; B, Apricorns/Kurt/Headbutt; C, creche/ovos/bicicleta/seguidor se previsto; D, Bug-Catching Contest/Voltorb/Pokéathlon; E, Safari/Baoba/Moomoo Farm; F, S.S. Aqua e Battle Frontier; G, Mt. Silver/Red/Rock Climb e rematches da Liga; H, pós-jogo restante (Embedded Tower, National Dex e presentes/eventos compatíveis). Recursos incompatíveis exigem equivalente aprovado ou `BLOQUEADO`, nunca uma conquista inventada.

## Gates, cadência e rollback

1. **Fonte e propriedade:** comparar SHA-256, origem/licença, índice, alias, IDs escritos e arquivos efetivos. Nome parecido, outra edição ou recibo incompleto é falha. Nenhum novo ID fora da faixa ou sem consulta ao registro central.
2. **Geometria e eventos:** testes Python/Ruby de objetos nativos, passabilidade e pares de retorno, portas de acesso, PBS e compatibilidade. Ponto geométrico só conta como candidato. Virar entrega exige evento/página ou costura nativa e condições explícitas preservadas. Não confundir fixture Ruby com jogo.
3. **Progressão:** casos positivos, negativos, defeat/retry, idempotência, recompensa, região dona e rota de fuga. Save/reload somente em amostra sintética e somente quando autorizado; nunca um save de Gabriel.
4. **Montagem e plataforma:** workflow separado para projeto isolado com compilação; validar manifests/bytes e sem gravação fora do escopo. Windows/JoiPlay aprovam separadamente, quando autorizados. Preservar Kanto, Hoenn, Sinnoh, Unova, Kalos e Decades.
5. **Sequência:** rodar uma fase por vez em cada frente independente. Verde permite a próxima; erro implica ler o job, corrigir no ramo e repetir só o lote afetado. Sem segunda execução simultânea do mesmo SHA. Se uma fonte/decisão realmente faltar, anotar item, causa, responsável e retomada; não mascarar. Relatar número anterior→novo e motivo da barra parada.
6. **Rollback:** testes escrevem apenas em staging descartável. Na falha, descartar staging/artefato, preservar a revisão aprovada e criar correção no ramo, sem force-push nem instalação. Em futura transação autorizada, exigir manifest pré/pós, exclusão mútua, backup limitado, restauração verificada e nenhuma publicação a partir de workflow vermelho. Bloqueio crítico suspende o lote, não os independentes.

**Workflows existentes nesta frente:** `Johto J19 - detached Route 45` para contrato/fonte, Ruby, portas, PBS e callbacks pendentes; `Johto J16-J19 - official read-only terrain receipt` para autenticar arquivo, terreno/PBS, camada/priority/tags e pontos locais; [GitHub Actions do projeto](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions) para manter recibos por SHA. Verificação independente J00 já passou no contrato 82→100 (link no início). Próximo lote independente: J02, atribuição de fonte e função para interiores essenciais, sem alocação. Em paralelo, recuperar/compor ativos comprováveis para J16/J19 sem reabrir o escopo do instalador.

## Como medir, sem confundir porcentagens

| Barra | Numerador ÷ denominador | Baseline verificável e interpretação |
|---|---|---|
| Entregas programadas da campanha | lotes com código e gates estáticos de saída ÷ **24 (J00–J23)** | Manter cada lote em fonte/candidato, implementado, revisado, montado ou aceito. Os testes atuais não permitem recontar as 24. Submetas J20 medidas à parte sobre **8**. |
| Entregas aceitas em jogo | lotes com gameplay e gates aplicáveis a cada plataforma ÷ **24** | Não há aceite integral comprovado nesta frente. Histórico legado separado: **12/12 preparação, 0/13 jogáveis e 0/13 testadas** conforme [tracker](../../data/regions/johto-progress.json); não somar as barras. |
| Mapas do recorte do autor | terrenos autenticados ÷ **74** | **74/74** no laboratório histórico. É contagem de arquivos/proveniência, não de mapas jogáveis. Catálogo completo jogável terá denominador fechado em J02, não 74 por padrão. |
| Recorte J16/J19 | cada grupo com denominador fixo | 11/11 terrenos com hash, 12/12 portas e 11/11 callbacks projetados em fixture, 3/3 cabeçalhos, **0/2** portas entre mapas nas duas aproximações, 19 medições locais (sem denominador de campanha), 17 testemunhos secos em duas bordas. |
| Progresso, QA e publicação | objetivo verificável de cada matriz, sem contagem por arquivos | Acesso por NPC separado do total de mapas e da história; testes estáticos separados de gameplay; publicação só depois de aceite, com link/versão/hash. |

**Próximo gate físico do Ice Path/Dark Cave:** pontos de gatilho, chegada e retorno legítimos e reprodutíveis no terreno, incluindo trilhos de gelo/rochas e separação de água, gelo, pontes e desníveis. A fonte oficial contém zero eventos nos mapas do recorte. Não vou transformar o gráfico local em coordenadas oficiais, nem usar um pacote antigo como prova do moderno; manter o restante do desenvolvimento em paralelo.
