# Kalos e Johto: identidade dos mapas em Windows e Android

O módulo `scripts/regions/kalos_johto_production_maps.py` conecta os planos de
fonte das duas regiões sem transformar a prévia privada de Johto em uma
instalação de produção. Não distribui conteúdo, não aloca MapIDs, não altera
o índice original e não grava saves.

1. A instalação de cada plataforma fornece o `MapInfos.rxdata` exato e o
   inventário de nomes físicos em `Data`. A exportação aprovada do
   [registro central](MAPIDS_REGISTRO_CENTRAL.md) identifica cada mapa por um
   símbolo estável e um ID físico; é distinta de uma lista de candidatos.
   Somente Johto pode associar opcionalmente um ID legado de prévia.
2. `Claim.from_registry` lê a exportação da região. Sua revisão de fonte
   é um SHA de commit. Kalos pode produzir o formato de entrada do
   corredor inicial com `kalos_opening_reservations`; Johto pode obter
   uma tabela de migração com `legacy_remap`, **somente** após verificar
   o símbolo de cada mapa no recibo da prévia. Um número de save ou nome
   de arquivo, sozinho, não é prova de que pertence a Johto.
3. `compose` recebe as adições na ordem efetiva do instalador. Cada uma
   usa o hash do índice que a anterior produziu. O código preserva as
   entradas já existentes, rejeita colisões físicas ou indexadas e
   bloqueia sempre 609–621 como destino novo. Cada adição precisa conter
   os bytes nativos correspondentes aos próprios IDs.
4. `publication_bindings` exige as mesmas regiões, revisão de fonte, IDs
   e pontos de início no Windows e no pacote Android pela fonte. Os
   hashes de base de Windows e Android podem diferir.

O recibo de composição não verifica passabilidade ou referências de
evento, não confirma resultado no motor e não sinaliza prontidão. O
montador, o leitor da seleção regional e o atualizador ainda precisam
consumir o recibo. Uma integração futura deve ligar transferências,
metadados, inícios e migração dos saves aos mesmos símbolos, sem afetar
os leitores da prévia legada. Não reutilizar mapa, tileset ou áudio de
terceiros sem os direitos requeridos.
