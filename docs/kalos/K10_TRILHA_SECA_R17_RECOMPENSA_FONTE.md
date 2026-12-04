# K10 · Achado da trilha seca de Rota 17: prova de fonte

[GitHub Actions 47315598374](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47315598374) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/d9011eb6d1fb56552b13c6faadeb0858f6c5825f)

- **Correção:** o Rare Candy da trilha baixa só é encontrado no evento **3902 em (8,4)**, no mapa atual e diante do jogador. O posto tem outro evento com o mesmo número e não pode substituir o achado. O código confronta identidade e posição autorais, valida o item e exige aumento de uma unidade na bolsa. Bolsa cheia ou entrega simulada sem aumento não gravam recibo; tentativa reentrante não duplica.
- O teste conserva as condições de origem: não altera os resultados de Frost, não concede autorização de Dendemille e não deixa buscar o item sem prontidão e resgate do Abomasnow. O recibo criado não abre a travessia da neve profunda. As posições e efeitos de inventário são fixtures; nenhuma instalação ou partida foi aberta.
- A entrega não cria ou reserva IDs de mapas e não substitui a prova de navegação da trilha existente. O Mamoswine, a paleta/máscara apropriada e as duas margens físicas continuam independentes.

Fonte adicional: [portões pendentes da campanha](CAMPANHA_PROXIMOS_PORTOES.md).
