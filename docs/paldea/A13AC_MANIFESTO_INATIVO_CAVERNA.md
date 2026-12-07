# A13ac — Manifesto inativo de revisão dos mapas e das emendas da Área Zero

O [registro central](../MAPIDS_REGISTRO_CENTRAL.md), o cadastro candidato e o registro em JSON delimitam Paldea a 8000–8999. A leitura em 8dbebcc411604071497c3a2c27a727c8d405974a (QA) e 11f8c81700e617dc778f5730cd1f686ac5196dfb (main) encontrou as mesmas 88 referências para Paldea, 8000–8087. O cadastro termina em 8087 e não contém 8088/8089. A busca nas PRs abertas por esses números não retornou proposta concorrente; as PRs abertas então identificadas para Paldea (#499 e #473) não tocavam o registro nem as três identidades. Busca de PR não coordena outros ramos nem substitui uma nova leitura no momento da decisão.

| Fonte | Identidade para revisão | Situação |
| --- | --- | --- |
| A13y | 8088 — primeira sala da caverna principal | Proposta, não reservado |
| A13aa | 8089 — descida intermediária da caverna | Proposta, não reservado |
| A13z | 8055 — aproximação exterior da Estação 4 | Reserva oficial existente, apenas referência |

8051 continua sendo a descida de chegada, anterior às estações; 8056 é o Zero Lab; 8057 corresponde à expansão. Nenhum deve tomar o lugar das três fontes deste manifesto. O teste checa ocupação, reserva, quarentena, arquivo rastreado, chaves e aliases no cadastro; nomes físicos como Map08089.rxdata são tratados como colisão de 8089.

O JSON encadeia os SHA-256 exatos dos três mapas Kanto e as duas traduções e faixas seladas verificadas em A13ab. O esquema não aceita ordens de reservar, ativar, instalar ou publicar, nem valores ambíguos desses campos; não contém conexões serializadas para o motor. As duas propostas requerem revisão no registro atual e as ligações exigem evidência nativa e condições da campanha. A saída é somente o manifesto para revisão, não um arquivo de mapa novo.
