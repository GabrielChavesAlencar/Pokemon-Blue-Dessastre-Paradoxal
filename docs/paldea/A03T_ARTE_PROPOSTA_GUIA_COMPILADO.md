# A03t · Fichas de arte somente como proposta e Guia compilado

## Arte ainda bloqueada
- A página publicada do [Florian de uniforme da Academia](https://www.pokengine.org/trainers/01e7jvk5/Florian) atribui caminhada/corrida RPG Maker a Kyledove e lista o chapéu da escola. Não lista ali um par completo **sem e com** chapéu/mochila.
- A [Juliana de uniforme da Academia](https://www.pokengine.org/trainers/01vuglw5/Juliana) dá crédito à arte frontal, não a dois conjuntos escolares completos. A variante de intercâmbio no mesmo catálogo é Blueberry Academy, não serve para Cabo Poco. O item não foi baixado.
- A marca de crédito nesses registros não elimina a [política do Pokéngine](https://www.pokengine.org/legal/public-use-policy), que exclui integração em conteúdo/projetos gerados com IA. Só conferimos metadados de disponibilidade/licença; não usamos as imagens para criar, copiar ou derivar arte. Showdown lista [arte de batalha creditada](https://play.pokemonshowdown.com/sprites/trainers/?filter=credited), não sprites das quatro direções; as [imagens da introdução](https://archives.bulbagarden.net/wiki/File:Juliana_Icon_SV_Scarlet-3.png) são referências de uso editorial e não um pacote de movimento.
- O [Gen 9 Resource Pack](https://eeveeexpo.com/resources/1101/) é útil para Pokémon/recursos posteriores; não prova os dois conjuntos de movimento do protagonista. Não encontramos pacote com permissão aplicável e poses exatas para **os dois estados**. Não foram importadas imagens ou alterados charsets.

## Proposta de desenho com o estilo já disponível
Os charsets FRLG de **Red/Leaf** já estão no Decades e são bons modelos de escala e leitura do estilo Kanto (silhueta de protagonista e separação de cabeça/mochila). Os nomes/bytes abaixo apenas estabelecem o controle de escala e a grade; nenhum deles será usado como Florian, Juliana ou substituto de proprietário:
- Red: `trainer_PLAYER_TRAINER_FRLG_Red.png` e corrida `FRLG_boy_run.png`.
- Leaf: `trainer_PLAYER_TRAINER_FRLG_Leaf.png`; o cadastro existente usa a mesma ficha em caminhada/corrida. A cópia `FRLG_girl_run.png` é byte a byte igual à ficha.
- Se houver arte humana autorizada própria, pedir **dois conjuntos por visual de protagonista**, antes e depois, com quatro direções e quatro quadros por direção em cada ficha de caminhada e corrida. Preservar rosto, cabelo, altura e ancoragem, mudando só chapéu/mochila. Sem derivar da arte bloqueada, sem NPC genérico e sem alterar seletor/ID.

## Guia da Aventura no arquivo compilado da base
Este teste lê o `Data/items.dat` do pin `ff6091b23603b3298ad72a7584b02a51e1d01c0e`; verifica o Git blob `a95f40c9ae7e7b6616d2b2de181946a4f46fa42c`, e lê o item através do decodificador Python do projeto. Não carrega o jogo ou bolso, não testa uso, não instala a receita integrada e não concede o Guia. A confirmação de catálogo **não supre** o vínculo de avatar nem o comportamento real da bolsa. O recebimento visual segue bloqueado; o evento da mesa e o passo de saída permanecem como estavam. **13/88 mapas candidatos; 2/20 fases aceitas.**
