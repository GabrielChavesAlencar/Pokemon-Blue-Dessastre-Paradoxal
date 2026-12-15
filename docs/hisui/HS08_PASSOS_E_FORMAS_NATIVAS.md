# HS08 — passo real e formas no Blue

Estado: código no ramo de Hisui, sem instalar mapas ou ganchos, sem rodar testes, workflows ou Game.exe.

## Encontros por passo real

- `blue_player_steps.rb` prepara um gancho local para o momento em que o jogador termina um passo de um tile. Só tenta Hisui após a decisão normal de eventos no tile, transferência, estado do jogador, terreno e equipe. Virar no lugar, saltar, movimento forçado, ficar parado, menu, ponte e porta não ativam a rotina. O gancho não roda em Kanto, nas outras regiões ou em mapas não verificados.
- A referência do ponto de chamada é o [Game_Player do Essentials](https://github.com/Maruno17/pokemon-essentials/blob/master/Data/Scripts/004_Game%20classes/008_Game_Player.rb) e [o encadeamento do passo e da batalha](https://github.com/Maruno17/pokemon-essentials/blob/master/Data/Scripts/012_Overworld/001_Overworld.rb). O host real do Blue ainda deve atestar que esse ponto de chamada existe e que as tabelas nativas dos mapas Hisui estão vazias; isso evita uma segunda batalha quando o jogador vira.
- `blue_terrain_roles.rb` interpreta a marca real do tile, não a cor da arte. Trilhas e terra neutra podem gerar encontros sem grama quando a zona estiver ligada. Água exige marca nativa, estado de navegação no motor e Basculegion. Braviary, bordas e passagens ficam fora.
- O horário vem de `pbGetTimeNow` e do ciclo nativo; repelente e os filtros do motor usam `allow_encounter?` (veja o [controlador nativo](https://github.com/Maruno17/pokemon-essentials/blob/master/Data/Scripts/012_Overworld/002_Battle%20triggering/003_Overworld_WildEncounters.rb)). Nenhum relógio próprio ou nova rotina global de encontro foi instalada.

## Catálogo de espécies

`species_native_demands.json`: **162 símbolos** usados nos encontros, batalhas e escolha inicial, dos quais **110** têm uso selvagem e **16** são variantes ou formas no conjunto. Identificador nacional é referência; os campos da forma nativa ficam vazios até conferir a base instalada. O inventário de batalha não equivale à Pokédex completa de Hisui. Não há substituição silenciosa de Zorua, Sneasel, Growlithe, Voltorb e outras formas especiais pelos equivalentes comuns.

## Situação

- **65/68** tabelas exteriores com zoneamento visual; **24** plantas interiores classificadas; **0** grades ligadas ao motor.
- **0/130** etapas da história instaladas, **0** testes novos. Sem faixa aprovada ou ganchos de Hisui na instalação.
- Próxima parte independente: alinhar nomes e tipos de treinadores, inventário de gráficos/áudio e formatos nativos de eventos, sem usar um sprite, forma ou música de outra base sem prova.
