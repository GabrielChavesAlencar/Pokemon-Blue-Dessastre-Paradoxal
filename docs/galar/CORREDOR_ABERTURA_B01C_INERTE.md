# Galar B01c | contrato inerte do corredor de abertura

Reúne [Postwick](../GALAR_GD06_POSTWICK_PILOTO_MAPID.md), Rota 1, [Wedgehurst](WEDGEHURST_B01B_TERRENO.md) e o [hall da estação](WEDGEHURST_ESTACAO_B01B.md) de acordo com o [plano](PLANO_EXECUCAO_WORKFLOWS.md). Nenhum porto ou viagem foi ativado. Os testes não criam nem montam arquivos no jogo.

| Par proposto | Aproximações existentes que a checagem visita em memória | Continuidade futuramente exigida |
|---|---|---|
| Postwick 7000 ↔ Rota 1 7011 | (25,1) ao norte de Postwick, (14,24) ao sul da Rota 1 | Deslocamento geométrico X = −11 de Postwick para a Rota 1. Não é uma coordenada PBS já montada. |
| Rota 1 7011 ↔ Wedgehurst 7001 | (17,1) ao norte da Rota 1, (16,28) ao sul de Wedgehurst | Deslocamento geométrico X = −1. A ponte e a chegada à praça continuam necessárias para a estação. |
| Wedgehurst 7001 ↔ estação 7023 | (11,12) na frente da estação, (13,16) no vestíbulo | Porta e retorno, não caminho de trem. Fachada e saída do hall continuam seladas. |

A proposta conserva os limites separados: floresta em Postwick, Rota 2 em Wedgehurst e embarque na estação. Não concede inicial, não ativa Poké Mart, não libera trem/expansão, não muda transporte global. A primeira passagem precisa permitir o corredor de terra sem grama conforme a história, mas não introduzir encontros antes da condição apropriada. O reencontro com Hop, o inicial e os Wooloo exigem testagem própria; este layout não os resolve.

O CI confere quatro reservas existentes, materializa e lê quatro objetos RPG::Map somente na memória, prova ida e volta **dentro de cada mapa** até os pontos marcados e trata a conexão entre eles como **hipótese topológica**. Rejeita quebra de alinhamento, atalho, porto ativo, trem ativo, falta de mapa e cap duplicado ou diferente do original. A prova Windows de Postwick conserva o escopo anterior; Rota 1, Wedgehurst e a estação não ganham rótulo nativo. Não houve alteração de mapa, cadastro, índice, executável ou save.

Implementação futura do B01c requer um novo sandbox e autorização de teste nativo: montar paletas autenticadas, ativar exclusivamente os pares aprovados nesse sandbox, provar passagem real nos dois sentidos e preservar todos os outros limites. Se falhar, descartar a sobreposição e reconstruir a partir do último lote verde; não ajustar a base compartilhada para satisfazer o teste.
