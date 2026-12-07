# A07e · Praça leste de Artazon, sem saída nova

O recorte é uma autoria em 2D **dentro de Artazon**, não a estrada observada da
cidade até a Área Leste 1. Seguem válidos o [recorte exterior A07a](A07A_ARTAZON_EXTERIOR_FECHADO.md)
e sua auditoria de referências da cidade, e o [inventário A07b](A07B_PROVINCIA_LESTE_1_SOMENTE_REFERENCIA.md),
que distingue o Centro leste de Artazon do Centro mais ao norte, na Área 1. Não copie
geometria, sprites ou capturas dessas referências.

A praça ganha 20 tiles de pavimento e três bordas de canteiro da **paleta Kanto
Outside autenticada em A07a**. O Centro mantém a sua fachada e o jogador tem um
trajeto seco de cinco passos, nos dois sentidos, no próprio recorte. São mantidos
o Centro oeste, a quadra, o moinho, o ginásio, o jardim e sua entrada única.
O perímetro, inclusive a barreira oeste, fica idêntico. Não escolhe coordenadas
para uma ligação ao mapa 8021 e não abre a costa nem a estrada de Schedar.

O teste revalida as reservas e a geometria A07d, verifica os três planos após
serialização em memória e recusa mudanças no Centro, nos tiles revisados,
nos canteiros e nas bordas. Sem nova alocação, escrita de MapInfos, instalação,
NPC, evento ou transferência. A praça melhora o candidato 8004 já contabilizado,
não é um MAP ID novo nem um aceite de campanha.
