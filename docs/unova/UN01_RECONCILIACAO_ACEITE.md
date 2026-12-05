# UN01: origem por arquivo e pré-condições de UN03

## Arte e direitos

A [matriz de proveniência](../../qa/unova_campaign/un01_rollout_readiness.json) separa os arquivos exatos da origem artística e dos termos. Para Bianca e Cheren, o Decades fixado fornece quatro PNGs de BW1 e os tipos de treinador corretos no PBS adicional. Os overworlds têm crédito geral de DiegoWT; os rips de VS/BW têm crédito geral de Barubary. Nenhum desses créditos demonstra, por si só, a cadeia dos quatro arquivos exatos. Obter direto da fonte, sem redistribuir pacotes ou assets, continua a regra. Para fechar cada linha, registrar o arquivo original identificável, link do autor e condição de uso/crédito correspondente (ou arte própria/licenciada aprovada para substituir). A auditoria não autoriza redistribuição.

A listagem completa das árvores de caminhada (1.259 entradas) e retratos (809) do Decades encontrou Aurea/Cedric Juniper rotulados B2W2, não uma Juniper BW1 validada. O Oak de Kanto, na folha visual DPP, continua substituto de Juniper **somente em QA**. Os demais substitutos provisórios são Daisy FRLG para a mãe, Gentleman FRLG para o pai, Ruin Maniac FRLG para N e Mr. Fuji FRLG para Ghetsis; o retrato temporário de N também pertence a esse tipo. Não se confunde autorização para usar substitutos no protótipo com aceitação de origem, fidelidade ou uso público.

## Motor, portal e lacuna de integração

- [Agente Nuvema 4002](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47225980790) já comprovou o trajeto e o retorno via Continue no perfil antigo de 990 mapas. O script e o perfil permanecem intocados. Não prova que a sobreposição atual do prólogo ou a Rota 2 fazem parte daquela build.
- [Prólogo até Rota 2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47417386744) passou no perfil descartável de 216 mapas, sem injetar progresso. Não reutilizar/alterar saves, instalador, registro ou perfil integrado para supor compatibilidade. Uma futura integração precisa de reconciliar a tabela de mapas, a origem e substitutos finais, viagens e compatibilidade de saves, em uma cópia; sem publicação automática.
- As barras públicas históricas 0/32 e 7 mapas de piloto não contam como etapa de campanha liberada. Não mexer em site nem Vercel. As 12 fases de execução são outra contagem.

## Trabalho independente enquanto UN01 está aberta

O registro mantém Striaton **4066**, ginásio **4067** e Dreamyard **4018** apenas como referências U08. Próximas provas: localizar fonte editável e direitos (ou propor traçado autoral sem instalação); mapear portas de ida/volta, colisões e a ligação ao fim da Rota 2; manter Dreamyard e ginásio separados até prova; auditar regras de Bianca, trio do ginásio, primeiro emblema/Cut e C-Gear antes de qualquer evento nativo. Nenhuma cidade, interior, gatilho, passagem ou MapID novo entra com esse checklist. A abertura de UN03 continua bloqueada até o aceite que lhe corresponde.

## Recibo

[Auditoria 47422298459](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47422298459), tentativa 1, job 145353692785, revisão `00a60d8d22005f1db0b01aa6a923411307e76612`: `UNOVA_UN01_ART_PROVENANCE_AND_UN03_GATES_SOURCE_ONLY` e 92 testes Python. O inventário adicional conferiu objetos Git sem extrair sprites novos. Quatro arquivos identificados e zero com termos comprovadamente vinculados ao arquivo original; nenhuma Juniper BW1. Nenhum teste de motor ou publicação nesta rodada. Próximo passo independente: prévia autoral das ligações de Striaton a Leste/Dreamyard e ao sul/Rota 2, com ginásio só referência, sem montagem ou portas ativas.

## Decisão sobre arte provisória — 05/12/2026 (BRT)

Gabriel aceitou que a primeira versão use placeholders e pretende trocar a arte no futuro. A fidelidade visual definitiva (inclusive a Juniper BW1) deixa de ser requisito de aparência para o primeiro candidato. A decisão não comprova termos de sprites de terceiros; preferir substitutos existentes de uso já validado ou arte própria/licenciada. Os quatro PNGs BW1 na matriz continuam com autorização de uso público não comprovada. Não alterar types, nomes ou comportamento da campanha só para reutilizar um gráfico. Nenhuma publicação neste passo.

Próximo gate: sobreposição de integração em **cópia descartável**, não no perfil publicado. Confrontar os 7 mapas 4000–4006 e 12 portas com o perfil de 990 mapas; preservar Nuvema 4002, o NPC de viagem e o retorno. A guarda `index.size == 990` do agente antigo exige verificação explícita: anexar arquivos ao índice não prova que a viagem continuará funcionando. A casa 4078 e Rota 2 4047 ficam fora do perfil atual; nenhum novo MapID é reservado. Conferir conflitos do índice e eventos, depois provar viagem do agente → Nuvema → prólogo → Accumula/Rota 2 → volta e reabertura com save descartável, antes de discutir lançamento. Main, instalador, Android, saves pessoais e demais regiões não fazem parte desta rodada.

Gabriel confirmou em 05/12/2026 que os placeholders, quando necessários, devem vir de Kanto. Reutilizar em Unova sem editar Kanto; a substituição artística pode vir depois. O novo ensaio da guarda do agente detecta em fonte que projetar dois mapas adicionais sobre 990 dá 992 e não satisfaz a guarda atual. O contador é uma projeção, não uma verificação do índice real carregado. Próximo passo: confrontar a projeção com os dados reais do perfil descartável, auditar colisões e selecionar um adaptador de viagem limitado ao QA antes de rodar Windows. Não mudar a guarda do perfil entregue nem acrescentar mapas de outras regiões.

### Auditoria do índice real de integração

O [histórico da viagem](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47225980790) confirma que a receita IB02 gerou 990 mapas e que o agente retornou após Continue, mas não contém o índice bruto como artefato. A raiz `blue-mapid-ib02-stage` e o recibo `blue-mapid-ib02.json` podem ser gerados pela biblioteca `scripts/mapid_windows/stage_checkout.py` em cópia hospedada, sem rodar ou editar instalador. O auditor `qa/unova_campaign/un01_ib02_index_audit.py` lê esse resultado, verifica o hash do índice, ocupações 4047/4078 e destinos seguintes, as 12 portas recíprocas e a identidade de Nuvema. Nesta revisão só há testes negativos sintéticos de hash/colisão; a atestação real exige a saída autenticada da receita. Não trocar por uma amostra de 216 mapas.
