# K07 · O contato que entrega a MO e o Lapras na Rota 12

O rival da saída de Shalour **5140** usa o evento 1701 em (32,12); a criadora da enseada oeste **5120** tem o seu próprio evento 1701 em (4,12). São duas identidades distintas, confrontadas com [inventário fixado](../../qa/kalos_campaign/k07_surf_handoff_mapid_slice.json) e [gerador da Rota 12](../../scripts/regions/kalos_route12_surf.py). Um evento copiado, um mapa vizinho, posição mudada ou página com exigência diferente da Torre não entrega nem a MO nem o Pokémon. A entrega de Lapras também exige a mesma bolsa e a mesma equipe depois da confirmação.

O CI leve mantém os seis portais, duas pernas de Surf topológicas e recusas da composição isolada. Nenhum arquivo de mapa montado foi trocado, o uso de Surf continua delegado ao motor, e Rota 12 não é considerada atravessada no Windows. A próxima prova usa o [build-only com pai autenticado](SHALOUR_R12_COUMARINE_PERFIL_DESCARTAVEL.md), sem iniciar partida ou afrouxar o pin.
