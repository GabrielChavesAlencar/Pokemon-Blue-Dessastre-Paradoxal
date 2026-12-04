# J04/J05 · Laboratório de Elm e escolha física do inicial

O menu Novo Jogo deve escolher **só a região**. O inicial de Johto é escolhido no
laboratório Blue-autoral de New Bark: conversar com Elm, interagir com uma das
três Poké Bolas e receber Chikorita/Cyndaquil/Totodile uma vez. Nada de conceder
um inicial no menu, disparar os callbacks sem ator, abrir porta falsa ou marcar
a história como concluída.

## O que existe

- [Gerador autoral fixado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/5e2618daf3cdaf729ef1b6666cb4ee3d01c15fdf/qa/unified_campaign/johto_author_new_bark.py)
  reproduz os interiores de New Bark a partir da fonte Aenaon e de Decades
  `ff6091b23603b3298ad72a7584b02a51e1d01c0e`. Usa o objeto do mapa 032 de
  Decades só como molde: todas as células e eventos internos são substituídos
  pelo projeto Blue-autoral. O laboratório 20×16 não é o aeroporto doador
  nem um mapa defeituoso a se adivinhar. O gerador antigo 676 documenta o
  hash da cópia privada. O mesmo projeto pode ser regenerado sem pedir envio
  ao usuário, mas o hash do **novo** resultado deve ser aprovado separadamente.
- [Portas e atores autorais](../../data/regions/johto-stage07-warps.json):
  New Bark `(5,21)` → laboratório `(10,11)`, retorno de `(9,12)`
  → New Bark `(5,22)`. [Eventos de história](../../data/regions/johto-stage08-story.json):
  Elm `(10,4)`, sprite `NPC_HGSS_Professor_Elm`; bolas `(7,7),(10,7),(13,7)`
  com `Object_Ball`, callbacks definidos. Os sprites/posições têm de ser
  conferidos no resultado. A ferramenta existente `johto_native_overlay.py`
  valida **apenas warps 201** na abertura; ela não instala esses scripts de
  interação nem comprova os iniciais. Ela usa IDs privados de QA, não IDs
  públicos da faixa 1000–1999.
- [Conferência no GitHub Actions](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47394245138/job/145255400235):
  74 papéis auditados, 0 Elm Lab registrado. No binário real de New Bark
  (1002, 22×48), `(5,21)` e `(5,22)` têm piso seco passável pelo critério
  estático. Isso não identifica a fachada/entrada física no binário composto
  nem garante que a saída não fique obstruída por um ator. Provados 2 contratos
  de porta, 1 Elm e 3 callbacks das bolas; nenhum evento instalado.

## Bloqueios e sequência

1. Revisar no registro central a identidade estável independente do laboratório
   existente Blue-autoral (sem copiar 676 nem inventar um ID neste ramo).
2. Rodar a geração pinada apenas em staging isolado e atestar bytes/arte/sprites,
   ambas as portas verificadas no mapa composto, chegadas sem ativar outra saída
   e circulação da porta a Elm e às três bolas. Usar o hash externo da revisão,
   não um hash autoaprovado no arquivo.
3. Montar, então, Elm e as três interações de ação no laboratório real via o
   contrato J05; o conjunto não concede Pokémon em viagens, após cancelar,
   duas vezes, fora do laboratório ou por simples escolha de região. A guarda
   local de R29 deve impedir sair sem inicial sem bloquear a ida/volta ao laboratório.
4. Só depois testar nativamente no Windows autorizado em sessão descartável
   (nenhum teste iniciado neste lote). Continuar precisa reabrir a mesma escolha,
   sem editar saves preexistentes. Não contar este recibo como jogo pronto.

## Geração repetida e proposta de registro

Em [47394975779](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47394975779/job/145257975306)
o mesmo gerador oficial produziu fisicamente a sala 20×16 em **997 temporário**,
Map SHA-256 `9079a6e05409e160ec09a3f3fc444f145ae92e2fcfa9ec2ea9b12f74b05fecb6`,
gráfico SHA-256 `39fef3a3c34a7027fe2e46f9e0cf9282a8d48338cc3bb4491bbac37f888a24d4`,
porta `(9,12)` com gatilho 1 e comandos `[201,0]`. Resultado confirmado por
parse binário. 0 atores/bolas registrados; 0 arquivos distribuídos. Não se usa
o 997 desse staging nem se substitui o 676 prévio.

**Proposta para discussão no registro: 1074** como `JOHTO_NEW_BARK_ELM_LAB`.
Consulta aos registros/projeções (14 refs incluindo main, os ramos relevantes
de Johto/MapID, atalho/iniciais e receita entregue `fd2fdfd`) encontra 74 papéis
ocupando **1000–1073**, nenhum 1074 ou reserva de compatibilidade; busca também
em 32 arquivos da receita distribuída (migração, fixtures, `registry`, instalador e
documentação), sem referências ao número. Ausência da tabela não equivale à
vaga física: antes de efetivar, centralizar o vínculo em
`qa/mapid_lab/extended_registry.json` e `docs/MAPIDS_REGISTRO_CENTRAL.md`,
conferindo índice, arquivos, recibos, PBS e branches aplicáveis na integração.
Somar um mapa muda 990→991; manter o gate de composição/viagem consistente, sem
remover as verificações dos outros mapas.

Compatibilidade de jogos: a modalidade física só existe para uma **aventura
nova** criada com recibo positivo de prólogo. Não inferir por faltar flag
antiga, por estar em Johto ou por a equipe estar vazia em visita. Não limitar
a circulação nem oferecer outro inicial aos saves que já receberam Pokémon no
menu anterior. Na futura integração, a interação exige `prologue_pending?`,
a escolha verdadeira informa `record_prologue_starter!`, e só se avalia
`finish_prologue!` no ponto de retorno físico que tiver prova.

## Composição QA preparada

[47395956188](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47395956188/job/145261400188)
gerou a sala 20×16 com retorno original projetado para 1002, mais Elm (2)
e Poké Bolas (3, 4, 5) com ações; removeu exatamente os três ícones estáticos.
SHA-256 do binário composto, **somente em memória**, 
`21fb4215bee1241f6983b3b6d73ec3ed67138ef12a735838ea98b833437aae9e`.
PNG de Elm confirmado na revisão nativa fixa, SHA-256
`f055fac3e45a48efd927f4f8729462d9b749b6c75e7e98fd1e0e4f491c5bfccb`.
Os 74 mapas originais não mudaram byte a byte. O plano de porta da cidade
transporta do `1002 (5,21)` para a sala candidata `1074 (10,11,2)` sem levar
outras portas antigas; a saída projetada leva a `1002 (5,22,2)`.
Nenhuma das duas portas foi ativada na versão entregue.

As três escolhas passaram em fixture de ator/bola exatos. O adaptador só recebe
um marcador positivo do Novo Jogo de Johto, exige estado ativo/real e o avatar
diante do ator, revê esse contexto após o menu, registra o objeto Pokémon real
via API do prólogo e retira só o objeto recém-adicionado se falhar. Não usa o
callback legado de entrega que altera o Pokégear. Save legado, visitante,
cancelamento, troca de mapa durante o menu e replay não concedem nada. A fase
não termina por uma escolha nem por simplesmente carregar a porta: a saída
precisa de prova física de que chegou no mapa/piso esperados.

### Porta pareada em New Bark

[47396450383](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47396450383/job/145263140725)
reprojetou a geometria dos 74 papéis na ordem JR05 e compôs, em memória, a
porta para Elm sobre o binário exato de New Bark (1002). O único evento
adicionado é o warp autoral reprojetado, ID 1; o original é event-free. A
comparação conservou todos os campos de piso, passabilidade, prioridades,
tags e geometria e deixou intacta a projeção dos 74 mapas. O agente regional
dinâmico não foi montado nem medido por este teste. Hash da cópia QA da cidade:
`c425ea0151c8b4f8039a737a528654ade44b5c7bc29a5976522af2d9b3743cdd`.
Porta 1002 `(5,21)` → 1074 `(10,11,2)`; saída 1074 `(9,12)` →
1002 `(5,22,2)`. Os dois comandos 201 foram verificados após serializar/ler,
sem colisão com outro trigger no pouso. `Object_Ball.png` foi conferido
da fonte Decades pinada: `f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220`.

Fixture da ordem Elm → bola → retorno simulado mantém 1 inicial e mochila
inalterada. Não se chama `finish_prologue!` ao ler ou aproximar da porta:
essa marca requer que o motor confirme o retorno no mapa/piso da cidade.
Nenhum dado foi distribuído. O gate verdadeiro da versão espera registro
de 1074 revisado, índice 991 montado, integração de arte/runtime e
travessia/saída nativas verificadas; não avançar barra de jogabilidade.

### Interface de montagem do instalador (somente fonte)

`scripts/regions/johto_elm_mapid_export.py::export_payload(...)` devolve
`files: {caminho POSIX relativo: bytes}` e `proof` com hashes de insumos e
saídas, sem escrever arquivos. A lista de arquivos reais de mapa deve ser
obtida do mesmo alvo, passada como `frozenset`; não deduzir presença só do
índice. Aceita 281 (QA de 207+74 mapas) ou 990 (forma da instalação de
viagens) e recusa se 1074 já aparecer, mesmo sem índice, ou se faltar
identidade de algum dos 74 terrenos anteriores. Acrescenta ao índice o
laboratório com pai 1002 e anexa um único tileset; nunca altera registros
ou paletas anteriores.

O resultado inclui 1002/1074/MapInfos/Tilesets, gráfico do laboratório, PBS
de metadados `[1074]` e uma fonte Ruby **passiva em Data**. O instalador
é que decide carregá-las após compilar, chamar o registro de ator com o
mapa e IDs atestados, e injetar as portas do prólogo. `JohtoPilot.rb` é
dependência de diálogo (`regional_state`/`elm`) da revisão entregue `fd2fdfd`;
a interface não exporta, altera nem carrega outra versão de JohtoPilot. Reaproveita sprites e os
três autotiles Decades `water2`, `Waterfall2`, `Tall Grass` somente com os
hashes confirmados; recusa substituir ativo de terceiro. A exportação não
registra callbacks, não termina prólogo, não compila PBS, não dá inicial,
não modifica o instalador ou a distribuição. O teste
[47402510359](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47402510359/job/145284370397)
provou 281→282 e recusou ID ocupado; a forma integrada 990→991 segue
dependente do gate e testes de viagem do instalador.

### Candidato de início em New Bark (adaptado)

[47403605774](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47403605774/job/145288271687)
leu do binário autoral Blue a chegada do evento `JH_HOME1F_TO_TOWN` para
**1002 (13,34, direção 2)**. Essa posição é a da saída da casa, **não** a
chegada do agente (13,35), um ponto inventado ou o quarto original. No
terreno alto, já com a porta Elm em QA, há 21 passos secos e recíprocos
até a porta 1002(5,21), e 20 passos de volta desde a chegada na cidade
(5,22), sem passar por (13,33), (13,35), (13,36) ou acionar outro evento.
São trilhas estáticas verificadas no mapa, não observação no motor.
O título só escolhe região: nada nesta prova concede um inicial, ativa
uma porta pública, modifica saves ou confirma saída do prólogo no jogo.

### Preparação a partir da montagem do instalador

A função `scripts/regions/johto_elm_mapid_prepare.py::prepare_elm_payload`
recebe a cópia de jogo já montada, os arquivos autorais de Johto extraídos
e o 7z oficial já disponível localmente, um espelho verificado do Decades,
uma pasta temporária exclusiva e o caminho absoluto do 7-Zip. Confira
`expected_count=990` para a integração. A função abre as entradas só
para leitura, cria/limpa uma pasta temporária separada para o gerador e
devolve todo o plano como bytes em memória, sem aplicar nada. Se faltarem
membros no diretório extraído, extrai **só os previstos** do 7z local após
conferir SHA; não tenta baixar fontes. O instalador decide como e quando
gravar, compilar no motor, registrar as ações, confirmar a saída e validar
a contagem 991.

[47406419707](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47406419707/job/145298061371)
confirmou em Linux 76 membros reaproveitados e 14 recuperados do 7z. Os sete
arquivos reproduziram byte a byte os do export QA 281→282. Revalidou a
origem do início adaptado e as duas caminhadas de 21/20 passos estáticos.
Não gravou no jogo, não iniciou Game.exe e não usou saves. A preparação de
fontes para a fixture faz downloads oficiais; a função em si não tem rede.
