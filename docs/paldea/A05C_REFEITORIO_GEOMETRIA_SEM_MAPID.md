# A05c · Refeitório com balcão fechado, sem MapID

O refeitório é uma sala distinta da sala 1-A e do saguão. A [gravação de Violet](https://www.youtube.com/watch?v=dLwBy9JLR0c&t=5462s)
e a [gravação de Scarlet](https://www.youtube.com/watch?v=8vPxt_WkGTw&t=86s)
mostram a conversa com Arven e, mais tarde, a ligação anônima. As
[capturas originais de jogo do balcão](https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/naranja-uva-academy-treasure-hunt)
e da [circulação entre as mesas](https://media.bisafans.de/5d93d27/spiele/editionen/karmesin-purpur/komplettloesung/034.jpg)
sustentam as duas funções espaciais. A área pública tem mesas dispostas de modo
a manter o corredor principal; a seção de serviço ao fundo fica separada por
balcão. A imagem não fornece uma geometria norte/sul à escala XP, nem fixa o
lado da porta, a pose de Arven, a região exata do telefonema ou uma chegada
ao saguão. Por isso o perímetro está todo fechado.

A geometria 2D é própria, 31×21: 413 células públicas alcançáveis, 24 células
de serviço isoladas, seis marcos com caminho de ida/volta e seis mesas sólidas.
São usados só tiles da paleta interna de Kanto (slot 18) verificados em
[A04x](A04X_SAGUAO_ACADEMIA_SEM_EVENTOS.md); a CI usa o recibo da passagem,
não uma nova extração no runner. Não foram copiados mapa, imagem ou recursos
das fontes de referência.

O mapa serializado existe somente em memória. Sem número, `MapInfos`,
personagens, eventos, vendedor, telefonema, ligação, script de comida,
carregamento no motor, save ou ativação do arco. A04/A05 ainda não passam:
faltam mapa oficialmente reservado, retorno autenticado, Arven autorizado e
cena nativa com o primeiro telefonema depois da apresentação dos Titãs.
Isso não ocupa o espaço do segundo telefonema. O resultado é a segunda de
seis salas lógicas posteriores ao saguão com geometria própria; preserva
**12/88 terrenos numerados** e **2/20 fases aceitas**.
