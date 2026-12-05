# Blue Map Studio

Editor local de mapas e eventos RPG Maker XP do Dessastre Paradoxal.

## Abrir no Windows

1. Execute o Blue-Story com internet para sincronizar a pasta do editor. Feche o `Game.exe` antes de salvar mapas.
2. Abra `Johto-Map-Studio\EDITAR_MAPAS.bat` ao lado do instalador ou em `%LOCALAPPDATA%\PokemonBlueDessastreParadoxal\Johto-Map-Studio`. O atalho anterior, `EDITAR_MAPAS_JOHTO.bat`, também abre o Blue Map Studio.
3. Deixe o terminal aberto e use o navegador em `http://127.0.0.1:8771/`.

## Explorar mapas

Use **Região** e **História ou área** para navegar. A árvore de `MapInfos.rxdata` organiza cidades, interiores e áreas. Os catálogos de campanha do projeto também agrupam mapas de Hoenn e Sinnoh por etapa quando o recibo da instalação identifica seus mapas. A lista só abre arquivos de mapa presentes nos perfis selecionados, usando os respectivos gráficos da pasta `Graphics`. Regiões sem mapas locais aparecem com contagem zero. O editor abre a campanha principal e os perfis separados do Blue-Story. Quando o mesmo MapID existe em dois perfis, a lista mostra o perfil de cada mapa.

Para incluir um projeto RPG Maker XP de outra pasta, use a linha de comando. A chave depois de `--profile` indica a região dos mapas cujo índice e recibos não a identificam. Repita a opção para abrir vários perfis.

```bat
py -3 scripts\regions\johto_map_editor.py --game-dir game --profile "PALDEA=C:\MeuProjeto\Paldea"
```

Use `--game-dir` com `--region` para escolher uma base externa como pasta principal. A pasta precisa conter `Data\Tilesets.rxdata` e os arquivos de mapa RPG Maker XP. Para ver a arte na prévia, mantenha os tilesets e autotiles correspondentes em `Graphics`.

## Editar no mapa

- Selecione a camada Piso, Meio ou Topo para pintar, apagar ou capturar tiles. A prévia mostra as três camadas e o primeiro quadro dos autotiles.
- Use **Novo evento** para colocar um NPC, diálogo, script ou transferência. Configure nome, posição, gráfico, gatilho e condições por página. Selecione um comando existente ou adicione um na página. A lista JSON de comandos dá acesso aos códigos RMXP. Parâmetros nativos representados como `original` referenciam dados da página carregada.
- Use **Editar evento** no evento selecionado ou ajuste sua posição pelo painel ou pela ferramenta **Evento**. Para editar uma transferência direta, informe destino e coordenadas no formulário; as portas de volta são eventos separados. O destino pertence ao mesmo perfil do mapa.
- **Duplicar evento** copia as páginas, condições, gráfico e comandos do evento selecionado e atribui um novo ID quando você salva. Revise referências explícitas a outros eventos ou switches antes de testar a cópia.
- **Aplicar evento ao mapa** mantém o rascunho na interface. **Salvar no jogo + backup** grava as alterações no `Data\MapNNN.rxdata` do perfil e guarda o original em `.blue-backups\map-studio-…`. Se a versão do mapa mudou desde que você o abriu, reabra antes de salvar. O evento de inicialização de Johto é protegido.

## Publicar patches de Johto

Nos mapas da prévia de Johto reconhecidos na campanha principal, o botão **Publicar este mapa na main** salva o mapa e publica o patch compatível em `data/regions/johto-map-edits/`. O patch contém os tiles e ajustes de posição e destino que o instalador já consegue reaplicar. A primeira publicação pode pedir autorização do GitHub no navegador. Se o arquivo remoto mudou desde a verificação, o editor interrompe a publicação.

Eventos novos, cópias, edições de páginas e alterações de outras regiões ficam na instalação local. Uma atualização que substitua mapas do perfil pode requerer reaplicar essas edições. Os backups ficam junto ao editor, inclusive quando ele abre outro perfil.
