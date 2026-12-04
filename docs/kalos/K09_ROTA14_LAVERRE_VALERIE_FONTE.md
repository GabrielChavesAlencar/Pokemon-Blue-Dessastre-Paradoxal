# K09 · Rota 14, selos de Laverre e Valerie: prova de fonte

[GitHub Actions 47315161472](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47315161472) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/ce0e173f60f9f6281ba303c6715eaded8607bdb4)

- A rota e o Ginásio exigem a transmissão vigente e o recibo de vitória sobre Clemont com VOLTAGE local. Com apenas a insígnia ou cidade sem energia, negam entrada.
- **Correção:** os dois selos usam o número **3303** em mapas diferentes. O da ala oeste fica em **(5,5)** e o da ala leste em **(16,5)**, com nomes diferentes no gerador. Cada lado só aceita o seu objeto exato, no mapa atual e diante do jogador, depois de vencer as **duas** treinadoras daquele lado. O ID sozinho, uma cópia do evento ou o selo do outro lado não bastam. Cada selo é registrado uma vez.
- Os dois selos deixam entrar na arena, sem conceder FAIRY; vitória contra Valerie concede a insígnia local. A TM99 exige Dazzling Gleam e pode ser retomada depois de uma bolsa cheia, sem repetir a batalha ou a entrega. Insígnias nativas não mudam.

A transmissão, os contatos, a bolsa e o retorno de batalha são modelados; os predicados de progressão e registro são reais. Não foi aberta nenhuma instalação, mapa físico, Fábrica, passagem nativa ou save. A arte dorsal exata para a dupla da Fábrica continua necessária; esta rodada não contorna nem recertifica esse gate.
