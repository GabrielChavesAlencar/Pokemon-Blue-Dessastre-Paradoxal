# K12 · R21/R22, pórtico e mirante: prova de fonte isolada

[GitHub Actions 47317121981](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47317121981) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/b4e9076dbcd2a0668adf83ee5bfa842a5be3c126)

- As rotas secas usam as oito insígnias e a vitória local de Wulfric, sem obrigar Waterfall. Não ter nenhum HM ou não haver cascata disponível não impede a trilha seca. Isso não é licença para usar Waterfall, nem muda a paleta da cascata separada da R22.
- **Correção:** para a entrada da Estrada da Vitória, a batalha de Robbie precisa partir do evento de autoria **5001 em (14,8)** no pórtico e manter o mesmo contato, mapa, ator, jogador e oito insígnias durante o diálogo e até o registro. Um objeto parecido, perda, reentrada ou contato que muda não liberam a entrada.
- Abrir a entrada não libera o mirante. O rival ainda precisa de vitória e do registro coerente com o inicial de Kalos; derrota ou outro inicial sem vitória vinculada mantém o alto bloqueado. O teste também reconfirma que retirar uma insígnia fecha os acessos derivados.

A presença no pórtico, os resultados de batalha e o encontro anterior foram modelados sem executar o jogo. Não monta mapa, não confirma subida da cascata, não libera R18, e não avança o clímax pendente de X/Y.
