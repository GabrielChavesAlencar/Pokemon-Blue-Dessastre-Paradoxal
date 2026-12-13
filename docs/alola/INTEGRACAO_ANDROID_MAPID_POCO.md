# Alola na instalação Android compartilhada do MapID

**Não use a prévia isolada v01 como instalador incremental.** Ela foi feita para abrir uma cópia separada. Este é o procedimento para acrescentar apenas a parte jogável de Alola à entrada existente que hoje aparece como **Kalos Teste**. Galar continua reservado para integração própria.

## Acesso e modo de trabalho

- Nenhum acesso ao aparelho até Gabriel autorizar explicitamente e confirmar que não há outro Dot fazendo alterações. Usar o Windows conectado ao POCO por USB; o computador na nuvem não é o host do cabo.
- Começar por `adb devices -l`. Só prosseguir se a linha do POCO autorizado estiver como `device`. Se estiver `unauthorized`, aguardar aceite no próprio aparelho. Se houver mais de um aparelho, selecionar explicitamente o serial correto. Conferir com scrcpy somente dentro da autorização.
- Conferir no JoiPlay a pasta que a entrada **Kalos Teste** abre. Não adivinhar pela versão ou pela pasta mais recente. Registrar localmente o caminho e a versão real. Não enviar serial, caminhos pessoais ou saves ao GitHub.

## Backup e pré-verificação

- Fechar o JoiPlay. Confirmar espaço livre. Guardar fora de qualquer pasta ativa do jogo uma cópia integral rastreável da instalação e dos saves, inclusive do File B. Comparar contagem, tamanho e SHA-256 dos originais e do backup, reler o backup e conservar o recibo local. Não editar o File B original.
- Fazer auditoria sobre uma cópia descartável **da instalação Android real**. A ferramenta `alola_android_shared_preflight.py --copia-android <pasta> --ids <ids-do-lote>` só lê arquivos de mapas/registro e imprime recibo na saída padrão. Seu recibo não inclui saves. Repetir com `--comparar-recibo` antes da troca, mais a conferência de todos os arquivos que serão editados.
- Cada MapID proposto deve ser de Alola no registro central (6000–6999), livre tanto no índice quanto no disco. 7000–7999 ficam intocados para Galar. Colisão, dono ambíguo, mudança do fingerprint ou outro Dot atualizando a base: parar e reconciliar sobre a base nova. A auditoria não substitui a verificação de dependências de evento, tileset e áudio.

## Delta incremental e validação

- Montar o delta na cópia real de Android: arquivos novos de mapas, gráficos e áudio com identidade própria; eventos e ligações limitados ao trecho efetivamente testável. Mesclar somente as entradas e os scripts necessários em `MapInfos.rxdata`, `Tilesets.rxdata` e `Scripts.rxdata` da própria base, mantendo o resto. Não transplantar esses arquivos de outra build ou de Windows.
- Na cópia de teste e com saves descartáveis: (1) iniciar um New Game de Alola; (2) entrar e voltar pelo NPC de regiões, sem liberar destinos incompletos; (3) abrir Kalos; (4) abrir **uma cópia** do File B na Rota 9 de Kanto e descartar o save ao terminar. Não é necessário jogar toda a campanha.
- Guardar um recibo com versão/fingerprint da base, hashes antes/depois dos arquivos alterados, MapIDs e resultado observado de cada teste. Não enviar saves ao GitHub. Só se todos passarem, aplicar o delta à instalação que a entrada atual usa, confirmar os mesmos acessos no POCO e deixar uma única entrada ativa. Manter o backup; se algo falhar, preservar a entrada original e não substituir os saves.

Estado deste documento: auditoria preparada; sem acesso ao aparelho, backup, delta real ou teste em JoiPlay.
