# MapID Android: conferência antes de liberar

Esta página registra o que testar. Não é um link de download e não manda executar as ferramentas de QA no celular.

| Prova | Resultado |
| --- | --- |
| JoiPlay real com a cópia piloto | Abriu, atravessou os mapas e voltou pelo Continuar ao mesmo ponto do Lab 10000, com estado do evento preservado. Não é prova do arquivo final de instalação. |
| Aplicação dos sete mapas e do índice | [Passou no GitHub](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47676978318): os 207 mapas de origem e o save simulado foram preservados. Falha reverteu, e a repetição não regravou. |
| Montagem do pacote de teste com boot normal | [Passou no GitHub](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47679718298): Game.ini aponta para o arquivo validado, perfil mkxp-z separado, hashes dos mapas coincidem e a segunda execução não usa Git nem muda o save simulado. O motor não foi iniciado nessa rodada. |

## Antes de disponibilizar

1. Preparar entrada própria do MapID Android, sem alterar o atualizador Android da versão estável. O usuário baixa um script/receita própria; o jogo é montado pelas fontes originais nos commits fixados. Não anexar APK, RTP, jogo de terceiros, saves, sonda de diagnóstico ou arquivos de teste à publicação.
2. Instalar pelo comando de entrega em uma pasta descartável, com o JoiPlay e o plugin RPG Maker oficiais compatíveis. No JoiPlay, cadastrar o **Game.exe dentro da pasta gerada pelo MapID**, não o instalador Windows nem a entrada antiga. Usar RPG Maker (mkxp-z) se a configuração confirmada do pacote for a mesma do teste.
3. Confirmar que chega ao menu e abre o jogo normalmente. Reabrir um save exclusivamente de teste e conferir que fica na pasta separada do MapID. Não reusar, copiar nem migrar saves pessoais nesta checagem. Preservar o resultado já verificado no Lab 10000; só repetir o percurso inteiro se a integração mexer nos mapas ou no caminho de travessia.
4. Rodar o mesmo comando de novo: na mesma versão ele não deve rebaixar nem baixar os mesmos arquivos. Para uma atualização real, testar arquivos alterados, retomada após falha e preservação do save. Esses testes não se confundem com a repetição da mesma versão.
5. Só após validar os dois pacotes, colocar os links **Windows MapID** e **Android MapID** na página de downloads, cada qual apontando para sua versão fixa. Fazer um único deploy, confirmar os dois downloads a partir da página pública e então avisar o jogador.

### Impressões digitais do piloto

- `Data/Map10000.rxdata`: `dd63b48e1dca65d0c571b7f5d1ebbcd3284e40d9bae7781eab96d3019d0e533e`.
- `Data/MapInfos.rxdata`: `e2d53858282a6177e4d7ac7819a0f29a71aef35e815746eb3abe711927c4a2e6`.

Usar as impressões dos arquivos gerados em Python: o oráculo Ruby confirma os valores internos, mas não serializa exatamente os mesmos bytes.
