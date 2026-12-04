# Kalos · Shalour → Rota 12 → Coumarine, cenário descartável

`qa/kalos_r12_corridor/prepare.py` prepara **material destacado**, não uma instalação nem um save: Shalour 5140, Enseada Oeste 5120, R12 Leste 5119 e Marina 5042, usando os quatro números já cadastrados no MapID Lab para facilitar a futura comparação. Não abre caminho para a Torre, o Rancho, estações ou outros mapas deliberadamente fora deste recorte. A Torre completa e seu recibo legítimo são pré-condições de uma futura aceitação, não simulados pelo preparador. O candidato não tenta montar o perfil nem registrar viagens.

O preparador usa os geradores de campanha, os tilesets e o sprite de ensaio já fixados no cenário Windows descartável da Cintilante, e o papel externo Kanto 5. A fonte de arte é verificada pelo manifesto FRLG (hash/tamanho de cada arquivo); o código recusa uma tabela Decades fora da revisão. No recorte, só o clone outdoor é exportado, e sem índice MapInfos, marcadores de instalação ou saves. Não publique o material exportado; ele é para uso descartável com as fontes já aprovadas e sem copiar para uma instalação pessoal. O preparador não baixa fontes.

## Teste leve

O CI Linux usa uma tabela **de fixture**, com a mesma identidade esperada de água nativa no cenário anterior (1072/tag 6 da [auditoria da HM03](SHALOUR_RIVAL_HM03_ROTA12_BASE_WINDOWS.md)); não recertifica os binários. Constrói quatro mapas em memória, lê de volta os seis portais com comandos 201 e comprova que o único portão específico, Shalour → R12, exige `route_open?(true)`. Os contatos de HM03 e Lapras carregam o mesmo requisito. As duas direções precisam de uma perna contínua na água e nenhum caminho só a pé; os planos são de topologia, não simulações do motor. Tags, prioridades e máscara erradas são recusadas.

O teste Ruby carrega o código real das políticas e da história. Só o provedor externo do recibo do instalador, itens, personagens e UI são objetos de teste. Sem recibo real a política retorna `:native` e a porta continua fechada, mesmo após HM03 e os marcos. Sem Rumble, vitória de treino Mega, marcador da Torre ou item que realmente ensina Surf, a porta não abre. O teste também confere o registro único da MO, a recusa do presente e a recuperação de Lapras quando se libera um espaço no grupo. Nenhuma ação pesada Windows ou gameplay foi executada.

## Pendências para a futura prova nativa

1. Preparar um perfil **descartável** a partir da instalação autenticada do MapID Lab, conferir as identidades e hashes do MapInfos e preservar todos os mapas e slots existentes que fiquem fora do recorte. Montar a composição da Torre completa sem forjar a prova de Kanto, nem fazer `BlueRegionalPolicy` devolver `:allowed` por override. Guardar os artefatos do questionário e do treino já comprovados; sem recibos válidos, refazer apenas os marcos necessários na cópia descartável.
2. Usar o export somente como entrada destacada, não copiar `Tilesets.rxdata` inteiro por cima do pai: o perfil integrado precisa preservar seus tilesets e apensar/referenciar a paleta autorizada localmente. Verificar hashes e tipos de toda imagem e do índice de mapas antes do primeiro movimento.
3. Testar recusa fria na saída, passagem após a entrega real, Lapras/restrições de grupo, Surf realmente **aprendido** e acionado pelo motor em cada margem. Comprovar a entrada em R12 Leste e Coumarine, retorno a Shalour, arquivo descartável recarregado e nenhum desvio pelo monotrilho. O caminho topológico sugerido não substitui a observação de posição, direção e estado de Surf a cada passo.

## Adaptador MapID de eventos, sem instalação

`qa/kalos_r12_corridor/mapid_overlay.py` consome uma **cópia descartável** de `versions/b6315916340adb316231dd5329596bcc50d4bfe5`, que deve conter o `runtime/` e o `manifest.json` produzidos pelo instalador. O pin externo `399d194e9e66d12b1662dee6b5a911bdb338eedfa6945f06fdda86b9bf76e376` vem da linha `MAPID_SETUP_RUNTIME_TRANSACTION_OK` do [job instalado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47244814393/job/144745255073), não do manifesto encontrado no próprio diretório. O instalador entregue não é esse runtime. **O runtime desse job e seus doadores autenticados ainda não estão disponíveis como entradas desta tarefa.**

O adaptador cruza o índice, inventário declarado e os 990 arquivos; verifica hashes do índice, mapas selecionados, scripts e arte necessários antes de usá-los. Revalida o doador oficial indicado no manifesto FRLG e usa os slots do próprio perfil pai. Os quatro mapas produzidos precisam manter todas as propriedades, bytearrays de terreno e tilesets iguais aos originais; somente os eventos, nas seis transferências e nos contatos autorais, podem ser acrescentados. Não copia o compilado de tilesets antigo por cima do pai, e não mexe em saves, MapInfos, outros mapas, marcadores ou instalação. O resultado é um delta destacado com hashes de antes/depois, não um novo manifesto de instalação. O consumidor futuro deve verificar o manifesto **completo** do pai antes de qualquer montagem e ligar os scripts/recibos autênticos separadamente.

Na ausência dos binários do pai genuíno, o CI leve usa fixtures explícitas para testar contrato, escopo, preservação de mapa não relacionado, pin incorreto, arquivo alterado ou excedente, ID com dono diferente, colisão de eventos e alteração de paleta. Não testa nem declara o runtime genuíno montado.

### Recuperação das entradas autênticas, sem iniciar partidas

O [run de referência 47244814393](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47244814393) reteve só o [envelope criptografado do instalador](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47244814393/artifacts/15793652450), com 38.323 bytes. O contrato do upload não contém o `runtime/`, seu `manifest.json` ou o doador. O diretório `LocalAppData/BlueMapIDLabDeployment/versions/<revision>` do runner foi temporário. O recibo público comprova o hash, mas não recupera os bytes desse diretório.

As rotas existentes têm escopos diferentes:

- O [workflow de montagem de fontes](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/.github/workflows/mapid-windows-setup-assemble.yml#L30-L39) usa `--verify-source-assembly`: monta a geometria e confere arquivos, sem instalar ou produzir o mesmo manifesto nativo. Sua saída não é substituto para o pai aprovado.
- O [workflow da fase 3](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/.github/workflows/mapid-qa-windows-phase3.yml#L34-L103) roda etapas de jogo/Continue; não o repetir para este objetivo. A repetição `--install` observada contra uma pasta instalada detecta a revisão e reaproveita os bytes, então não comprova que outra montagem limpa produza o mesmo SHA.
- A [receita do instalador](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/scripts/mapid_windows/assemble_sources.py) tem um caminho suportado só de construção: `--install`, sem `--play` e sem rodar sondas de Continue. O motor é invocado apenas **como compilador**, no perfil descartável da [etapa de build](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/scripts/mapid_windows/runtime_prepare.py#L90-L158); o recibo real é gerado pela [transação existente](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/scripts/mapid_windows/install_prepared.py#L60-L96). O renderer hospedado já pinado limita a execução aos ramos MapID aceitos; não há esse job separado no ramo Kalos. Não sobrescrever `GITHUB_REF`, não mexer no ramo de terceiros e não executar no computador pessoal.

Próxima execução segura, quando houver o job de build separado: usar um runner Windows hospedado aceito e limpo; fixar a receita em `b6315916340adb316231dd5329596bcc50d4bfe5`; executar somente `--install`; reobter o [FRLG da fonte do autor](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/data/regions/kanto-source.json#L2-L7) com SHA `48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683`; conferir o manifesto completo com o verificador original e exigir literalmente o pin anterior, antes de chamar o adaptador no **mesmo scratch**. Não gerar recibos manuais, não subir arte ou runtime, não copiar saves. O log pode publicar só resultado, contagens e hashes. Se os bytes compilados divergirem, manter a trava: uma revisão idêntica do código, inventário com 990 mapas e sucesso da montagem não autenticam a mesma árvore instalada. Reprodutibilidade byte a byte não foi comprovada com dois builds limpos; um pin de nova árvore não substitui o atual automaticamente.

### Chamador opt-in para o build-only

O [workflow reutilizável](../../.github/workflows/kalos-r12-parent-build-only.yml) foi preparado no ramo isolado. Não tem gatilho de push nem dispatch próprio. O GitHub dá [o contexto real do chamador](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations#github-context) ao workflow reutilizável. Portanto, o único chamador aceito por este recorte é o ramo que **já consta** na receita original: `refs/heads/qa/mapid-regional-travel-kalos`, no mesmo repositório. Não há configuração de `GITHUB_REF`, mudança de allowlist nem autorização em ramo novo. O segundo checkout é o SHA do próprio workflow chamado; a receita permanece `b6315916340adb316231dd5329596bcc50d4bfe5`.

Opt-in exato: o responsável pelo ramo MapID aceito deve revisar e adicionar um workflow chamador exclusivamente para esse build na origem já permitida. Substitua `<SHA_CALOS_REVISADO>` pelo commit imutável que contém o workflow reutilizável. O chamador não precisa de acesso de escrita nem de segredos:

```yaml
name: MapID Lab · build-only de auditoria R12
on:
  push:
    branches: [qa/mapid-regional-travel-kalos]
    paths: [.github/workflows/mapid-r12-build-only-opt-in.yml]
permissions:
  contents: read
jobs:
  approved-hosted-build:
    uses: GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/.github/workflows/kalos-r12-parent-build-only.yml@<SHA_CALOS_REVISADO>
    with:
      build_and_audit: true
```

Esse arquivo chamador **não foi adicionado** a um ramo compartilhado. Também não se deve publicar/reexecutar a fase 3 de viagem como substituto. O job Windows monta o instalador somente no runner, executa `--install` (o motor atua só no compilador) e passa o parent gerado ao verificador original. O doador já baixado pelo instalador é extraído do cache em diretório temporário usando os membros e hashes permitidos, apenas depois de confirmar o pin. O adaptador audita quatro mapas, seis portas e dois trajetos topológicos de Surf, revalida o manifesto integral original e remove o delta destacado com o diretório temporário. Sem upload de runtime, arte, delta ou save. Se o pin divergir, o marcador `KALOS_R12_PARENT_PIN_MISMATCH no_export=1` encerra antes de extrair ou exportar. O CI de Linux valida o contrato do workflow e a sintaxe PowerShell, não executa o Windows.
