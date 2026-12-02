# Kalos · Nash e Anina na Rota 14 (QA Windows isolado)

Base `f798fb78387087aad74793d62758f257ebcd9b0d`. Perfil descartável carrega apenas os pré-requisitos já verificados de energia e Clemont. Não restaura revanche, vitória dos dois treinadores, recepção de item, Pokédex de Montanha ou nenhuma etapa da fábrica.

No mapa original da Rota 14, dois encontros opcionais usam os eventos autorais #3102 e #3103. Nash deve carregar Goomy macho nível 38, conceder um nocaute e pagar ₽3.040 uma vez. Anina deve carregar Litwick e Haunter fêmeas nível 34, registrar dois nocautes e pagar ₽1.088 uma vez. Repetir cada evento não inicia batalha e não paga. A sonda volta fisicamente à posição inicial sem montar as saídas, em 46 passos secos, preservando os 124 tiles de poças. Mewtwo do perfil de QA serve para exercer as batalhas, não medir dificuldade. Não inclui o TM06.

Trevor permanece separado: a autoria exige um espaço próprio da Pokédex de Montanha, por nome e ordem completa das 151 espécies, marcado como obtido e desbloqueado. Em Decades fixado tem apenas a lista genérica de Kalos no índice 29, além das outras listas e Nacional. Não se pode equivaler as duas, liberar Nacional ou inventar a entrega só para avançar o teste. Sem edição de código compartilhado, publicação ou save real.

Marcador esperado: `KALOS_WINDOWS_R14_TRAINERS_NATIVE_OK:AUTHORED_NASH_AND_ANINA_THREE_REAL_KOS_4128_UNIQUE_PAYOUTS_DRY_RETURN`.
