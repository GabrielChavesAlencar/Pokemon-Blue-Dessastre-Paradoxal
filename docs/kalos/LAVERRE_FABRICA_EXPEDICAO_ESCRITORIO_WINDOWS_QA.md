# Kalos · Expedição e porta do escritório (QA Windows isolado)

Base `b722a8b8012ca63ed171f70c8924b1c97e27d557`. O perfil descartável restaura somente os recibos comprovados de [Doca](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46833821153), [Esteira e Embalagem](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46835375359), e do trajeto anterior. Não repete nem paga esses combates.

No salão da produção, o painel original informa 3/4, e pisar no portal do escritório a (15,0) produz a recusa original sem mudar de mapa. A interação da Expedição (#3404) executa o combate original com Swalot nível 37. O Game.exe deve registrar um nocaute, ₽1.480 uma vez e apenas o recibo do quarto recruta. Repetir a interação não combate nem paga de novo. O painel então confirma que a produção está livre dos recrutas; a mesma porta do escritório abre e permite entrar em (12,13) antes de voltar fisicamente à produção e ao pátio. Três mapas, 110 passos secos e quatro transferências.

Somente a Expedição é montada como equipe de batalha. Não há conversa com administrador, cientistas ou presidência, nem restauração, publicações, saves reais ou alteração de autoria. O Mewtwo nível 100 do perfil de QA não mede balanceamento.

Marcador esperado: `KALOS_WINDOWS_LAVERRE_FACTORY_DISPATCH_NATIVE_OK:THREE_RECEIPTS_COLD_OFFICE_DENIED_REAL_EXPEDICAO_SWALOT_KO_1480_ONCE_4_OF_4_PHYSICAL_OFFICE_RETURN`.
