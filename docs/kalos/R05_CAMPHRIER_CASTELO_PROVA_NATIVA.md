# Kalos: Rota 5, Camphrier e Shabboneau em QA Windows

A [prova de Sycamore](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46621923419)
confirmou a vitória, a opção de adiar e o presente único. Este próximo
ensaio separado não repete aquela batalha, a abertura nem a Rota 4.

O gerador monta no runner a geometria autoral de
[`kalos_camphrier.py`](../../scripts/regions/kalos_camphrier.py) com as
mesmas paletas já autorizadas do projeto. Os 20 mapas temporários
mantêm as 38 travessias nativas (19 ligações de ida/volta), com as
condições verdadeiras em
[`KalosCamphrier.rb`](../../scripts/regions/KalosCamphrier.rb).
As duas passagens condicionais são apenas na ida: de Lumiose para
a Rota 5 e da bifurcação leste da Rota 7 para a Rota 6. O ensaio
preserva os MapIDs e arquivos anteriores por checagem de índice e
hashes; nunca grava seus aliases no registro ou no instalador.

Roteiro de execução:

- Coloca o personagem uma única vez na Avenida Sul, não em cada mapa.
  Reapresenta a insígnia Bug provada anteriormente como pré-condição
  declarada de QA. Testa o portão da Rota 5 sem vitória e, em seguida,
  com vitória mas sem a escolha. Somente após a segunda negativa
  replica a escolha de parceiro já comprovada no ensaio de Sycamore.
  Não marca nova batalha ou vitória ocorrida neste cenário.
- Passa a pé pelo parque e encosta da Rota 5, segue a Camphrier e fala
  com o guia. Chega à bifurcação leste, interage com a placa e confirma
  que a ponte oeste é uma parede física real, sem mapa de destino.
  Tenta Rota 6 antes de falar com o guardião e deve receber a negativa.
- Entra no Castelo Shabboneau, fala com o guardião original, confirma
  que seu diálogo registra o requisito narrativo do desvio para o
  palácio, sem receber uma Flauta Poké. Retorna pela rota real a Lumiose
  depois de **226 passos** planejados e **8 transferências**. As negativas
  e a batida não contam como transferências.
- Os 20 mapas são a estrutura descartável; o trajeto exercita apenas
  cinco (Lumiose Sul, R05, Camphrier, Castelo e acesso leste da R07).
  Valida apenas o predicado posterior de R06 após o guardião, não
  sua travessia nem Parfum, Furfrou, Snorlax ou o oeste da Rota 7.

O marcador esperado no motor é
`KALOS_R05_CAMPHRIER_NATIVE_OK:8_TRANSFERS_3_DENIALS_CASTLE_AND_BRIDGE`.
O teste estrutural com os doadores autênticos já confirma o roteiro;
só o novo workflow pode atestar a execução no Game.exe. Nada é
publicado, entregue ao usuário ou apontado por MapIDs definitivos.
