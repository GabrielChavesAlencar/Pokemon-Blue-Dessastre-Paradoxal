# MapID: segundo lote de BGM de Johto

Candidato separado; não chamado pelo instalador e não publicado. São **41 mapas
adicionais**, **15 gravações** verificadas por tamanho, cabeçalho OggS e SHA-256,
adquiridas sem cópia persistente da [coleção HGSS do ENLS](https://www.enls.eu/prelooped/album/?game=HGSS).
O pacote oficial de mapas de Johto não nomeia uma faixa em nenhum dos 74 mapas,
então a seleção cruza o catálogo de MapIDs JR04, o compilador histórico de Blue
(`scripts/regions/johto_opening.py`) e a
[reconstrução auditável do cabeçalho de cada mapa HGSS](https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/src/data/map_headers.h).
A reconstrução é referência para os símbolos de sequência, não é uma fonte de
áudio ou autorização da Nintendo. Não se distribuem gravações, ROM, dados binários
de mapas nem código de terceiros neste lote.

- **Correção importante:** as duas entradas de Dark Cave, 1029/1060, usam Ice Path
  nos cabeçalhos originais, não Union Cave como a prévia antiga associava no
  lado oeste. Union Cave e seus pisos 1032–1034 mantêm a faixa própria.
- **Compartilhamento explícito:** 1030/1031 (Rotas 32/33) mantêm a faixa temática
  que a prévia de Blue já escolhia; o cabeçalho original distingue o símbolo
  da sequência de cada variante. Isso não é uma alegação de bytes idênticos
  aos das duas variantes do jogo original.
- **Silêncio intencional:** 1025 (Mt. Silver Peak) fica fora do catálogo de
  reprodução; o cume original indica silêncio. Uma futura passagem nativa
  deste mapa tem de provar que não herda a faixa da área anterior.
- **Não resolvidos:** 11 IDs com variantes de gravação não autenticadas e 16
  IDs sem identidade musical exata. Por exemplo, não se confunde Whirl Islands
  B3F com a Gruta de Lugia separada e silenciosa, nem o andar de um Battle Tower
  local com o salão da recepção. Veja as razões por ID no manifesto.

O módulo `johto_verified_bgm_next.stage(game, scratch)` retorna somente
`MapID -> (nome-base, volume)`. Não muda o Ruby ativo, o MapInfos, mapas,
eventos nem saves. Não sobrescreve arquivos preexistentes nem ativa novas
músicas quando a fonte falha ou não corresponde ao hash. O runtime integrador
continua responsável por respeitar música configurada/mute e testar reprodução
nas transições reais. Um download completo desse lote usa 53.035.581 bytes
(53 MB decimais). A receita não envia gravações ou as embute no executável.

**Cobertura de candidatos:** 6 do primeiro lote + 41 deste = 47/75 IDs com
gravação/binding verificáveis, 1 ID deliberadamente sem ligação de áudio, e
27 IDs pendentes. Esta contagem não é validação nativa nem publicação.

Teste de contrato: `python -B -m scripts.mapid_windows.test_johto_verified_bgm_next`.
