# Galar B02c · composição destacada do corredor sul da Wild Area

Proposta somente para teste em scratch, baseada nos quatro terrenos autorais aprovados: [Meetup Spot](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47471502347), [Rolling Fields](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47471830517), [East Lake Axewell](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47472098268) e [Motostoke](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47473050278). O percurso revisado passa por East Lake Axewell, e não há atalho do campo direto a Motostoke.

| De | Borda | Para | Borda |
|---|---|---|---|
| 7038 Meetup Spot | norte x15 | 7039 Rolling Fields | sul x25 |
| 7039 Rolling Fields | norte x39 | 7042 East Lake Axewell | sul x39 |
| 7042 East Lake Axewell | norte x34 | 7002 Motostoke | sul x51 |

O modelo abre **seis tiles de chão**, sem mudar altura, fonte, eventos, índices, arquivo real de conexões, reserva ou trilha. Sobram **20 limites checados e fechados**, entre eles os quatro outros tiles do vão de Meetup, o prédio da estação e os dois elevadores. O teste estático percorre **159 passos** da praça diante da estação até o pé do elevador leste, e **159 de volta**, sem água, grama alta ou salto de uma região à outra.

O comando `galar_b02c_wild_area_corridor.py <Kanto MapID Lab imutável> <scratch novo>` confere paleta/dados montados, compara hashes dos quatro mapas selados, grava quatro cópias e um arquivo de conexões **proposto, não executado**. O índice, paleta e grafo de entrada são conferidos antes/depois. Sem saves, produtos, usuários, trens, lojas ou elevadores ativados. O CI Linux não finge testar movimento nativo; a próxima fase é harness Windows externo ao instalador para provar ida/volta e recusas, com a vaga pesada coordenada. B02c ainda não está aceito como integrado/jogável.
