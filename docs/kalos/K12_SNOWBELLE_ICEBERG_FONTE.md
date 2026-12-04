# K12 · Vila Pokémon, Snowbelle e Insígnia Iceberg: prova de fonte isolada

[GitHub Actions 47316528991](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47316528991) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/f2108edad0cabea95277c6fbb790d0d6088b3630)

- **Correção:** antes o leitor genérico escondia insígnias duplicadas ao cruzar listas e podia lançar erro se o registro vinha malformado. O Ginásio de Snowbelle agora aceita somente uma lista local válida sem duplicatas, com as **sete** insígnias anteriores e a vitória contra Olympia. Registro errado ou incompleto não abre nem quebra o portão; nenhum registro persistido é reescrito.
- O teste confirma o encontro com Wulfric na Vila como requisito. As duas alas exigem **quatro** treinadores distintos e os discos voltados para o centro. Mudança no registro durante a confirmação para a rotação em vez de abrir acesso. A arena abre com os dois discos, mas só vitória sobre Wulfric concede ICEBERG. A TM13 só sai para Ice Beam e não é repetida ao recuperar espaço na Bolsa.
- O inventário de insígnias é conferido contra o próprio registro de Kalos, e a equipe de Wulfric contra a autoria PBS (Abomasnow Nv.56, Cryogonal Nv.55, Avalugg Nv.59). As respostas de batalha e a presença no trecho final são fixtures, não resultado do motor ou atalho real.

**Dependência não avançada:** a [fase KA20/K11](../KALOS_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md#ka20--lysandre-xerneasyveltal) requer escolha do mantenedor para o clímax X/Y e versão/segundo arco. Este ensaio isolado não escolhe lendário, não abre o acesso a R18 ou Snowbelle, não monta Waterfall/R22, não altera saves e não aceita nenhuma fase nativa.
