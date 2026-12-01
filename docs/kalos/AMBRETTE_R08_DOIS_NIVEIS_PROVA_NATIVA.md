# Ambrette e as duas alturas da Rota 8: prova candidata

Escopo da QA regional: no jogo original preparado em Windows hospedado, alternar somente os dados do perfil descartável. A rota começa na Rota 8 alta em (11,17), com o andamento anterior fornecido no perfil para isolar esta etapa. Não testa novamente Snorlax nem altera comportamento compartilhado. Nenhum ID global alocado: o fixture recusa colisões com qualquer arquivo de mapa/index nativos e não monta no jogo do usuário.

## Fontes e sequência

- Layout regional: `scripts/regions/kalos_ambrette.py` (blob `e8a8c47bc6cc557adeaa8b2767966f640bdf28ef`); callbacks: `scripts/regions/KalosAmbrette.rb` (blob `1c29219bc5f1fa22a038f65ed602e46c72c1ea21`). Fonte do jogo/receita fixa em `e53a9b9f2ec1b9c222133f79efc2a7e525b4cb75`.
- São 4 mapas adicionados ao fixture prévio: Ambrette, laboratório, aquário e R08 baixa. R08 alta recebe saída física, conservando o retorno existente para Caverna de Conexão. Doador Kanto 5/7/36 com verificação de geometria e tabelas originais (sem redistribuir arquivos).
- Itinerário planejado por geometria: R08 alta → Ambrette → laboratório → Ambrette → aquário → R08 baixa → aquário → Ambrette → R08 alta, **176 passos, 8 transferências, 8 interações e 2 colisões esperadas**. A parede física a leste da cidade fica em (34,14), depois do marco seco (33,14); a de Cyllage fica em (10,2) na R08 baixa. Ambas ficam sem evento de transferência.
- Laboratório: recusa sem fóssil; após fornecer **um** item nativo Jaw Fossil apenas para a QA, cancelar ou negar confirmação deve preservá-lo; aceitar restaura um Tyrunt nível 20, consome o item e não repete sem um novo item. Não valida a obtenção em Glittering nem restaura Sail Fossil neste teste. O pescador não deve duplicar uma Vara Velha já obtida no perfil. Nenhum NPC pode mudar o checkpoint prévio de Santalune.

Provas locais de estrutura passaram com os doadores exatos e fixture sintético, em testes distintos. Resultado nativo só após o `Game.exe` escrever `KALOS_AMBRETTE_NATIVE_OK:UPPER_TOWN_LAB_AQUARIUM_COAST_ROUNDTRIP_FOSSIL_FRONTIERS` e finalizar sob Windows hospedado. Não prova o ramo aerodactylite, outros fósseis, pescaria, Rota 9/Cyllage, combate, publicação, saves ou disponibilidade do jogo.
