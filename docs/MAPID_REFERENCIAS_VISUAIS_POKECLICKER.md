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
## Estudo do projeto-fonte do PokéClicker

Revisão em **09/12/2026**. Fontes fixadas: [PokéClicker, revisão `b6b4200d6a7f`](https://github.com/pokeclicker/pokeclicker/tree/b6b4200d6a7f8d0528727b64155028bf18bba5bf) e [Wiki, revisão `675918717bc0`](https://github.com/pokeclicker/pokeclicker-wiki/tree/675918717bc09f7945934f5a3782acf509386a9e). O resultado mais útil é que o repositório contém **o mapa de arte em camadas e as áreas clicáveis em arquivos separados**.

| Fonte | O que contém | O que aproveitar como referência |
| --- | --- | --- |
| [Guia da pasta Map tools](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/README.md) | Fluxo no Tiled, composição de terreno e água, posicionamento de marcos, escala e exportação. | Entender a ordem das camadas, a leitura de altura e o tratamento da orla. |
| [Melemele editável](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_melemele.tmx) | Mapa ortogonal de 100 × 60 células, cada uma de 16 × 16 px. A revisão tem 17 camadas de tiles, todas em CSV, e não tem camada de objetos. | Isolar contornos, trilhas e vegetação. O atlas inteiro serve de contexto; a rota deve ser delimitada antes de ser redesenhada. |
| [Imagem exportada de Melemele](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/src/assets/images/alola-melemele.png) | Arte final de 1600 × 960 px, sem exigir reconstruir o projeto web. | Melhor ponto de partida para um recorte visual limpo e uma comparação de silhuetas. |
| [AlolaSVG.html](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/src/components/regionMaps/AlolaSVG.html#L289-L414) e [mapRoute.ejs](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/src/templates/mapRoute.ejs) | Retângulos clicáveis, ligações de interface, numeração e rotação. As posições são dadas em células de 16 px e convertidas pelo template. | Delimitar o destaque de cada rota sem seguir a cor rosa a olho. O retângulo representa um alvo de interface, não piso caminhável. |
| [gameHelper.js da Wiki](https://github.com/pokeclicker/pokeclicker-wiki/blob/675918717bc09f7945934f5a3782acf509386a9e/scripts/gameHelper.js#L260-L320) | A Wiki escolhe a imagem da sub-região e extrai do HTML do jogo só os elementos correspondentes à rota selecionada. | Conferir por que a Wiki realça um trecho, embora mostre a ilha toda. |
| [Formato TMX](https://doc.mapeditor.org/en/stable/reference/tmx-map-format/) e [Terrain Sets](https://doc.mapeditor.org/en/stable/manual/terrain/) | Referência oficial do Tiled para dependências externas, camadas e combinação de bordas. | Abrir ou inspecionar o projeto corretamente; não confundir o conector gráfico de um tile com sua passagem no motor do Blue. |

### Como o atlas foi construído

- **Água primeiro.** Melemele tem uma base de água e uma camada de água tonalizada. Depois vem a silhueta da ilha. A diferença de cor ajuda a ler a profundidade sem depender de uma linha preta em volta do mapa.
- **Relevo em passadas.** O guia recomenda separar os níveis em várias camadas. No TMX, a base do terreno e os patamares aparecem entre camadas de rotas e detalhes. Isso permite que uma trilha passe no piso acima ou abaixo de uma escarpa sem receber a mesma borda. A borda escura, o topo claro e a faixa de pedra junto ao mar dão leitura à altura; as quinas precisam virar junto com o patamar.
- **Elementos por cima.** Pontes, construções e copas têm camadas próprias. No arquivo de Melemele, as copas ainda se distribuem por mais de uma camada. Isso ajuda a montar o bosque sem transformar toda a área em obstáculos, nem esconder o início da trilha.
- **Peças de mais de uma fonte.** Melemele referencia [`tiles_FRLG.tsx`](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/tiles_FRLG.tsx), [`tiles_Advanced.tsx`](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/tiles_Advanced.tsx) e [`tiles_custom.tsx`](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/tiles_custom.tsx). As duas primeiras folhas definem conjuntos de terreno para combinar trechos de caminho, costa e morro. O visual final não vem de um único tileset puro de Kanto ou Hoenn. Ao trabalhar com outra folha, procure equivalentes por função: trecho reto, canto interno, canto externo, parede e base do barranco.
- **Arquivo reproduzível para consulta.** Para abrir offline no Tiled, manter o `.tmx`, os `.tsx` que ele referencia e os PNGs apontados por esses `.tsx` na estrutura relativa original. Uma folha ausente pode fazer a área parecer vazia. Se ler o XML diretamente, `0` significa célula vazia; os GIDs precisam ser interpretados levando em conta `firstgid` e os bits de transformação do Tiled. Eles **não** são IDs de tiles do RPG Maker XP.

### Índice dos arquivos editáveis (Gerações 1–8)

Os nomes abaixo foram conferidos na pasta da revisão fixada. As divisões são do atlas; não autorizam reservá-las como MapIDs no Blue.

| Região | Arquivo ou grupo no PokéClicker |
| --- | --- |
| Kanto | [Kanto](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Kanto_kanto.tmx), [Sevii 1–3](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Kanto_sevii123.tmx), [Sevii 4–7](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Kanto_sevii4567.tmx) |
| Johto | [Johto](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Johto.tmx) |
| Hoenn | [Hoenn](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Hoenn.tmx) |
| Sinnoh | [Sinnoh](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Sinnoh.tmx) |
| Unova | [Unova](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Unova.tmx) |
| Kalos | [Kalos](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Kalos.tmx) |
| Alola | [Melemele](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_melemele.tmx), [Akala](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_akala.tmx), [Ula’ula](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_Ulaula.tmx), [Poni](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Alola_Poni.tmx). `Alola_Magikarp_Jump.tmx` é um atlas separado e não serve de planta das rotas de USUM. |
| Galar | [Sul](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Galar_South.tmx), [Norte](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Galar_North.tmx), [Isle of Armor](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Galar_Isle_of_Armor.tmx), [Crown Tundra](https://github.com/pokeclicker/pokeclicker/blob/b6b4200d6a7f8d0528727b64155028bf18bba5bf/other/Map%20tools/Galar_Crown_Tundra.tmx) |

### Exemplo conferido: Rota 2 de Melemele (6011)

Use o [destaque da Rota 2](https://wiki.pokeclicker.com/#!Routes/Alola_Route_2) como máscara e o TMX da ilha como fundo. A máscara foi calculada a partir dos **14 retângulos** de `route: 2, region: 6` na revisão fixada de `AlolaSVG.html`. Na transformação do template, o retângulo que tem `rotate: true` troca largura por altura sem mudar a origem final. Os demais conservam dimensões e origem. Somando as áreas como uma **união**, sem contar sobreposições, a máscara tem **121 células** e é conexa por lados. Isso comprova a forma do destaque no atlas, não a colisão da rota no Blue.

| Medição | Resultado |
| --- | --- |
| Retângulo longo do trecho oeste/norte | Origem em célula `(10, 12)`; `17 × 3` antes da rotação; `3 × 17` depois. |
| Caixa da união, em células | `x=[10,31)`, `y=[7,29)` com origem no alto à esquerda. O limite direito/inferior é exclusivo. |
| Caixa da união, em pixels do atlas | Origem `(160,112)`, tamanho `336 × 352`; equivalente a `x=[160,496)`, `y=[112,464)`. |
| Quadro ampliado para estudar o entorno | Sugestão: origem `(48,96)`, tamanho `560 × 400`. Mostra o motel, o patamar do cemitério e a vizinhança de Verdant. Tudo fora da máscara continua sendo **contexto**. |

**Leitura para o desenho em Hoenn/RSE:** começar pelo corredor que sobe desde Hau’oli junto à costa oeste, faz a curva larga e avança para nordeste. Dar continuidade à parede de pedra debaixo do motel e ao patamar ao sul do cemitério, usando quinas e transições entre os lados, em vez de barras de pedra soltas. Manter o bosque de Verdant a leste como marco; o caminho principal precisa continuar legível mesmo sem copas ou fachadas. No recorte, praia, cemitério, campos e caverna ajudam a entender o entorno, mas não viram setores jogáveis dentro do 6011.

**Confirmação de edição:** o trajeto e os lugares vizinhos devem ser checados no [percurso gravado de Ultra Moon](https://www.youtube.com/watch?v=V9ue_u0MSh8) e no [guia da Rota 2 de USUM](https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Ultra_Sun_and_Ultra_Moon/Part_3), principalmente o acesso a Big Wave Beach, que diferencia os jogos Ultra. No registro de Alola do Blue, Hau’oli (6001), Rota 3 (6012), Verdant (6032), cemitério (6033), campos (6034) e praia (6035) são referências separadas; não criar novos IDs nem abrir essas passagens pelo destaque. O motel é um marco do corredor; não se infere um novo ID de interior a partir da fachada. Veja a [ficha da revisão da Rota 2 no Blue](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/8c375ac1077071c72fa56f7c63f6d8757edfa51c/docs/alola/ROTA_02_REVISAO_VISUAL.md).

### Procedimento reutilizável no Blue

1. **Fixar as fontes.** Registrar repositório e revisão, sub-região, edição original e chave do registro central do Blue. Confirmar a rota com região/sub-região, não apenas pelo número.
2. **Isolar o trecho.** Abrir o TMX com as dependências, conferir a imagem completa e fazer um recorte com margem de contexto. Usar os elementos da interface para separar a rota das áreas vizinhas. Ao reproduzir o destaque para análise, aplicar a rotação pelo template e tirar a união das células; não tratar as áreas vazias dentro da caixa retangular como parte da rota.
3. **Redesenhar de baixo para cima.** Primeiro a costa e os níveis do terreno, depois a trilha, depois as paredes de pedra e seus retornos, depois copas e marcos. Fazer uma revisão sem decoração para enxergar falhas de contorno. Se um barranco muda de direção, mudar também a orientação da quina e conferir o encontro com o nível seguinte. A resolução de 16 px do atlas não determina o tamanho do mapa do Blue nem suas coordenadas de entrada.
4. **Escolher a paleta pelo visual e pela fonte.** Em Melemele, comparar Kanto/FRLG e Hoenn/RSE no mesmo traçado. Hoenn é a direção visual preferida por Gabriel para a prévia da Rota 2; isso não aprova o uso em outros mapas nem a distribuição do pacote. Especificar quais tiles fazem cada função e confirmar seus autotiles, prioridades e passagens no formato do projeto antes de integrar. Se algum recurso não tiver uso confirmado, manter a prévia separada ou trocar por uma peça autoral ou já aprovada.
5. **Comparar em duas escalas.** Na miniatura, checar costa, curva, níveis e ordem dos marcos. A 100%, procurar quinas desconectadas, areia entrando no paredão, recortes em copas, fachadas apoiadas no vazio e trilhas que parecem terminar no mar. Enviar o recorte e a prévia com rótulos claros, no mesmo enquadramento sempre que possível.
6. **Revalidar no motor.** Antes de substituir um mapa testado, guardar a versão anterior e registrar os pontos de entrada/saída e eventos que precisam sobreviver. No Windows descartável, conferir colisão, travessias ida/volta, bloqueios ainda fechados, eventos e save/reabertura quando o recorte altera progressão. Aprovação visual, teste estático, execução no motor e publicação são quatro estados distintos.

### Créditos, direitos e limites da prova

Usar links e números de revisão, não incluir o TMX, o PNG do atlas, as folhas de tiles do PokéClicker ou a máscara SVG na distribuição. A procedência de folhas misturadas nem sempre pode ser determinada só pelo nome `.tsx`. Antes de publicar recursos gráficos de terceiros, a revisão precisa identificar fonte, créditos e permissão do recurso específico. O estudo comprova como a referência foi construída; não certifica permissões, jogabilidade, visibilidade de atores, níveis, encontros nem acesso aos vizinhos dentro do Blue.

