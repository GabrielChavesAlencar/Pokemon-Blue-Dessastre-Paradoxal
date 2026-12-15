# HS04 — zonas selvagens, passagens e localização da história

**Estado:** programação e preparação de dados. Nada instalado, nenhum MapID alocado, nenhum teste de motor. Todos os arquivos continuam desativados.

## Encontros ao andar

As cinco grades em `qa/hisui_campaign/visual_zones/` são candidatas derivadas das matrizes de arte aprovadas. Um tile da arte não prova colisão. O zoneamento usa terra e água separadas, para ao redor das áreas seguras e não exige grama. A base física, o modo de deslocamento e o horário ficam a cargo da ligação ao motor. Trilhas, campos e cavernas dependem de superfície transitável. Água só poderá gerar encontro após o acesso nativo com Basculegion.

| Área | Tabelas com zona visual | Células candidatas em terra | Água | Seguras | Âncora ainda pendente |
| --- | ---: | ---: | ---: | ---: | --- |
| obsidian | 14 | 6023 | 297 | 251 | Deertrack Heights, Lake Verity |
| crimson | 13 | 5459 | 272 | 434 | nenhuma |
| cobalt | 16 | 2904 | 790 | 248 | Spring Path |
| coronet | 12 | 3587 | 0 | 490 | nenhuma |
| alabaster | 10 | 6857 | 0 | 477 | nenhuma |

Total: **65/68 tabelas exteriores com zona visual**, **3 sem âncora compatível**. Não forçar os marcadores em Lake Verity e Spring Path a agir como pontos de nado, nem mover a área segura de Heights Camp para incluir Deertrack Heights. A marcação é uma proposta de zoneamento, sem uso pelo motor. Na referência do [site oficial do jogo](https://legends.arceus.pokemon.com/pt-pt/gameplay/), habitats terrestres e aquáticos são distintos e a atividade depende do horário.

Cavernas e interiores: **24 plantas classificadas**, 12 destinadas a encontros por passo e 12 protegidas ou somente de evento. Snowpoint B1F fica sem encontro aleatório durante o acesso a Regigigas; não mistura a câmara com os andares de exploração.

## História e acessos

- **128/130** etapas agora têm ambiente de referência, sem afirmar posição final. Duas etapas de Ingo passaram a apontar para Clamberclaw Cliffs e a busca de Sabi foi associada a Whiteout Valley e à entrada de Snowpoint como sequência, não como um único ponto. As posições de Beni, Craftworks, Coin e Arezu ainda precisam de ponto local. Referências de cena: [Clamberclaw Cliffs](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Legends:_Arceus/Part_8), [Sabi](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Legends:_Arceus/Part_9), [Coin e Arezu](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Legends:_Arceus/Part_5).
- A etapa sem mapa físico virou uma regra: a [Placa Draco](https://bulbapedia.bulbagarden.net/wiki/Draco_Plate) é concedida uma vez, após a terceira captura do trio dos lagos, em qualquer ordem. O confronto final da história só aceita os comprovantes de placas do inventário do motor; flags de progresso sozinhas não bastam.
- Falta a planta especial do **Hall of Origin**. Não se substitui pelo templo e não se libera Arceus sem esse destino.
- **21 pares simbólicos de ida/volta** listados em `symbolic_transfers.json`, nenhum ativo. Os lagos não se interligam. Não habilitar o mapa do outro lado só porque existe uma porta no desenho e não antecipar as armadilhas de Snowpoint ou a câmara de Regigigas.

## Próxima rodada

1. Preparar o leitor de colisão/passabilidade e o plano de vínculo à instalação QA. Verificar índice de mapas, arquivos, registro central e a reserva exclusiva de Hisui antes da montagem nativa.
2. Preparar a arte/contrato especial do Hall of Origin e fechar as três âncoras selvagens pendentes com terreno comprovado. Seguir em paralelo com os handlers de NPC, treinador, música e recompensas.
3. Não rodar testes, workflows, builds ou Game.exe nessa fase.
