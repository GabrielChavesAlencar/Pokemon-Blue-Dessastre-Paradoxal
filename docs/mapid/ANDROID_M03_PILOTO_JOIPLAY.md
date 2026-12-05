# M03: piloto MapID Android em instalação isolada

Estado: **MOBILE_NATIVE_PENDING**. Este roteiro é para QA; não é um link de instalação Android nem autorização para alterar a instalação pessoal. Base comum: receita Windows `5e1be29586f7a6f5d943e79906348285b3837b2f` (MapID Windows áudio); `424a6226` altera somente orquestração/observadores de QA.

## O que já passou

- O teste anterior [W08a](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46749853670/job/143009609909) e a reexecução em Linux sobre os mesmos blobs dessa receita passaram 6/6: caminhos canônicos, aliases, proteção de arquivos de mapas 999/1000/10000, reexecução sem mudanças, rollback e recuperação de interrupção real do processo. O candidato QA troca apenas duas checagens de nomes de mapa. O atualizador legado, seus limites e canal permanecem intocados.
- [Pré-checagem oficial](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46768409049/job/143075194059): JoiPlay 1.21.000 e plugin RPG Maker 1.22.00, assinaturas verificadas pelo emissor e suporte comum a arm64-v8a, armeabi-v7a e x86_64. Nenhum APK foi instalado nesse teste.
- [Preflight KVM](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46781204208/job/143119574925): acesso negado antes de iniciar Android. Não repetir a mesma rodada nem alterar permissões de hipervisor. Software emulation é apenas uma alternativa de diagnóstico a verificar, não um resultado.

## Montagem a preparar

1. Fixar o commit, os insumos publicados pelos autores e seus hashes. Cache separado com chave por receita e raiz de teste. Não anexar jogos ou APKs de terceiros. A entrega futura é uma receita de fontes, não novos pacotes binários do jogo.
2. Usar pasta e perfil dedicados ao piloto, fora de qualquer raiz Android estável. Exigir diretório direto, sem symlinks, coinstalação ou save existente. Antes do código do jogo, confirmar por leitura a pasta real usada pelo JoiPlay; não confiar em apenas um parâmetro de linha de comando. Bloquear se não for possível separar a pasta real de saves/cache.
3. Reaproveitar `qa/mapid_lab/fixture.rb` e `verify_fixture.py` para os mapas autorais; preservar o carregamento canônico de três ou mais dígitos. Validar a base e seu índice, a propriedade de cada slot, a geometria e o tileset passável; recusar se algum ID ou alias existente for ocupado. Criar somente o overlay de QA para os IDs cobertos, sem mudar nada no instalador legado ou na instalação real. A montagem nativa ainda é um passo separado.
4. Com os APKs oficiais verificados, permitir carga real da cópia descartável e registrar versões, arquitetura, hash dos arquivos compilados e revisão. Não usar conta do usuário nem configurações do dispositivo pessoal.

## Aceitação nativa (distinta de código/compilação)

- Usar entrada normal e percorrer a matriz do [roteiro M03](../BLUE_EXTENDED_MAPID_IMPLEMENTACAO_CODEX.md#5-m02m03--primeiro-teste-real-em-windows-e-android): confirmar o caminho exato `Map1000.rxdata`, travessia real em IDs altos, portas, evento com self-switch, encontro conforme o plano e retorno ao mapa legado.
- Salvar uma partida estritamente sintética em **10000**, fechar o JoiPlay por completo e reabrir por **Continuar**. Provar sessões diferentes, MapID 10000, coordenada e self-switch preservados. Uma leitura direta de Marshal ou um reload no mesmo processo não substitui isso.
- No mesmo piloto, testar atualização incremental, rejeição por ownership/hash, recuperação de interrupção, repetição com zero downloads de arquivos já verificados e nenhuma troca redundante. Se faltar ambiente Android, manter `MOBILE_NATIVE_PENDING`, sem declarar `BLUE_MAPID_M03_JOIPLAY_NATIVE_OK`.
- O site recebe os dois links MapID somente depois de existirem downloads públicos revisados, testados e distintos dos legados. Este ramo não faz deploy nem publica aplicativos.
