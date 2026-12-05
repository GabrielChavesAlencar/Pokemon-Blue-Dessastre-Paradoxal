# Striaton: planta autoral do ginásio, ainda sem mapa

Rascunho funcional de 23 × 31 células: entrada ao sul, guia no saguão, duas salas de teste e espaço da batalha ao norte. O desenho é original para o projeto. Não se afirma que essas são as dimensões, posições ou artes do interior de Black/White. A ideia de responder com vantagem de tipo e o vínculo com o primeiro ginásio já constam das referências de BW1 registradas em [UN03](UN03_FONTES_E_BLOQUEIOS.md).

| Ponto na planta | Célula | Papel no ensaio |
|---|---|---|
| Entrada e retorno | (11,29) | Deve permanecer acessível; sem transferências nesta etapa. |
| Guia | (6,26) | Posição sugerida para explicar a regra, sem criar NPC ou casa. |
| Primeira cortina | (11,18) | Símbolo fogo; placa de água abre só esta passagem. |
| Segunda cortina | (11,9) | Símbolo água; placa de grama abre passagem ao líder. |
| Ponto da batalha futura | (11,5) | Alcançável só depois das duas respostas. |

As placas ficam nas colunas 6, 11 e 16, nas linhas 22 e 13. Resposta errada não avança; não se aciona a segunda sala a distância; voltar pela entrada não exige resolver nada de novo. Seleção de líder, equipes, batalha, medalha, esmeralda, Fennel e Cut continuam nos seus contratos separados. O ensaio não atribui MapID, não monta evento, não toca na Rota 2 e não representa aceitação ou campanha jogável. **4067 permanece só referência**, assim como 4066 e 4018. A próxima prova de geometria, quando elegível, deve escolher uma paleta de interior de uso comprovado e validar as duas direções sem abrir acesso da campanha.

## Próxima verificação em fonte

A receita provisória de paleta autoral do piloto gera três espécimes `RPG::Map` **somente em memória**, com as cortinas fechadas, a primeira aberta e ambas abertas. A prova compara as 2.139 células com o modelo da planta, verifica ida e volta pelo caminho e exige bordas fechadas. Não são gravados índices, arquivos de mapa, eventos de navegação, placas de interação ou ligações à cidade. Não confundir colisão em formato nativo com jogo rodando no motor.

## Proposta de travessia, ainda desligada

A prova seguinte usa cópias em memória para um par de ida e volta: cidade (22,6) → saguão (11,29) e saguão (11,30) → cidade (22,7). Os pares não reutilizam o próprio gatilho como chegada. A praça ainda liga as direções Rota 2 e Dreamyard, e a entrada hipotética não permite alcançar o líder sem resolver as cortinas. Os desenhos originais continuam sem essa porta. Não há evento `Transfer Player`, MapID reservado, mapa montado nem acesso pelo jogo.

## Circuito de circulação candidato

Um ensaio independente combina apenas as plantas em memória: Rota 2 → Striaton → saguão → Striaton → Dreamyard → Striaton → Rota 2, com chegada distinta em cada lado e caminho de volta ao sul. O norte da Rota 2 existente e o líder continuam fechados. Isto valida a distribuição dos caminhos para futura ligação, não autoriza nem implementa os portais no jogo.

## Diagnóstico do motor

O Game.exe apontou que uma janela decorativa herdada da planta genérica encobria a parede na célula (3,1): camada inferior de parede bloqueada, mas camada superior passável com prioridade zero. Foram removidas as decorações herdadas **apenas da amostra de colisão**, sem mudar a paleta compartilhada, o tileset de Kanto ou mapa instalado. A confirmação passa pelo mesmo motor.

## Caminhada e comandos de placas no motor isolado

[Windows 47567853940](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47567853940), job 145823605159, revisão `e16eb5011c64b5181302901929b9b9121bd679a5`: `UNOVA_UN03_GYM_PLATE_WALK_NATIVE_UNINDEXED_ONLY`. Passos reais de colisão do motor, ordem Água/Planta, 24 passos de volta. O mapa não foi montado. A rodada seguinte usa o interpretador nativo para despachar comandos de teste: dois acertos e cinco recusas (distância, ordem ou repetição), sem instalar gatilho de placa nem registrar mapa ou evento. Não é prova de toque em um evento de campanha.

[Windows 47570547247](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47570547247), job 145832129524, revisão `3a5769c92dc864d7f7d09a2b220e27e236747680`, confirmou sete comandos de placas pelo interpretador original: dois aceitos e cinco recusados, sem registrar mapas ou eventos. A rodada seguinte prepara o desafio a partir da célula alcançada pelas placas e confere se a volta à entrada permanece possível tanto na derrota quanto na vitória. Não valida blackout regional nem integração da campanha.

[Windows 47570754901](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47570754901), job 145832769752, revisão `934605ac076e02b2867400a3511c3e69352888b4`: seis batalhas nativas isoladas; o comando só aceitou desafiar no ponto do líder, e em todos os resultados o caminho de volta passou em 24 passos. Não exercita blackout ou portas reais. Próximo recorte independente: primeira versão editável da barreira de Cut de Dreamyard e caminho de retorno ao ponto exterior de Fennel, sem montar mapas ou abrir novas casas.
