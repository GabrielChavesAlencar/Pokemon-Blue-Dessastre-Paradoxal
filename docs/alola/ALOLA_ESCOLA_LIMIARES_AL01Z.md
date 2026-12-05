# AL01z — entrada física da Escola de Treinadores sem integração

## Evidência da campanha USUM

- A [prancha dos arredores da edição Ultra](https://www.pokebip.com/pages/jeux-video/pokemon-ultra-soleil-ultra-lune/guide-des-lieux/maps/abords-ekaeka.jpg), [captura do exterior USUM](https://archives.bulbagarden.net/wiki/File:Trainers%27_School_USUM.png) e [gameplay de Ultra Moon no 3DS](https://www.youtube.com/watch?v=CT4IAXVVRt4&t=327s) separam a chegada pelos Arredores de Hau’oli do ingresso no prédio. A sequência passa pelo laboratório do Kukui, Centro Pokémon dos Arredores e pátio da Escola. No cartucho, o marco do Exp. Share é visto em 05:27, antes de completar os desafios da escola. Isso não autoriza implementar concessão, atores ou afinar horários por este documento.
- O [guia USUM da Escola](https://www.gamerguides.com/pokemon-ultra-sun-moon/guide/walkthrough/melemele-island/route-1-trainers-school), [planta da edição Ultra](https://www.pokekalos.fr/jeux/3ds/ultrasoleilultrune/articles-ecole-de-dresseurs-533.html) e [captura do térreo](https://archives.bulbagarden.net/wiki/File:Trainers%27_School_1F_SMUSUM.png) separam pátio/quadras, porta frontal, corredor térreo e sala lateral de porta verde. A porta lateral não é a entrada frontal. A chegada à Escola não deve pular automaticamente para o térreo nem ativar os mistérios opcionais noturnos.
- Ordem de referência para discutir o desenho: Rota 1/Arredores → frente da Escola → circulação pelo pátio; a porta frontal é o acesso físico ao térreo. Não ligar a Escola ao trecho de subida a Iki por um atalho; não confundir o Centro dos Arredores com o da cidade.

## Diagnóstico no projeto

| Candidate | Ponto auditado | O que ainda não existe |
| --- | --- | --- |
| **6010** Rota 1 norte/trecho principal | `home_outskirts_approach` (32,24); cap leste continua `hauoli_outskirts_not_linked` | Terreno receptor contínuo dos Arredores passando pelo Centro e pátio de aproximação. 6010 **não** é toda a Rota 1; (32,24) **não** é um ponto de viagem à escola. |
| **6030** pátio | aproximação sul (17,27), bloqueio em (17,28); duas quadras separadas no mesmo terreno | Proposta de ida/volta vinda dos Arredores reais, não de um encaixe presumido. |
| **6030** porta física | posição de aproximação (17,11), testada contra a célula bloqueada (17,10); `internal:pending_trainers_school` | Planta autoral, identidade aprovada e paleta interna confirmada para o vestíbulo receptor, mais o retorno exato ao pátio. Não alocar por inferência a partir do cadastro nem transformar 6030 no prédio. |

O recibo [AL01k nativo](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47484259646/job/145562120714) tem `MAPID_ALOLA_AL01K_SCHOOL_OUTER_NATIVE_TERRAIN_OK`: 106 passos no Game.exe temporário com três sondas negativas, dois campos de caminhada, 385 mapas no baseline e nenhum limiar aberto. A escola é o quarto terreno nativo **isolado** de Alola; não é vínculo, campanha instalada ou novo lote aceito.

## Prova exigida antes de abrir qualquer porta

1. Delimitar no projeto o recorte dos Arredores entre Centro e frente da escola, usando a sequência contínua original nos dois sentidos para saber qual é o acesso. Fixar onde o jogador reaparece no retorno. Enquanto não houver mapa receptor verificável, manter (17,28) fechado.
2. Autorar uma pequena entrada/vestíbulo com Kanto interno confirmado por SHA, chão, parede e passagem real. Documentar a identidade aprovada, a chegada imediatamente dentro e a volta imediata ao pátio. Não usar corredor genérico de outro mapa, porta verde lateral ou degraus de outro andar como destino.
3. Somente após aprovar essas pré-condições, separar prova de caminhada/porta de campanha. Exigir ida/volta pela mesma porta, nenhuma entrega ou batalha sem versão/progressão/atores autorizados, e confirmações negativas para visitantes e repetição. Nenhum estado de campanha, itens, expansões noturnas, IDs, arquivos de runtime, Windows, saves ou produção foi alterado por esta rodada.
