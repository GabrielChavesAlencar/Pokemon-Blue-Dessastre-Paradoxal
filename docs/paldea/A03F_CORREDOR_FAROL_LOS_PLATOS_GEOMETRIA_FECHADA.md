# A03f · Corredor Poco Path → Farol → Área Sul 1 → Los Platos

Proposta de geometria, **sem ligar nenhum mapa**. A [captura do jogo](https://www.youtube.com/watch?v=xFi5NwtSSwM) mostra a saída de Inlet Grotto e o encontro de Arven. O [roteiro da subida e descida](https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/inlet-grotto-and-poco-path-lighthouse) confirma que Nemona fala no alto do farol, depois se volta ao chão e se segue ao norte. A [descrição da estrada](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#Road_to_Los_Platos) confirma Los Platos e o rio entre o caminho do farol e a vila. São marcos e ordem visual, não origem dos pontos cartesianos da adaptação de Kanto.

| Ponta A, pose/limite | Ponta B, pose/limite | Estado |
| --- | --- | --- |
| Poco Path 8028 norte: (22,1)/(22,0) | Farol 8030 sul: (8,26)/(8,27) | Candidato fechado |
| Farol 8030 norte: (8,12)/(8,11) | Área Sul 1 8012 sul: (28,50)/(28,51) | Candidato fechado |
| Área Sul 1 8012 perto da vila: (28,30)/(28,29) | Los Platos 8001 sul: (15,28)/(15,29) | Só referência do par sul A04 já ensaiado separadamente |

As duas bordas exteriores de Poco Path e Área Sul 1 tinham uma reserva de destino direto no desenho anterior; **não** se devem montar esse atalho e a rota pelo Farol ao mesmo tempo. Não foi alterado o layout anterior nem o A04r. O contrato propõe substituir o atalho pelo Farol intermediário **só** em futura integração. O acesso de Poco ao Farol precisa da conclusão real da Gruta e do retorno autêntico ao alto; a saída para Área Sul 1 requer a resolução da cena verdadeira com Arven, escada e apresentação com Nemona e ida/volta em build descartável. A Gruta não recebe ligação direta para o Farol, nem se cria saída para Mesagoza, laboratório ou mirante.

A leitura real da RAR de Kanto autorizada foi em memória na nuvem e confirmou as quatro geometrias seladas sem copiar arte ou escrever mapas. O CI reproduz os hashes usando apenas os nibbles de passagem autenticados dos tiles usados. Encontrou seis trechos secos, somando **110 passos em cada sentido**: 17 em Poco Path, 44 nos três subtrechos a pé na base do Farol, 20 em Área Sul 1 (incluindo as duas margens da ponte) e 29 da entrada sul ao pátio do Centro de Los Platos. Essa soma **não inclui travessias nem escada**: é a distância dentro dos quatro terrenos, não um trajeto contínuo disponível. Seis limites físicos permanecem opacos; as quatro geometrias não mudaram, nenhum evento, ator, save, portal ou código nativo foi instalado.
