# Sinnoh: payload de QA sobre o jogo já montado

Entrada única: `qa/mapid_lab/sinnoh_prepare_payload.py::prepare_sinnoh_payload(game_scratch, stage, reports, *, scene_receipt_zip=None, regional_start_runtime=None, baseline_report=None)`. Este módulo **não escreve** arquivos, não baixa recursos, não abre Game.exe, não ativa instalação nem cria provedor para o título.

Chamada após a verificação real de controles de `qa/mapid_lab/physical_prologue_baseline.py`:

```python
files, passive = prepare_sinnoh_payload(
    game,
    tmp / "mapid-sinnoh-sr02/terrain",
    tmp,
    baseline_report=spec,  # opcional se o JSON corrente do baseline já existe em tmp
)
```

- `reports=tmp`: exige `blue-mapid-sr05-stage.json` (origem SR04), `blue-mapid-ib02.json` (paletas/digests da composição IB02) e `physical-prologue-baseline-report.json` **desta mesma execução**, salvo se `baseline_report=spec` já produzido pelo verificador for passado. Não aceite relatório de outro jogo.
- `game_scratch`: todos os controles/MapIDs/PNG são lidos da montagem descartável real de 990 mapas. Células, passagens, hierarquia, slots atuais e bytes de estoque são checados; não sobrescreve as tabelas, a Rota 201, outros eventos ou outras regiões.
- Relatório canônico `qa/mapid_lab/sinnoh_physical_combined.receipt.json` contém **somente metadados e digests**. Origem: run 47401438123, artefato 15877033820, SHA-256 `e08f3d4372532576d07a3c70a7716082b3f6b68bd35825df1bf9b49cab53e92d`. Pin verificado em [47407347338](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47407347338); SHA-256 do JSON `976de6728d8da48751e8e961b5d78d207400b38e42bafb119b6d45ef8073e9a6`. Em QA, é possível passar o ZIP original para provar os mesmos metadados; não é exigido na montagem posterior e não contém mapas, artes ou saves.
- `regional_start_runtime`: lê de `scripts/mapid_windows/RegionalStartRuntime.rb` do checkout raiz, ou aceite um path regular com os bytes exatos pinados. Não faz checkout/download desse Ruby. As outras dependências são `scripts/regions/SinnohPilot.rb` e `qa/mapid_lab/sinnoh_physical_prologue_combined.rb`; os PNG stock já presentes no jogo são validados sem cópia.
- `files` tem só os seis RXDATA grafted: 3000, 3001, 3002, 3003, 3005, 3009. Se o grafo ainda não contém os dois registros exatos, acrescenta apenas a revisão de `PBS/map_connections.txt`. `passive` guarda Ruby em ordem, nomes da arte, spawn candidato `[3000,9,8,2]` e flags booleanas de autorização todas falsas.

O teste Linux deste wrapper verifica o pin real e recusas (JSON alterado, alias de filesystem, pasta incorreta e dados ausentes). A verificação positiva sobre as tabelas da montagem real será feita chamando o wrapper no mesmo runner que já montou os 990 mapas; não declare esse resultado antes da chamada.
