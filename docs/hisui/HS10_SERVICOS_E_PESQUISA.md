# HS10 — serviços de Jubilife e pesquisa

Programação separada do jogo principal. Este lote não altera o registro central, o mapa do jogador, a bolsa, o nível máximo regional nem arquivos de save. Nenhum teste ou workflow enviado.

- Entreposto de Ress, Pastos de Marie, loja de Choy, bancada de Anvin, avaliação de Cyllene e relatório de Laventon têm rotas separadas. O NPC só pode abrir seu serviço no evento de Hisui verificado, e os menus ainda precisam do host do Blue. Nenhuma saída é aberta pela aparência do mapa.
- A receita inicial pede 1 Apricorn + 1 Tumblestone para produzir 1 Poké Ball. A interface passa débitos e crédito juntos para a transação do motor. Estoque insuficiente ou bolsa cheia não avançam a missão; o recibo da fabricação inicial impede repetição em caso de reentrada. Não foram cadastrados IDs de itens.
- O livro de pesquisa separa tarefas observadas e entregues, valida a origem do registro e deduplica cada espécie/forma, tarefa e faixa atingida. Voltar ao NPC ou reabrir a sessão não pode render a mesma pontuação duas vezes se o host restaurar o estado. Os cinco marcos da história usam pontos entregues, não apenas observados. A tabela exata de tarefas por espécie ainda falta.
- Referência primária: [Como jogar — Pokémon Legends: Arceus](https://legends.arceus.pokemon.com/pt-pt/gameplay/) e [guia Nintendo BR de captura e fabricação](https://www.nintendo.com/pt-br/whatsnew/pokemon-legends-arceus-aprimore-suas-tecnicas-de-captura-com-este-guia/). A forma de integração com o Blue é adaptação.

## Estado
128/130 passos com mapa visual aprovado (98,5%); 65/68 tabelas externas com zona visual (95,6%). 0/130 ligados ao motor, 0 testes novos e campanha não liberada. Faltam MapIDs verificados para Hisui, fonte das tarefas por espécie e vínculo dos serviços a eventos/menus da base QA. Próximo: montar os controles de abertura das expedições e os vínculos do jogo às permissões de montaria.
