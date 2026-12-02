# Laverre: portão e pátio da Fábrica de Poké Bolas (QA Windows)

Composição descartável da Praça da Árvore e do pátio original. Usa
`kalos_ball_factory.py` (`fb3599324b6c078a03914bc734eb5674f9564584`) e
`KalosBallFactory.rb` (`c1641c09bb2da88525a5c8dc8444f4ff013460fd`).
Parte de um ponto de chegada já comprovado na Praça da Árvore.

A porta autoral 5 em `(21,0)` recusa mesmo com energia e progresso
até o ginásio quando ainda não há vitória de Valerie e Insígnia Fada.
Apenas depois da recusa, restaura os dois valores autenticados no
[duelo original](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46826180717),
sem repetir batalha, dinheiro, insígnia no array nativo ou MT.
A mesma porta passa para `(14,18)` no pátio e o letreiro 3401
confirma que a Flare ainda tomou a produção. Retorno a pé pela
porta 2 `(14,19)`. Nenhuma vitória ou chave da fábrica é criada;
produção, escritório, as batalhas, presentes e publicação ficam fora.

Marcador:
`KALOS_WINDOWS_LAVERRE_FACTORY_YARD_NATIVE_OK:MISSING_FAIRY_DENIED_VALERIE_RECEIPT_REAL_YARD_STATUS_RETURN`.
