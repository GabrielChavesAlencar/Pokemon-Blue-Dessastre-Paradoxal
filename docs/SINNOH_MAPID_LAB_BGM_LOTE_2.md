# Sinnoh MapID Windows: auditoria e proposta separada de BGM, lote 2

O [pacote original de PhantomFae](https://eeveeexpo.com/resources/1661/)
foi lido em memória a partir do link do autor. O ZIP tinha 89.235.961 bytes e
SHA-256 `79a7a4e4d176039daa9d3a2866540ced4daad4c9043a9a82378dae45a60e9e26`.
Nenhuma mídia foi gravada no repositório, incluída em instalador, publicada
como artefato ou copiada para o PC do usuário. Créditos à biblioteca
[ENLS's Pre-Looped Music Library](https://www.enls.eu/prelooped/) e à música
original de Game Freak/Nintendo. A instrução do autor sobre uso em fangames
não constitui licença de redistribuição do áudio original.

Nos 144 MapIDs de Sinnoh (3000–3143), o primeiro lote já mapeia 3000–3009.
Terminada a verificação de identidade e SHA de cada mapa doador, este
levantamento classifica os outros 134 assim:

| Número de mapas | Resultado fonte |
| ---: | --- |
| 106 | Campo `autoplay_bgm` verdadeiro, referência exata e mídia Vorbis verificada |
| 4 | Autoplay ativo, mas o nome exato do arquivo referenciado não existe no ZIP |
| 10 | Autoplay desativado e referência vazia; pode herdar a música anterior |
| 1 | Autoplay com referência explicitamente vazia; não forçar música |
| 1 | Referência preenchida, mas autoplayer desativado no doador |
| 12 | Mapas de autoria do projeto sem vínculo musical de fonte aprovado |

Se aplicado, o conjunto dos dois lotes terá **116/144 (80,56%) dos
MapIDs de Sinnoh com BGM atribuída**, não 116 mapas jogáveis/testados.
A lista detalhada e SHA-256 estão no recibo
[`sinnoh_followup_bgm.receipt.json`](../scripts/mapid_windows/sinnoh_followup_bgm.receipt.json).
Ele não certifica o runtime de um instalador já entregue.

### Decisões do segundo lote

- 106 mapas originais usam 32 gravações diurnas; 69 deles contam com
  variante noturna real `_n` (21 gravações únicas), não cópias artificiais.
  Os 53 OGG foram decodificados até o fim por FFmpeg sem erros.
  Todos os valores observados de volume e tom eram 100/100 e continuam
  vinculados por mapa, em vez de um ajuste global. Em `PBS/map_metadata.txt`
  do ZIP não se encontraram propriedades BGM. Não se importam comandos do
  doador, seus scripts de eventos ou música de batalha.
- 3 gravações reaproveitam **somente se os bytes coincidirem** com as já
  verificadas no primeiro lote (Route 201 dia/noite e Lake).
  Restam 50 arquivos novos, 70.659.302 bytes (67,39 MiB), lidos do mesmo ZIP
  que o instalador já reúne para a geometria. Não é um novo download.
- 3017, 3030, 3066 e 3128 referenciam nomes sem o membro exato; nomes
  parecidos no arquivo não autorizam associação. 3063 (Mt. Coronet) e
  3091 (Oreburgh City) mantêm os estados explícitos do doador. 3115
  (Cycling Road South Gate) tinha um espaço no fim do nome no índice original;
  o cotejo usa a normalização de aparência do SR02, sem mudar o nome gravado,
  e conserva a herança. Os 12 mapas de autoria do projeto (8 ginásios e
  4 andares Galactic Eterna) aguardam um vínculo auditável próprio.
- Alguns mapas originais têm comandos de música que não pertencem ao
  autoplay; esta proposta usa apenas o BGM de mapa doador verificado.
  Não restaura scripts, altera uma linha de eventos ou interfere nos IDs
  3000–3009; não sobrescreve quaisquer gravações existentes.

### Gate de integração futura

1. Na mesma montagem descartável do lote 1, chamar
   `scripts.mapid_windows.sinnoh_followup_bgm.proposal(game, sinnoh_zip,
   overlays=...)` com o diretório de jogo e o ZIP já autenticados. O
   resultado é somente um delta em memória. Validar que não intersecta os
   dez MapIDs iniciais e que áudio novo é gravado com criação exclusiva.
   Não usar em instalação do usuário sem o fluxo de transação.
2. Rodar `verify_compiled(runtime, proof)` após compilação. Reprovar na
   ausência de faixa, alteração dos hashes, colisão de prefixo, índice
   trocado, confusão com os 28 protegidos, ou alteração da música original
   já ligada a qualquer mapa. Não mascarar falha com uma faixa genérica.
3. Em Windows descartável, testemunhar o nome BGM selecionado e caminho
   reproduzido em pares de mapas acessíveis com mudança de tema; escolher
   ao menos cidade/rota/caverna e teste noite/dia. Checar um mapa que herda
   a trilha e outro com ausência explícita, integridade do lote 1 e
   transição normal para outra região. Diferenciar resolução do stream de
   uma gravação audível se o backend de teste for nulo. Não emular evidência
   de Wii/Android nem presumir que todos os mapas estão acessíveis.

O módulo é isolado. Nesta rodada houve auditoria da fonte e testes
estruturais/fixtures, sem nova montagem assinada, Game.exe, publicação,
mudança ao instalador ativo ou alterações no Android.
