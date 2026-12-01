# Campanha única do Blue: montagem e migração

**Objetivo:** um jogo e um fluxo de viagem compartilhado para as regiões com conteúdo comprovado, sem juntar saves de perfis diferentes nem sobrescrever mapas. O seletor de perfis segue como recuperação enquanto a composição não passar pelas verificações. A pesquisa do portal não conta como implementação da campanha.

Base de análise: [revisão pós-PR 463](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/tree/d241b60edd7e1281b12abecf41b42d4e0453c354).

## Última validação da composição Windows

O ensaio compilou 688 mapas uma vez e criou e reabriu quatro saves sintéticos, de Kanto, Hoenn, Johto e Kalos, em um perfil descartável. A reabertura de Hoenn manteve as coordenadas e os bytes do slot e aplicou em memória as três revisões esperadas. As travas do seletor impediram o início por Johto e Kalos sem recibo de instalação. [Run Windows 46620311030](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46620311030)

O censo comprovou Kanto nos 18 IDs 604–621 da instalação limpa. No exemplar legado do #463, o índice, o arquivo e o recibo comprovaram Johto no 604. O conjunto Windows e Android tem 19 alvos tipados ausentes e até 66 posições para investigar após as exclusões conhecidas. A camada de Johto e Kalos usada em QA adicionou 88 mapas. Os destinos de produção seguem pendentes de auditoria das referências dinâmicas e da origem dos saves legados. [Censo comparativo 46620310950](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46620310950)

As fixtures exigem que a origem vincule o slot à revisão, ao índice, ao recibo e ao mapa do perfil. Kanto mantém a posição original. A chegada candidata de Johto precisa da mesma identidade de mapa e de prova de passagem. A execução nativa da migração, a recuperação de interrupções e o aceite do Blue-Story.exe compartilhado ainda estão pendentes. [Testes Windows 46620311010](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46620311010)

## Inventário inicial

| Região | O que já existe | O que falta para a campanha única |
|---|---|---|
| Decades | Jogo-base e Cherryhill como chegada do transporte. | Preservar arquivos, saves, conexões, início e retorno. |
| Kanto | Fonte FRLG, instalador e catálogo de até 182 mapas. | Reusar os IDs publicados: Celadon 276–279, Rock Tunnel 604–608, Lavender/Torre 609–621. |
| Hoenn | Integrador opcional, fontes fixadas e zona 700–999 protegida. | Conferir os recibos reais e preservar toda a zona, não apenas os mapas usados hoje. |
| Johto | Prévia privada com 100 posições previstas em 600–699, não aceite nativo integral. | Conciliar IDs com Kanto e inspecionar pacote e grafo de referências. O PR 463 comprovou especificamente a posse de Johto do MapID 604 no exemplar reportado. |
| Sinnoh | Piloto isolado de 9 mapas; outro fluxo compartilhado de 144 mapas construível localmente com fontes privadas verificadas. | Confirmar o perfil compartilhado, seu recorte de IDs 452–595, provas de retorno e compatibilidade no Windows/JoiPlay. Não misturar os dois pilotos. |
| Unova | Corredor descartável de 7 mapas para QA no Windows (276–282). | Os IDs 276–279 coincidem com Celadon. A proposta anterior 518–599 também coincide em 78 IDs com Sinnoh. Nova reserva só após censo e aceite. |
| Kalos | Corredor simbólico autoral e mecânicas em ramos de trabalho. | Não há pacote de mapas nativos confirmado nesta base. Montar e verificar o trecho antes de expor destino. |

## Fase 1: preflight sem efeitos

Em uma **cópia de teste**, com Python 3.11 ou superior, sem iniciar jogo ou instalador:

```powershell
py -3 -B qa/unified_campaign/preflight.py --game "D:\staging\game"
```

As ferramentas estão em `qa/unified_campaign/`, fora do código distribuído pelos atualizadores. O diagnóstico sai em JSON e retorna código 2 para indicar que a migração permanece bloqueada. A auditoria compara índice e arquivos físicos, distingue ocupação sem prova de dono, registra contratos sobrepostos e não procura nem reserva o “primeiro ID livre”. O relatório não é recibo de instalação e não lê saves. Nem um relatório sem órfãos habilita automaticamente o transporte ou a integração.

**Colisões declaradas principais:** Kanto × Johto 604–621 (18 posições); Kanto × piloto de Unova 276–279 (4); Sinnoh × proposta histórica de Unova 518–595 (78). São comparações entre contratos; confirme a ocupação real em cada perfil. Um slot ausente do índice e do disco ainda pode estar reservado ou referenciado.

## Fase 2 inicial: referências tipadas no staging

O módulo `qa/unified_campaign/johto_mapping.py` recebe um plano explícito e injetivo, nunca escolhe destinos. Na contribuição isolada de Johto, atualiza em memória as chaves/pais de MapInfos, o destino de transferência direta RMXP 201 e as duas extremidades de conexões PBS. Preserva coordenadas, IDs de evento, comentários e conexões externas autorizadas. A operação inteira recusa comandos dinâmicos, scripts e destinos não demonstrados. Não serializa para o jogo nem aplica um plano real.

Ainda precisamos do pacote verificado e do censo atual, além da verificação tipada de metadados, plugins, eventos comuns e referências a saves. Não passe a tabela PBS combinada ou a pasta ativa ao módulo: o mesmo número pode pertencer a duas regiões.

## Próximas fases de código e verificação

1. **Fechar referências de Johto em staging.** Verificar o pacote privado OFFLINE12 pelo SHA esperado e a licença aplicável. Conservar original, slot legado e símbolo em campos diferentes. Classificar transferências, pais de MapInfos, conexões PBS, descanso/respawn, encontros, common events, scripts e caminhos dinâmicos. Bloquear referência sem interpretação e não executar código de doadores para obtê-la.
2. **Montar a convivência de Kanto, Johto e Hoenn.** Manter os IDs publicados e preservar o namespace de Hoenn. Para instalações combinadas novas, remapear somente o que for necessário em Johto, com matriz explícita e comprovada. Não deslocar mapa do usuário só porque coincidiu o número. Para uma instalação que já usa Johto legado, aceite separado da migração de saves/referências, com recuperação e teste de reabertura. Não trocar arquivos reais entre perfis.
3. **Transação e gate de viagem.** Revalidar hashes sob lock, preparar overlay fora do jogo ativo, aplicar com recibo e rollback e só declarar pronto depois da compilação/teste. A prontidão de transporte deve ser verificada por região, sem abrir destinos não montados nem depender de Kanto para liberar outros destinos comprovados. Conservar NPC, percurso reverso, início regional e progresso.
4. **Adicionar Sinnoh, Unova e Kalos somente por trecho comprovado.** Respeitar fontes privadas, reservas concorrentes e conflitos acima. Não promover a apresentação do portal ou um teste sintético a pacote jogável. IDs de quatro dígitos não são opção autorizada sem prova em editor, Windows, JoiPlay e atualização.
5. **Aceite das duas plataformas.** Exercitar saída e retorno, batalhas, quedas, transições, idempotência do instalador, reabertura de save sintético e rollback. No Android, preservar fonte autorizada e atualizar incrementalmente com delta verificado. Não publicar ZIP privado, arte de terceiro, ROM nem saves. Publicar a versão unificada só depois de comprovar o recorte efetivo.

[Registro central de IDs](MAPIDS_REGISTRO_CENTRAL.md) · [Perfis atuais](../scripts/windows/region_profiles.py)

### Remapeamento tipado dos dados PBS de Johto

A etapa de staging agora também cobre cabeçalhos `[MapID]` de metadados e `[MapID,versão]` de encontros. Em metadados, só `HealingSpot` e `DiveMap` podem conter referências tipadas reescritas; coordenadas, níveis, taxas, versões e textos permanecem intactos. Exige inventário explícito da contribuição isolada de Johto. Formatos desconhecidos, duplicatas e referências externas não autorizadas bloqueiam a transformação. Testado em exemplos do Essentials v21.1 (69 metadados e 19 tabelas preservados byte a byte no plano identidade). Não foi aplicado a uma instalação, pacote ou save.

### Recibo de composição v1

A proposta de Johto em staging agora pode ser vinculada ao SHA-256 do ZIP autorizado, ao inventário ocupado do alvo, aos hashes pré e pós-composição e ao mapeamento explícito de cada MapID de origem e destino. O recibo exige uma vaga comprovada para cada destino e bloqueia qualquer mudança nos bytes dos mapas ocupados, inclusive os usados como pontos de conexão. O resultado continua `staging_only`, sem autorização para publicar. Seus insumos ainda precisam ser coletados de uma cópia real das duas fontes; os testes sintéticos não atestam compilação, mapa jogável nem disponibilidade de uma faixa de IDs.

### Trazer a geometria de Johto da fonte do autor, sem redistribuição

A obtenção de origem funciona separadamente da composição. O módulo `qa.unified_campaign.johto_author_source` consulta o botão de download da [página original no Eevee Expo](https://www.eeveeexpo.com/resources/828/), exige o identificador público esperado no MEGA, baixa para uma pasta de staging existente e verifica formato, tamanho e SHA-256. Reutiliza apenas um cache íntegro. Não executa nada do pacote, não o inclui no GitHub e não altera a instalação do jogo. No Windows, a descriptografia usa CNG; no ambiente Linux, usa OpenSSL.

```text
python -B -m qa.unified_campaign.johto_author_source --cache <pasta-de-staging-existente>
```

Confirmação do download real: arquivo 7z de 8.330.075 bytes, SHA-256 `0ec75515960c8ce8a5b415afb6698ceb3ad141448f0196f8659c3bcf6e436db2`. O catálogo interno contém 152 arquivos MapNNN do conjunto Kanto/Johto. É **uma fonte diferente**, tanto do ZIP v1 previamente auditado quanto do OFFLINE12 privado. O mapa 079 é New Bark Town, o 080 Cherrygrove, o 081 Violet e o 087 Mahogany, mas os IDs da fonte não são IDs de destino. O pacote não passa como OFFLINE12 e não substitui a revisão de cada mapa, as ligações locais, os interiores / eventos autorais e a comprovação de compatibilidade. A próxima etapa é auditar a geometria dessa revisão sob recebimento próprio e reconstruir em staging contra a base exata do alvo, sem os arquivos brutos de terceiros no instalador.

A revisão `johto-author-geometry-v1` extrai em staging somente os 74 mapas de origem, os dois índices e 14 imagens necessárias encontradas no arquivo. Os 90 membros são conferidos individualmente por tamanho e SHA-256 antes de criar a saída. Nem executáveis, scripts, áudio, saves nem mapas de Kanto são extraídos; MapInfos e Tilesets da fonte ficam na pasta isolada e nunca são copiados por cima do jogo. O teste com o 7z real e libarchive gerou o recibo `GEOMETRY_ONLY_NOT_INSTALLABLE`. A autotile `R49Water.png` não veio no pacote e o próximo passo deve confirmar seu uso real por mapa, antes de transformar a revisão em entrada do estágio reprodutível. No Windows, o staging usa o `7z.exe` do 7-Zip por lista literal em uma pasta temporária, confere que só os membros solicitados foram escritos e recompõe os bytes na ordem do manifesto. No Linux, usa `bsdtar` com suporte 7z. O arquivo real e a ordem dos membros foram validados localmente com libarchive; a extração com `7z.exe` ainda precisa passar no runner Windows.

A revisão pública também já passou por `audit_johto → plan_johto → stage_johto` via `qa.unified_campaign.johto_author_preview`. A prova usou MapInfos, Tilesets e os **207 mapas físicos** do Decades fixado em `ff6091b23603b3298ad72a7584b02a51e1d01c0e`, verificados antes/depois. O gerador criou **74 mapas remapeados** em uma pasta descartável e confirmou que a autotile ausente `R49Water.png` não é usada. Os IDs 600–673 do ensaio são **somente do sandbox**, não reservas na campanha unificada (Kanto e Johto mantêm os bloqueios existentes). O resultado ainda é `GEOMETRY_PREVIEW_ONLY`: não traz a lógica de eventos, interiores, conexões ou autorização de instalar. Os índices e os mapas da base foram preservados, e nenhum executável ou save foi aberto.

A prévia agora importa **42 conexões Johto** depois de conferir o PBS original extraído diretamente da revisão 7z (SHA-256 do membro `f7fa3768fa968b8dd4b284342c29e5ea03e7722ab3cb0f3660f38d57e3bd7170`). O adaptador lê o arquivo completo, mas não copia as 69 conexões fora do recorte nem as reaproveita no jogo. A comparação com o grafo histórico confirmou as mesmas 42 relações; a prova primária é o arquivo do autor atual. O gerador estrutural preservou a base Decades e produziu 42 linhas Johto remapeadas em saída separada. Não comprovou passabilidade no motor. **A ligação Rota 29–Cherrygrove e as portas da casa/laboratório de New Bark ainda faltam**: não aparecem automaticamente com o download e devem ser implementadas/revisadas no Blue.

### Gate Windows antes de gerar a campanha combinada

O validador `qa.unified_campaign.windows_combined_gate` cruza **uma proposta explícita** com o censo de uma cópia descartável: índice e disco têm de concordar; referências pendentes, perfil legado de Johto, destinos protegidos de Kanto/Hoenn/Sinnoh e qualquer mapa ou referência em uso bloqueiam a proposta. Não dá nem reserva números. Passar no gate não permite escrever na instalação nem declarar jogo pronto. O workflow `Blue-Story Windows · campanha combinada QA` roda os testes, recompila o Blue-Story e executa somente seu self-test no runner Windows. Um binário compilado nessa tarefa **não contém por si só uma campanha unificada**, não é enviado ao release e não recebe saves reais.

A ligação autoral **Rota 29 ↔ Cherrygrove** agora tem dois eventos de contato na prévia, sem editar o cenário. As estradas nas bordas se alinham, mas o posto bloqueia o acesso vindo de New Bark e do centro da cidade; acrescentar só uma linha de conexão PBS não resolveria. Testamos estruturalmente o caminho até cada porta e a volta, e a chegada fica um passo longe do gatilho oposto. As 42 conexões originais e os arquivos da base Decades permanecem intactos. Ainda é uma prévia isolada: faltam a montagem dos interiores/eventos de New Bark e a verificação no motor.

O censo parcial de referências `python -B -m qa.unified_campaign.windows_reference_scan --game <cópia>` lê mapas nativos e pais de MapInfos, sem abrir saves, compilar ou executar Ruby. Na base oficial verificada do Decades, contou 207 entradas e arquivos, **1.123 transferências diretas** e 203 referências de hierarquia; o **ID 3** aparece como destino, mas não está no índice ou disco. Ele fica protegido, não é vaga. O censo indica separadamente referências/rotas opacas e ainda precisa de CommonEvents, PBS, plugins e política de saves. Por isso devolve código 2, não libera nenhum número e não vira recibo de instalação.

O censo Windows agora inspeciona também as camadas nativas da base fixada: **10 CommonEvents**, mapa inicial/editor em System, 184 metadados e 768 tabelas de encontros nos PBS e compilados. O PBS de conexões desta base tem só comentários e a tabela compilada correspondente está vazia, portanto nenhuma linha histórica comentada foi tratada como ligação ativa. A leitura ampliada encontrou **19 IDs referidos sem mapa físico/indexado** (incluindo o 3); nenhum pode ser presumido vaga. Os arquivos de scripts e plugins compilados foram identificados como **405 e 57 seções opacas**, sem executá-las. Isso ainda não fecha o censo do produto Windows com todas as regiões, nem decide a migração de saves.

A prévia inicial de New Bark agora combina **77 mapas** (74 de Johto + quarto, térreo e laboratório), conserva **42 conexões** da fonte e verifica **8 transferências** (seis acessos internos e as duas da Rota 29/Cherrygrove, preservadas byte a byte). As geometrias internas usam as artes originais identificadas a partir da base Decades fixada e a autoria Blue; não importam scripts de doadores. Esta saída de `johto_author_new_bark` é revisão isolada, não instalável. O próximo teste precisa montar uma base executável descartável, incluir metadados/sistema/PBS no fluxo de QA e conferir spawn, passagem e retorno em saves sintéticos. IDs de interiores desta pasta não podem ser usados na campanha compartilhada.

A triagem léxica opcional `qa.unified_campaign.windows_ruby_reference_scan` descomprime com limite e tokeniza os arquivos oficiais com Ripper, **sem executar** os scripts analisados. Ela reconhece formas explícitas como atribuição a `$game_temp.player_new_map_id` e algumas chamadas de transferência, distingue argumentos opacos de literais simples e não trata comentários ou texto como comandos. Na base Decades examinou **405 seções do motor e 358 arquivos de plugins compilados**, encontrando **169 ocorrências de referência não literal nos padrões cobertos**, sem candidato literal nesses padrões. Isso não é uma auditoria semântica: não cobre todas as maneiras de calcular destinos. Continua bloqueado para alocação e todos os resultados são apenas evidências para a cópia QA.

### Primeiro smoke nativo de New Bark no runner Windows

O workflow do PR de QA, ativado somente por label no #465 deste repositório, monta a revisão pública e uma segunda cópia Windows descartável. Compila no motor e exige recibo inédito de Novo Jogo, seis portas entre quarto/casa/New Bark/laboratório e gravação/reabertura de um save sintético. Preserva o posto R29 e os 77 mapas da prévia; **o posto não é percorrido por esse smoke mínimo**. Só o recibo JSON sai do runner. O overlay passou em prova estrutural local, sem modificar 221 arquivos da base; o resultado nativo ainda depende da primeira execução no Windows. Nada aqui é instalável ou libera IDs de produção.
