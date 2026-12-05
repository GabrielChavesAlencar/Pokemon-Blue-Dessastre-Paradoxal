# K08 → K09 · portas autorais de Lumiose Norte, Prisma e Rota 14

A [auditoria de fonte 47529327711](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47529327711/job/145702771941), revisão `46e4c5e26f37fc3c0c27d1a37e98561a0dbf7520`, reconstruiu sete layouts de Kanto a partir dos geradores autorais e confirmou dimensões, papel da paleta, hash da geometria e propriedade no registro Kalos imutável. A checagem não tocou mapas físicos, não alterou reservas e não chamou o motor.

| Porta de ida | Condição | Volta |
|---|---|---|
| Rota 13 Sul 5122, evento 3, (27,22) → Lumiose Norte 5097 | Transmissão restaurada | Evento 1, (4,0), direto |
| Lumiose Sul 5099, evento 4, (21,0) → Lumiose Norte 5097 | Transmissão restaurada | Evento 2, (21,28), direto |
| Lumiose Norte 5097, evento 4, (18,8) → Recepção Prisma 5154 | Transmissão restaurada | Evento 1, (9,14), direto |
| Recepção 5154, evento 2, (9,4) → Quiz 5155 | Transmissão restaurada | Evento 1, (14,24), direto |
| Quiz 5155, evento 2, (15,2) → Arena 5153 | Transmissão e quatro escolhas corretas vencidas | Evento 1, (10,16), direto |
| Lumiose Norte 5097, evento 5, (25,0) → Rota 14 5123 | Transmissão e vitória de Clemont com Voltage local | Evento 2, (17,28), direto |

As 12 páginas são de toque autoral: a condição só autoriza a ida e não pode bloquear o retorno. A auditoria também recusaria um acesso direto pela rua para a Torre ou Rota 14, ou de Lumiose Norte para a arena sem passar pelo quiz. Em Ruby, quatro estações completas não abrem a Rota 14; o evento verdadeiro de Clemont, o recibo de vitória, a insígnia local e a energia sustentam a abertura. Remover a insígnia ou perder a transmissão fecha o acesso de ida.

Os [testes históricos de Lumiose](LUMIOSE_NORTE_WINDOWS_QA.md), [recepção](TORRE_PRISMA_RECEPCAO_WINDOWS_QA.md), [arena](TORRE_PRISMA_ENTRADA_ARENA_WINDOWS_QA.md) e [Rota 14](ROTA14_ENTRADA_WINDOWS_QA.md) são partes independentes em perfis descartáveis; juntar os resultados não prova o caminho ativo no jogo atual. Ainda falta um pai integrado autenticado e a travessia real nesse pai.
