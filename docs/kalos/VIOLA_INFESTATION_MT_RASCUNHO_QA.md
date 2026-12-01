# Viola: auditoria de Infestation e rascunho de MT em QA

A edição Decades fixada tem TM83 = Bulldoze no PBS primário, confirmado
também no [motor na prova de Viola](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46598862064).
O levantamento da lista de diretórios do mesmo repositório verificou
34 fragmentos de itens. As duas ocorrências de Infestation são
TM83 dos backups Gen 6 e Gen 7, não fontes ativas. Isso não basta para
certificar o estado completo da instalação composta.

O leitor `viola_item_trial.py --audit` confere o índice da receita e
somente lê todos os fragmentos `PBS/**/items*.txt`, incluindo plugins
de dados. Informa separadamente cópias de backup oficiais conhecidas,
que não entram no compilador. Se vir uma fonte ativa de Infestation,
uma chave do rascunho, um TM83 ativo diferente ou uma leitura incerta,
não monta nada. O passo seguinte
confere novamente o próprio `GameData::Item` compilado, que tem
precedência sobre a leitura de fonte. A [rodada hospedada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46608515615)
conferiu **33 fontes ativas** e **1.258 itens já compilados**, sem
máquina Infestation. Isso é um resultado daquela receita exata.

Em uma **outra** cópia descartável, depois da prova da política de
Viola, testa-se o identificador descritivo **proposto**, não atribuído,
`BLUE_KALOS_TM_INFESTATION`. O rascunho é uma TM reutilizável, sem
preço, no bolso nativo de TM. O compilador real precisa criar
**somente** esse registro marginal, com todos os demais registros
compilados byte a byte equivalentes. Nenhum remapeamento de TM83,
arquivo gráfico novo, publicação ou inclusão na receita de usuário.

O adaptador de prêmio só roda dentro da prova, usa o NPC de Viola real
e exige Kalos, insígnia Bug, vitória local, a mesma sessão de progresso
e a definição correta da máquina. A gravação ocorre só após
`pbReceiveItem` real; inventário cheio não marca o prêmio.
A prova repete a interação para impedir duplicação. O teste
`pbUseItemOnPokemon` escolhe um Pokémon realmente compatível do
catálogo, não ensina diretamente no objeto e verifica a presença
de Infestation após o aprendizado sem consumir a TM. A TM83
original de Bulldoze não muda. Esta prova não valida menu visual,
talentos, balanceamento, instalação, Android, saves ou lançamento.

Recibo esperado: `KALOS_VIOLA_INFESTATION_NATIVE_OK:ONCE_TAUGHT_SHARED_TM83_UNCHANGED`.
Há testes locais de sintaxe, bloqueios de fonte e guardas do prêmio.
A primeira tentativa recompilou toda a tabela e o gate impediu
mudanças observadas em Repel, PP Up e outros itens preexistentes.
A correção isola o registro em uma tabela efêmera, passa o único
fragmento pelo parser nativo com o schema do Item, acrescenta apenas
o novo registro ao catálogo intacto e confere a leitura de volta após
o `Item.save` original. Não recompila nem substitui itens existentes.
A nova entrega e o aprendizado real ainda exigem prova no Game.exe.
