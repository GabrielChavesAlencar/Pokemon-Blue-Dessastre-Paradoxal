# Referências visuais para desenhar e polir mapas do MapID

**Projeto:** Pokémon Blue — Desastre Paradoxal  
**Escopo:** Kanto a Galar, gerações 1 a 8. Paldea, Hisui e Decades não entram neste guia.

## Regra de trabalho

**Sempre consultar a [PokéClicker Wiki → Routes](https://wiki.pokeclicker.com/#!Routes) antes de desenhar um mapa sem referência ou refazer um mapa cuja aparência ficou ruim.** Fazer isso na primeira revisão visual da fase, antes de mexer no arquivo. Um mapa aprovado em colisão ou compilação ainda pode precisar de polimento.

A Wiki mostra **o trecho destacado sobre um mapa regional**. Use para localizar a rota, entender a silhueta geral, o entorno, os marcos grandes e as ligações aparentes. O [modelo da página de rota](https://github.com/pokeclicker/pokeclicker-wiki/blob/main/pages/Routes/main.html) e o [código que gera o destaque regional](https://github.com/pokeclicker/pokeclicker-wiki/blob/main/scripts/gameHelper.js) mostram de onde vem a visualização. O destaque nem sempre é uma planta jogável com cada tile. Se não renderizar, use o índice da região, confirme o nome na [lista de rotas do PokéClicker](https://github.com/pokeclicker/pokeclicker/blob/develop/src/modules/routes/RouteData.ts) e procure uma captura da edição original. Se a rota só tiver visão regional, registre esse limite.

## Atalhos por região

Os links de exemplo são pontos de partida, não uma lista do que já está pronto.

| Geração | Índice da região | Exemplo na Wiki | Como usar no desenho |
| --- | --- | --- | --- |
| 1 | [Kanto](https://wiki.pokeclicker.com/#!Regions/Kanto) | [Kanto Route 1](https://wiki.pokeclicker.com/#!Routes/Kanto%20Route%201) | FRLG como referência local de estilo: bordas de mata, gramado e ligação entre cidades. |
| 2 | [Johto](https://wiki.pokeclicker.com/#!Regions/Johto) | [Johto Route 29](https://wiki.pokeclicker.com/#!Routes/Johto%20Route%2029) | Separar silhueta dos caminhos, desníveis e vegetação. Para interiores, confirmar em HGSS ou em material autorizado. |
| 3 | [Hoenn](https://wiki.pokeclicker.com/#!Regions/Hoenn) | [Hoenn Route 101](https://wiki.pokeclicker.com/#!Routes/Hoenn%20Route%20101) | Priorizar a leitura de caminhos, vegetação e bordas d’água. Confirmar a edição do mapa antes de decidir entradas. |
| 4 | [Sinnoh](https://wiki.pokeclicker.com/#!Regions/Sinnoh) | [Sinnoh Route 201](https://wiki.pokeclicker.com/#!Routes/Sinnoh%20Route%20201) | Usar textura de terreno e distribuição de espaços abertos como pistas. Confirmar alturas, neve e entradas por local. |
| 5 | [Unova](https://wiki.pokeclicker.com/#!Regions/Unova) | [Unova Route 1](https://wiki.pokeclicker.com/#!Routes/Unova%20Route%201) | Identificar se o trecho vem de BW ou B2W2. Conferir terreno e marcos na edição escolhida. |
| 6 | [Kalos](https://wiki.pokeclicker.com/#!Regions/Kalos) | [Kalos Route 2](https://wiki.pokeclicker.com/#!Routes/Kalos%20Route%202) | Traduzir o enquadramento 3D em vista de cima com tiles de Kanto/FRLG; manter marcos e ritmo do caminho. |
| 7 | [Alola](https://wiki.pokeclicker.com/#!Regions/Alola) | [Alola Route 1](https://wiki.pokeclicker.com/#!Routes/Alola%20Route%201) | Anotar ilha e sub-região; não juntar trechos de SM e USUM sem conferência. Referência para quando o trabalho de Alola for retomado. |
| 8 | [Galar](https://wiki.pokeclicker.com/#!Regions/Galar) | [Galar Route 2](https://wiki.pokeclicker.com/#!Routes/Galar%20Route%202) | Separar rota principal, áreas laterais e locais nomeados. Conferir as duas bocas de cada passagem no jogo de referência. |

## Do mapa regional a um mapa jogável

1. **Identificar.** Registrar região, edição de referência, nome da rota e MapID do projeto. Números de rota repetem entre regiões; nunca usar só “Rota 2” para decidir qual arquivo editar.
2. **Ler o visual.** Anotar de três a cinco elementos que tornam esse lugar reconhecível: curva do caminho, rio ou costa, ponte, posição relativa da mata, escada, prédio ou placa. Marcar o que é visível, o que foi confirmado em outra fonte e o que é decisão autoral do projeto.
3. **Conferir os detalhes que faltam.** Para interiores, largura exata, desníveis, passagens e áreas que a Wiki simplifica, buscar captura, vídeo ou mapa da edição original e registrar o link com o trecho ou minuto. Usar fonte separada para diálogos, NPCs, encontros, itens, bloqueios da história, posições exatas de entrada e saída e permissões para uso em jogo. Se a passagem não estiver comprovada, conservar o bloqueio ou deixar a ligação pendente; não inventar um teleporte.
4. **Redesenhar com material do projeto.** Usar o tileset de Kanto/FRLG como base visual para mapas novos que precisem dele, preservando a identidade de cada região pela forma do caminho, uso de vegetação, altura, água e marcos. Desenhar interiores relevantes do zero ou com material autorizado; não criar casas de NPCs irrelevantes só para preencher espaço. Em Johto, priorizar interiores cujo caminho, móveis ou portas não sejam legíveis.
5. **Comparar antes e depois.** Capturar a mesma área, escala e enquadramento. Checar se o caminho principal é legível, se portas e saídas parecem utilizáveis, se as bordas não têm emendas visíveis e se objetos e paredes têm escala coerente. Uma miniatura ajuda a avaliar a forma geral; a visão no tamanho do jogador ajuda a identificar passagem e colisão confusas.
6. **Validar separadamente.** Nos workflows, conferir MapID e dono, paleta e tiles válidos, zonas caminháveis, colisão, duas direções da entrada/saída, integridade dos eventos e saves quando aplicável. Marcar **visual revisado**, **montado** e **testado no jogo** separadamente. Uma fase verde de imagem não comprova que o mapa esteja jogável.

## Ficha para copiar em cada fase

```text
Região / edição / rota:
MapID / dono / arquivo:
Problema visual que motivou a revisão:
PokéClicker Wiki (link e data da consulta):
Marcos que aparecem na referência:
Complemento da edição original (link e trecho):
Decisões autorais do MapID:
Antes / depois:
Colisão, entradas e eventos preservados ou validados:
Status: visual revisado | montado | testado no jogo
Dúvidas ou conexões ainda fechadas:
```

## Limite de uso

A PokéClicker Wiki é uma referência visual para orientar o desenho; os encontros, níveis e requisitos que ela publica pertencem ao PokéClicker. A [licença do repositório da Wiki](https://github.com/pokeclicker/pokeclicker-wiki/blob/main/LICENSE) não é prova de autorização individual para copiar arte de terceiros. Neste fluxo: **citar os links, não incluir imagens, sprites, tiles, SVGs ou áudio desse site na distribuição**. Se for preciso importar um recurso, confirmar separadamente a origem, a permissão e os créditos exigidos.
