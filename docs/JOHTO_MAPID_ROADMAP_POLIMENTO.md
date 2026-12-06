# Johto MapID: polimento dos mapas

**Problema relatado:** o acabamento visual deixa a desejar em grande parte de Johto, principalmente nos interiores. A aprovação de terreno ou de um ID no registro não significa que o mapa tenha passado pela revisão visual.

## Ordem de trabalho

| Lote | Escopo | Critério para fechar |
| --- | --- | --- |
| JV01 · Abertura | New Bark **1002** e laboratório Elm **1074** da receita Windows; quarto, escada e casa só após localizar suas identidades nessa mesma receita | Quarto com mobiliário e saída legível, laboratório distinto de casa genérica, rota contínua até Elm; entrada, saída, gatilhos e inicial preservados. |
| JV02 · Primeiros serviços | Cherrygrove **1003** e Violet **1004**; Centro Pokémon, loja, ginásio e Sprout Tower após inventário do perfil instalado | Balcões, PC, porta, escada e corredor visíveis, sem áreas inacessíveis; cura, compras e eventos existentes continuam funcionando. |
| JV03 · Cidades e centros da história | Goldenrod **1000**, Azalea **1005**, Ecruteak **1006**, Olivine **1007**; priorizar Rádio, ginásios, teatro e farol | Cada prédio relevante é reconhecível, as mudanças de piso e entradas ficam legíveis e os percursos existentes são preservados. |
| JV04 · Rotas e masmorras | Rota 34 **1001**, Ilex Forest **1011**, Slowpoke Well **1012–1013**; depois rotas e cavernas restantes com identidade confirmada | Passagens e limites legíveis, sem obstáculos nos caminhos existentes. Água, escadas, eventos, transições e habilitação por HM continuam regidos pelo mapa original. |
| JV05 · Revisão geral | Somente mapas instalados e com função para o jogador | Revisar o catálogo para detectar mapas sem comparação visual ou sem evidência, sem contar mapas que só têm um ID reservado. |

A referência **1074** é do laboratório na receita MapID Windows; a atualização do registro central está no [PR #500](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/pull/500). Não usar 674–699, que são IDs do perfil anterior, como IDs para a edição MapID. Não reservar, desenhar ou construir casas sem função de história, serviço ou interação relevante. Quando a função de um interior não estiver confirmada, mantenha-o fora do lote.

## Método por mapa

1. Capturar antes foto, mapa/tileset, SHA, pontos de entrada, transferências, NPCs, demais eventos, móveis com interação e passabilidade. Cada imagem externa é referência; nenhuma autorização de uso de arte é inferida.
2. Revisar piso, paredes, luz, mobília e silhueta de entrada, com arte própria ou com fonte de uso comprovado. Evitar decoração que pareça interativa sem ser, cópia de interiores e salas vazias desproporcionais.
3. Comparar antes/depois de camadas e tilesets e preservar ID, hierarquia, dimensões, eventos, BGM/metadata e conexões em lotes estritamente visuais. Quaisquer mudanças deliberadas de colisão ou percurso são propostas separadas, com registro.
4. Validar estruturalmente no GitHub antes de abrir no motor. No teste visual, usar cópia e save descartáveis, testar ingresso/saída, interações e colisão e guardar imagens lado a lado. Não abrir validação no PC pessoal por causa deste documento.

## Medição palpável

Contar **revisão visual programada** e **revisão visual aceita no motor** como barras separadas, cada uma com números absolutos. Fixar o denominador por lote depois que o inventário confirmar a identidade dos interiores e registrar toda mudança no escopo. A revisão visual não aumenta a barra de mapas jogáveis se o mapa já era jogável. Este planejamento não altera nenhum mapa nem aumenta percentuais.

## JV01: pontos protegidos já identificados

Os pontos abaixo vêm do [teste do início físico de Johto da receita Windows](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/424a6226e14617e2dd89a07e9b03bf44ef75b9bf/qa/mapid_lab/johto_physical_start_native.rb). São os pontos do perfil MapID, não os da prévia 600–699.

| Mapa | Coordenadas (x,y) a preservar |
| --- | --- |
| 1002 · New Bark | (13,34) início; (5,21) porta de Elm; (5,22) retorno e ponto usado no save do teste. |
| 1074 · Laboratório Elm | (10,11) chegada; (10,4) Elm; (7,7) escolha de Chikorita; (9,12) saída. As demais Pokébolas permanecem protegidas pelo inventário de eventos do próprio mapa. |

Para o lote cosmético, o [comparador sem execução do jogo](../qa/mapid_lab/johto_visual_only_contract.py) pode receber essas posições em `--protect X Y` e protege automaticamente os tiles de todos os eventos. Ele recusa diferença de ID, estrutura, eventos e metadados. Antes de editar, ainda é necessário comparar os arquivos do perfil exato e mapear os caminhos livres entre os pontos. O quarto e a escada continuam fora deste inventário enquanto os IDs não forem confirmados. Nenhum mapa foi alterado por esta etapa.
