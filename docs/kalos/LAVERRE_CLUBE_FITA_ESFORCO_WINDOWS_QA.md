# Kalos · Clube Pokémon de Laverre (QA Windows isolado)

Base `bf20637b1901e5b69e1adae0ca6295183e8cd544`. Esta fase usa a praça e o bairro originais comprovados na [entrada de Laverre](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46814769024), sem carregar a fábrica, cientistas, ginásio ou Rotas 15/16.

A porta oeste do bairro (#2, 7,7) leva ao Clube (7,9). O evento original #3201, em (7,4), deve recusar 509, 510 e 511 pontos de esforço no primeiro Pokémon, conceder uma única Fita de Esforço nativa aos 512 e recusar repetição. O plugin original Level Based Mixed EV System and Allocator redefine os limites base (510/252) para 512 no total e 256 por atributo. O perfil descartável configura os pontos só para testar o limite; não simula treinamento ou vitórias. O segundo Pokémon e a mochila ficam intactos, sem dinheiro, progressão ou medalhas novos. Sai pela porta original e retorna fisicamente à praça: 92 passos secos e quatro transferências.

O catálogo compilado de fitas do Decades Windows deve corresponder ao blob `3b91dedc0fa7cfd2a283d1ae8b4ff70e896f6792` e conter `EFFORT`; nenhuma fita ou arte é criada ou substituída. Sem publicação ou save real.

Marcador esperado: `KALOS_WINDOWS_LAVERRE_FAN_CLUB_NATIVE_OK:PHYSICAL_FAN_CLUB_509_510_511_REFUSED_512_NATIVE_EFFORT_ONCE_RETURN`.

A primeira [execução nativa](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46846941902) compôs os mapas e parou na checagem prévia por esperar os limites do Essentials base. Este ajuste muda só o teste: mantém fraco e forte ao redor do limite real, sem mudar o motor ou a autoria. O perfil anônimo põe os EV em HP, Defesa e Velocidade para que o espelhamento nativo de Ataque/Ataque Especial não altere o total.
