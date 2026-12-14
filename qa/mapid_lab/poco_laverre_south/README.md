# POCO: Laverre - ligação sul com a Rota 14 (somente diagnóstico)

A origem deste preparo é o espelho Android do POCO: `android/poco-verified-20261213` em
`c79c5bc7e7a964732e0fef6c83f07b2d602c348f`. O tar é um delta, **não** a instalação
completa. Ele não traz `Data/Map5074.rxdata`, `Data/Map5076.rxdata` ou
`Data/Map5123.rxdata`. A presença dos IDs no índice não comprova geometria ou
eventos do aparelho. Nenhum mapa, save ou instalador é alterado nesta etapa.

## Fonte nativa assinada

| Origem | Gatilho / quadrado de aproximação | Destino / chegada |
| --- | --- | --- |
| 5074 Praça da Árvore | 17,24 / 17,23 | 5076 / 12,1 |
| 5076 Entrada Sul, norte | 12,0 / 12,1 | 5074 / 17,23 |
| 5076 Entrada Sul, sul | 12,17 / 12,16 | 5123 / 17,1 |
| 5123 Rota 14, norte | 17,0 / 17,1 | 5076 / 12,16 |

Fonte: `20205a1ef79766b783b72add9989741ad46c3888`,
`docs/kalos/ROTA14_PRACA_SUL_LAVERRE_WINDOWS_QA.md` e
`docs/kalos/LAVERRE_CENTRO_POKEMON_WINDOWS_QA.md`. A travessia Windows
descartável da praça sul passou no run `46814769024` nos dois sentidos.
O par Rota 14 ↔ Entrada Sul não exige rival, Trevor, Surf, batalha ou serviço.
A verificação de progresso do portão Lumiose Norte → Rota 14 é separada. A porta
da clínica de 5074 para 5032 também é separada. Não mudar nenhuma delas.

A arte aprovada V2 da Entrada Sul tem 64×30 e contatos diferentes da planta
nativa assinada de 25×18. A arte aprovada da Rota 14 também tem outra escala.
Não transportar coordenadas entre versões ou redimensionar o mapa do usuário.

## Pré-checagem na janela do cabo

Copiar exclusivamente os cinco arquivos Data aceitos pelo verificador para uma
pasta QA; não copiar ou abrir o File B para esta análise. Rodar no checkout:

    python qa/mapid_lab/poco_laverre_south/audit_native.py <pasta-qa/Data>

O relatório contém hashes, dimensões, camadas dos pisos e páginas/transferências
dos quatro contatos assinados. Código 2 pede um arquivo válido; código 1 exige
investigar a revisão e a passagem real, sem sobrescrever. Código 0 confirma só
os eventos estáticos, **não** a colisão efetiva, bloqueios do estado do jogador
ou a travessia no JoiPlay.

Na cópia descartável, caminhar ida/volta 5074 ↔ 5076 ↔ 5123 sem Surf e verificar
o Centro separadamente. Se falhar, registrar qual transição, a posição, a
mensagem e o evento do mapa. Consertar apenas o gatilho/piso identificado,
mantendo controles de Lumiose, portas do Centro, escala e demais eventos.
