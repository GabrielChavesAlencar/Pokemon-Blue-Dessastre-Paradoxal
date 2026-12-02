# Kalos · Médium e Gengarita de Laverre (QA Windows isolado)

Base `d7d5ee28e5049635f57972ee55acdf6909273a0a`. Este trecho usa a praça sul e o bairro originais (74 passos secos, duas transferências), sem clube, ginásio, fábrica ou rotas futuras. A interação original #3201 está em (10,9).

Sem Pokédex, o médium não entrega nada. Com Pokédex e sem Gastly, Haunter ou Gengar vistos, deve dar a recusa original. Depois, o perfil descartável chama o mesmo `Player::Pokedex#register` que o motor usa para marcar um Haunter visto. É uma condição de teste, não um encontro selvagem comprovado nem uma captura. A equipe continua igual e nenhum dos três fantasmas consta como possuído.

A mesma interação deve chamar o receptor de itens original, colocar exatamente uma `GENGARITE` na mochila e gravar só `laverre_gengarite_received`. Repetir não deve entregar item. As demais quantidades, dinheiro, equipe e medalhas não mudam, e o trajeto volta fisicamente à praça. O registro compilado nativo está no blob `a95f40c9ae7e7b6616d2b2de181946a4f46fa42c`, bolso 6 e marca `MegaStone`. Não testa Mega Evolução, publicação ou save real.

Marcador esperado: `KALOS_WINDOWS_LAVERRE_GENGARITE_NATIVE_OK:NO_DEX_NO_GHOST_DENIED_NATIVE_SEEN_ONLY_HAUNTER_STOCK_GENGARITE_ONCE_RETURN`.
