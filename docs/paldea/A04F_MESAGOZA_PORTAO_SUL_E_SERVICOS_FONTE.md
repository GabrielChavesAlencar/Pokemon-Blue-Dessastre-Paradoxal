# A04f: contrato fechado do portão sul e dos serviços

O par abaixo é **uma proposta**, não um teleporte. Os dois pontos
foram conferidos nas geometrias de Kanto fixadas. A chegada fica no
piso vizinho e voltada para longe do próprio acionador; o motor ainda
precisa aprovar o canto de Mesagoza e a travessia inteira.

| Ponta | Aproximação → cap fechado | Direção ao voltar |
| --- | --- | --- |
| Área Sul 1 (`8012`) | (28,1) → (28,0) | sul |
| Mesagoza (`8002`) | (26,42) → (26,43) | norte |

A fonte mostra o portão inicialmente fechado. A segunda luta com
Nemona diante do portão inclui Pawmi Terastal; a sequência documentada
de vitória precede a entrada. O recorte não presume o que acontece
na derrota ou na revisita, não autoriza a entrada após usar o Centro
e não substitui Nemona por evento genérico. Primeiro comprovar chão,
ator e batalha reais, e depois as três ramificações e o retorno.
[Percurso até o portão](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#The_Price_of_Admission) ·
[Referência visual oficial da chegada](https://www.pokemon.com/uk/features/reminisce-on-pokemon-scarlet-and-violet-with-the-pokemon-tcg).

Em **Los Platos (`8001`)**, três posições distintas chegam a pé da
praça, viradas para norte, diante dos balcões já desenhados:

| Função futura | Pose | Tile do balcão |
| --- | --- | --- |
| Fabricação de MTs | (25,11), norte | (25,10), 1369 |
| Cura | (27,11), norte | (27,10), 1430 |
| Poké Mart | (29,11), norte | (29,10), 1370 |

A [fonte oficial](https://press.pokemon.com/pt-BR/NEW-POKEMON-PICNICS-AND-MORE-REVEALED-FOR-THE-POKEMON-SCARLET-AND-POKE)
confirma a TM Machine nos Centros. Uma etapa futura exige interação
por botão, callbacks nativos de cura e loja aprovados, receitas e
preços reais do projeto e teste isolado de recuperação. Nada de dar
MT gratuitamente como substituto, inventar estoque ou transformar
cura em liberação da viagem. O Centro **do lado de fora de Mesagoza**
tem apenas a aproximação (40,8) no setor alto de Área Sul 1, sem
posição exclusiva por balcão. O representante da Liga tem sua própria
missão; os Centros internos de Mesagoza ainda não têm planta nem pose.

A conferência in-memory com a paleta real de Kanto manteve os mesmos
`Map8001`, `Map8002` e `Map8012` fechados, confirmou as máscaras
das aproximações e preservou **221 registros** da fonte. Poco Path,
academia, portões leste/oeste e santuário não foram ligados; não houve
gravação, portas ativas, NPCs, cenas, cobrança, cura ou respawn.

Nota A04h: a [pesquisa da luta original](A04H_NEMONA_SEGUNDA_LUTA_FONTE.md)
confirmou que também é possível seguir após perder. O gate futuro
deve exigir a conclusão real do encontro, não só uma vitória. As
posições, as regras de serviço e o bloqueio deste lote não mudaram.
