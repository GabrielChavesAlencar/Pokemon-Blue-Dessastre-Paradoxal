# Paldea (QA) — Liga, travessia oeste e registro de Geeta

Este handoff descreve fonte e compilação estática. Não houve gameplay no Windows/Android, publicação no instalador, alteração do celular nem progresso artificial de campanha.

## Liga e sobreposição em Mesagoza

A arena interna usa o centro da faixa desenhada do piso, não a parede. O compilador isolado confirma os oito ginásios, entrada pela praça de Mesagoza, entrevista, quatro integrantes da Elite, Geeta e o duelo final com Nemona: 15 eventos físicos e 165 quadrados de colisão (76 em Mesagoza e 89 na Liga). A cadeia de testes [49623993701](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49623993701) também compilou a travessia oeste.

O [artefato exato](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49621624495/artifacts/16918692016) contém `Map8002.rxdata`, `Map8033.rxdata`, recibo e `SHA256SUMS`. O Map8002 arquivado acrescenta IDs 15 e 16, em (12,0) e (50,51). São IDs do candidato, não chaves rígidas da lógica. Ao juntar Starfall e Área Zero, usar nova alocação de IDs se necessário, manter a identidade e coordenadas de cada evento e os quadrados autorizados. Nunca sobrepor Map8002 com a cópia inteira de uma frente.

## Travessia Oeste

- Ramo jogável em fonte QA: Cortondo ↔ Província Oeste 1 ↔ Cascarrafa ↔ Deserto Asado ↔ Porto Marinada. As quatro transferências existentes de Cascarrafa/Asado/Porto e o roteiro de Kofu são preservados.
- Cortondo e Província Oeste 1 ganharam uma dupla de transferências por ação, guardadas pela abertura da Caça ao Tesouro; a aproximação foi certificada em 97 quadrados adicionados nos dois mapas.
- O desenho aprovado não continha a ponte pequena usada no caminho original. Adicionamos camada reversível e visível, com peças originais do primeiro plano da ponte da Rota 120 de Hoenn, giradas para encaixar nas duas margens. Nenhum PNG aprovado mudou. Com a ponte, há 116 passos de testemunha entre a entrada de Cortondo e o término norte de Oeste 1, 61 quadrados a mais, e apenas um quadrado sobre água liberado: o próprio tablado. Indicar o tablado (66,40) como livre de encontros no futuro integrador de habitats. A câmara de Titã empacotada no mesmo mapa continua separada.
- A saída nordeste de Oeste 1 e a saída sudeste de Cascarrafa ganharam mais duas transferências por ação e 54 quadrados de caminho de entrada na cidade. A passagem atravessa a rampa pavimentada e preserva os andares e a arena isolada do ginásio. O acesso para Medali e a travessia da Caverna de Alfornada não pertencem a esta entrega.

## Chave de vitória da Liga

`PaldeaLeagueVictory.league_clear?(world)` é uma consulta somente de leitura para futuras integrações pós-Liga. O código grava `paldea.story.victory.geeta_clear.v1=true` na mesma transação da vitória verdadeira sobre Geeta, antes da revanche de Nemona. A compatibilidade com saves legados reconhece apenas a etapa posterior a Geeta acompanhada dos cinco recibos booleanos exatos das quatro vitórias da Elite e da vitória de Geeta, sem alterar o save. A chave `paldea.story.victory.nemona_final.v1` continua independente para a sequência que depende da conclusão da Rota da Vitória.
