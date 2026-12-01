# Entrada de Santalune e Ginásio de Viola (QA Windows isolado)

A prova começa em Rota 3 (12,1), o mesmo ponto alcançado na prova
Rota 2 ↔ Floresta ↔ Rota 3. Nesta cópia independente, a saída norte de
R3 leva à cidade. O passeio usa o [layout autoral](../../scripts/regions/kalos_opening_terrain.py):
R3 25×20, Santalune 33×24 e Ginásio 23×20, com doadores oficiais Kanto
role 5 (externo) e 7 (interior). A área interna pode ser acessada sem
ganhar uma insígnia, conforme as portas do construtor. Não foram criadas
condições novas nem retiradas as do projeto.

Depois da posição inicial, o movimento deve fazer quatro transferências
nativas com direção prevista e 120 passos contínuos até o jardim de
Santalune, as duas fronteiras, a entrada do Ginásio e (11,3), perto do palco.
Depois retorna à mesma posição na R3, sem teleporte ou configuração manual
intermediária. As rochas para R04 e R22 são reais no mapa; a prova tenta
atravessá-las e exige que o personagem permaneça parado.

O Centro e a Floresta não estão conectados nesta cópia. Não comprova lutas,
treinadores, vitória de Viola, Insígnia Bug ou abertura pós-Viola. Não permite
começar Kalos, não toca saves e não publica. Os mesmos slots 297–299 são
confirmados como vazios na base original e só entram em outra cópia privada.
Usa a compilação Windows já preparada pelo workflow com as seis provas anteriores.

Aceite: `KALOS_R03_SANTALUNE_GYM_NATIVE_OK:3_MAPS_4_TRANSFERS_120_STEPS_2_CLOSED`.
A estrutura Marshal e o caminho passaram no teste local com doadores oficiais;
a confirmação do motor depende do Game.exe hospedado.
