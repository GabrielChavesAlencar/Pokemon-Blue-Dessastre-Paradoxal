# K04 · Contatos do jardim de Parfum

O [gerador de Camphrier](../../scripts/regions/kalos_camphrier.py) define o jardim (MapID **5106**) e cinco páginas nativas: mordomo **401** (17,26), Shauna oeste **402** (7,14), Shauna leste **403** (23,14), pegadas oeste **404** (10,9) e pegadas leste **405** (20,9). O [ensaio histórico](R06_PARFUM_FURFROU_PROVA_NATIVA.md) já descreve o percurso legítimo. Antes deste ajuste, chamar os métodos de fora do evento podia avançar as pegadas ou registrar o empréstimo da Flauta.
 
A correção valida a página ativa, o mapa, o evento real diante do jogador e o papel específico. Ao confirmar um posto, também verifica que jogador, região, posição e etapa ainda são os mesmos. Uma fase começa com Shauna a oeste e as pegadas a leste; a outra exige Shauna a leste e as pegadas a oeste. O empréstimo é registrado uma só vez pelo mordomo após Furfrou; não acrescenta item na Bolsa e não abre a ponte. O achado opcional de Cut continua separado.

O CI leve verifica as cinco páginas do gerador, a ordem, interações fora do mapa e da página, contatos interrompidos e repetições. O alias baixo legado continua aceito quando corresponder ao papel gerado; nenhum ID foi reservado. Não houve novo teste no Game.exe, alteração de mapa/instalador ou publicação.
