# Laverre: TR regional de Valerie preservando a MT99 do estoque (QA Windows)

O [teste base](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46826180717)
mostrou três KOs reais e a Insígnia Fada, mas a função original recusou
a MT99: ela ensina Waterfall no estoque. As duas outras TRs do mesmo
movimento (`TM21`, `TM079`) são preservadas e não são reutilizadas.

A sonda descartável usa o precedente de registro isolado de
[Shalour](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46723053810).
Ela usa o ID regional de QA `BLUE_KALOS_TM99_DAZZLINGGLEAM` (TR do
bolso 9, movimento Dazzling Gleam), só em memória. O callback autoral
tem uma projeção apenas nos dois tokens referentes à entrega, na cópia
descartável. O arquivo autoral, o banco em disco e os outros itens
continuam iguais. Uma colisão de ID é recusada.

O teste entra fisicamente na arena com as duas marcas de ala já
comprovadas. Só a Insígnia Fada, sem a vitória, não basta. Após restaurar
a vitória verdadeira, a interação entrega a TR uma vez pelo receptor
nativo e registra o recibo existente. Ao sair e reentrar não duplica
prêmio, nem abre luta. Volta à ala leste. Remove o item provisório da
bolsa e do registro, confere que os registros e a bolsa voltaram ao
estado original, e mantém `items.dat` intacto. Sem salvar jogo, aplicar
isso em produção, ensinar o golpe ou publicar.

Marcador:
`KALOS_WINDOWS_LAVERRE_DAZZLING_NATIVE_OK:BADGE_ONLY_DENIED_KALOS_TR_ONCE_STOCK_TM99_INTACT_ROLLBACK`.
