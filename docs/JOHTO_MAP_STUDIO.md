# Blue Map Studio

Editor local de mapas e eventos RPG Maker XP do Dessastre Paradoxal.

## Abrir no Windows

Abra `Blue-Map-Studio.exe` para usar a versão portátil. Ela procura a instalação padrão do Blue-Story em `%LOCALAPPDATA%\PokemonBlueDessastreParadoxal` e usa o Python que o instalador já preparou. Se a pasta padrão estiver ausente, selecione a raiz que contém `game` e `tools`. O executável contém o código do editor e usa os mapas da instalação selecionada.

Também é possível abrir `Johto-Map-Studio\EDITAR_MAPAS.bat` ao lado do Blue-Story ou dentro da instalação gerenciada. O atalho anterior, `EDITAR_MAPAS_JOHTO.bat`, continua funcionando. Deixe o terminal aberto enquanto usa o editor no navegador, em `http://127.0.0.1:8771/`.

## Explorar mapas

Use **Instalação**, **Região** e **Etapa da história** para navegar. No filtro de história, as áreas seguem a progressão da campanha. Por exemplo, Johto começa em New Bark Town, passa pela Rota 29 e chega a Cherrygrove City. A árvore de `MapInfos.rxdata` agrupa os interiores com a área correspondente. Os catálogos do projeto complementam a ordem de Hoenn e Sinnoh quando o recibo identifica seus mapas. Regiões sem arquivos no perfil selecionado aparecem com contagem zero.

O editor abre a campanha principal e os perfis separados do Blue-Story. Também detecta a versão ativa do **Blue MapID Lab**, incluindo os mapas de Unova e Kalos que o instalador disponibilizou. O perfil do Lab é de consulta para preservar a instalação verificada. Cada resultado mostra a instalação de origem, inclusive quando duas instalações contêm o mesmo MapID.

Para incluir um projeto RPG Maker XP de outra pasta, use a linha de comando. A chave depois de `--profile` indica a região dos mapas cujo índice e recibos não a identificam. Repita a opção para abrir vários perfis.

```bat
py -3 scripts\regions\johto_map_editor.py --game-dir game --profile "PALDEA=C:\MeuProjeto\Paldea"
```

Use `--game-dir` com `--region` para escolher uma base externa como pasta principal. A pasta precisa conter `Data\Tilesets.rxdata` e os arquivos de mapa RPG Maker XP. Para ver a arte na prévia, mantenha os tilesets e autotiles correspondentes em `Graphics`.

## Editar no mapa

- Selecione a camada Piso, Meio ou Topo para pintar, apagar ou capturar tiles. A prévia mostra as três camadas e o primeiro quadro dos autotiles.
- O mapa abre com um zoom que cabe na área de visualização. Use **Mover mapa**, mantenha **Espaço** pressionado ou arraste com o botão do meio para mover a vista. **Centralizar** leva a vista à área com eventos ou ao centro do mapa. O seletor inclui **25%**, **10%**, **5%** e **1%**.
- Use **Novo evento** para colocar um NPC, diálogo, script ou transferência. Configure nome, posição, gráfico, gatilho e condições por página. Selecione um comando existente ou adicione um na página. A lista JSON de comandos dá acesso aos códigos RMXP. Parâmetros nativos representados como `original` referenciam dados da página carregada.
- Use **Editar evento** no evento selecionado ou ajuste sua posição pelo painel ou pela ferramenta **Evento**. Para editar uma transferência direta, informe destino e coordenadas no formulário; as portas de volta são eventos separados. O destino pertence ao mesmo perfil do mapa.
- **Duplicar evento** copia as páginas, condições, gráfico e comandos do evento selecionado e atribui um novo ID quando você salva. Revise referências explícitas a outros eventos ou switches antes de testar a cópia.
- **Aplicar evento ao mapa** mantém o rascunho na interface. **Salvar só no jogo** grava as alterações no `Data\MapNNN.rxdata` do perfil e guarda o original em `.blue-backups\map-studio-…`. Feche o `Game.exe` antes de salvar. Se a versão do mapa mudou desde que você o abriu, reabra antes de salvar. O evento de inicialização de Johto é protegido.

## Salvar e publicar na main

O botão **Salvar e publicar na main** salva o mapa com backup e faz um commit no GitHub. Pode ser necessário entrar no GitHub no navegador na primeira publicação, com uma conta que tenha acesso de escrita ao repositório.

O arquivo publicado fica em `data/regions/map-studio-edits/`. Ele identifica a região, o perfil e a versão inicial do mapa e registra as alterações de tiles e eventos em ordem. Ao duplicar um evento ou reaproveitar um comando existente, o patch referencia o conteúdo do mapa de origem. Saves, gráficos e arquivos binários ficam na instalação. Se houver conflito com outro patch da mesma versão na main, a edição local permanece salva. O editor exibe o link do commit quando o GitHub confirma a publicação.

Para aplicar em outra instalação, baixe o JSON do patch e indique o jogo de destino. O editor verifica o checksum e faz backup antes de aplicar.

```bat
Blue-Map-Studio.exe --game-dir "C:\PastaDoJogo" --apply-map-edit "C:\Downloads\patch.json"
```

Nos mapas compatíveis da prévia de Johto, use **Publicar patch de compatibilidade Johto** para o formato anterior consumido pelo instalador em `data/regions/johto-map-edits/`. Esse formato cobre tiles e os ajustes de posição e destino aceitos pelo instalador. Os patches regionais têm aplicação pelo comando acima.
