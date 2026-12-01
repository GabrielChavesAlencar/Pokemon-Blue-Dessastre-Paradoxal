# Coumarine: Estação Alta ⇄ Bairro Alto no Windows original

QA descartável com a fonte Windows de Pokémon Decades fixada. Retoma **dentro** da Estação Alta, em (8,5), após a prova separada do monotrilho. Com os dois mapas originais de autoria do projeto e as paletas aprovadas, percorre 36 passos nativos e duas portas de contato de ida/volta. O par de portas é diretamente disponível no mapa original e não exige marcador do monotrilho: não inventamos um bloqueio.

Aciona a placa física #2001 no Bairro Alto primeiro sem registro local (silêncio) e outra vez restaurando só marcos comprovados antes (Viola, Sycamore, Rota 7, Glittering, Grant e Geosenge). O autor do evento deve então dar a indicação exata do Centro a leste e do retorno à estação a oeste, uma vez. O teste captura só a mensagem na fronteira da UI. Ações, caminhada, intérprete e transferências são nativos. A história, bolsa e equipe permanecem iguais antes/depois de cada ação; a única mudança intencional é restaurar aquele registro de QA.

Recibo esperado: `KALOS_WINDOWS_COUMARINE_HILL_NATIVE_OK:UPPER_DOORS_HILL_SIGN_RECORD_ROUNDTRIP`.

Não inclui entrada no Centro, Fly, ginásio ou Rota 12. Não cria marcador de prontidão, usa IDs temporários só na instalação descartável do runner e não publica.
