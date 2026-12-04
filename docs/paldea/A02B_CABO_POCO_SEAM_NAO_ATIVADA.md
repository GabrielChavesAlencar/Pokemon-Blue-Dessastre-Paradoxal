# Paldea A02b: junção Cabo Poco ↔ Poco Path (não ativada)

As duas aproximações têm prova no motor, em percursos isolados.
Ainda não existe passagem recíproca ativa ou comprovada. Não há alteração em portas, conexões,
índice, saves, receita ou instalador.

| Ponta | Coordenada candidata | Bloqueio intacto | Evidência |
|---|---|---|---|
| Cabo Poco `paldea:sv:cabo_poco`, 8000 | aproximação (18,2) | (18,1), norte | [CP02 Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47251389067): aproximação atingida, avanço recusado, retorno ao ponto original. |
| Poco Path `paldea:sv:poco_path`, 8028 | aproximação (15,30) | (15,31), sul | [A02a estático](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47306471654): aproximação no modelo, cap selado; a [prova seca posterior de Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47309161412) confirmou o acesso e o bloqueio pelo motor. |

Código-fonte verificado de Cabo Poco:
`1af8126b2f9422c9a94a54aa63e409c24fcad6cb`.
Planta e gerador atuais de Poco Path:
`cc4a19bf774687beb2f0a0aad6678e87712da9e6`.
A [fonte/paleta de Kanto](../PALDEA_PD06_CABO_POCO_PILOTO_TILESET_KANTO.md)
mantém seus hashes. Não trocar IDs nem deslocar os caps só para fazer o teste
passar. Para fechar A02, compor os dois terrenos aprovados no mesmo exemplar e
provar apenas duas transições opostas, sem rota para Área Sul 1 ou a gruta,
sem invocar reposição artificial após o início do percurso e sem abrir
a campanha. Um passo de ida e outro de volta devem preservar posição esperada,
passabilidade da chegada e estado local. Uma falha mantém as duas pontas
fechadas; reteste só o teste da ligação corrigida. Até passar, **A02 não fecha**.

Complemento: a [prova estática com a paleta oficial exata](PALETA_KANTO_COMPOSICAO_ESTATICA.md)
validou a aproximação sul e o cap de Poco Path, com o Kanto preservado.
Houve carregamento e caminhada isolada no Game.exe em Poco Path; ainda não houve travessia entre mapas.
