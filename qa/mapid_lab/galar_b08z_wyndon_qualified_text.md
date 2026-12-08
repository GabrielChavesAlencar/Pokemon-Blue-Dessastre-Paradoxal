# Wyndon B08z: evidência de texto, sem autorização de runtime

[Extração de texto de Pokémon Sword v1.3.0, por CPokemon](https://github.com/CPokemon/swsh-text/blob/76c6e4d50003403991ee00b282f7b6e77bf84b11/story/en.txt), autenticada por tamanho, SHA-256 e blob Git. É uma fonte secundária de proveniência que preserva o texto extraído do jogo, não comprova o grafo dos scripts. Nenhum texto extraído nem arquivos do jogo são incorporados à branch.

| Escopo | Arquivo no dump | Evidência |
| --- | --- | --- |
| Primeiro balcão das semifinais | `main_event_1490`, linhas 11433–11447 | Há menção à conferência de insígnias e depois Hop aponta o vestiário. São oito entradas textuais visíveis e cinco placeholders. Nenhuma das quatro linhas de escolha/resposta do grupo das finais aparece neste recorte. |
| Balcão das finais, depois das semifinais | `main_event_1675`, linhas 11747–11753 | Pergunta de prontidão, duas escolhas textuais e duas respostas no mesmo grupo. Não usar para implementar o primeiro balcão. |

**Guardas.** O rascunho B08y continua selado e inativo (sem IDs, flags, diálogo, save, luta, transferência ou avanço). A ausência de texto explícito na primeira seção não prova que o jogo não apresenta uma opção: os placeholders e os scripts de evento continuam sem resolução. Repetição e recusa nas semifinais permanecem **não comprovadas**. Para avançar, precisamos de captura contínua da primeira interação (insígnias, diálogo, eventual menu e destino), seguida de recusa/retorno ou uma trilha verificável do script original. A evidência abrange a extração de Sword; não pressupõe paridade de Shield.

A rotina só recebe a fonte original em arquivo temporário, verifica identidade e imprime contagens. Rejeita fonte alterada, seção duplicada, cópia das opções das finais para o grupo inicial e rascunho B08y modificado.
