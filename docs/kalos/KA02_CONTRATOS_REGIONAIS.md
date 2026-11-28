# KA02: sobreposição de contratos entre regiões

A instalação pública auditada em #416 comprovou 592 mapas físicos e indexados, incluindo Kanto e Hoenn. O exemplar **não comprova** titularidade física atual de Johto e Sinnoh. O relatório de Windows com 648 mapas de Sinnoh B04 é evidência de 17/11 e não substitui o exemplar atual. Nenhuma ausência foi usada para liberar IDs.

Kanto K05 utiliza 609–614 no lote de Lavender e 615–621 na Torre Pokémon. O pacote de entrada da prévia de Johto declara 600–681; a prévia completa declara 600–699. A interseção de contratos é **609–621** (13 IDs). Ao detectar qualquer mapa já existente pela instalação ou pelo índice, o instalador da prévia de Johto recusa o lote. Essa análise não afirma ocupação dupla numa instalação real e não tenta instalá-la.

Kalos não usará essa faixa. Preservam-se também 276–279 (Celadon), 442–517 (proteção administrativa de Sinnoh), 518–599 (proposta de Unova), 600–699 (Johto) e 700–999 (Hoenn), além dos destinos publicados que o censo já guarda. Ausência de prova, inclusive para possíveis IDs de quatro dígitos, não é indicação de vaga.

Próxima prova: confrontar os manifestos de titularidade das instalações autorizadas de Johto/Sinnoh e as referências em runtime; se houver proposta de conciliação, manter IDs/saves publicados e testar um plano isolado à parte. A origem da referência legada ao ID 3 está identificada em Map001; este PR não a muda. Sem encaixe verificado, nenhuma reserva ou integração de Kalos.

## Recorte somente leitura: produtores de destinos no Decades original

A validação automatizada `.github/workflows/kalos-ka02-base-pbs.yml` fixa a revisão upstream `ff6091b23603b3298ad72a7584b02a51e1d01c0e` e usa somente três PBS de referência e o índice, por tamanho e SHA-256. Nenhum arquivo do jogo é publicado.

- Base: 207 IDs no índice; uma configuração de casa, que consta no índice, e nenhuma configuração `DiveMap` em `map_metadata.txt`.
- Voo: de 233 pontos no PBS, 101 têm destino; são 46 destinos distintos e todos constam no índice base. O consumidor está na entrada compilada 302, linha 228, no mesmo Decades fixado.
- A captura de retorno de Escape e do Pokémon Center usa o mapa corrente na entrada 242, linhas 620 e 628. Isso não verifica todos os produtores, saves antigos ou plugins.

O resultado não vale como comprovante dos PBS combinados com Kanto, Hoenn ou outras regiões. Não habilita Kalos nem reserva IDs. Para a primeira alocação real, checar também se o resultado combinado com a main continua sem IDs duplicados, além dos manifestos e dos PRs abertos previstos no registro central.
