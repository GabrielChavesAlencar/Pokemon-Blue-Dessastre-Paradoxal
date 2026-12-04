# K13 · Quatro câmaras da Elite: prova de fonte isolada

[GitHub Actions 47317805074](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47317805074) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/6a38c3fc6e782a9d3e69f4a87dc47643e7fee7cf)

- **Correção:** Malva, Siebold, Wikstrom e Drasna só iniciam luta pelo objeto exato do evento da câmara, diante do jogador, com a mesma tentativa antes/depois da confirmação e do combate. As duas primeiras usam o número **5101**, as opcionais **5201**, em mapas e com nomes distintos. O gerador e os treinadores PBS concretos foram confrontados. Não é possível repetir uma vitória válida na mesma tentativa.
- A ordem de batalha da autoria **continua livre**. Wikstrom e Drasna exigem prontidão própria da ala; não foi inventada uma ordem com Malva/Siebold primeiro. Uma tentativa ativa é necessária. O teste também confirma cancelamento, ausência de treinador no catálogo compilado modelado, acompanhante de outra campanha preservado, registro trocado durante o diálogo, empate e abandono zerando as vitórias daquela tentativa.
- Quatro vitórias tornam verdadeiras as regras das quatro câmaras, mas não concedem campeã, Hall ou conclusão de Kalos. Sem autorização anterior, o ensaio fecha a recepção; somente um perfil de teste isolado permite atingir as verificações seguintes.

A primeira rodada detectou o retorno incorreto da mensagem comum na fixture e a segunda detectou uma ordem indevida suposta pela fixture. Só foram ajustadas essas expectativas; o workflow final passou. Não inclui Game.exe, montagem integrada, combate observado no motor, save pessoal, Diantha, AZ, R18, Waterfall nem a dependência X/Y ainda pendente.
