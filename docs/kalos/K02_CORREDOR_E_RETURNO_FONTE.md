# Kalos · K02 · corredor inicial, portões e retorno

[Run aprovado 47308103229](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47308103229) · commit `8f2bde55ec7c74b51686825884d6364f3bc23397` · marcador `KALOS_K02_EARLY_GATE_AND_RETURN_GRAPH_OK`.

Auditoria **de fonte** independente: quarto de Vaniville → margem oeste da Rota 7, com Creche e Campos de Berries. O objetivo é detectar portões unidirecionais deslocados, avanço por ramal errado, falta de retorno e interiores desnecessários **antes** de qualquer prova nativa. Não substitui os ensaios isolados anteriores da abertura, da ponte, da Creche e de Berries.

A sonda verifica a ligação dos condicionais no compositor real e constrói páginas nativas de eventos com os geradores existentes. Os IDs usados na fixture são anônimos; não são reservas do MapID Lab. As 44 transferências têm destino/posição/sentido corretos e respawn não foi testado. Carta, BUG, Sycamore, Shabboneau e Snorlax entram em **32 combinações** de recibos possíveis para provar a topologia. A matriz não altera nem finge os recibos do jogo; ela testa se uma ligação fica disponível depois da autorização e se sempre há caminho de volta.

- **23** mapas no recorte, **44** transferências direcionais, **5** gates.
- **160** checagens de negação e **306** checagens de retorno.
- **2** serviços opcionais somente conectados à Rota 7 oeste: Creche e Campos de Berries. Não servem de atalho para passar pela ponte nem precisam ser visitados para avançar.
- As **5** regressões cobrem cenário saudável, ponte sem gate, retorno removido, atalho por serviço e interior/porta fora do escopo.
- [Primeiro run 47307940494](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47307940494). O grafo saudável passou; o único teste vermelho esperava uma classificação mais específica para o atalho injetado. O código agora exige, em cada sentido, que serviços só apontem para a margem oeste. Nenhuma lógica de jogo foi alterada nessa correção.

Isso é uma entrega estrutural de K02, não fechamento de K01/K02 integradas. Sem textura/autotile real, colisão observada, Game.exe, saves ou MapIDs novos; as barras de teste e de mapa jogável não sobem. Próximo ponto independente de K02: validar as referências/encaixes reais dos tiles de Kanto e a presença apenas dos interiores úteis no inventário do restante do corredor antes de compor mais episódios.
