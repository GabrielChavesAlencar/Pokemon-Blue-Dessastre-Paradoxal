# M03: pontos auditados da interface para observar o save real

Estado: apenas código-fonte. Não é usado no Android atual, no jogo de produção
nem na primeira sonda (que para antes de Main). Ainda não há origem nativa
para nenhum recibo Android.

## Pino e âncoras

O Git blob Data/Scripts.rxdata da revisão Decades
ff6091b23603b3298ad72a7584b02a51e1d01c0e é
0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35 (SHA256
45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda).
A leitura offline do arquivo encontrou:

- UI_Save, seção 413707: PokemonSaveScreen#pbSaveScreen, no ramo confirmado pelo
  jogador, chama Game.save. Antes dessa chamada o observador deve recusar
  arquivamento sobre qualquer slot; em caso de retorno verdadeiro, registrar
  a observação. Não usar invocação direta de Game.save como prova.
- UI_Load, seção 588613: somente case cmd_continue chama Game.load(@save_data)
  nesse fluxo. Registrar logo depois dessa chamada nesse mesmo ramo e antes
  do retorno, não via hook global de Game.load. Não alterar as demais opções.
- SaveData, seção 352320: o slot nativo deriva de System.data_directory se
  houver diretório válido. Recusar caminho diferente e não deixar o fallback
  para a pasta de trabalho passar.

O observador android_m03_observer.rb é **inativo** enquanto esses pontos não
forem instalados exclusivamente no candidato de QA, depois de provar a
primeira sonda e validar o diretório de saves. Não arma auto-save, não
movimenta o jogador e não abre nenhum save para leitura. A sessão deve
entrar deliberadamente no mapa sintético e gravar apenas uma vez.

O host Android tem de medir os dois processos e a lacuna (nenhuma instância
do runtime), calcular o mesmo SHA-256 do save antes de Continue e juntar os
recibos verificados. Rejeitar boot token repetido, retorno a 999 antes da
observação, self-switch perdido, ou qualquer modo que não passou pela
interface nativa. Os recibos no disco não conferem certificação sozinhos.
