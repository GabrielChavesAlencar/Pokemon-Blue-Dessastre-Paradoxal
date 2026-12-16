# HS38 — Triagem de MapIDs de quatro dígitos em Hisui

A triagem nova lê índices e mapas físicos até 9999, inclusive referências de portas, eventos comuns, mapa inicial, metadados, tabelas de encontros e conexões em arquivos compilados e PBS. Para se proteger de falsa ausência, acusa nomes de mapas não canônicos e recusa inventário quando os arquivos físicos e o índice divergem. O resultado registra IDs observados e pontos que ainda precisam de revisão, não diz quais IDs estão livres.

A saída é explicitamente parcial. Scripts, destinos calculados, teste de reabertura com save sintético e reservas de PRs ainda exigem evidência independente. Esta triagem não substitui o selo do censo de [HS37](HS37_FONTE_E_CENSO_WINDOWS.md) nem a reserva central do PR #504. O código fica isolado em Hisui: não muda o scanner de Johto, outras regiões, instalador ou main.

Nenhum censo da nova cópia foi executado, nenhum ID foi atribuído e nenhum mapa foi instalado. Nenhum teste rodou.
