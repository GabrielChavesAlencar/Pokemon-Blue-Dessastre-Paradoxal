# Galar B01c | prova nativa estacionada de Wedgehurst ↔ hall

**Não executada.** A sonda fica desativada até a prova nativa do par Rota 1 ↔ Wedgehurst passar e o coordenador liberar o único slot. O resultado de [portas de fonte](../WEDGEHURST_ESTACAO_PORTAS_B01C.md) não é um passe no motor.

## Gatilhos obrigatórios

1. Conferir rodada nativa bem-sucedida do par 2 no repositório, workflow, branch e SHA especificados. Preencher `GALAR_PAIR2_RUN_ID` e `GALAR_PAIR2_SHA` no rascunho só com valores verificados. O workflow futuro recusará continuar sem o recibo nativo específico e o grafo restaurado.
2. A partir do commit estacionado, criar apenas a branch isolada `qa/mapid-galar-campaign-b01c-wedgehurst-hall-native` e copiar `docs/galar/qa/B01C_WEDGEHURST_HALL_WINDOWS_DRAFT.yml` para `.github/workflows/mapid-lab-galar-wedgehurst-hall-native.yml` naquela revisão. O arquivo fora de `.github/workflows` nunca dispara Windows.
3. A execução usa Kanto pré-compilado e perfil vazio. Monta apenas Wedgehurst (7001) e hall (7023), com atlas Kanto autenticados; Postwick, seu inicial, Rota 1, Rota 2 e laboratório ficam **fora do sandbox Galar**. A cena inicial posiciona o observador em (11,12) e depois usa movimento e ação nativos. Não há novo NPC, sprite, comportamento global ou alteração de paleta.

## Critério

Somente as duas ações locais invisíveis de porta devem acionar o comando 201 no teste: `7001,11,12 → 7023,13,16 → 7001,11,12`. A pé, as duas soleiras permanecem bloqueadas: o botão que é testado seleciona o evento nativo verificado, não se altera a colisão. A rotina espera **98 passos, duas ações de porta, seis bloqueios físicos e quatro recusas de ação** no balcão de bilheteria, loja, catraca e saída norte. Nenhum embarque, encontro, loja ou gatilho de história pode funcionar.

O observador restaura os dois arquivos do mapa byte a byte; o host verifica grafo, dados, ativos e os 385 mapas da base. Somente recibo é anexado, zero saves. Uma rodada verde seria evidência do par em laboratório, não campanha, estacionamento em rota do jogo público, transporte, edição de PC ou publicação. Se a interação não funcionar com as duas geometrias fechadas, diagnosticar o ponto antes de rever a porta; não contornar com warp automático ou abrir estação/serviços.
