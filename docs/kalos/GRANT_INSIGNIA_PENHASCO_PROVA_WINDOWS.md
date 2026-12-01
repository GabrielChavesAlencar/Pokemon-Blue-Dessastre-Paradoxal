# Grant, Insígnia Penhasco e Rock Tomb: prova candidata em Windows

O [Decades Windows original ff6091b2](https://github.com/HazyCrazy/Pokemon-Decades/tree/ff6091b23603b3298ad72a7584b02a51e1d01c0e) roda em ambiente descartável. A montagem inclui **dois mapas** (Cyllage e seu Ginásio), dois papéis gráficos originais (5 e 36), apenas as duas entradas PBS do Grant extraídas da autoria e seus callbacks reais. Nada é reservado ou publicado. A chegada costeira original de Cyllage já foi demonstrada no run 46672722477; este caso começa na porta do Ginásio em (24,7).

- Anda pelo piso do Ginásio até o **evento 905** de Grant (12,3), e retorna pela mesma saída: cinquenta passos ordinários, duas transferências e três interações com o mesmo NPC.
- O líder não começa sem a autorização localizada do fixture. A sonda só a cria depois de o compilador nativo confirmar o registro de Grant: **Amaura e Tyrunt, ambos nível 25 no PBS**, com os movimentos autorais. O motor pode aplicar suas regras originais de escalonamento; a sonda registra equipe e níveis efetivos separadamente.
- O motor, e não o teste, executa os turnos, causa dano e registra o resultado e os dois KOs. A sonda só escolhe um movimento válido do jogador. Depois da vitória, confirma uma única Insígnia Penhasco regional, sem alterar as insígnias nativas de Decades, e um único TM39 de Rock Tomb na Bolsa pelo método nativo.
- Repetir o evento deve mostrar o texto de vitória já registrada, sem revanche e sem entregar outra MT. A autorização efêmera é retirada ao sair. Não testa os outros treinadores do Ginásio, Rock Tomb ensinada a um Pokémon ou a abertura da Rota 10.

A aplicação real fica pendente até o `Game.exe` hospedado emitir `KALOS_WINDOWS_GRANT_NATIVE_OK:AMAURA_TYRUNT_CLIFF_ONCE_NATIVE_ROCKTOMB`. Os testes de estrutura locais não são testes de batalha.
