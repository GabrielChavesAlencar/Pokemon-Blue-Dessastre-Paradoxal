# K05 · Grant e Strength de Rota 10: prova de fonte

[GitHub Actions 47311605722](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47311605722) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/aa897c674263d60803a72784e245b81cc6b7be79)

- **Grant:** com o recibo anterior de fóssil modelado, falta de prontidão, pulo e derrota não dão CLIFF. A vitória concede a Insígnia Penhasco só em Kalos e libera a Rota 10, sem tocar nas insígnias nativas ou de Hoenn. A TM39 só é entregue se corresponder a Rock Tomb; bolsa cheia permite retomar sem revanche.
- **Strength:** carregar o HM de outra origem ou ter Pokémon desmaiado não basta. O teste usa o registro regional real e verifica recibo local, Pokémon apto com o golpe, posição e direção, objeto de evento exato, `strengthUsed`, posição final do rochedo e entrada correspondente em `movedEvents`. Não simula a vitória ou o movimento como se fossem observados no jogo.
- **Correção:** a recompensa lateral TM73 não pode ser chamada à distância só porque o rochedo foi movido anteriormente. O código confirma o evento **1002 em (28,11)** e que ele é o evento diante do jogador, exige metadados de Thunder Wave e verifica exatamente uma unidade a mais na bolsa antes de registrar, sem duplicar quando a UI cede o controle. A posição/nome foram confrontados com o gerador real.

A prova trabalha com retornos de batalha e movimento modelados, sem abrir o motor. Não muda a [prova histórica de Grant](GRANT_INSIGNIA_PENHASCO_PROVA_WINDOWS.md) ou confirma nova montagem, travessia de Reflexos, progressão nativa ou mapa jogável.
