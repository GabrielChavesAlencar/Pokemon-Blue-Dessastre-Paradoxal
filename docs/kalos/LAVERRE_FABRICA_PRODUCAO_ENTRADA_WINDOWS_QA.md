# Laverre: entrada original na produção da Fábrica de Poké Bolas (QA Windows)

O teste descartável monta o pátio e a sala de produção de
`kalos_ball_factory.py` (`fb3599324b6c078a03914bc734eb5674f9564584`) e
`KalosBallFactory.rb` (`c1641c09bb2da88525a5c8dc8444f4ff013460fd`).
Parte da posição do [pátio comprovado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46829609165).
Não repete o duelo de Valerie nem nenhuma etapa anterior.

A porta original 1, em `(14,9)`, deve recusar mesmo com a vitória de
Valerie e a Insígnia Fada já recuperadas quando falta a marca de
prontidão local. A sonda recoloca apenas essa marca descartável,
sem gravar nenhum resultado, e atravessa a mesma porta. Na produção,
o painel original 3405 deve informar **0/4** recrutas e que o escritório
continua tomado. Ninguém é enfrentado e a porta do escritório não é
montada. Volta a pé pela porta original 2 e não muda o progresso,
a bolsa, o dinheiro ou as insígnias. Sem cientistas, presentes ou publicação.

Marcador:
`KALOS_WINDOWS_LAVERRE_FACTORY_FLOOR_NATIVE_OK:UNREADY_DENIED_FAIRY_RECEIPT_REAL_FLOOR_ZERO_OF_FOUR_RETURN`.
