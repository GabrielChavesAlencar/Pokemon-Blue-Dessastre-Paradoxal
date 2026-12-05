# K06 · Prova de fonte do rival na Torre Mestra

O [gerador da Torre](../../scripts/regions/kalos_shalour_tower.py) já coloca o rival no evento **1602 (11,12)** no [térreo 5152](../../qa/kalos_campaign/k06_tower_mapid_slice.json). A batalha só começa pelo evento e página correspondentes. Mudança de contexto durante a conversa ou após o combate não registra vitória do rival. Erro durante batalha desfaz somente as regras ainda pertencentes àquela tentativa, mantendo as de outro evento.

A regressão mantém oito variantes de rival, a equipe visitante, os quatro patinadores, RUMBLE local e TM98. Como sempre neste CI leve, posição, ações de UI e resultado de batalha são modelados; a prova do percurso e das batalhas no mesmo runtime ainda exige Windows. Nenhuma nova reserva, mapa ou publicação.
