# Galar B01c | portas propostas de Wedgehurst ↔ estação

Terceiro par da abertura, **somente contrato de fonte**, independente da prova Rota 1 ↔ Wedgehurst ainda pendente. As duas aproximações abaixo vêm dos croquis autorais já conferidos fisicamente no [Game.exe](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47310352585). Essa prova confirmou a fachada e a saída do hall **fechadas**. O [roteiro da estação](WEDGEHURST_ESTACAO_B01B.md) registra as fontes de Sword/Shield e a distinção entre hall e embarque. Coordenadas pertencem à adaptação 2D de Kanto, não ao jogo de Switch.

| Direção proposta | Aproximação a pé, olhando para | Destino autorizado do descritor |
|---|---|---|
| Wedgehurst (7001) → hall (7023) | (11,12), norte para (11,11) | (13,16) dentro do hall, olhando para norte |
| Hall (7023) → Wedgehurst (7001) | (13,16), sul para (13,17) | (11,12) do lado de fora, olhando para sul |

A futura prova poderá usar um evento de botão de ação em cada lado, **sem mudar o piso ou exigir atravessar o tile vedado**. O identificador local proposto (1) é só por mapa; sem criar ou reservar ID de mapa. O contrato limita o conteúdo a um comando nativo de transferência 201 com destino direto, seguido do fim. Os descritores estão explicitamente desativados: não se cria, compila ou grava evento, mapa, índice ou grafo. Não existe NPC de embarque, venda, viagem regional, script ou autogatilho. Não promover o par com base na aceitação desta fonte.

O teste estrutural valida os identificadores 7001/7023 e as duas coordenadas com os croquis, confirma os quatro MapIDs históricos e a leitura das duas matrizes seladas. Recusa destino/posição incorretos, código extra, gatilho por toque, ID em colisão, troca da porta pela catraca e qualquer ativação da estação ou trem. Também preserva outros nove limites, incluindo as catracas, os balcões e as saídas de Rota 1/Rota 2/Weald. O futuro B02 programa trem e volta em fase própria, não nesta porta.

Próxima prova, se autorizada e com slot isolado: montar somente as duas geometrias verificadas, criar um evento local por lado na cópia de QA e testar o botão nativo diante das portas, retorno à marca exterior, recusa de caminhar através da porta fechada, nenhuma ação extra nas catracas e zero saves. A checagem de regressão confirma grafo, rotas e mapas alheios byte a byte. Toda a montagem fica fora do produto.
