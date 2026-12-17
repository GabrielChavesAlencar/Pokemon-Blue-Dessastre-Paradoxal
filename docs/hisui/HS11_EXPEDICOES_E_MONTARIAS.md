# HS11 — Expedições de Jubilife e montarias

- Ress tem cinco destinos de campanha, cada um filtrado pela progressão e por um par de acessos nativos verificáveis. Obsidian Fieldlands depende do primeiro Volo; as quatro áreas seguintes dependem dos respectivos marcos de pesquisa e da missão anterior. Nenhum destino aparece com MapID fictício. Uma transferência enfileirada não vale como chegada; a missão só recebe confirmação quando o motor informa a posição no acampamento.
- A volta ao portão de Jubilife é independente da promoção de pesquisa. Ida e volta precisam de coordenadas, orientação e chegada segura verificadas. Ancient Retreat permanece na história, fora da lista de expedições.
- Cinco montarias têm regras separadas: Wyrdeer acelera em solo sem remover colisão; Ursaluna procura só em ponto de pesquisa autorizado; Basculegion exige água adjacente navegável; Sneasler e Braviary dependem de trajetos registrados e pouso seguro. Não há voo global, HM emprestado de outra região ou atalho através de paredes. O encaixe dos movimentos, efeitos e sprites no motor ainda depende do host Blue.
- Referência: [site oficial de Legends: Arceus](https://legends.arceus.pokemon.com/pt-pt/gameplay/), seções de acampamentos e montarias. No Blue, as permissões de escalada e voo são limitadas a passagens cadastradas para preservar o desenho 2D.

**Contrato de chegada (HS90).** O adaptador recebe `schedule_transfer.call(map_id, x, y, facing, ticket: ticket)`. Na chegada real, passa o mesmo objeto a `expedition_arrival(ticket:, actual: [map_id, x, y, facing])`; no cancelamento, chama `expedition_cancelled(ticket:)`. Uma chegada terminal inválida libera outra tentativa sem confirmar a missão. O cancelamento ou o retorno de uma viagem antiga nunca encerra a atual.

## Estado
Cinco expedições e cinco montarias programadas em código, nenhuma habilitada no jogo. 128/130 etapas da história com mapa visual aprovado (98,5%); 65/68 perfis externos com zona visual (95,6%); 0/130 ligados ao motor. Nenhum teste novo. Próximo: integrar a troca de fases dos Nobres e as batalhas especiais aos recibos da história; os MapIDs verificados e a base QA continuam pendentes.
