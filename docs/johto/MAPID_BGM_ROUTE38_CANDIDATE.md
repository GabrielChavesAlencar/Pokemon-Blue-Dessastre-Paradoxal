# Johto, restauração de BGM com fontes fixadas

Candidato isolado ainda não chamado pelo instalador. O fluxo só monta os arquivos no
scratch da receita e retorna `MapID -> (nome-base, volume)` para o integrador.
Não altera MapInfos, eventos, Ruby central, outros mapas ou saves.

| MapID | Local | Faixa | Origem |
| --- | --- | --- | --- |
| 1002 | New Bark Town | HGSS 104 New Bark Town | ENLS |
| 1003 | Cherrygrove City | HGSS 113 Cherrygrove City | ENLS |
| 1026 | Route 29 | HGSS 109 Route 29 | ENLS |
| 1039 | Route 38 | HGSS 166 Route 38 | Decades |
| 1040 | Route 39 | HGSS 166 Route 38 | Decades |
| 1074 | Elm Laboratory | HGSS 107 Elms Lab | ENLS |

O `THEMES` histórico em `scripts/regions/johto_opening.py` associa essas músicas
aos mesmos locais na prévia antiga. JR04 e a composição de Elm provam os IDs
novos e o pai de Elm (1002). Os 74 terrenos Johto do pacote JR03 vêm com BGM
vazio e autoplay desligado. Os 16 OGGs do pacote são de Kanto.

Os quatro arquivos em [ENLS's Pre-Looped Music Library](https://www.enls.eu/prelooped/)
foram lidos diretamente de sua [coleção HGSS](https://www.enls.eu/prelooped/album/?game=HGSS),
com HTTPS 200, assinatura OggS, tamanho exato e SHA-256 fixado no módulo. New Bark
também corresponde byte a byte à cópia usada pela QA anterior
(`e3e353226501cb896b804f5046c7226bbdb8dab3cba5f99ddcadcbd7f668fca9`).
O preparador do pacote documenta uso em fangames e crédito; isso não comprova
uma licença independente do titular das composições. O candidato usa aquisição
direta na origem, não hospeda, não embute e não publica arquivos de áudio.
As atribuições ficam no comprovante do runtime, separadas do crédito de Decades.

[Route 38 vem dos bytes já presentes em Decades](https://github.com/HazyCrazy/Pokemon-Decades/blob/ff6091b23603b3298ad72a7584b02a51e1d01c0e/Audio/BGM/HGSS%20166%20Route%2038.ogg):
Git blob `e95bf5490e794f60f7d1a47306d0e320643692da`, 774.849 bytes, SHA-256
`d01a65ea791f11d4bc21bdf274bdc678da82fa9357970fd8a92c48986528ff9d`. Não baixa de outra fonte se o arquivo estiver ausente.
Em indisponibilidade, tamanho diferente, hash diferente ou conflito de destino,
o mapa fica pendente sem substituir o arquivo existente e sem travar a instalação.
Uma prova posterior no jogo precisa observar `BlueMusic.current_bgm.name` em
transições reais; o inventário não prova reprodução. Os demais mapas seguem
sem um vínculo de áudio verificado por este candidato.

Testes de contrato: `python -B -m scripts.mapid_windows.test_johto_verified_bgm`.
