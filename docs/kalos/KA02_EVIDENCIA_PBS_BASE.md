# KA02: Recorte somente leitura: produtores de destinos no Decades original

A validação automatizada `.github/workflows/kalos-ka02-base-pbs.yml` fixa a revisão upstream `ff6091b23603b3298ad72a7584b02a51e1d01c0e` e usa somente três PBS de referência e o índice, por tamanho e SHA-256. Nenhum arquivo do jogo é publicado.

- Base: 207 IDs no índice; uma configuração de casa, que consta no índice, e nenhuma configuração `DiveMap` em `map_metadata.txt`.
- Voo: de 233 pontos no PBS, 101 têm destino; são 46 destinos distintos e todos constam no índice base. O consumidor está na entrada compilada 302, linha 228, no mesmo Decades fixado.
- A captura de retorno de Escape e do Pokémon Center usa o mapa corrente na entrada 242, linhas 620 e 628. Isso não verifica todos os produtores, saves antigos ou plugins.

O resultado não vale como comprovante dos PBS combinados com Kanto, Hoenn ou outras regiões. Não habilita Kalos nem reserva IDs. Para a primeira alocação real, checar também se o resultado combinado com a main continua sem IDs duplicados, além dos manifestos e dos PRs abertos previstos no registro central.
