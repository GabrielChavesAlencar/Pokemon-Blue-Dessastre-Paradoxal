# Rota 10 norte ⇄ Geosenge: prova nativa descartável em Windows

Depois do desvio lateral com Strength, o próximo trecho principal não passa pela porta nordeste de Cyllage. Em `kalos_geosenge.py`, a saída norte da Trilha Menir tem o evento 2 em (17,0), que leva a Geosenge pelo sul (15,21). Voltar pelo sul da cidade (15,22) retorna à Rota 10 (17,1). A função original `BlueKalosGeosenge.geo_open?` exige três vitórias dos recrutas da **Rota 10**, distintas das de Glittering Cave.

A sonda independente monta os dois mapas autorais nessas coordenadas e uma cópia da paleta externa FRLG de papel 5 sem alterar o tileset original. A sessão começa no sul da Rota 10. Reproduz só marcos anteriores já provados (BUG, Sycamore, ponte R07, Glittering/fóssil e CLIFF), não resultados dos novos recrutas. O treinador de teste Mewtwo Lv.100 serve para repetir os controles da interface de combate; não comprova dificuldade nem equilíbrio.

O run precisa registrar:

1. O primeiro recruta recusa o combate antes de carregar a fase isolada. O marcador de elegibilidade só é criado na cópia descartável após compilar e conferir as fichas originais.
2. Três batalhas nativas com as fichas Houndour 21/Golbat 23, Electrike 23/Croagunk 21 e Gulpin 24. Verifica equipe realmente carregada, HP inicial, controles legais, conclusão nativa com KOs e cada flag após vitória. A porta ainda recusa duas vitórias, libera com a terceira, e repetir o terceiro evento não gera outra luta.
3. Ida e volta físicas pela porta autoral: 108 passos, duas transferências e a fala do informante. A flag de Korrina não aparece; o código mantém a Rota 11 impedida, mas esta sonda nem monta o mapa da Rota 11 nem prova a porta leste no motor. O desvio Strength não é exigido nesse percurso.
4. No final o marcador local de elegibilidade é removido. Sem IDs permanentes, instalação, save de usuário ou publicação.

Recibo exigido: `KALOS_WINDOWS_GEOSENGE_NATIVE_OK:THREE_FLARE_WINS_GATE_DENIES_TWO_NATIVE_ROUNDTRIP`.

Referências de evidência anterior: [desvio Strength nativo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46689794755), [entrada sul no Menhir](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46683126839), [Grant nativo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46679343115).
