# A04g: prova Windows do terreno de Mesagoza (estacionada)

O [workflow](../../qa/mapid_lab/paldea_mesagoza_native_workflow_draft.yml)
fica fora de `.github/workflows` até a liberação do slot Windows.
O mapa é o [mesmo recorte A04e](A04E_MESAGOZA_PORTOES_E_ACADEMIA_FECHADOS.md)
de Mesagoza, ID 8002, sem mudar cenários ou serviços. A prova monta
somente a cidade, em uma cópia descartável. Nenhuma província, rota,
academia interna ou save do jogador está presente.

O roteiro da paleta original Kanto parte de (26,42), recusa o portão
sul, passa pela praça e pelos passeios laterais, recusa os portões
oeste e leste, sobe a escadaria inteira e recusa a porta da academia.
Desce a escadaria e volta ao piso inicial. Cada passo tem posição
esperada, usa colisão e passos comuns do motor e não pode acionar
evento. Total previsto: **172 passos**, **4 caps fechados**, subida e
descida da mesma escada, nenhum teleporte ou serviço. Não existe
batalha com Nemona neste recorte.

Os 385 mapas anteriores são compilados antes da montagem. Depois,
as impressões digitais verificam a base (mapas, índice, grafo e
paleta), o mapa acrescentado e a ausência de saves. A prova
estática com o arquivo oficial FRLG confirmou os mesmos índices de
itinerário e colisão na paleta original e no slot 26 simulado:
`9b8dbac04c48515f66192c96a2e981a933f2c3e72a023ecba43741f04ee6b829`.
Esta rodada não foi disparada e o marco A04 continua aberto.
