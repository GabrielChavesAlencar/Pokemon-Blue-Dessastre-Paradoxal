# Trilha de Paldea / Kitakami / Blueberry (código de QA)

A [coleção oficial no Nintendo Music](https://share.music.nintendo.com/en-US/US/officialPlaylists/71ae660c-9314-4273-b74e-eea8f5b8cbfb) identifica o repertório de Scarlet/Violet. Os IDs de referência deste seletor acompanham o índice da [edição Super Music Collection](https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9mon_Scarlet_%26_Pok%C3%A9mon_Violet_and_Expansion_Pass%3A_Super_Music_Collection) (disco e faixa) e da [catalogação SV](https://www.enls.eu/prelooped/album/?game=SV), não IDs internos do motor. Nenhum áudio foi anexado ou instalado por este código.

- **Abertura:** casa SV003, Cabo Poco SV004, Poco Path SV009, Província Sul SV020, Los Platos SV026, Mesagoza SV028, Academia SV032. Dormitório SV035 e gruta guiada SV015/016 só por cena; o encontro comum não recebe a faixa da cena.
- **Campanha:** temas regionais por MapID; lutas com líderes, Titãs, Equipe Star, Elite, Geeta, Nemona, Clavell e Penny por evento proprietário. Os guardas e chefes da Star usam faixas diferentes.
- **Área Zero:** parada exterior, descida, IA e Protocolo de Proteção são papéis separados. SV422 só depois do retorno.
- **DLCs:** repertórios distintos para Kitakami e cada bioma comprovado do Terário, com temas próprios para o Clube da Liga e seus desafios quando o evento específico puder comprová-los. Cues incertos continuam em aberto; isso não prova som em todos os mapas.

Antes de ativar, converta apenas os arquivos de áudio locais autorizados para OGG, confira seus hashes e capte 100% das transições críticas em Windows e JoiPlay. A verificação precisa confirmar: duas regiões sem vazamento de tema, derrota/repetição e retorno à faixa do mapa, batalha comum versus batalha de história, e silêncio explícito preservado. Áudio faltante deve ser relatado antes de promoção, não trocado silenciosamente por trilha de outra região.

`paldea_cue_policy.rb` é um seletor puro, não injeta hooks, nem acessa saves. A trilha final de todas as áreas permanece pendente de ativos/instalação e de teste de playback.