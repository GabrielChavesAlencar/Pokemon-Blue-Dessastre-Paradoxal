# Rota 2 de Alola — revisão visual de Melemele

**Estado:** primeira prévia no ramo de Alola, separada da geometria testada no motor. A [Rota 1 V3 aprovada](ROTA_01_REVISAO_VISUAL.md#aceite-visual-de-gabriel--09122026) permanece arquivada para polimento e integração posterior. Rota 3 não alterada.

## Referências consultadas em 09/12/2026

- [PokéClicker Wiki, Rota 2 destacada](https://wiki.pokeclicker.com/#!Routes/Alola_Route_2): o trecho acompanha a borda oeste e dobra para nordeste acima dos patamares verdes. A imagem de Melemele fornecida por Gabriel serviu de base para o recorte de comparação, sem importar seus pixels para o tilemap.
- [Percurso real no Ultra Moon](https://www.youtube.com/watch?v=V9ue_u0MSh8) e [descrição de USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3): Hau’oli ao sul, acesso à praia a oeste junto ao motel, ramificações para cemitério e campos a leste e aproximações do setor norte e Verdant. O destaque regional não determina telas, colisões ou portas exatas.

## Candidato

O [tilemap](../../qa/regions/alola_campaign/alola_route02_visual_v1.json) tem **35×25 tiles**, três planos e peças do Outside autenticado de Kanto/FRLG. O relevo tem quinas unidas desde o início da proposta. O motel é uma fachada de referência; usei areia na saída oeste e patamares nas ramificações leste. Apenas as aproximações entram no 6011. Hau’oli (6001), Rota 3 (6012), Verdant (6032), cemitério (6033), campos (6034) e praia (6035) continuam em registros separados, com seus acessos fechados neste mapa visual. Nenhum MapID foi alocado.

A leitura estática das tabelas de passagem e prioridade encontrou 476 células internas conectadas e as sete aproximações na mesma área caminhável. O desenho não substitui o Map6011 que já entra nas provas de Verdant. A próxima etapa após a revisão visual será validar os encaixes, as entradas e a colisão no Windows sem mudar outras regiões, saves, instalador ou main.

## Aceite provisório de Gabriel — 09/12/2026

A versão com **tiles de Hoenn e bordas corrigidas**, mostrada no chat, foi aceita por enquanto. A revisão mantém o traçado estudado no Tiled: dobra da estrada, motel sobre a costa, patamares e entrada de Verdant. A prévia não substitui o candidato anterior em Kanto nem o Map6011 testado; nenhum arquivo do tileset de Hoenn foi adicionado. A próxima revisão visual é a [Rota 3](ROTA_03_REVISAO_VISUAL.md).
