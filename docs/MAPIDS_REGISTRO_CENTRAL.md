# Registro central de IDs de mapa

**Revisão de 30/11/2026 (BRT).** Este é o ponto de entrada único para decisões sobre MapIDs no Dessastre Paradoxal. Os manifestos de instalação, relatórios de CI e auditorias antigas são evidências vinculadas aqui, não cadastros paralelos. Antes de usar um número, confira a revisão funcional mais recente, os manifestos das instalações de destino e PRs simultâneos. Em divergência, bloqueie a alocação e registre a evidência em vez de escolher uma versão por data ou por número.

## Canal MapID estendido (separado do legado)

As tabelas de censo e conflitos abaixo descrevem o jogo legado. Não use os IDs daquele censo para decidir vagas no **perfil MapID estendido**, nem aplique os IDs estendidos a saves ou atualizações legadas. A referência mecânica de atribuição do laboratório é o [registro esparso](../qa/mapid_lab/extended_registry.json), validado pelo [alocador](../qa/mapid_lab/registry.py). As faixas são:

| Faixa | Titular no perfil estendido |
| --- | --- |
| 1–999 | Kanto |
| 1000–1999 | Johto |
| 2000–2999 | Hoenn |
| 3000–3999 | Sinnoh |
| 4000–4999 | Unova |
| 5000–5999 | Kalos |
| 6000–6999 | Alola |
| 7000–7999 | Galar |
| 8000–8999 | Paldea |
| 9000–9999 | Decades (`base` no alocador) |

**Johto 1074 fica reservado ao Laboratório do Professor Elm.** A [receita Windows separada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/424a6226e14617e2dd89a07e9b03bf44ef75b9bf/scripts/regions/johto_elm_mapid_export.py) já usa esse ID. A [prova GitHub em cópia isolada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47652496151) partiu de um instalador com 991 mapas, incluindo o laboratório. A reserva impede nova atribuição; não altera os 74 mapas-base de Johto nem afirma publicação.

**QA não é publicação.** 6012 (Rota 3), 6036 (Melemele Meadow) e 6037 (Seaward Cave) conservam as reservas de Alola. A [prova de travessia Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47657599480) montou os três mapas somente em um clone descartável e não alterou o instalador original. 10000 está fora dos blocos de alocação: é um ID de prova de compatibilidade, não um mapa de campanha. Nenhuma reserva ou prova Windows certifica entrega no Android.

## Contagem por região

O [censo histórico da instalação oficial](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46178720402) fixado em `2299b47c5b28459b3b793eda9e29fc727915f7da` encontrou **592 mapas físicos e indexados**, sem órfãos. Os números abaixo não são somáveis entre colunas. Um traço em uso significa **não comprovado nessa instalação**, não significa inexistência em outro canal, prévia ou save.

| Região | Em uso no exemplar oficial | Mapeamento, faixa ou status fora do exemplar | Casas/interiores dispensáveis com contagem verificada |
| --- | ---: | --- | --- |
| Decades (base) | 207 | Exemplar limpo KA00 e parcela sem marcadores de Kanto/Hoenn no censo. | Não auditada |
| Kanto | 182 | Inclui Celadon 276–279 e Lavender/Torre 609–621. Proteja também o contrato K04 604–608; isso não prova ocupação de Kanto em cada instalação. Preserve IDs já publicados. A meta de 207 mapas na fonte de Kanto não é a contagem publicada. | Não auditada |
| Hoenn | 203 | Instalador compartilhado protege 700–999. A receita Android histórica de Celadon preservou 199 do seu antecessor; não somar ou misturar os dois canais. | Não auditada |
| Johto | — | Prévia privada: 100 IDs (600–699), 82 no pacote de entrada (600–681). A prova posterior do Windows confirma Johto no 604 da instalação afetada, não uma região instalada no censo histórico nem em todos os canais. | Não auditada |
| Sinnoh | — | 144 destinos no mapa compartilhado (452–595); faixa administrativa de 76 (442–517). As faixas se sobrepõem e não dão 220. | Não auditada |
| Unova | 0 alocados | Proposta histórica 518–599, não reservada. Piloto 276–282 exclusivamente em QA; 276–279 conflitam com Kanto na campanha. | Não auditada |
| Kalos | 0 alocados | Desenho simbólico; 297–299 foram usados apenas no piloto descartável KA02. Não são reserva nem publicação. | Não auditada |
| Alola | 0 alocados | Planejamento. | Não auditada |
| Galar | 0 alocados | Planejamento. | Não auditada |
| Paldea | 0 alocados | Planejamento. | Não auditada |
| Hisui | 0 alocados | Planejado no catálogo; sem faixa verificada. | Não auditada |
| Ilhas Sevii | 0 alocados | Conteúdo opcional separado de Kanto; fora da meta atual de 207. Sem faixa ou total aprovado. | Não auditada |

**Não auditada** significa que ainda não existe um inventário confirmado de casas removíveis naquela região. Não significa que o total é zero. Não contabilizar casas, cidades, eventos, entradas ausentes ou mapas sem nome como vagas.

## Conflitos e proteções

| Caso | Evidência e decisão |
| --- | --- |
| Kanto × Johto | **18 IDs em conflito de contrato**, 604–621: 5 do [K04, Rock Tunnel](../scripts/regions/k04_corridor.py) (604–608) + 13 do [K05, Lavender/Torre](../scripts/regions/k05_contract.py) (609–621), todos dentro da prévia Johto 600–699. Isso não é prova de ocupação simultânea. O [caso Windows #463](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/463) confirmou o **604 ocupado por Johto** naquela instalação. Preservar os dois lados; não sobrescrever ou renumerar automaticamente. |
| Kanto × piloto Unova | **4 IDs**, 276–279, dos 7 usados na [prévia isolada de Unova](../scripts/regions/unova_opening_stage.py). Na campanha, correspondem ao Kanto K06 (Celadon). Não promover a faixa de QA nem transferir saves do piloto automaticamente. |
| Sinnoh × proposta de Unova | **78 IDs**, 518–595, aparecem tanto no [mapeamento compartilhado Sinnoh](../data/regions/sinnoh-shared-mapids.json) quanto na [proposta histórica de Unova](../data/regions/unova-a05-mapid-candidates.json). 596–599 não foram liberados só por estarem fora dessa interseção. A evidência de Sinnoh de 648 mapas em 17/11 não comprova disponibilidade hoje. |
| Destino legado ID 3 | O exemplar atual vê transferências tipadas do Map001 para o ID 3, ausente tanto no índice como em disco. No Decades original, ocorrem nos eventos 1 e 2, página 1. Não corrigir por adivinhação nem reutilizar o ID sem prova de intenção e do runtime. |
| Referências dinâmicas | 16 posições no exemplar coincidem byte a byte com entradas do Decades original. Isso comprova origem, não os destinos possíveis nem ausência de conflito. Plugins, composições Johto/Sinnoh e JoiPlay físico não foram provados nesse censo. |
| Quatro dígitos | 999 é o teto operacional do editor padrão do RPG Maker XP. ID 1000+ só deve virar opção após teste em cópia isolada do projeto, com editor, índice, carregamento, ida/volta, save/reabertura, atualizador e regressão nas duas plataformas. A triagem reproduzível em `.github/workflows/kalos-ka02-mapid-width.yml` usa arquivos sintéticos: os validadores de contratos de Johto e Sinnoh aceitam 999 e recusam 1000; a verificação de mapas externos do atualizador Kanto pela fonte reconhece o arquivo de 999, mas não o de 1000. Isso não testa o motor, o editor nem o JoiPlay e não define um teto universal. Hoje não há faixa 1000+ aprovada. |

### Caso Windows: de quem é o 604?

| ID ou faixa | Kanto | Johto | Regra para a campanha compartilhada |
| --- | --- | --- | --- |
| 604 | Destino contratado de Rota 9 (K04) | Ocupado no exemplar afetado: índice, arquivo e recibo de Johto concordam | Bloquear a instalação compartilhada de Kanto sobre esse exemplar; não sobrescrever o arquivo. |
| 605–608 | Rota 10, Centro do Rock Tunnel, 1F e B1F (K04) | A faixa está no contrato da prévia; o caso 604 não mede a ocupação de cada um | Conferir individualmente no perfil alvo; não liberar pelo número nem pelo nome do mapa. |
| 609–621 | Lavender e Pokémon Tower (K05) | A faixa está no contrato da prévia | Proteger os destinos de Kanto; não tratar o desvio de K04 como verificação de toda esta faixa. |
| 600–603 e 622–699 | Sem sobreposição com K04/K05 por estes contratos | Faixa da prévia Johto; 600–681 são do pacote de entrada, 682–699 da prévia | Não assumir vaga: ainda depende do índice, arquivos, referências e reservas do alvo. |

O [instalador Windows](../scripts/windows/region_profiles.py) usa perfil separado para Kanto quando comprova que Johto ocupa um destino de **K04 ainda não registrado como Kanto**. O jogo compartilhado fica com o status `separate_profile_required`; a instalação não mescla as regiões, não transfere o save, e esse detector não certifica o bloco K05. Se o dono não puder ser comprovado, registre como **conflito sem titularidade confirmada**; não renomeie o arquivo, não copie `MapInfos.rxdata` de outro perfil e não force a atualização.

**Outros números a não reaproveitar:** 297–299 do [piloto Kalos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46267052330) foram usados só no GitHub Actions; 600–673 do [ensaio Johto sobre Decades limpo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/465) são números temporários, não reservas para produção. A faixa 800–805 do [piloto isolado de Sinnoh](../scripts/regions/sinnoh_map_id_guard.py) não é uma faixa de Sinnoh no jogo compartilhado, onde Hoenn protege 700–999.

## Casas e interiores

- **Regra obrigatória para todas as regiões, antes de criar ou importar um mapa e antes de propor ou reservar seu ID:** não criar nem reservar ID para casa de NPC que não tenha função no jogo. Casa sem papel na história, no progresso ou em evento relevante, e que não ofereça item, serviço, encontro ou transporte, fica só como fachada, sem interior acessível e sem MapID próprio. Isso também vale para casas que existam no jogo de referência. Diálogo apenas decorativo não justifica um interior; diálogo útil que não dependa dele pode ser colocado na rua ou em mapa existente.
- Se o interior for necessário, informe no PR qual função justifica o mapa. Na dúvida, mantenha-o como candidato sem ID até confirmar a função. Quando unir ambientes em um mapa necessário, preserve as portas de volta e as transições corretas.
- Em conteúdo publicado, confirmar referências de entrada e saída, eventos e scripts (inclusive dinâmicos), itens e serviços, NPCs/flags e onde saves antigos podem reabrir. Não excluir, renumerar ou reciclar um ID publicado por economia, salvo plano de migração aprovado, com teste e rollback.
- O censo de casas deve contar **interiores físicos**, um por ID de destino, não fachadas ou portas. Marcar cada um como necessário, fachada possível, fusão possível ou incerto. Só contar uma economia confirmada depois de passar pelos checks acima.

## Como manter este registro

1. **Antes de criar ou importar um mapa ou reservar seu ID**, aplique primeiro a regra de casas e interiores acima. Se o mapa for necessário, confira a versão do registro na `main` e os PRs ativos. Identifique primeiro o alvo exato: Windows compartilhado, perfil Windows separado, receita Android ou cópia de QA, e anote a revisão. Compare o índice `Data/MapInfos.rxdata`, os arquivos físicos e os recibos e manifestos de titularidade desse alvo. Confira reservas, metadados e conexões PBS, transferências, scripts e onde os saves podem reabrir. Arquivo sem índice, índice sem arquivo ou recibo divergente é bloqueio, não vaga. Um número ausente nesta página não está automaticamente livre.
2. **Enquanto o mapa estiver em preparação**, indique no PR o ID, a região, o nome do mapa e o canal de destino. Registre separadamente **ID de origem** (no pacote doador) e **ID de destino** (no jogo). Use os estados **proposto**, **somente QA**, **reservado**, **em conflito**, **ocupado** e **publicado**. Uma reserva não conta como mapa em uso. Experimentos descartáveis não criam reservas.
3. **Quando o mapa for criado ou importado**, marque o ID como **ocupado** neste documento no mesmo PR do mapa. Registre uma entrada por ID com região, nome/símbolo, canal, revisão ou PR e evidência de que o mapa está no índice e em disco. Ajuste a contagem da região se o mapa for novo no recorte contado; uma renumeração ou o mesmo mapa em dois canais não soma outro mapa. A contagem do censo histórico acima permanece vinculada à sua revisão. Marque **publicado** só depois de comprovar a entrega no canal indicado.
4. **Antes do merge**, releia a `main` e confira se algum PR paralelo reservou ou ocupou o mesmo ID. Não integre sem atualizar o registro, ou se houver colisão, referência relevante sem resolução ou save que exigiria migração ainda não validada. Antes de mover um ID publicado, prove a ida e volta, o retorno/cura e a reabertura de saves sintéticos na cópia isolada, com migração reversível. Alterar esta página não realoca nenhum ID. Remoções e renumerações também exigem atualização no mesmo PR. Não copie arquivos, saves, RARs ou trechos de scripts para cá.

### Ocupações após o censo

Registre aqui os novos mapas validados e os conflitos físicos confirmados, com canal/perfil, revisão e evidência do índice, arquivo e recibo. Não duplique os 592 mapas do censo nem transforme o planejamento em ocupação.

| MapID | Região | Mapa | Canal | Status | PR/revisão e evidência |
| --- | --- | --- | --- | --- | --- |
| 604 | Johto | Mapa da prévia privada (não é a Rota 9 de Kanto) | Windows compartilhado, exemplar afetado pelo #463 | Ocupado por Johto naquele exemplar, em conflito com o destino K04 | [#463](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/463): MapInfos, arquivo e hash do recibo confirmam o dono. Não generalizar para Android, perfis separados ou outros IDs. |
| 903 | Hoenn | Rota 115 (MapKey 129) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H09 | Catálogo Hoenn 4. A migração conferiu o índice e os arquivos físicos, preservou os 203 IDs anteriores e incluiu a Rota 115 como 204º mapa. Outros exemplares usam o primeiro ID disponível da faixa protegida. |
| 904 | Hoenn | Scorched Slab (MapKey 196) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H11 | Catálogo Hoenn 5. O interior oferece a TM Sunny Day e retorno à Rota 120. A migração conferiu o índice e os arquivos físicos e preservou os 204 IDs anteriores. Outros exemplares usam o primeiro ID disponível da faixa protegida. |
| 905 | Hoenn | Recepção da Safari Zone (MapKey 140) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H12 | Catálogo Hoenn 6. Balcão e retorno à Rota 121. A simulação de captura da Safari Zone pertence ao H19. |
| 906 | Hoenn | Rota 123 (MapKey 142) | Campanha compartilhada e instalador pelas fontes | Ocupado na instalação de referência H12 | Catálogo Hoenn 6. Liga as Rotas 118 e 122, com encontros, treinadores e coleta. A migração preservou os 205 IDs anteriores. Outros exemplares usam os primeiros IDs disponíveis da faixa protegida. |
| 907 | Hoenn | Rota 105 Submersa (MapKey 256) | Campanha compartilhada | Ocupado na cópia de referência H14 | Catálogo Hoenn 7. Galeria de Dive que liga os dois pontos da Rota 105. A migração confere índice e arquivos antes de alocar e preserva os 207 IDs anteriores. Instalações com outra ocupação usam o primeiro ID livre da faixa protegida. |
| 908 | Hoenn | Navio Abandonado (MapKey 164) | Campanha compartilhada | Ocupado na cópia de referência H14 | Catálogo Hoenn 8. Entrada pela escada no casco da Rota 108. O convés liga o depósito e o porão alagado. A migração preservou os 208 IDs anteriores e aloca os primeiros IDs livres da faixa protegida. |
| 909 | Hoenn | Compartimento Submerso do Navio Abandonado (MapKey 264) | Campanha compartilhada | Ocupado na cópia de referência H14 | Catálogo Hoenn 8. Compartimento com piso de chegada sob as 12 células de água funda do porão. O retorno usa Dive nas mesmas coordenadas. |
| 910 | Hoenn | Rota 124 Submersa (MapKey 257) | Windows e atualização Android pelas fontes | Ocupado na cópia de referência H14 | Catálogo Hoenn 9. A migração preservou os 210 IDs anteriores e atribuiu o próximo ID livre. O MapID da superfície continua 818 na referência. O mapa submerso é obtido localmente na fonte fixada. |

**Evidências:** [KA00](kalos/KA00_BASELINE_EXECUCAO.md) · [KA02 histórico](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/410) · [KA02 atual](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/416) · [Sinnoh/Unova histórico](MAPIDS_DECADES_SINNOH_UNOVA_2026-11-17.md) · [Contrato Johto](../data/regions/johto-stage12-package-contract.json) · [Roadmap Kanto e Sevii](KANTO_ROADMAP_PUBLICACAO_WINDOWS_ANDROID.md).

## 15/12/2026 — composição local do MapID Windows

A entrada deste ensaio é a cópia de 1.010 mapas com o lote das Rotas 7, 8 e 12, as prévias de Alola e Galar e os 11 mapas de abertura de Paldea. Os IDs 650–652 já pertenciam à Rota 12 nessa cópia. A composição em `scripts/mapid_windows/regional_candidate.py` exige os hashes da entrada, preserva os eventos locais e recusa colisões de MapID.

| MapID | Região e uso neste ensaio | Origem |
| --- | --- | --- |
| 653 | Kanto, Rota 16 a oeste de Celadon (372) | pacote de produção de Celadon de 15/12 |
| 654 | Kanto, portaria da Rota 16 | mesmo pacote |
| 655 | Kanto, casa com presente único do HM02 | mesmo pacote |
| 8013 | Paldea, recorte de 36 células de pradaria, sem novo MapID | artefato 16924453077 e projeção f6e3bfa9 |
| 8014 | Paldea, 9 células de chão rochoso no oeste da Área 3, sem ampliar o mapa nem abrir a toca | artefato 16925707060, confrontado com a geometria de 68 × 48 |
| 8031 | Paldea, evento 14 da excursão na academia, sem novo MapID | artefato 16922514507 |
| 8063 | Kitakami, Mossui | artefato 16922514507 |
| 8064 | Kitakami, estrada de Mossui | artefato 16922514507 |

O índice de saída inclui 1.015 mapas. Os cinco IDs adicionais mantêm as identidades das fontes. A contagem inclui prévias. O ensaio não aprova uma campanha, não muda a versão instalada e não valida saves pessoais.

Para reproduzir em cópias isoladas, execute na raiz com Python 3.11 ou mais recente e as dependências do projeto. A pasta de Celadon contém o plano, o recibo de produção, a tabela de referência e os arquivos de produção selecionados. A projeção é `qa/paldea_campaign/paldea_habitat_runtime.rb` de f6e3bfa9. O último argumento da composição deve apontar para um diretório novo. Aplique a saída apenas sobre uma cópia descartável da entrada correspondente antes de auditar.

```powershell
python -B -m scripts.mapid_windows.regional_candidate $entrada $celadon $zip16924453077 $projecao $zip16922514507 $delta
python -B -m scripts.mapid_windows.audit_regional_candidate $copiaComDelta
python -B -m scripts.mapid_windows.test_regional_runtime $copiaComDelta ruby
```

A suíte Ruby usa scripts extraídos da cópia e simula serviços do motor, diálogos e resultados de batalha. Ela não abre o jogo.

### Conferência com o pacote público de 15/12

O ZIP de 26f58941 contém 288 arquivos de jogo. A verificação compara as artes, as ligações de Celadon, as diferenças permitidas nos 14 mapas adaptados e os hashes das 18 músicas locais. O script apenas lê o ZIP. A montagem usa os arquivos de produção, sem executar o modelo de boot Android. O recibo de instalação do aparelho não serve como comprovante do áudio no Windows.

A opção `--music` recebe a pasta com `asset-manifest.json` e os 15 OGG originais em `read-only/`. A montagem exige SHA-256 integral. A inicialização compara tamanho, cabeçalho e hash de três amostras de 1 KiB por faixa. As amostras não detectam toda alteração possível entre esses trechos. A opção `--canyon` recebe o ZIP do artefato 16925707060. Ela libera o terreno ocidental apenas depois de conferir os três planos de tiles, a imagem, o caminho da entrada e as áreas protegidas. Os mapas 8013 e 8014 usam as mesmas tabelas para espécie, edição e horário no jogo e na Pokédex.

```powershell
python -B -m scripts.mapid_windows.regional_candidate $entrada $celadon $zip16924453077 $projecao $zip16922514507 $delta --music $musica --canyon $zip16925707060
python -B -m scripts.mapid_windows.verify_poco_20261215 $copiaComDelta $pasta26f58941 $producaoCeladon
```

O teste automatizado no Game.exe levou o personagem de Kanto aos nove destinos disponíveis e de volta pelo Agente Regional. Alola e Galar são visitas temporárias sem gravação. Em Kalos, o mapa de chegada não define uma música e o Windows agora interrompe a faixa de Pallet. O Fly exige seleção na interface, histórico e sessão compatíveis, região física, visita e destino cadastrados até a transferência. Sem atlas calibrado, a interface apresenta nomes locais e não cria pontos de voo. A campanha de Paldea e os finais das expansões continuam em desenvolvimento. Não há instalador final neste lote.

## 16/12/2026 — candidato descartável Windows, expansão da campanha

Este registro se refere ao perfil local de 1.028 MapIDs. Preserva os IDs já registrados no projeto, sem reserva de casa decorativa, mudança de saves ou instalação pública. O cadastro de Paldea nesse perfil tem 26 mapas. A fonte das verificações é `scripts/mapid_windows/audit_regional_candidate.py`.

| MapIDs | Uso efetivo no candidato |
|---|---|
| 8014 e 8004 | Continuação da Área Sul 3, Klawf e Artazon |
| 8065 e 8075 | Apple Hills e Praça da Lealdade |
| 8073 e 8074 | Salão e Estrada dos Foliões, segunda placa |
| 8076 e 8078 | Montanha Oni e Toca do Medo, encontro e retorno |
| 8066 e 8069 | Campos Tristões e Paradise Barrens, terceira placa |
| 8080 | Lago Cristal e retorno à Montanha Oni |
| 8006, 8007 e 8034 | Cascarrafa, Porto Marinada e Asado. Carteira, leilão, ginásio e quatro travessias. Recepção e arena são setores do 8006 |

A abertura de Kitakami usa o evento 14 do 8031 e preserva 8063 e 8064. Festival, Memorial, máscaras e final usam os mapas da tabela e os da abertura. Os três mapas de Kofu entram em conjunto. O caminho externo pela Província Oeste 1 (8018) continua fechado nesse perfil. As verificações de estrutura e regras não comprovam uma partida de ponta a ponta.

### Continuidade verificada em 16/12

O evento 6 do mapa 8028 permanece em (12,58), diante do ponto (11,58). Sem novo mapa ou alteração do arquivo de terreno. O complementar exige o comprovante da Liga local e a captura só é marcada pelo resultado nativo 4. No perfil sem Liga o encontro permanece fechado.

Em Kitakami, o encadeamento estático do convite à despedida e ao retorno ao 8031 percorreu 125 interações em 58 eventos e 4.270 passos por perfil, com 17 resultados simulados de batalha. Os dois perfis são antes e depois do final de Paldea. Não houve execução do jogo.

### Província Oeste 1 no perfil de 1.029 mapas

O ID 8018, de paldea:sv:province_07 no registro cdee73ff, usa o slot local 266. O exterior de 109 × 81 e a caverna de 28 × 22 vêm de e0634cac. O mapa composto de 143 × 81 mantém os setores separados. A caverna permanece fechada neste lote. O corredor passa pelos eventos 8003/11, 8018/1, 8018/2 e 8006/7, guardados pelo briefing. A ponte de madeira criada no código ocupa o ponto (66,40), único piso aberto no rio. O desenho tem sua própria assinatura. Foram preservados todos os eventos anteriores.

O teste de rotas verificou as duas direções entre a chegada a Cortondo, o cruzamento da ponte, a praça de Cascarrafa e o leilão em Porto Marinada. Os trechos têm 81, 116, 54, 35, 96 e 45 passos. Auditoria com 380 referências e 2 selos. Teste jogando pendente.

### Asado e Erva Ácida

O mapa 8034 conserva o slot Windows 265 e as duas saídas originais. O exterior permanece em (0,0) e a câmara de 28 × 22 começa em (88,0). Eventos 3–7 para os dois combates, a refeição, entrada e retorno. A volta fica livre. A ida exige os dois resultados locais. As 37 células de areia do recorte leste usam o terreno 241 e alimentam a Pokédex e os encontros. Fontes locais 16924293505 e e0634cac. Nenhuma reserva nova.

### Caminho das Lendas no candidato de 1.032 mapas

O perfil acrescenta 8023 (Província Leste 3, papel 267), 8036 (Lago Casseroya, 268) e 8030 (laboratório do Farol, 269). As câmaras funcionais ficam em setores dos mapas provinciais. O laboratório é necessário para a cena posterior às cinco refeições. As alterações em 8028 preservam a enseada e em 8018 preservam as duas estradas, acrescentando o caminho seco ao ninho. A entrada física de fora para 8023 e 8036 continua fechada. Não há ponto de atlas inventado. As rotas internas, a superfície de nado e 27 atores foram verificados no perfil local.

### 2026-12-16 · Área Zero no candidato Windows

Mantidas as reservas `paldea:sv` de 8050 (Zero Gate), 8051 (descida), 8052–8055 (estações) e 8056 (laboratório). Papéis locais 270–276. Em 8002, somente o evento 18 da volta usa uma nova página condicionada ao retorno pendente. Sem destino de Fly nem conexão exterior provisória. As reservas continuam sob responsabilidade de Paldea.
