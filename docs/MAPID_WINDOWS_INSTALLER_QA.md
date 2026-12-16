# MapID Windows — instalador offline isolado (QA)

Este lote entrega a infraestrutura de instalação, **não o jogo completo**. Não
recupera mapas, músicas, arquivos comerciais, saves ou dependências privadas de
nenhum PC. Não modifica Blue-Story, Android, instalação principal ou Vercel.

## Contrato

- Entrada: pasta separadamente preparada e verificada por uma receita autorizada,
  contendo exatamente `manifest.json` e `runtime/`.
- A receita deve fornecer o SHA-256 do manifesto e o SHA de 40 caracteres da
  revisão, por um canal confiável independente do pacote. O hash não é assinatura
  digital: não confiar em um pin fornecido por um remetente não verificado.
- O manifesto usa `deployment.manifest_for` e `deployment.wire`. O runtime
  precisa ter Game.exe, Data/MapInfos.rxdata, Data/Tilesets.rxdata e
  Data/Scripts.rxdata; cada arquivo normal tem tamanho e SHA-256. Não incluir
  saves nem diretórios de save, exceto arte de menu de save em Graphics.
  Nomes de arquivo são uma barreira, não um detector de conteúdo renomeado.
- O ZIP é validado antes da troca de versão; a extração temporária, a verificação
  completa e a publicação ocorrem sob um lock. Um erro não altera o ponteiro
  ativo. A atualização não modifica versões anteriores; rollback verifica a
  versão anterior antes de restaurá-la. O pacote rejeita caminhos ambíguos,
  membros duplicados, links e arquivos não listados.
- A raiz padrão do Windows é `%LOCALAPPDATA%\BlueMapIDLabDeployment`. O
  utilitário não assume a propriedade de uma pasta existente sem marcador.
  `--root`, antes do subcomando, permite uma raiz de nome idêntico em um
  diretório de QA descartável. Não use uma pasta de jogo existente.
- O lock é conservador: após encerramento abrupto, não remova
  `transaction.lock` sem verificar que nenhum instalador está aberto. Não
  apague versões antigas para liberar espaço sem preservar a reversão.

## Comandos

Em um checkout de código, use
`python -m scripts.mapid_windows.installer`; o EXE gerado pelo CI usa os mesmos
argumentos e não precisa de Python instalado.

```powershell
# Valores REV e PIN são obtidos da receita de montagem, não do ZIP recebido.
python -m scripts.mapid_windows.installer pack --prepared C:\QA\prepared --archive C:\QA\candidate.zip --revision $REV --manifest-sha256 $PIN
MapID-Installer-QA.exe install --archive C:\QA\candidate.zip --revision $REV --manifest-sha256 $PIN
MapID-Installer-QA.exe status
MapID-Installer-QA.exe verify-current
MapID-Installer-QA.exe rollback
```

O comando pack verifica a entrada, escreve sem sobrescrever o ZIP e testa os
bytes do arquivo gerado em uma pasta temporária, antes de retornar tamanho e
SHA-256. É necessário espaço para essa validação e para a instalação paralela.
Os comandos retornam JSON em caso de sucesso e código diferente de zero em
caso de erro.

## Evidência e limites

```text
python -m unittest discover -s tests -p test_mapid_windows_deployment.py -v
python -m unittest discover -s tests -p test_mapid_windows_installer.py -v
```

O workflow roda fixtures descartáveis em Linux e Windows e monta um EXE
independente de QA no Windows, executa a CLI compilada contra os mesmos
arquivos sintéticos e publica apenas o utilitário e seu SHA-256 como artefato.
Não é release pública. O executável contém o código do instalador, não o jogo.

Ainda faltam para o aceite final: receita completa verificada com autorização
para todo conteúdo, candidato real, isolamento dos saves em execução do motor,
testes de instalação/atualização/reversão com esse candidato, matriz de partidas
e um instalador definitivo com evidência da revisão exata. Não executar
Game.exe da pasta imutável antes de confirmar o isolamento de saves e quaisquer
arquivos gerados pelo motor. A lista de mapas indexados não comprova jogabilidade.
