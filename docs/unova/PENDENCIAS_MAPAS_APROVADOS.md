# Unova BW1: pendências dos redesenhos aprovados

Fotografia da montagem QA em 14/12/2026: **110/125 com alguma montagem**, **15 sem montagem**, **1/125 com teste no Game.exe da arte nova** (Rota 1). A casa da Bianca usa somente o candidato histórico 4078 em cópia descartável: não tem reserva de produção, não modifica Nuvema e não abre portas. Nenhum novo destino foi liberado na campanha.

## Seis interiores sem identidade confirmada

| Área | Evidência e condição para integrar |
| --- | --- |
| Escola dos Treinadores de Striaton | Aprovação visual sem dono central; não reutilizar 4067. Confirmar entrada da escola, retorno e mapa funcional. |
| Sala de Fennel e Amanita | O ensaio de C-Gear demonstra lógica de história, não qual arquivo representa a casa; o desenho exclui 4066 e 4067 como donos diretos. Confirmar a escada e a volta. |
| Arena de Lenora | O QA antigo usa 4036 como biblioteca/ginásio em conjunto; a ficha visual da arena não autoriza 4036/4037 como seu ID próprio. Resolver como setor do ginásio ou reservar um ID distinto depois de validar a prateleira e o trajeto. |
| Portão sul de Nimbasa | O teste antigo confirma 4049 ↔ 4038 com Juniper, não o salão aprovado. Confirmar as duas portas do salão no BW1 sem abrir a Rota 5. |
| Portão norte de Castelia | Aprovação visual sem MapID. Diferenciar a área interna da saída existente de Castelia e do corredor da Rota 4. Preservar o bloqueio da Bianca. |
| Sala da história de Drayden | Aprovação visual com porta sul aproximada. Confirmar o acesso pela casa de Drayden antes de escolher um ID; não reaproveitar o ginásio de Iris por proximidade. |

## Nove ambientes do Castelo de N

São cinco andares, a sala de Anthea e Concordia, o laboratório, o quarto de N e a sala do trono. O preflight confere as artes e projeta os pontos de referência do desenho, mas esses pontos ainda não são colisão, portas nem âncoras nativas no jogo.

O MapID 4040 continua **reservado**. [As provas do Castelo antigo em QA](UN09_CASTLE_GATES_QA.md) usaram outro mapa temporário e não certificam os desenhos novos. As portas, o clímax com N e Ghetsis, a captura inicial e a volta pós-Elite 4 + Alder continuam fora desta montagem. Não declarar o Castelo instalado nem executar novos testes do motor durante a fase de montagem.
